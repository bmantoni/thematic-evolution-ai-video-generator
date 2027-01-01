"""High-level hybrid storyboard. File inputs are resolved relative to the story."""
import hashlib
import json
from pathlib import Path

from storyboard_timing import MusicalClock
from tools.hybrid_storyboard import FPS, SPAN, boundary, text
from tools.reference_replay import digest

# Older production records keep the original four-second default.
PRODUCTION_VERSION = 3
TRANSITION_SHOTS = {'morph': 4, 'journey_inward': 4, 'journey_outward': 4, 'evolution': 3}
TRANSITIONS = set(TRANSITION_SHOTS)
FIELDS = {'seconds', 'bar', 'beat', 'prompt', 'transition', 'transition_seconds',
          'elaboration', 'camera', 'reference', 'transformation'}


def signature(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def fields(obj, allowed, label):
    if not isinstance(obj, dict):
        raise ValueError(f'{label} must be an object')
    extra = obj.keys() - allowed
    if extra:
        raise ValueError(f"Unknown {label} field(s): {', '.join(sorted(extra))}")


def image(path, root):
    name = text(path)
    source = root / name
    if not source.is_file():
        raise ValueError(f'Missing image: {name}')
    from PIL import Image
    with Image.open(source) as im:
        im.verify()
    return dict(path=name, sha256=digest(source))


def transition_span(cue, kind, previous, arrival, version):
    if 'transition_seconds' in cue:
        return boundary(cue['transition_seconds'])
    if version < 3:
        return SPAN
    available = arrival - previous['arrival']
    # Let an authored action play before leaving, unless only one shot fits.
    if 'elaboration' in previous and available > SPAN:
        available -= SPAN
    return min(available, TRANSITION_SHOTS[kind] * SPAN)


def compile_story(board, root=Path('.'), *, version=PRODUCTION_VERSION):
    """Expand arrival cues into consecutive four-second shots. Never run a model."""
    fields(board, {'name', 'duration', 'starter', 'style', 'resolution', 'music', 'scenes'}, 'story')
    duration = boundary(board['duration'])
    resolution = board['resolution']
    if (not isinstance(resolution, list) or len(resolution) != 2
            or any(type(n) is not int or n <= 0 for n in resolution)):
        raise ValueError('resolution must contain positive integer width and height')
    cues = board['scenes']
    if not duration or not isinstance(cues, list) or not cues:
        raise ValueError('Supply a positive duration and an opening scene')
    clock = MusicalClock.from_config(board.get('music', {'bpm': 120}), strict=True)
    if 'music' in board:
        fields(board['music'], {'bpm', 'beats_per_bar', 'offset_seconds'}, 'music')
    scenes = []
    for k, cue in enumerate(cues):
        fields(cue, FIELDS, f'scene {k+1}')
        if 'bar' in cue and 'music' not in board:
            raise ValueError('Bar cues require music.bpm')
        start = boundary(clock.seconds_at(cue))
        if start > duration or (not k and start) or (k and start <= scenes[-1]['arrival']):
            raise ValueError('Start at zero and use increasing arrivals within the duration')
        scene = dict(arrival=start, prompt=text(cue['prompt']))
        for key in ('camera', 'elaboration'):
            if key in cue:
                scene[key] = text(cue[key])
        if 'reference' in cue:
            scene['reference'] = image(cue['reference'], root)
        if k:
            transition = text(cue.get('transition', 'morph'))
            if transition not in TRANSITIONS:
                raise ValueError(f'Unknown transition {transition}')
            span = transition_span(cue, transition, scenes[-1], start, version)
            if not span or start - span < scenes[-1]['arrival']:
                raise ValueError('Transition must fit between consecutive arrivals')
            scene.update(transition=transition, begin=start-span)
        elif any(key in cue for key in ('transition', 'transition_seconds', 'transformation')):
            raise ValueError('The opening scene cannot have an incoming transition')
        scenes.append(scene)

    plan = dict(name=text(board.get('name', 'Untitled')), fps=FPS, frames=duration,
                resolution=resolution, style=text(board['style']), starter=image(board['starter'], root),
                scenes=scenes, shots=[])
    previous = signature([resolution, plan['style'], plan['starter']['sha256']])
    active = 0
    for start in range(0, duration, SPAN):
        if active+1 < len(scenes) and scenes[active+1]['arrival'] == start:
            active += 1
        incoming = active+1 < len(scenes) and start >= scenes[active+1]['begin']
        target = active + int(incoming)
        scene = scenes[target]
        shot = dict(start=start, end=start+SPAN, depends_on=start-SPAN if start else None,
                    action='transform' if incoming else 'elaborate', scene=scene['prompt'],
                    behavior=scene['transition'] if incoming else 'elaboration', cue=target)
        # Keep later cues independent of an already approved prefix.
        previous = signature([previous, shot, scenes[active], scene])
        shot['intent'] = previous
        plan['shots'].append(shot)
    # Keep discovery reproducible when only the animation note changes.
    for cue, scene in zip(cues, scenes, strict=True):
        if 'transformation' in cue:
            scene['transformation'] = text(cue['transformation'])
    for shot in plan['shots']:
        note = scenes[shot['cue']].get('transformation')
        if note and shot['action'] == 'transform':
            shot['discovery_intent'] = shot['intent']
            shot['intent'] = signature([shot['intent'], note])
    return plan
