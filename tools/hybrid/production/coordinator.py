"""Walk one storyboard in order, discovering only at verified shot boundaries."""
from argparse import Namespace
from copy import deepcopy
import shlex

from tools.hybrid.direction import direct
from tools.hybrid.discovery import choices
from tools.hybrid.production import takes
from tools.hybrid.receipts import inspect
from tools.hybrid.timing import FPS, SPAN


def transitions(plan, state, end):
    """Schedule one search per unpinned transition. Explicit endpoints take priority."""
    start = plan['cached'] * SPAN
    manual = set(map(int, state['guides']))
    for cue in plan['scenes'][1:]:
        a, b = cue['begin'], cue['arrival']
        if not start <= a < end:
            continue
        if b in manual:
            continue
        if any(a < frame < b for frame in manual):
            raise ValueError(f'Pin a destination at frame {b} to use manual intermediate guides.')
        yield a


def prepare(plan, state, story, record, index, source, args, generate):
    """Choose guides for this entire transition before its first animation job."""
    shot = plan['shots'][index]
    # No discovery clients are created on a preview, resume or assembly.
    request = Namespace(generate=generate, port=args.port, candidates=args.candidates)
    if index == plan['cached']:
        choices.apply_one(plan, state, story, record, request)
        if 'discovery' in plan:
            plan['discoveries'] = [plan['discovery']]
    else:
        choices.continuation(plan, state, story, record, shot, source.parent, request)
    info = plan.get('discovery')
    if not info or info['start'] != shot['start']:
        return None
    label = 'Saved' if info['reviewed'] else 'Automatic'
    print(f"{label} keyframes at {info['start']/FPS:g}s:", *info['selected'])
    if info['stop']:
        print(f"Rediscover after the stop at {info['stop']['resume']/FPS:g}s.")
    elif not info['scores'][info['selected'][-1]]['ready']:
        print('Low confidence in destination. Inspect the keyframes with review.')
    return info


def pause(info, story, args):
    command = ['./visualizer', 'review', str(story), '--after', str(info['start']//FPS)]
    if args.production:
        command += ['--production', str(args.production)]
    for item in args.vary:
        command += ['--vary', item]
    print('Paused before animation. Save choices in the browser or accept the automatic selection.')
    print(shlex.join(command + ['--browser']))
    print(shlex.join(command + ['--select', 'auto']))
    print('Then repeat the production command with the remaining shot allowance.')


class Coordinator:
    """The proposal files and verified take receipts are the durable checkpoints."""

    def __init__(self, plan, state, story, record, args, end):
        self.plan, self.state = plan, state
        self.story, self.record, self.args = story, record, args
        self.searches = set(transitions(plan, state, end))
        self.active = None
        self.directed = direct(deepcopy(plan))

    def advance(self, index, source, generate):
        shot = self.plan['shots'][index]
        if shot['start'] in self.searches:
            self.active = prepare(self.plan, self.state, self.story, self.record,
                                  index, source, self.args, generate)
            if not self.active:
                return None
            if self.active['stop']:
                self.searches.add(self.active['stop']['resume'])
            self.directed = direct(deepcopy(self.plan))
        return self.directed

    def preview(self, source, end, seeds):
        """Follow the verified prefix. Later guide choices depend on real output."""
        rows = []
        for i in range(self.plan['cached'], end//SPAN):
            start = i*SPAN
            row = dict(index=i, frame=start, action='dependent')
            rows.append(row)
            if source is not None:
                directed = self.advance(i, source, False)
                if directed:
                    shot = directed['shots'][i]
                    guides = [takes.fingerprint(p) for p in takes.inputs(shot, self.record.parent)]
                    key = takes.identify(shot, seeds.get(start), takes.fingerprint(source), guides)
                    row['key'] = key
                    row['action'], source = inspect(self.record.parent/'.visualizer'/key)
                    continue
                source = None
            if start in self.searches:
                row['reason'] = 'discover at the handoff'
                if self.args.review:
                    row['reason'] += ' and pause for review'
        return rows

    def needs_review(self, shot):
        if (self.args.review and self.active and not self.active['reviewed']
                and shot['start'] < self.active['end']):
            pause(self.active, self.story, self.args)
            return True
        return False
