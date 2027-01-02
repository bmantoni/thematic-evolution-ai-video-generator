"""Follow verified takes to the requested discovery, without submitting work."""
from argparse import Namespace
from copy import deepcopy
from pathlib import Path
import tempfile

from tools.hybrid.direction import direct
from tools.hybrid.discovery.choices import apply_one, continuation
from tools.hybrid.timing import FPS, SPAN, boundary


def apply(plan, state, story, record, args):
    """Bind each later discovery to the exact completed endpoint that produced it."""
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
    from tools.hybrid.production.preview import preview, opening, variations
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
