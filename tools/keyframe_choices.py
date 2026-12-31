"""Persist suggestions separately from artist choices and apply them to the shot plan."""
from tools.hybrid_discovery import collect, context, save_json
from tools.hybrid_story import compile_story, signature
from tools.hybrid_storyboard import STRIDE, FPS
from tools.reference_replay import digest, read


def proposal(record):
    return record.parent/(record.stem+'.discovery')/'proposal.json'


def discover(ctx, record, client, count, clip=None):
    from tools.keyframe_rank import rank
    from tools.scene_readiness import Clip
    path = proposal(record)
    if path.exists():
        raise ValueError('Proposal already exists. Review it or use a new production record.')
    encoder = clip or Clip()
    files = collect(ctx, client, count)
    rows, auto = rank(ctx, files, encoder)
    save_json(path, dict(version=1, key=ctx['key'], auto=auto, scores=rows,
                         images=[digest(p) for p in files]))


def ordered(items, n):
    if (not isinstance(items, list) or not 1 <= len(items) <= 6 or
            any(type(i) != int or not 1 <= i < n for i in items) or
            items != sorted(set(items))):
        raise ValueError('Choose distinct candidate numbers in ascending order, ending with the destination')
    return items


def layout(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.convert('L').resize((16, 9), Image.Resampling.BOX)


def layout_change(left, right):
    from PIL import ImageChops, ImageStat
    difference = ImageStat.Stat(ImageChops.difference(left, right)).mean[0]
    return min(1., difference/128.)


class Review:
    def __init__(self, plan, state, story, record):
        self.story, self.record = story, record
        self.prefix_frames = state.get('prefix', {}).get('frames', 0)
        self.section = state if '_section' in state else None
        ctx = context(plan, state, story, record)
        self.root = ctx['directory']
        self.override = self.root/'choices.json'
        data = read(proposal(record))
        self.id = signature(data)
        if data['key'] != ctx['key'] or data['version'] != 1:
            raise ValueError('Stale discovery. Story or source changed. Use a separate --production record.')
        self.files = collect(ctx, None, len(data['images'])-1)
        if data['images'] != [digest(p) for p in self.files]:
            raise ValueError('Discovery images changed. Review the original candidates.')
        self.data = data
        self.start, self.end = ctx['start'], ctx['target']['arrival']
        self.title = ctx['target']['prompt']
        self.auto = ordered(data['auto'], len(self.files))
        from tools.hybrid_director import legacy_direction
        self.legacy = legacy_direction(plan, ctx['target'])
        self.kind = ctx['target']['transition']
        self.stop = None
        self.layouts = [layout(p) for p in self.files]
        self.scores = [dict(row, continuity=round(1.-layout_change(self.layouts[0], thumb), 4))
                       for row, thumb in zip(data['scores'], self.layouts, strict=True)]
        self.selected = self.auto
        if self.override.exists():
            choice = read(self.override)
            if choice['proposal'] != self.id:
                raise ValueError('Stale review choices. Reopen the original proposal.')
            self.selected = ordered(choice['selected'], len(self.files))
            self.stop = choice.get('stop')
            if self.stop is not None and self.stop != self.selected[-1]:
                raise ValueError('Invalid intermediate stop')

    def info(self):
        from tools.hybrid_director import offsets, suggest_stop
        from tools.hybrid_storyboard import SPAN
        end = self.end if self.stop is None else self.start + SPAN
        def schedule(until):
            return {str(n): [self.start] + [self.start + t for t in
                    offsets(self.kind, until-self.start, n, legacy=self.legacy)] for n in range(1, len(self.files))}
        times = schedule(end)
        suggestion = suggest_stop(self.scores, self.selected, self.start, self.end)
        stop = None
        if self.stop is not None:
            stop = dict(candidate=self.stop, arrival=end, resume=end+SPAN,
                        destination=self.title, limit='One intermediate stop, no automatic search')
        return dict(title=self.title, start=self.start, end=self.end, fps=FPS, stride=STRIDE,
                    prefix_frames=self.prefix_frames,
                    automatic=self.auto, selected=self.selected, scores=self.scores,
                    timing=times, direct_timing=schedule(self.end), suggested_stop=suggestion, stop=stop,
                    revision=signature([self.id, self.selected, self.stop]))

    def save(self, selection, revision, stop=None):
        from tools.hybrid_production import resolve
        state = read(self.record) if self.record.exists() else dict(version=2, guides={})
        plan = resolve(compile_story(read(self.story), self.story.parent), state, self.record.parent)
        if self.section:
            from tools.hybrid_storyboard import SPAN
            state = self.section
            plan['cached'] = self.start//SPAN
            cue = plan['shots'][plan['cached']]['cue']
            plan['scenes'][cue]['begin'] = self.start
        current = Review(plan, state, self.story, self.record)
        if self.id != current.id or revision != current.info()['revision']:
            raise ValueError('Review changed on disk. Reopen before saving.')
        if stop is not None:
            from tools.hybrid_storyboard import SPAN
            if self.end-self.start < 3*SPAN:
                raise ValueError('A stop needs three shots. Keep the cue or edit the storyboard first.')
            ordered([stop], len(self.files))
            selection = [i for i in self.selected if i < stop] + [stop]
        if selection is None:
            self.override.unlink(missing_ok=True)
            self.selected = self.auto
        else:
            chosen = ordered(selection, len(self.files))
            save_json(self.override, dict(proposal=self.id, selected=chosen, stop=stop))
            self.selected = chosen
        self.stop = stop

    def attach(self, plan):
        info = plan['discovery'] = self.info()
        info['guides'] = {}
        times = info['timing'][str(len(self.selected))]
        previous = 0
        for j, (f, i) in enumerate(zip(times, [0, *self.selected], strict=True)):
            info['guides'][str(f)] = i
            guide = dict(path=self.files[i].relative_to(self.record.parent).as_posix(),
                         sha256=self.data['images'][i], origin='source' if not j else
                         ('chosen' if self.override.exists() else 'automatic'))
            delta = layout_change(self.layouts[previous], self.layouts[i])
            previous = i
            for shot in plan['shots']:
                if shot['status'] == 'pending' and shot['start'] <= f <= shot['end']:
                    at = str(f-shot['start'])
                    if at not in shot['guides']:
                        shot['guides'][at] = guide
                        if not self.legacy and j and f > shot['start']:
                            shot['layout_change'] = max(shot.get('layout_change', 0.), round(delta, 4))
                    if shot['end'] == self.end and f == self.end:
                        shot['needs'] = [x for x in shot['needs'] if x != 'choose destination']
                    if f == shot['start'] == 0:
                        shot['needs'] = [x for x in shot['needs'] if x != 'establish opening from starter']


def apply(plan, state, story, record, args):
    """Bind each later discovery to the exact completed endpoint that produced it."""
    apply_one(plan, state, story, record, args)
    if 'discovery' in plan:
        plan['discoveries'] = [plan['discovery']]


def apply_one(plan, state, story, record, args):
    path = proposal(record)
    if getattr(args, 'collect', False):
        from tools.z_image import LocalComfy
        if args.browser or args.serve:
            raise ValueError('Use --generate or --rank to open review')
        if not path.exists():
            ctx = context(plan, state, story, record)
            collect(ctx, LocalComfy(args.port), args.candidates)
            plan['collected'] = args.candidates
            return
    if not path.exists() and (getattr(args, 'generate', False) or getattr(args, 'rank', False)):
        from tools.z_image import LocalComfy
        ctx = context(plan, state, story, record)
        discover(ctx, record, LocalComfy(args.port) if args.generate else None, args.candidates)
    if not path.exists():
        if getattr(args, 'stop_at', None) is not None or any(
                getattr(args, key, False) for key in ('select', 'restore', 'browser', 'serve')):
            raise ValueError('No proposal yet. Run discover with --generate or --rank first.')
        return
    review = Review(plan, state, story, record)
    if getattr(args, 'stop_at', None) is not None:
        review.save(None, review.info()['revision'], args.stop_at)
    elif getattr(args, 'select', None) is not None or getattr(args, 'restore', False):
        selection = [int(i) for i in args.select.split(',')] if args.select is not None else None
        review.save(selection, review.info()['revision'])
    review.attach(plan)
    if getattr(args, 'browser', False) or getattr(args, 'serve', False):
        from tools.keyframe_review import serve
        serve(review, args.browser)
