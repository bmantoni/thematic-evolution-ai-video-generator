"""Build one edit from camera measurements, transformation cadence and the loop seam."""
import math
import re

import numpy as np

from storyboard_timing import MusicalClock
from tools.hybrid.finishing.continuity import plan_shot
from tools.hybrid.finishing.easing import automatic
from tools.hybrid.finishing.motion import constraints
from tools.hybrid.timing import FPS, SPAN


def forward_moves(story, frames):
    """Use an explicit push or inward journey as permission to extend forward motion."""
    if not story:
        return
    clock = MusicalClock.from_config(story.get('music', {'bpm': 120}), strict=True)
    previous = 0
    for i, scene in enumerate(story['scenes']):
        end = round(clock.seconds_at(scene)*FPS)
        if not i:
            if end != 0:
                raise ValueError('Start the storyboard at zero')
            continue
        duration = scene.get('transition_seconds', 4)*FPS
        if duration != round(duration) or not 0 < duration <= end-previous or end > frames:
            raise ValueError('Check the transition duration and scene order')
        previous = end
        kind = scene.get('transition', 'morph')
        note = scene.get('camera', '').lower()
        following = story['scenes'][i+1:i+2]
        limit = frames-1
        if following:
            next_scene = following[0]
            limit = round((clock.seconds_at(next_scene)-next_scene.get('transition_seconds', 4))*FPS)
        if kind == 'journey_outward' or re.search(
                r'\b(back|backward|backwards|outward|pullback|static|stationary|locked|stop|still|fixed|hold the camera)\b', note):
            continue
        # A lateral glide is not a push, even if the preceding take moved forward.
        if re.search(r'\b(sideways|lateral(?:ly)?|strafe|(?:from|to|glide) (?:the )?(?:left|right))\b', note):
            continue
        if kind == 'journey_inward' or re.search(r'\b(forward|forwards|inward|push in|glide)\b', note):
            yield end-int(duration), min(end, frames-1), limit


