"""Optical flow, smooth camera paths, framing and local frame interpolation."""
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


def scales(data, start, *, hold=None):
    """Extend measured outward travel, easing to a quarter speed with finite crop room."""
    fps = data['fps']
    flow = np.asarray(data['motion'], dtype=float)
    if not np.isfinite(start) or not np.isfinite(flow).all() or fps <= 0:
        raise ValueError('Invalid transition time or motion data')
    at = round(start*fps)
    lead = max(3, round(fps*.5))
    if at < lead or at >= len(flow) or abs(start*fps-at) > .0001:
        raise ValueError('Start on a frame with half a second of approach and room to continue')
    h, w = data['height'], data['width']
    speed, _, quality = flow.T
    prior = speed[at-lead:at]
    good = quality[at-lead:at] >= .7
    if good.mean() < .8 or (prior[good] > .0002*h).mean() < .8:
        raise ValueError('Need a reliable forward approach before the transition')
    if hold is None:
        hold = np.zeros(len(flow)-at, dtype=bool)
    if np.any((quality[at:] < .35) & ~hold):
        raise ValueError('Tracking lost during the transition. Try a shorter continuous excerpt.')
    # Match the median radius of the ring in measure. For a
    # centered zoom, log magnification per step is approximately flow / radius.
    radius = .62 * min(w, h)
    incoming = np.median(prior[good])
    phase = np.minimum(1., np.arange(len(flow)-at) / (3*fps))
    desired = incoming * (.625 + .375*np.cos(np.pi*phase))
    # Cover missing forward travel. Never unwind the crop when motion returns.
    extra = np.maximum(0., desired - np.maximum(speed[at:], 0.)) / radius
    extra[hold] = 0.  # Keep existing camera travel, even if edges cannot be tracked.
    # Spread the budget across the whole glide instead of hitting a hard stop.
    extra *= np.log(1.18) / max(np.log(1.18), extra.sum())
    return np.exp(np.r_[np.zeros(at+1), np.cumsum(extra)])


def reframe(frame, factor):
    if factor == 1:
        return frame
    h, w = frame.shape[:2]
    matrix = cv2.getRotationMatrix2D(((w-1)/2, (h-1)/2), 0, factor)
    return cv2.warpAffine(frame, matrix, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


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
