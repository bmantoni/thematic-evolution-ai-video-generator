"""Compare timing curves on a finished local adaptive run. No generation or inference."""
import argparse
from contextlib import ExitStack, contextmanager
import csv
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np

from checkpoint_store import Checkpoint, read_png, signature
from precision_feedback import HeldCamera

MODES = ('original', 'locked', 'wide')


def boundaries(plan, decisions):
    """Check the decision log against the window limits in the verified plan."""
    starts = [i for i, cue in enumerate(plan) if 'adaptive_hold' in cue]
    if not starts or [d['first'] for d in decisions] != starts:
        raise ValueError('Expected one decision for every adaptive window')
    holds = []
    for i, d in zip(starts, decisions):
        spec = plan[i]['adaptive_hold']
        anchor = d['choice']
        if d['end'] != spec['end'] or not i < d['end'] <= len(plan):
            raise ValueError('Search window disagrees with the render plan')
        if anchor is not None and (type(anchor) is not int or not i < anchor < d['end']):
            raise ValueError('Anchor outside its search window')
        if 'elaboration_prompt' in spec:
            if d['skipped'] != 0:
                raise ValueError('Elaboration cannot skip generation')
            continue
        skipped = 0 if anchor is None else min(d['end']-anchor, spec['frames']) - 1
        if d['skipped'] != skipped:
            raise ValueError('Hold length disagrees with the render plan')
        if skipped:
            holds.append((i, anchor, anchor + skipped + 1))
    if not holds:
        raise ValueError('No camera-only adaptive holds to compare')
    return holds


def retiming(count, stride, holds, mode):
    """Map each playback tick to a fractional input tick for scene motion alone."""
    if mode not in MODES or stride < 2:
        raise ValueError('Choose a supported mode and at least two ticks per source frame')
    ticks = np.arange(count * stride, dtype=float)
    if mode == 'original':
        return ticks
    for first, anchor, release in holds:
        end = anchor * stride
        length = min(anchor - first, 2 if mode == 'wide' else 1) * stride
        # Hermite curve with unit incoming velocity and zero at the anchor.
        u = np.arange(length) / length
        ticks[end-length:end] += length * u*u * (1-u)
        if release >= count:
            continue
        end = release * stride
        if mode == 'wide':
            # Unfold the first interval of change over two intervals, borrowing
            # one camera-only source interval. Arrive at the exact cue at normal speed.
            u = np.arange(1, 2*stride) / (2*stride)
            ticks[end-2*stride+1:end] = end - stride + stride * u*u
        else:
            u = np.arange(stride) / stride
            ticks[end-stride:end] -= stride * u * (1-u)**2
    return ticks


def camera_steps(plan, starter, stride):
    """Local inverse transforms from each playback tick to its predecessor."""
    camera = HeldCamera(starter)
    eye = np.eye(3)
    steps = [eye]
    for cue in plan[1:]:
        camera.matrix = eye
        camera.advance(cue)
        prev = eye
        for t in range(1, stride + 1):
            pose = eye + (camera.matrix - eye) * (t / stride)
            steps.append(np.linalg.solve(prev, pose))
            prev = pose
    return steps + [eye] * (stride - 1)


def transform(steps, source, target):
    a, b = sorted((source, target))
    matrix = np.eye(3)
    for step in steps[a+1:b+1]:
        matrix = matrix @ step
    return matrix if source <= target else np.linalg.inv(matrix)


def warp(image, matrix):
    return cv2.warpAffine(image, matrix[:2], image.shape[1::-1],
                          flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_REFLECT)


def sample(frame, steps, t, source):
    """Place neighboring RIFE views at the intended camera pose before mixing."""
    def view(k):
        return frame(k) if k == t else warp(frame(k), transform(steps, k, t))
    a = math.floor(source)
    weight = source - a
    if weight == 0:
        return view(a)
    return cv2.addWeighted(view(a), 1-weight, view(a + 1), weight, 0)


def change(before, current, step):
    delta = cv2.absdiff(warp(before, step), current)
    h, w = delta.shape
    y, x = round(.1*h), round(.1*w)
    return float(delta[y:h-y, x:w-x].mean())


