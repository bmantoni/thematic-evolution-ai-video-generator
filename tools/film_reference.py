"""Record an offline film baseline or compare a reconstruction to that baseline."""
import argparse
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np

from tools.finish_film import check_times, inspect_video
from tools.motion_study import measure
from tools.reference_replay import digest
from tools.scene_selection import center, high


def frame_hashes(video):
    """Include all decoded planes, so equal brightness cannot conceal color changes."""
    lines = subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', str(video), '-map', '0:v:0',
        '-fps_mode', 'passthrough', '-f', 'framehash', '-hash', 'sha256', '-'], text=True)
    return [line.rsplit(',', 1)[-1].strip() for line in lines.splitlines()
            if line and not line.startswith('#')]


def validate_timing(video, count, fps):
    times = inspect_video(video)
    check_times(times, fps, count)
    if abs(times[0]) > .002:
        raise ValueError('Expected the film to start at zero')
    # Presentation timestamps do not tell us how long the last frame stays on screen.
    duration = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1', str(video)], text=True).strip()
    if not duration or duration == 'N/A':
        raise ValueError('Expected a video stream with a known duration')
    if not math.isclose(float(duration), count / fps, abs_tol=.002):
        raise ValueError('Film duration differs from the frame clock')


def metrics(video, size):
    """One row per displayed frame. Include the incoming change across the wrap."""
    cap = cv2.VideoCapture(str(video))
    rows = []
    first = previous = None
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame.shape[:2] != tuple(reversed(size)):
                raise ValueError('Unexpected image dimensions')
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            fine = high(center(gray).astype(np.float32))
            small = cv2.cvtColor(cv2.resize(frame, (672, 378), interpolation=cv2.INTER_AREA),
                                 cv2.COLOR_BGR2GRAY)
            if first is None:
                first = small
            change = cv2.mean(cv2.absdiff(previous, small))[0] if previous is not None else 0.
            rows.append([cv2.mean(gray)[0], np.abs(fine).mean(), change])
            previous = small
    finally:
        cap.release()
    if not rows:
        raise ValueError('Empty film')
    rows[0][2] = cv2.mean(cv2.absdiff(previous, first))[0]
    return np.array(rows, dtype=float)


def summarize(rows, motion, boundaries):
    n = len(rows)
    if (not boundaries or boundaries[0] != 0 or boundaries[-1] != n or
            any(type(i) is not int for i in boundaries) or
            any(b - a < 2 for a, b in zip(boundaries, boundaries[1:]))):
        raise ValueError('Use increasing chapter boundaries from zero to the frame count')
    if len(motion) != n - 1:
        raise ValueError('Incomplete motion measurements')
    result = []
    for a, b in zip(boundaries, boundaries[1:]):
        brightness, detail, change = rows[a:b].T
        # A motion row is the displacement from i to i+1. Exclude the next chapter.
        speed = np.asarray(motion[a:b-1])[:, 1]
        result.append(dict(start=a, stop=b, mean_luma=round(float(brightness.mean()), 3),
                           fine_detail=round(float(detail.mean()), 4),
                           median_speed=round(float(np.median(speed)), 3),
                           incoming_change=round(float(change[0]), 4),
                           mean_change=round(float(change[1:].mean()), 4)))
    return result


def record(video, boundaries):
    original = digest(video)
    data = measure(video)
    size = [data['width'], data['height']]
    rows = metrics(video, size)
    n = len(rows)
    validate_timing(video, n, data['fps'])
    chapters = summarize(rows, data['motion'], boundaries or [0, n])
    hashes = frame_hashes(video)
    if len(hashes) != n or digest(video) != original:
        raise ValueError('Incomplete or changed input')
    return dict(version=1, sha256=original, size=size, fps=data['fps'], frames=n,
                chapters=chapters, decoded_sha256=hashes)


def compare(video, baseline):
    n = baseline['frames']
    expected = baseline['decoded_sha256']
    if baseline['version'] != 1 or len(expected) != n:
        raise ValueError('Unsupported or incomplete reference')
    validate_timing(video, n, baseline['fps'])
    cap = cv2.VideoCapture(str(video))
    try:
        if [cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)] != baseline['size']:
            raise ValueError('Film dimensions differ')
    finally:
        cap.release()
    actual = frame_hashes(video)
    if len(actual) != n:
        raise ValueError('Decoded frame count differs')
    for i, (a, b) in enumerate(zip(expected, actual, strict=True)):
        if a != b:
            raise ValueError(f'Decoded frame {i} differs')
    return digest(video) == baseline['sha256']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--record', type=Path, help='Write a new private reference JSON')
    mode.add_argument('--compare', type=Path, help='Check all decoded frames and timing')
    parser.add_argument('--boundaries', type=int, nargs='+', help='Frame indices including 0 and total')
    args = parser.parse_args()
    cv2.setNumThreads(4)
    try:
        video = args.video.resolve(strict=True)
        if args.record:
            data = record(video, args.boundaries)
            with args.record.open('x', encoding='utf-8') as stream:
                json.dump(data, stream, indent=2, allow_nan=False)
            print(f"Recorded {data['frames']} frames and {len(data['chapters'])} chapters.")
        else:
            if args.boundaries:
                parser.error('Chapter boundaries are only used when recording')
            ref = json.loads(args.compare.read_bytes())
            identical = compare(video, ref)
            print(f"Verified {ref['frames']} frames and timing. File bytes match: {identical}")
    except (ValueError, KeyError, OSError, TypeError, subprocess.CalledProcessError, cv2.error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
