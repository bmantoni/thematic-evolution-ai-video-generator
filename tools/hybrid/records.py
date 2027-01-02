"""Resolve saved decisions, pinned guides and verified cached openings."""
import os
from pathlib import Path

from tools.hybrid import archive
from tools.hybrid.files import digest, read
from tools.hybrid.story import PRODUCTION_VERSION, fields, image
from tools.hybrid.timing import SPAN, STRIDE, boundary


def bind(plan, bundle, pin, folder):
    """Explicitly associate the artist's story with a known historical production."""
    m, assets, _ = archive.verify(bundle, pin)
    if m['frame_count'] > plan['frames'] or [m['width'], m['height']] != plan['resolution']:
        raise ValueError('The story must cover the archive and match its resolution')
    source = read(assets['records/board.json'])
    prior = read(assets['records/plan.json'])
    cues = [(s['arrival'], s['prompt']) for s in plan['scenes'] if s['arrival'] <= m['frame_count']]
    recorded = [(boundary(s['seconds']), s['scene']) for s in source['timeline']]
    if cues != recorded:
        raise ValueError('Arrival times or scene prompts differ from the archived story')
    if plan['starter']['sha256'] != m['files']['records/discovery/1/starter.png']:
        raise ValueError('Starter differs from the archived production')
    for scene in plan['scenes']:
        if scene['arrival'] > m['frame_count']:
            break
        if 'reference' in scene and scene['reference']['sha256'] not in m['files'].values():
            raise ValueError('Reference image missing from archive')
    prefix = plan['shots'][:len(m['shots'])]
    for shot, old in zip(prefix, prior['shots'], strict=True):
        if any(shot[key] != old[key] for key in ('start', 'end', 'action', 'scene')):
            raise ValueError(f"Shot at {shot['start']} differs from the archive")
    return dict(path=Path(os.path.relpath(bundle, folder)).as_posix(), sha256=pin,
                intents=[s['intent'] for s in prefix])


def manual_choices(pairs, story, plan):
    choices = {}
    for pair in pairs:
        frame, sep, path = pair.partition('=')
        if not sep or not frame.isdecimal():
            raise ValueError('Use --guide FRAME=IMAGE')
        index = int(frame)
        if index > plan['frames'] or index % STRIDE or str(index) in choices:
            raise ValueError('Use unique in-range guide frames divisible by eight')
        choices[str(index)] = image(path, story.parent)
    return choices


def resolve(plan, decisions, folder):
    """Annotate each shot with usable cached inputs or the work still required."""
    fields(decisions, {'version', 'cache', 'guides', 'handoff', 'prefix'}, 'production')
    if decisions.get('version') not in (1, 2, PRODUCTION_VERSION):
        raise ValueError('Unsupported production record')
    plan['director'] = decisions['version']
    cache = decisions.get('cache')
    if 'prefix' in decisions and 'handoff' not in decisions:
        raise ValueError('An approved prefix needs an actual shot handoff')
    overrides = decisions['guides']
    if not isinstance(overrides, dict):
        raise ValueError('Production guides must be a frame-to-image mapping')
    for frame, choice in overrides.items():
        if not frame.isdecimal() or int(frame) % STRIDE or int(frame) > plan['frames']:
            raise ValueError(f'Invalid guide frame {frame}')
        if digest(folder / choice['path']) != choice['sha256']:
            raise ValueError(f'Guide at frame {frame} changed. Review and save it again.')
    if 'handoff' in decisions:
        from tools.hybrid.handoff import load
        if cache or '0' in overrides:
            raise ValueError('Use either a handoff, a cache or an opening guide')
        _, _, plan['handoff'] = load(decisions['handoff'], folder, tuple(plan['resolution']))
        film = plan['handoff'].get('film_sha256')
        if film and 'prefix' in decisions and decisions['prefix']['sha256'] != film:
            raise ValueError('Use the finished film that matches this glide handoff')
    cached = []
    if cache is not None:
        path = folder / cache['path'] / 'manifest.json'
        if digest(path) != cache['sha256']:
            raise ValueError('The bound production manifest has changed')
        m = read(path)
        cached = m['shots']
        if not cached or len(cached) != len(cache['intents']):
            raise ValueError('Incomplete cache binding')
    valid = True
    for i, shot in enumerate(plan['shots']):
        a, b = shot['start'], shot['end']
        manual = {str(int(f)-a): dict(v, origin='manual') for f, v in overrides.items()
                  if a <= int(f) <= b}
        shot['guides'] = manual.copy()
        if not valid:
            reason = 'previous shot needs generation'
        elif i >= len(cached):
            reason = 'no cached take'
        elif shot['intent'] != cache['intents'][i]:
            reason = 'story or source changed'
        else:
            saved = cached[i]
            guides = {k: dict(path=v, sha256=m['files'][v], origin='cache')
                      for k, v in saved['guides'].items()}
            if any(v['sha256'] != guides.get(k, {}).get('sha256') for k, v in manual.items()):
                reason = 'guide choice changed'
            else:
                shot.update(status='cached', take=saved['source'], guides={**guides, **manual},
                            workflow=m['files'][saved['workflow']])
                continue
        valid = False
        needs = []
        if not i and '0' not in manual and 'handoff' not in plan:
            needs.append('establish opening from starter')
        if incoming_destination(plan, shot) and str(SPAN) not in manual:
            needs.append('choose destination')
        needs.append('animate')
        shot.update(status='pending', reason=reason, needs=needs)
    plan['cached'] = sum(s['status'] == 'cached' for s in plan['shots'])
    plan['pending'] = len(plan['shots']) - plan['cached']
    return plan


def incoming_destination(plan, shot):
    return shot['action'] == 'transform' and shot['end'] == plan['scenes'][shot['cue']]['arrival']