@contextmanager
def encode(path, size, fps):
    process = subprocess.Popen([
        'ffmpeg', '-nostdin', '-n', '-loglevel', 'error', '-f', 'rawvideo',
        '-pix_fmt', 'bgr24', '-s', f'{size[0]}x{size[1]}', '-r', str(fps), '-i', '-',
        '-c:v', 'libx264', '-threads', '4', '-crf', '17', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', str(path)], stdin=subprocess.PIPE)
    try:
        yield process.stdin
    finally:
        try:
            process.stdin.close()
        finally:
            code = process.wait()
    if code:
        raise RuntimeError(f'FFmpeg failed writing {path}')

def comparison(target, mode, width):
    """One video clock keeps the panes synchronized when seeking or looping."""
    w = min(1152, width)
    filters = (f'[0:v]scale={w}:-2:flags=lanczos[left];'
               f'[1:v]scale={w}:-2:flags=lanczos[right];'
               '[left][right]hstack=inputs=2')
    subprocess.run(['ffmpeg', '-nostdin', '-n', '-loglevel', 'error',
                    '-i', str(target / 'original.mp4'), '-i', str(target / f'{mode}.mp4'),
                    '-filter_complex', filters, '-c:v', 'libx264', '-threads', '6',
                    '-pix_fmt', 'yuv420p', '-crf', '16', '-movflags', '+faststart',
                    str(target / f'compare-{mode}.mp4')], check=True)


def study(root, target):
    if target.exists() or target.resolve().is_relative_to(root.resolve()):
        raise ValueError('Choose a new report directory outside the render')
    cp = Checkpoint(root)
    starter, config = cp.load()
    plan = json.loads((root / 'plan.json').read_bytes())
    if config['plan'] != signature(plan) or cp.validate(len(plan)) != len(plan):
        raise ValueError('A complete verified source sequence and matching plan are required')
    holds = boundaries(plan, json.loads((root / 'adaptive-holds.json').read_bytes()))
    fps = config['output_fps']
    ratio = fps / config['generation_fps']
    if not ratio.is_integer() or ratio < 2:
        raise ValueError('This study requires an integer interpolation ratio of at least two')
    stride = int(ratio)
    folder = root / f'interpolated_{fps}fps'
    count = len(plan) * stride
    if len(list(folder.glob('*.png'))) != count:
        raise ValueError('Expected a complete numbered RIFE sequence')

    @lru_cache(maxsize=12)
    def frame(i):
        data = np.frombuffer((folder / f'{i+1:08d}.png').read_bytes(), np.uint8)
        bgr = cv2.imdecode(data, cv2.IMREAD_COLOR)
        if bgr is None or bgr.shape[1::-1] != starter.size:
            raise ValueError(f'Invalid RIFE frame at tick {i}')
        return bgr

    for i in range(len(plan)):
        expected = read_png(cp.frame(i), starter.size)
        if not np.array_equal(frame(i*stride)[:, :, ::-1], np.asarray(expected)):
            raise ValueError(f'RIFE sequence misses source frame {i} at its expected time')
    print(f'Confirmed {len(plan)} source frames. Holds {holds}', flush=True)
    clocks = {m: retiming(len(plan), stride, holds, m) for m in MODES}
    steps = camera_steps(plan, starter, stride)
    changes = {m: [] for m in MODES}
    previous = {}
    target.mkdir(parents=True, exist_ok=False)
    with ExitStack() as stack:
        videos = {m: stack.enter_context(encode(target / f'{m}.mp4', starter.size, fps))
                  for m in MODES}
        for i in range(count):
            metrics = {}
            for mode, clock in clocks.items():
                source = clock[i]
                if source not in metrics:
                    image = sample(frame, steps, i, source)
                    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                    metrics[source] = (image.tobytes(), gray)
                data, gray = metrics[source]
                videos[mode].write(data)
                delta = None if not i else round(change(previous[mode], gray, steps[i]), 5)
                changes[mode].append(delta)
                previous[mode] = gray

    with (target / 'motion.csv').open('x', newline='', encoding='utf8') as output:
        writer = csv.writer(output)
        writer.writerow(['tick', 'seconds', *MODES, 'locked_tick', 'wide_tick'])
        for i in range(count):
            writer.writerow([i, i/fps, *(changes[m][i] for m in MODES),
                             clocks['locked'][i], clocks['wide'][i]])
    edges = []
    for first, anchor, release in holds:
        for kind, k in [('entry', anchor), ('release', release)]:
            if k == len(plan):
                continue
            row = dict(kind=kind, source=k, seconds=k/config['generation_fps'])
            for mode, values in changes.items():
                ramp = 2 if mode == 'wide' else 1
                tick = (k if kind == 'entry' else k-ramp) * stride
                jump = abs(values[tick+1] - values[tick])
                lo = max(1, (k-2)*stride)
                region = np.array(values[lo:k*stride+2])
                row[mode] = dict(jump=round(jump, 3), peak=round(float(region.max()), 3),
                                 max_step=round(float(np.abs(np.diff(region)).max()), 3))
            edges.append(row)
            print(row)
    summary = dict(fps=fps, count=count, stride=stride, edges=edges, changes=changes)
    (target / 'metrics.json').write_text(json.dumps(summary, indent=2), encoding='utf8')
    for mode in MODES[1:]:
        comparison(target, mode, starter.width)
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    (target / 'index.html').write_text(template.replace('/*DATA*/', json.dumps(summary)),
                                       encoding='utf8')
    print(target / 'index.html')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('render', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    try:
        study(args.render, args.report)
    except (ValueError, KeyError, RuntimeError, OSError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
