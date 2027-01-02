"""Measure visible movement and retime selected intervals of a silent, constant-rate film."""
import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np

from tools.hybrid.finishing.camera import measure, render, smooth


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
