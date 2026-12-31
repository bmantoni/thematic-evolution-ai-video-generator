"""Preview a continuous forward glide across a stalled transition in a silent excerpt."""
import argparse
import json
from pathlib import Path
import subprocess

import cv2
import numpy as np

from tools.finish_film import check_times, inspect_video, joins
from tools.motion_study import measure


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
    # Match the median radius of the ring in motion_study.measure. For a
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


def preview(video, start, output):
    if output.exists():
        raise ValueError('Choose a new output folder')
    stamps = inspect_video(video)
    data = measure(video)
    factors = scales(data, start)
    fps, w, h = data['fps'], data['width'], data['height']
    check_times(stamps, fps, len(factors))
    output.mkdir(parents=True)
    dest = output/'glide.mp4'
    command = ['ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
               '-s', f'{w}x{h}', '-r', str(fps), '-i', '-', '-an', '-c:v', 'libx264',
               '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-threads', '6',
               '-movflags', '+faststart', str(dest)]
    cap = cv2.VideoCapture(str(video))
    try:
        with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
            for i, factor in enumerate(factors):
                ok, frame = cap.read()
                if not ok:
                    raise ValueError(f'Missing source frame {i}')
                proc.stdin.write(reframe(frame, factor).tobytes())
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, command)
    finally:
        cap.release()
    check_times(inspect_video(dest), fps, len(factors))
    after = measure(dest)
    report = dict(start=start, magnification=factors.tolist(), original=data, preview=after,
                  joins_before=joins(data), joins_after=joins(after))
    (output/'glide.json').write_text(json.dumps(report, allow_nan=False))
    print(f'Verified {len(factors)} frames, ending at {factors[-1]:.3f}x in {dest}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--start', type=float, required=True, help='Transition start in seconds')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    preview(args.video, args.start, args.output)
