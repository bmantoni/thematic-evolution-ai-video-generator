"""Measure visible movement and retime selected intervals of a silent, constant-rate film."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

import cv2
import numpy as np


def measure(video, *, diagnostics=False, start_frame=0):
    """Median outward flow (source pixels/frame) and accepted fraction of the sampled ring."""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or not math.isfinite(fps) or fps <= 0:
        raise ValueError(f"Cannot read {video}")
    width, height = map(int, (cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    scale = min(1., 896 / width)
    w, h = round(width * scale), round(height * scale)
    y, x = np.mgrid[24:h-24:12, 24:w-24:12]
    points = np.float32(np.c_[x.ravel(), y.ravel()])
    centered = points - [w / 2, h / 2]
    radii = np.linalg.norm(centered, axis=1)
    ring = (radii > h * .317) & (radii < h * .854)
    if ring.sum() < 20:
        raise ValueError("Too few sample points for motion analysis")
    unit = centered[ring] / radii[ring, None]
    points = points[ring]
    opts = dict(winSize=(21, 21), maxLevel=3)
    prev = None
    result = []
    changes = []
    if start_frame and not cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame):
        cap.release()
        raise ValueError('Could not seek to the approach')
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        frame = cv2.cvtColor(cv2.resize(bgr, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            if diagnostics:
                changes.append(round(cv2.mean(cv2.absdiff(prev, frame))[0], 4))
            dest, forward, _ = cv2.calcOpticalFlowPyrLK(prev, frame, points, None, **opts)
            back, reverse, _ = cv2.calcOpticalFlowPyrLK(frame, prev, dest, None, **opts)
            good = (forward.ravel() > 0) & (reverse.ravel() > 0) & (np.linalg.norm(back-points, axis=1) < 1.25)
            delta = (dest - points)[good] / scale
            radial = (delta * unit[good]).sum(axis=1)
            result.append([round(float(np.median(q)), 4) if len(q) else 0.
                           for q in [radial, np.linalg.norm(delta, axis=1)]] + [round(float(good.mean()), 4)])
        prev = frame
    expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    if not result or (expected and start_frame+len(result)+1 != expected):
        raise ValueError("Incomplete decode")
    data = dict(width=width, height=height, fps=fps, motion=result)
    if diagnostics:
        data['change'] = changes
    return data

def smooth(values, sigma):
    radius = math.ceil(sigma * 3)
    weights = np.exp(-.5 * (np.arange(-radius, radius+1) / sigma)**2)
    return np.convolve(np.pad(values, radius, mode="edge"), weights / weights.sum(), mode="valid")


def plan(data, windows, softness=.68):
    """Map output frames to fractional source frames. Preserve interval boundaries exactly."""
    fps = data['fps']
    flow = np.array(data['motion'], dtype=float)
    if not np.isfinite(flow).all() or fps <= 0 or not math.isfinite(softness) or softness <= 0:
        raise ValueError("Invalid motion data or smoothing width")
    mapping = np.arange(len(flow)+1, dtype=float)
    last = 0
    for left, right in sorted(windows):
        a, b = round(left*fps), round(right*fps)
        if left < 0 or a < last or b <= a or b >= len(mapping):
            raise ValueError("Use separate, ordered intervals inside the clip")
        last = b
        # Track inward and outward motion equally. Ignore unreliable matches during reveals.
        radial, _, quality = flow[a:b].T
        valid = quality >= .35
        if valid.sum() < 3:
            continue
        ix = np.arange(b-a)
        speed = np.interp(ix, ix[valid], np.abs(radial[valid]))
        # A little clock time keeps almost-still frames ordered. Limit outliers.
        scale = np.percentile(speed, 90)
        if scale < .2:
            continue
        mass = np.minimum(speed, scale * 1.6) + scale * .05
        goal = smooth(mass, min(softness * fps, (b-a)/4))
        def cumulative(x):
            dist = np.r_[0., np.cumsum(x)]
            return dist/dist[-1]
        # Equal distance along the smoother target curve, using existing source motion.
        t = np.interp(cumulative(goal), cumulative(mass), np.arange(b-a+1))
        mapping[a:b+1] = a + t
    return mapping

def render(video, output, data, mapping, rife, workers=2):
    from concurrent.futures import ThreadPoolExecutor
    fps, width, height = data['fps'], data['width'], data['height']
    exe = Path(rife).resolve(strict=True)
    model = (exe.parent / 'rife-v4.6').resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp)
        def source(n):
            return folder / f's{n}.png'
        def sample(n):
            return folder / f'f{n}.png'
        def interpolate(n):
            t = mapping[n]
            i = math.floor(t)
            if abs(t-round(t)) < .001:
                return source(round(t))
            subprocess.run([str(exe), '-m', str(model), '-0', str(source(i)),
                            '-1', str(source(i+1)), '-s', str(t-i), '-o', str(sample(n))],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            return sample(n)

        cap = cv2.VideoCapture(str(video))
        needed = {int(i) for t in mapping for i in (math.floor(t), math.ceil(t))}
        for i in range(len(mapping)):
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f"Missing input frame {i}")
            if i in needed and not cv2.imwrite(str(source(i)), frame, [cv2.IMWRITE_PNG_COMPRESSION, 1]):
                raise OSError("Cannot save input frame")
        cap.release()
        print("Source ready. Interpolating", sum(abs(t-round(t)) >= .001 for t in mapping), "frames", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            paths = []
            for i, path in enumerate(pool.map(interpolate, range(len(mapping)))):
                if i and i % 96 == 0:
                    print("Ready through frame", i, flush=True)
                paths.append(path)
        # Keep the original untouched. Publish only after a successful encode.
        result = folder / "render.mp4"
        cmd = ['ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
               '-s', f'{width}x{height}', '-r', str(fps), '-i', '-', '-an', '-c:v', 'libx264',
               '-crf', '14', '-pix_fmt', 'yuv420p', '-threads', '6', '-preset', 'fast',
               '-movflags', '+faststart', str(result)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for path in paths:
                frame = cv2.imread(str(path))
                if frame is None or frame.shape != (height, width, 3):
                    raise ValueError(f"Invalid sample {path.name}")
                proc.stdin.write(frame.tobytes())
        if proc.returncode:
            raise RuntimeError("Video encoding failed")
        after = measure(result)
        if len(after['motion']) != len(mapping)-1 or abs(after['fps']-fps) > .001:
            raise ValueError("Unexpected frame count or rate")
        result.rename(output)
        return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--window', type=float, nargs=2, action='append', required=True, metavar=('FROM', 'TO'))
    parser.add_argument('--softness', type=float, default=.68)
    parser.add_argument('--rife', type=Path, help='rife-ncnn-vulkan executable with sibling rife-v4.6 directory')
    args = parser.parse_args()
    cv2.setNumThreads(4)
    data = measure(args.video)
    mapping = plan(data, args.window, args.softness)
    args.directory.mkdir(parents=True, exist_ok=False)
    report = dict(original=data, windows=args.window, softness=args.softness, source=mapping.tolist())
    (args.directory/'plan.json').write_text(json.dumps(report))
    if args.rife:
        report['eased'] = render(args.video, args.directory/'eased.mp4', data, mapping, args.rife)
        (args.directory/'comparison.json').write_text(json.dumps(report))
        print("Verified",len(mapping),"frames",flush=True)


if __name__ == '__main__':
    main()
