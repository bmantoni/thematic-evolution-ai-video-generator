"""Preview a continuous forward glide across a stalled transition in a silent excerpt."""
import argparse
import json
from pathlib import Path
import subprocess

import cv2

from tools.hybrid.video import check_times, inspect_video
from tools.hybrid.finishing.motion import joins
from tools.hybrid.finishing.camera import measure, reframe, scales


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
