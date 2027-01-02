"""Inspect or apply automatic motion finishing to a silent constant-rate film."""
import json
import math
import shutil

import numpy as np

from storyboard_timing import MusicalClock
from tools.hybrid.files import digest
from tools.hybrid.finishing.camera import measure, render
from tools.hybrid.finishing.easing import automatic
from tools.hybrid.video import check_times, inspect_video


def constraints(fps, frames, pins, protect, story=None, *, loop=False):
    def frame(seconds):
        value = seconds*fps
        if (not math.isfinite(value) or value < 0 or value > frames+.0001
                or abs(value-round(value)) > .0001):
            raise ValueError(f'Time {seconds} must fall on a frame within the film')
        return min(frames-1, round(value))

    locks = [frame(t) for t in pins]
    ranges = [(frame(a), frame(b)) for a,b in protect]
    if story is not None:
        if abs(story['duration']*fps-frames) > .0001:
            raise ValueError('Storyboard duration must match the film')
        music = story.get('music')
        clock = MusicalClock.from_config(music if music is not None else {'bpm':120}, strict=True)
        if not isinstance(story['scenes'], list) or not story['scenes']:
            raise ValueError('Use a hybrid storyboard with scene arrivals')
        for scene in story['scenes']:
            if 'bar' in scene and music is None:
                raise ValueError('Bar cues require music.bpm')
            seconds = clock.seconds_at(scene)
            # On a loop a scene arriving at the exact end lands on frame zero.
            locks.append(0 if loop and abs(seconds*fps-frames) < .0001 else frame(seconds))
    return sorted(set(locks)), ranges


def joins(data):
    """Measure the edges of four-second hybrid shots independently of the edit."""
    flow = np.asarray(data['motion'])
    fps = data['fps']
    half = max(3, round(fps/3))
    def median(rows):
        reliable = rows[rows[:,2] >= .35, 1]
        return round(float(np.median(reliable)), 3) if len(reliable) >= .7*half else None
    return [dict(frame=i, before=median(flow[i-half:i]), after=median(flow[i:i+half]))
            for sec in range(4, math.ceil(len(flow)/fps), 4)
            if half <= (i := round(sec*fps)) <= len(flow)-half]


def finish(video, output, pins=(), protect=(), story=None, rife=None):
    if output.exists():
        raise ValueError('Use a new output directory. Existing work is preserved.')
    timestamps = inspect_video(video)
    data = measure(video, diagnostics=True)
    fps, frames = data['fps'], len(data['motion'])+1
    check_times(timestamps, fps, frames)
    pins, protect = constraints(fps, frames, pins, protect, story)
    edit = automatic(data, pins, protect)
    report = dict(input_sha256=digest(video), original=data, joins=joins(data), **edit)
    output.mkdir(parents=True)
    (output/'plan.json').write_text(json.dumps(report, allow_nan=False))
    for window in edit['windows']:
        events = ', '.join(f"{e['frame']/fps:g}s" for e in window['events'])
        print(f"Ease {window['start']/fps:g} to {window['end']/fps:g}s around {events}")
    if not edit['windows']:
        print('No timing changes suggested.')
    print('Timing plan saved in', output/'plan.json', flush=True)
    if not rife:
        return
    dest = output/'finished.mp4'
    if edit['windows']:
        after = render(video, dest, data, np.asarray(edit['source']), rife)
    else:
        shutil.copyfile(video, dest)
        after = data
    check_times(inspect_video(dest), fps, frames)
    (output/'result.json').write_text(json.dumps(dict(sha256=digest(dest), joins=joins(after),
                                                     finished=after), allow_nan=False))
    print(f'Verified {frames} frames at {fps:g} fps in {dest}')
