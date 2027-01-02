"""Shot boundaries and the original guide rhythm shared with offline studies."""
from storyboard_timing import number

FPS = 24
SPAN = 96
STRIDE = 8


def boundary(seconds):
    frames = number(seconds, 'cue time') * FPS
    if frames < 0 or abs(frames-round(frames)) > 1e-6 or round(frames) % SPAN:
        raise ValueError('This experiment requires cues on four-second boundaries')
    return round(frames)


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Each shot needs a nonempty visual direction')
    return value.strip()


# Relative intervals, from room for an opening gesture to rapid change and release.
# These proportions come from the artist's preferred six-guide study.
RHYTHM = (4, 2, 1, 2, 3)


def positions(count, frames, stride):
    """Resample the rhythm and quantize cumulative times, keeping both endpoints."""
    import numpy as np

    if not all(type(x) is int and x > 0 for x in (count, frames, stride)):
        raise ValueError('Use positive integer counts')
    if count < 2 or frames % stride or count - 1 > frames // stride:
        raise ValueError('Guides must fit between two distinct aligned endpoints')
    if count == 2:
        return [0, frames]
    blocks = frames // stride
    weights = np.interp(np.linspace(0, len(RHYTHM)-1, count-1), np.arange(len(RHYTHM)), RHYTHM)
    times = [0]
    for i, t in enumerate(np.cumsum(weights)[:-1], 1):
        latest = blocks - (count-1-i)
        times.append(min(latest, max(times[-1]+1, round(blocks*t/sum(weights)))))
    return [t*stride for t in times] + [frames]
