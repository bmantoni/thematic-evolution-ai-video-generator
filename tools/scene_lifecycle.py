"""Resolve scene boundaries from timeline intent before observing any images."""
import math

from storyboard_timing import number


# Quarter-second samples of the approved spiral transition. The final sample
# clears the reference. Adding Redux leaves the sampler and camera unchanged.
# (denoise, feedback blend, Redux strength, zoom)
_TRANSITION = (
    (.52, .72, .25, 1.015), (.55, .74, .42, 1.018),
    (.59, .77, .65, 1.023), (.63, .80, .90, 1.030),
    (.67, .83, 1.12, 1.037), (.70, .85, 1.30, 1.043),
    (.72, .87, 1.45, 1.046), (.72, .87, 1.45, 1.046),
    (.70, .85, 1.32, 1.043), (.67, .83, 1.10, 1.037),
    (.64, .80, .86, 1.031), (.61, .78, .63, 1.025),
    (.58, .76, .42, 1.020), (.55, .74, .22, 1.016),
    (.52, .72, None, 1.015),
)


def source_frame(seconds, fps):
    return max(0, math.ceil((number(seconds, 'scene start') - 1e-9) * fps))


def transition(cue, authored, following, duration, fps):
    """Expand one later scene. Synthetic steps never start a second search."""
    first = source_frame(cue['seconds'], fps)
    boundary = duration
    end = source_frame(duration, fps)
    # Keep the ramp within the authored shot, even for closely spaced bars.
    edits = {}
    for other in following:
        frame = source_frame(other['seconds'], fps)
        if {'scene', 'prompt', 'hold', 'adaptive_hold', 'reference_image',
                'elaboration_prompt'} & other.keys():
            boundary = min(boundary, other['seconds'])
            end = min(end, frame)
            break
        for key in other:
            edits.setdefault(key, frame)
    if end <= first:
        return
    last = min(end - first - 1, max(1, round(3.5 * fps)))
    # At most 15 steps even on a very long or high-frame-rate board.
    ticks = {round(j * last / 14) for j in range(15)}
    peak = round(6 * last / 14)
    auto_zoom = not authored.intersection(('zoom', 'rotation', 'pan_x', 'pan_y'))
    auto_ref = cue.get('reference_image') is not None and 'reference_strength' not in authored
    automatic = {'denoise', 'feedback_blend'} - cue.keys()
    if peak and 'transition_prompt' in cue:
        cue['prompt'] = cue['transition_prompt']
        cue['_destination_frame'] = first + peak
    for offset in sorted(ticks):
        frame = first + offset
        j = 6 if offset == peak else round(14 * offset / last)
        denoise, blend, strength, zoom = _TRANSITION[j]
        settings = {}
        for key, value in (('denoise', denoise), ('feedback_blend', blend)):
            if key in automatic and frame < edits.get(key, end):
                settings[key] = value
        if auto_zoom and frame < edits.get('zoom', end):
            settings['zoom'] = zoom
        if auto_ref and frame < edits.get('reference_strength', end):
            if strength is None:
                settings.update(reference_image=None, reference_strength=1.)
            else:
                settings['reference_strength'] = strength
        if offset == peak and '_destination_frame' in cue:
            settings['prompt'] = cue['scene']
        if offset == 0:
            cue.update(settings)
        elif settings:
            yield dict(seconds=frame / fps, _scene_step=True, **settings)
    if last == 0 and boundary < duration:
        # A one-tick accent has no room for the normal return to baseline.
        reset = {}
        if auto_zoom:
            reset['zoom'] = 1.015
        if auto_ref:
            reset.update(reference_image=None, reference_strength=1.)
        if reset:
            yield dict(seconds=boundary, _scene_step=True, **reset)


def schedule(events, plan, fps, *, infer=False, readiness=None):
    """Mark automatic windows, leaving explicit anchors and searches in control."""
    boundaries = {len(plan)}
    candidates = {}
    blocked = set()
    for i, row in enumerate(plan):
        if 'hold_anchor' in row:
            blocked.add(i)
            if row['hold_anchor'] >= 0:
                blocked.add(row['hold_anchor'])
        if 'adaptive_hold' in row:
            blocked.update(range(i, row['adaptive_hold']['end']))
    boundaries.update(blocked)

    for event in events:
        if event.get('_scene_step'):
            continue
        i = source_frame(event['seconds'], fps)
        named = 'scene' in event or 'elaboration_prompt' in event
        if i >= len(plan):
            if named:
                raise ValueError('Scene has no source frame inside the render')
            continue
        row = plan[i]
        previous = plan[i-1] if i else {}
        # While a reference is active, a series of prompt edits can guide a
        # single transformation. A named scene always starts a new one.
        reference = event.get('reference_image') is not None
        prompt = ('prompt' in event and row['prompt'] != previous.get('prompt')
                  and 'redux_reference' not in row)
        surge = ('denoise' in event and i and row['denoise'] >= .65
                 and row['denoise'] - previous['denoise'] >= .15)
        if not (named or reference or prompt or surge):
            continue
        boundaries.add(i)
        if named and i in candidates and candidates[i][0]:
            raise ValueError('Two scene descriptions resolve to the same source frame')
        if named or (infer and i not in candidates and i > 0):
            candidates[i] = (named, event)

    limit = len(plan)
    for first in sorted(boundaries, reverse=True):
        end, limit = limit, first
        if first not in candidates or first in blocked:
            continue
        _, event = candidates[first]
        # An opening has a known first frame. Everywhere else the detector
        # needs a new layout, a settling step and room to elaborate.
        if end - first < (2 if first == 0 else 3):
            continue
        shorthand = 'scene' in event
        span = end - first
        spec = dict(algorithm='first-ready-v1', end=end,
                    frames=span if shorthand else min(span, max(2, math.ceil(2*fps))),
                    evolution='settle-v1', elaboration_prompt=event.get('elaboration_prompt'))
        if shorthand:
            spec['evolution'] = 'scene-v1'
            if first and readiness:
                from tools.scene_readiness import CLIP, TIMING
                previous = plan[first-1]['prompt']
                target = event['scene']
                spec['readiness'] = TIMING
                if readiness == CLIP and previous.strip().casefold() != target.strip().casefold():
                    spec.update(readiness=CLIP, outgoing=previous, destination=target)
            if '_destination_frame' in event:
                spec['destination_frame'] = event['_destination_frame']
        if first == 0:
            spec['opening'] = True
        if span > math.ceil(4*fps):
            spec['search_end'] = first + max(2, math.ceil(4*fps))
        plan[first]['adaptive_hold'] = spec
