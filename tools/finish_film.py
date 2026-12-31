"""Inspect or apply automatic motion finishing to a silent constant-rate film."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np

from storyboard_timing import MusicalClock
from tools.motion_finish import automatic
from tools.motion_study import measure, render
from tools.reference_replay import digest


def inspect_video(path):
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                            'stream=codec_type:frame=best_effort_timestamp_time',
                            '-of', 'json', str(path)], check=True, capture_output=True)
    data = json.loads(probe.stdout)
    if [s['codec_type'] for s in data['streams']] != ['video']:
        raise ValueError('Use a silent film with one video stream. Finish before adding audio.')
    return np.array([float(x['best_effort_timestamp_time']) for x in data['frames']])


def check_times(timestamps, fps, frames):
    if (len(timestamps) != frames or not frames or not np.isfinite(timestamps).all()
            or not np.allclose(timestamps-timestamps[0], np.arange(frames)/fps,
                               rtol=0., atol=.002)):
        raise ValueError('Expected a complete constant-rate film')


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='New folder for the timing plan and optional film')
    parser.add_argument('--pin', type=float, action='append', default=[], help='Keep a cue at this second')
    parser.add_argument('--protect', type=float, nargs=2, action='append', default=[],
                        metavar=('START','END'), help='Keep timing throughout an interval in seconds')
    parser.add_argument('--story', type=Path, help='Pin scene arrivals from a matching hybrid storyboard')
    parser.add_argument('--rife', type=Path, help='Write the finished film with this local RIFE executable')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--auto', action='store_true',
                      help='Plan whole-film timing, cadence and forward glides together')
    parser.add_argument('--loop', action='store_true', help='Allow a gentle return to frame zero with --auto')
    parser.add_argument('--no-glide', action='store_true', help='Keep the original framing with --auto')
    parser.add_argument('--no-continuity', action='store_true', help='Skip cadence repair with --auto')
    mode.add_argument('--continuity', action='store_true',
                      help='Smooth uneven transformations on a hybrid film after camera finishing')
    mode.add_argument('--glide', action='store_true',
                        help='Carry the forward approach through an assembled hybrid chapter')
    args = parser.parse_args()
    cv2.setNumThreads(4)
    try:
        if (args.loop or args.no_glide or args.no_continuity) and not args.auto:
            raise ValueError('Use --auto for loop, glide and continuity controls')
        if args.glide:
            if args.pin or args.protect or args.story or args.rife:
                raise ValueError('Use --glide separately from changes to timing')
            from tools.hybrid_glide import finish_chapter
            return finish_chapter(args.video.resolve(), args.output.resolve())
        story = json.loads(args.story.read_text(encoding='utf-8')) if args.story else None
        if args.auto:
            from tools.whole_film import finish as whole
            return whole(args.video.resolve(), args.output, args.pin, args.protect, story, args.rife,
                         loop=args.loop, glide=not args.no_glide, continuity=not args.no_continuity)
        process = finish
        if args.continuity:
            from tools.transformation_continuity import finish as process
        process(args.video.resolve(), args.output, args.pin, args.protect, story, args.rife)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