def bridge(flow, start, end, height):
    """Borrow a small crop during a stall and release it inside real forward travel."""
    half = FPS//2
    if start < half or end-start < FPS:
        return None
    lead = flow[start-half:start]
    prior = lead[lead[:, 2] >= .7, 0]
    threshold = height*.0002
    if len(prior) < .8*half or np.mean(prior > threshold) < .8:
        return None
    incoming = float(np.median(prior))
    steps = flow[start:end]
    radial = steps[:, 0]
    if np.any(steps[:, 2] < .35):
        return None
    if any(np.median(radial[i:i+half]) < -threshold for i in range(0, len(steps)-half+1, half//2)):
        return None
    if np.median(radial[:half]) > .45*incoming:
        return None
    # A centered crop magnifies apparent travel at the radius used for tracking.
    # Ease the added push. Do not back out the crop until native motion can hide it.
    radius = .62*height
    phase = np.minimum(1., np.arange(len(steps))/(FPS*2))
    extra = np.maximum(0., incoming*(1+np.cos(np.pi*phase))*.5 - np.maximum(0., radial))
    speed = np.maximum(0., radial-threshold)
    release = np.where(phase >= 1, speed*.4, 0.)
    budget = min(float(extra.sum()), float(release.sum()), radius*math.log(1.18))
    if budget < radius*.005:
        return None
    path = np.r_[0., np.cumsum(extra/extra.sum()-release/release.sum())]
    path[0] = path[-1] = 0.
    return np.exp(np.clip(path, 0., 1.) * budget/radius)


def approach(flow, start, end, scale, height):
    """Arrive at a measured closer handoff. Favor adding motion during quieter steps."""
    # The last edge already contains the jump. Match that crop on the last frame.
    steps = flow[start:end-1]
    phase = np.linspace(0., 1., len(steps))
    speed = np.where(steps[:, 2] >= .35, np.maximum(0., steps[:, 0]), 0.)
    lead = flow[max(0, start-FPS//2):start]
    good = lead[lead[:, 2] >= .7, 0]
    incoming = float(np.median(good)) if len(good) >= FPS*.4 else 0.
    if incoming > .0002*height:
        progress = np.minimum(1., np.arange(len(steps))/(3*FPS))
        desired = incoming*(.625+.375*np.cos(np.pi*progress))
        weights = np.maximum(0., desired-speed)
    else:
        weights = np.sin(np.pi*phase)**2 / (1.+speed)
    if weights.sum() < .01:
        weights = np.sin(np.pi*phase)**2
    return np.minimum(scale, np.exp(np.log(scale)*np.r_[0., np.cumsum(weights)]/weights.sum()))


def camera(data, moves, reserved, hard_pins, jumps):
    flow = np.asarray(data['motion'])
    zoom = np.ones(len(flow)+1)
    glides = []
    for a, b, limit in moves:
        # A chapter may end after several shots of elaboration. Carry the crop
        # up to the verified matching handoff, never across an intervening move.
        join = next((k for k in sorted(jumps) if b <= k <= limit), None)
        end = join-1 if join else b
        if (end-a < FPS or any(l <= end and r > a for l,r in reserved)
                or any(a < p <= end for p in hard_pins)
                or max(data['change'][a:end]) > 24):
            continue
        if join:
            curve = approach(flow, a, join, jumps[join], data['height'])
        else:
            curve = bridge(flow, a, b, data['height'])
        if curve is None:
            continue
        zoom[a:end+1] = curve
        glides.append(dict(start=a, end=end, peak=float(curve.max()),
                           reason='matched handoff' if join else 'stalled push'))
    return zoom, glides


def wrap_plan(seam, count, locks, protected, loop):
    """The opening is a virtual frame at count. Never duplicate it in the file."""
    start = count-8
    if not loop:
        return 'inspect only'
    if any(i > start for i in locks) or any(b > start for _, b in protected):
        return 'protected ending'
    if seam['change'] > 24 or seam['anchor'] > 24 or seam['peak'] > 24:
        return 'large visual change, review manually'
    if seam['change'] <= max(2., 2*seam['typical']):
        return 'already smooth'
    return 'blend'


def ease_at_cues(flow, timing, fps):
    """Smooth a speed step centered on a fixed cue without moving that image."""
    positions = np.array(timing['source'])
    edges = sorted({0, len(flow), *timing['pins'], *(i for a,b,_ in timing['protected'] for i in (a,b))})
    distance = np.r_[0., np.maximum(.1, flow[:, 1]).cumsum()]
    windows = []
    for left, cue, right in zip(edges, edges[1:], edges[2:]):
        if cue not in timing['pins']:
            continue
        half = min(round(1.5*fps), (cue-left)//2, (right-cue)//2)
        if half < fps//2:
            continue
        a, b = cue-half, cue+half
        if any(l < b and r > a for l,r,_ in timing['protected']):
            continue
        if np.min(flow[a:b, 2]) < .7:
            continue
        travel = np.interp(positions[a:b+1], np.arange(len(distance)), distance)
        speeds = np.diff(travel)
        radius = fps//3
        lo, hi = [float(np.median(x)) for x in
                  (speeds[half-radius:half], speeds[half:half+radius])]
        # A rest has no forward progress to redistribute. Preserve deliberate stops.
        if min(lo,hi) < .75 or max(lo,hi) < 2*min(lo,hi) or abs(lo-hi) < 2:
            continue
        target = (lo+hi)/2
        u = (np.arange(half)+.5)/half
        blend = np.cos(np.minimum(1., u*2)*np.pi/2)**2
        # Redistribute the difference across each shoulder separately. The two
        # half-intervals retain exactly their original distance and duration.
        sides = (speeds[:half][::-1], speeds[half:])
        # Both sides must be able to reach the same speed. Leave at least 20%
        # of each step in reserve so neither side has to stop to fund the ramp.
        shape = np.sin(np.pi*u)**2
        for side in sides:
            capacity = (.8*np.dot(side, shape)+np.dot(side, blend))/blend.sum()
            target = min(target, capacity)
        for side in sides:
            delta = (target-side)*blend
            room = side*shape
            delta -= delta.sum()*room/room.sum()
            side += delta*min(1., .8/max(.01, float(np.max(-delta/side))))
        clock = np.interp(travel[0]+np.r_[0., speeds.cumsum()], distance, np.arange(len(distance)))
        clock[0], clock[half], clock[-1] = positions[a], cue, positions[b]
        if np.all(np.diff(clock) > 0):
            positions[a:b+1] = clock
            windows.append(dict(start=a, end=b, cue=cue, before=lo, after=hi))
    return positions, windows


def timeline(data, seam, story=None, pins=(), protect=(), guides=(), *,
             loop=False, glide=True, continuity=True):
    count = len(data['motion'])+1
    if data['fps'] != FPS or count % SPAN:
        raise ValueError('Use complete four-second shots at 24 fps')
    locks, blocks = constraints(FPS, count, pins, protect, story, loop=loop)
    locks = sorted(set(locks) | set(guides))
    if any(a >= b for a,b in blocks):
        raise ValueError('Protected intervals must have positive duration')
    if any(not 0 <= i < count for i in locks):
        raise ValueError('Guide outside the film')
    wrap = wrap_plan(seam, count, locks, blocks, loop)
    reserved = list(blocks)
    if wrap == 'blend':
        reserved.append((count-8, count-1))

    changes = np.array(data['change'])
    if changes.shape != (count-1,) or not np.isfinite(changes).all():
        raise ValueError('Incomplete frame changes')
    explicit, _ = constraints(FPS, count, pins, ())
    moves = list(forward_moves(story, count)) if glide else []
    zoom, glides = camera(data, moves, reserved, explicit, data.get('jumps', {}))
    repairs, samples = [], {}
    if continuity:
        for a in range(0, count, SPAN):
            b = a+SPAN-1
            rel = [i-a for i in locks if a <= i <= b]
            keep = [(max(l,a)-a, min(r,b)-a) for l,r in reserved if l < b and r > a]
            patch = plan_shot(changes[a:b], rel, keep)
            if not patch['edits']:
                continue
            repairs.append(dict(start=a, weak=len(patch['weak']), edits=len(patch['edits'])))
            reserved.append((a, b))
            for i, left, right, t in patch['edits']:
                samples[a+i] = [a+left, a+right, t]

    # Assign each interval a single clock. A crop can coexist with cadence repair.
    camera_locks = [g['end']+1 for g in glides if g['reason'] == 'matched handoff']
    timing = automatic(data, locks+camera_locks, reserved+[(g['start'],g['end']) for g in glides])
    positions, shoulders = ease_at_cues(np.asarray(data['motion']), timing, FPS)
    for i, t in enumerate(positions):
        if abs(t-i) < .001:
            continue
        if abs(t-round(t)) < .001:
            t = float(round(t))
        samples[i] = [math.floor(t), math.ceil(t), t-math.floor(t)]
    if wrap == 'blend':
        for i in range(1, 8):
            u = i/8
            samples[count-8+i] = [count-8, 0, u*(1.45-.45*u)]
    return dict(frames=count, fps=FPS, pins=locks, protected=blocks, easing=timing['windows'],
                cue_easing=shoulders, glides=glides, magnification=zoom.tolist(), cadence=repairs,
                seam=dict(seam, decision=wrap), samples=samples)
