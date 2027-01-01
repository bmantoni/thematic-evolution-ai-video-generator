"""Persist suggestions separately from artist choices and apply them to the shot plan."""
from tools.hybrid_discovery import collect, context, save_json
from tools.hybrid_story import PRODUCTION_VERSION, compile_story, signature
from tools.hybrid_storyboard import STRIDE, FPS
from tools.reference_replay import digest, read


def proposal(record):
    return record.parent/(record.stem+'.discovery')/'proposal.json'


def proposal_for(record, ctx):
    # Preserve the original proposal and overrides when the first scene changes.
    path = proposal(record)
    if path.exists() and read(path)['key'] != ctx['key']:
        return ctx['directory']/'proposal.json'
    return path


def discover(ctx, record, client, count, clip=None):
    from tools.keyframe_rank import rank
    from tools.scene_readiness import Clip
    path = proposal_for(record, ctx)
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
        path = proposal_for(record, ctx)
        if not path.exists():
            raise ValueError('Stale discovery. Story or source changed.')
        data = read(path)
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
                    reviewed=self.override.exists(),
                    timing=times, direct_timing=schedule(self.end), suggested_stop=suggestion, stop=stop,
                    revision=signature([self.id, self.selected, self.stop]))

    def save(self, selection, revision, stop=None):
        from tools.hybrid_production import resolve
        state = read(self.record) if self.record.exists() else dict(version=PRODUCTION_VERSION, guides={})
        plan = compile_story(read(self.story), self.story.parent, version=state['version'])
        resolve(plan, state, self.record.parent)
        if self.section:
            from tools.hybrid_storyboard import SPAN
            state = self.section
            plan['cached'] = self.start//SPAN
            cue = plan['shots'][plan['cached']]['cue']
            if state['_local_intent']:
                shot = plan['shots'][plan['cached']]
                # Recheck the original cue, including its scheduled start.
                shot['discovery_intent'] = continuation_intent(plan, shot)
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
                        # Adjacent shots rebase their shared endpoint paths independently.
                        shot['guides'][at] = guide.copy()
                        if not self.legacy and j and f > shot['start']:
                            shot['layout_change'] = max(shot.get('layout_change', 0.), round(delta, 4))
                    if shot['end'] == self.end and f == self.end:
                        shot['needs'] = [x for x in shot['needs'] if x != 'choose destination']
                    if f == shot['start'] == 0:
                        shot['needs'] = [x for x in shot['needs'] if x != 'establish opening from starter']


def apply(plan, state, story, record, args):
    """Bind each later discovery to the exact completed endpoint that produced it."""
    from argparse import Namespace
    from tools.hybrid_storyboard import boundary, SPAN
    from tools.hybrid_director import direct
    from copy import deepcopy
    import tempfile
    from pathlib import Path

    after = getattr(args, 'after', None)
    requested = boundary(after) if after is not None else None
    early = requested is None or requested == plan['cached']*SPAN
    quiet = Namespace()
    apply_one(plan, state, story, record, args if early else quiet)
    if 'discovery' in plan:
        plan['discoveries'] = [plan['discovery']]
    root = record.parent / (record.stem+'.discovery')
    if early and not any(root.glob('continuation-*')):
        return
    # A fresh plan needs only Pillow. Load the render backend for continuations.
    from tools.hybrid_run import preview, opening, variations
    end = plan['frames'] if getattr(args, 'through', None) is None else boundary(args.through)
    seeds = variations(getattr(args,'vary',[]), plan['cached']*SPAN, end)
    found = early
    for shot in plan['shots'][plan['cached']+1:]:
        start = shot['start']
        if start >= end or shot['action'] != 'transform':
            continue
        cue = plan['scenes'][shot['cue']]
        previous = plan.get('discovery', {})
        resume = (previous.get('stop') or {}).get('resume')
        if start != cue['begin'] and start != resume:
            continue
        if requested != start and not any(root.glob(f'continuation-{start}-*')):
            continue
        prior = direct(deepcopy(plan))
        with tempfile.TemporaryDirectory() as tmp:
            first = opening(prior, state, story, record, Path(tmp))
            rows = preview(prior, state, record, first, start, seeds)
        if not rows or rows[-1]['action'] != 'reuse':
            if requested == start:
                raise ValueError(f'Complete the earlier shots through {start/FPS:g}s before discovery.')
            break
        run = record.parent/'.visualizer'/rows[-1]['key']/'run'
        continuation(plan, state, story, record, shot, run, args if requested == start else quiet)
        if requested == start:
            found = True
    if not found:
        raise ValueError('Choose a transition start or the resume time of an intermediate stop')


