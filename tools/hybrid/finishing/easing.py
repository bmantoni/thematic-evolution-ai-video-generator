"""Detect changes in apparent motion and propose a monotone, cue-locked edit."""
import math

import numpy as np

from tools.hybrid.finishing.camera import smooth


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    return [(int(a), int(b)) for a, b in edges.reshape(-1, 2)]


def barriers(flow, changes, fps, pixel):
    """Return protected source edges. Never interpolate across a likely cut."""
    _, speed, quality = flow.T
    blocked = []
    for a, b in runs(quality < .35):
        if b-a >= math.ceil(.25*fps):
            blocked.append((a, b, 'unreliable tracking'))
    for a, b in runs(speed < .25*pixel):
        if b-a >= round(1.5*fps):
            blocked.append((a, b, 'sustained rest'))
    if changes is not None:
        diff = np.asarray(changes, dtype=float)
        if diff.shape != speed.shape or not np.isfinite(diff).all():
            raise ValueError('Invalid frame changes')
        for i in np.flatnonzero(diff > 24):
            local = np.median(diff[max(0, i-6):i+7])
            if quality[i] < .35 or diff[i] > max(48, local*4):
                blocked.append((int(i), int(i+1), 'possible cut'))
    return blocked


def detect(flow, fps, pixel):
    """Compare short robust neighborhoods on either side of every frame."""
    radial, speed, quality = flow.T
    half = max(3, round(fps/3))
    events = []
    for i in range(half, len(flow)-half+1):
        left, right = slice(i-half, i), slice(i, i+half)
        if min(np.mean(quality[s] >= .35) for s in (left, right)) < .7:
            continue
        a, b = [np.median(speed[s][quality[s] >= .35]) for s in (left, right)]
        ratio = (max(a,b)+.25*pixel)/(min(a,b)+.25*pixel)
        if ratio < 2 or abs(a-b) < pixel:
            continue
        # Favor the actual discontinuity over either shoulder of the step.
        jump = abs(speed[i]-speed[i-1]) if min(quality[i-1:i+1]) >= .35 else 0.
        score = math.log(ratio) + min(1., jump/max(a,b))
        events.append((score, i, a, b, ratio))
    chosen = []
    for _, i, a, b, ratio in sorted(events, reverse=True):
        if any(abs(i-event['frame']) <= half for event in chosen):
            continue
        chosen.append(dict(frame=i, before=round(float(a),3), after=round(float(b),3),
                           ratio=round(float(ratio),2)))
    return sorted(chosen, key=lambda x:x['frame'])


def redistribute(flow, fps, pixel, sigma):
    """Follow the same visible path with a smoother speed, anchoring both ends."""
    _, speed, quality = flow.T
    valid = quality >= .35
    x = np.arange(len(flow))
    # Estimate short gaps from neighbors. Never use a failed track as a stop.
    mass = np.interp(x, x[valid], speed[valid])
    mass = np.maximum(mass, .12*pixel)
    target = smooth(mass, sigma*fps)
    # Preserve incoming and outgoing speed at the window edges.
    taper = np.minimum(x, x[::-1]) / min(fps*.6, len(x)/4)
    blend = np.sin(np.minimum(1., taper)*math.pi/2)**2
    target *= np.dot(mass, blend)/np.dot(target, blend)
    target = mass + blend*(target-mass)
    t = np.interp(np.r_[0., target.cumsum()], np.r_[0., mass.cumsum()], np.arange(len(x)+1))
    t[0], t[-1] = 0, len(x)
    return t


def automatic(data, pins=(), protect=()):
    """Frame numbers are inclusive. Protected ranges affect neither side of a cue."""
    fps = data['fps']
    flow = np.asarray(data['motion'], dtype=float)
    if (flow.ndim != 2 or flow.shape[1] != 3 or not len(flow)
            or not np.isfinite(flow).all() or not math.isfinite(fps) or fps <= 0
            or (flow[:, 1:] < 0).any() or (flow[:, 2] > 1).any()):
        raise ValueError('Invalid tracking measurements')
    n = len(flow)
    pixel = data['width']/1792 * 24/fps
    if not math.isfinite(pixel) or pixel <= 0:
        raise ValueError('Invalid image width')
    bounds = {0, n, *pins}
    locked = barriers(flow, data.get('change'), fps, pixel)
    for a, b in protect:
        if a >= b:
            raise ValueError('Protected interval must have positive duration')
        locked.append((a, b, 'artist protected'))
    for a, b, _ in locked:
        bounds.update((a,b))
    if any(type(i) is not int or not 0 <= i <= n for i in bounds):
        raise ValueError('Cue or protection outside the film')
    mapping = np.arange(n+1, dtype=float)
    windows = []
    boundaries = sorted(bounds)
    for l, r in zip(boundaries, boundaries[1:]):
        if r-l < fps or any(a <= l < b for a,b,_ in locked):
            continue
        events = detect(flow[l:r], fps, pixel)
        groups = []
        for event in events:
            event['frame'] += l
            if not groups or event['frame']-groups[-1][-1]['frame'] > round(4*fps):
                groups.append([])
            groups[-1].append(event)
        for group in groups:
            a = max(l, group[0]['frame'] - round(2*fps))
            b = min(r, group[-1]['frame'] + round(2*fps))
            # Broad ramps for large changes, short ramps for moderate steps.
            severity = max(e['ratio'] for e in group)
            sigma = min(1.4, .38+.18*math.log2(severity), (b-a)/(4*fps))
            mapping[a:b+1] = a + redistribute(flow[a:b], fps, pixel, sigma)
            windows.append(dict(start=a, end=b, sigma=round(sigma,3), events=group))
    if np.any(np.diff(mapping) <= 0):
        raise ValueError('Automatic edit out of order')
    return dict(windows=windows, source=mapping.tolist(), pins=sorted(set(pins)),
                protected=locked)