def continuation_intent(plan, shot):
    cue = plan['scenes'][shot['cue']]
    target = {k: v for k, v in cue.items() if k != 'transformation'}
    return signature([shot['start'], target, plan['scenes'][shot['cue']-1]['prompt'],
                      plan['style'], plan['resolution']])


def continuation(plan, state, story, record, shot, run, args):
    """Apply the same endpoint-bound proposal in review, planning and production."""
    from copy import deepcopy
    from tools.hybrid_handoff import bind
    from tools.hybrid_storyboard import SPAN

    root = proposal(record).parent
    start = shot['start']
    cue = plan['scenes'][shot['cue']]
    # Keep old proposals addressable. New discoveries depend on this scene and
    # the three images used for handoff, not the complete earlier shot history.
    receipt = read(run/'receipt.json')['frames']
    label = signature([receipt['frame_096.png'], digest(run/'receipt.json'),
                       shot.get('discovery_intent', shot['intent'])])
    section = root / f'continuation-{start}-{label}'
    subset = deepcopy(plan)
    current = subset['shots'][start//SPAN]
    local_intent = not section.exists()
    if local_intent:
        intent = continuation_intent(plan, shot)
        current['discovery_intent'] = intent
        label = signature([intent, *[receipt[f'frame_{i:03d}.png'] for i in (84, 94, 96)]])
        section = root / f'continuation-{start}-{label}'
    section_record = section/'choices.json'
    if not proposal(section_record).exists() and not vars(args):
        return
    subset['cached'] = start//SPAN
    subset['scenes'][shot['cue']]['begin'] = start
    binding = bind(run, section)
    section_state = dict(version=state['version'], guides={}, handoff=binding)
    if any(start < int(f) <= cue['arrival'] for f in state['guides']):
        raise ValueError('Transition already has explicit guides')
    if 'prefix' in state:
        section_state['prefix'] = state['prefix']
    section_state['_section'] = start
    section_state['_local_intent'] = local_intent
    apply_one(subset, section_state, story, section_record, args)
    if 'collected' in subset:
        plan['collected'] = subset['collected']
    info = subset.get('discovery')
    if info and info['start'] == start:
        for sub in subset['shots'][start//SPAN:cue['arrival']//SPAN]:
            for guide in sub['guides'].values():
                if guide['origin'] in ('automatic','chosen','source'):
                    guide['path'] = (section/guide['path']).relative_to(record.parent).as_posix()
            plan['shots'][sub['start']//SPAN] = sub
        plan['discovery'] = info
        plan.setdefault('discoveries', []).append(info)


def apply_one(plan, state, story, record, args):
    path = proposal(record)
    if path.exists():
        index = plan['cached']
        if index == len(plan['shots']) or plan['shots'][index]['action'] != 'transform':
            if not any(getattr(args, flag, False) for flag in
                       ('generate', 'rank', 'collect', 'select', 'stop_at', 'restore', 'serve', 'browser')):
                return
        path = proposal_for(record, context(plan, state, story, record))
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
        selection = None
        if args.select is not None:
            selection = review.auto if args.select == 'auto' else [int(i) for i in args.select.split(',')]
        review.save(selection, review.info()['revision'])
    review.attach(plan)
    if getattr(args, 'browser', False) or getattr(args, 'serve', False):
        from tools.keyframe_review import serve
        serve(review, args.browser)
