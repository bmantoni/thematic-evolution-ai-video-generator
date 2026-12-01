"""Interpolate a completed recursive FLUX render using RIFE ncnn Vulkan."""
import argparse
from fractions import Fraction
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('experiment', type=Path)
    p.add_argument('--source-fps', type=Fraction, default=Fraction(4))
    p.add_argument('--output-fps', type=Fraction, default=Fraction(24))
    p.add_argument('--rife', type=Path, default=Path(shutil.which('rife-ncnn-vulkan.exe') or shutil.which('rife-ncnn-vulkan') or 'rife-ncnn-vulkan.exe'))
    p.add_argument('--model', default='rife-v4')
    p.add_argument('--crf', type=int, default=17)
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    root = a.experiment.resolve()
    source = root / 'frames' if (root / 'frames').is_dir() else root
    frames = []
    for f in source.glob('*.png'):
        m = re.fullmatch(r'(?:frame_)?(\d+)\.png', f.name)
        if m:
            frames.append((int(m[1]), f))
    frames.sort()
    if len(frames) < 2 or [i for i, _ in frames] != list(range(frames[0][0], frames[0][0]+len(frames))):
        p.error('Need at least two consecutively numbered source PNGs')
    if a.source_fps <= 0 or a.output_fps <= a.source_fps:
        p.error('Output FPS must exceed positive source FPS')
    if not 0 <= a.crf <= 51:
        p.error('CRF must be 0–51')
    n = round(len(frames) * a.output_fps / a.source_fps)
    label = str(a.output_fps).replace('/', '-')
    out = root / f'interpolated_{label}fps'
    video = root / f'interpolated_{label}fps.mp4'
    print(f'{len(frames)} frames at {a.source_fps} FPS -> {n} frames at {a.output_fps} FPS; duration {float(n/a.output_fps):.3f}s', flush=True)
    print(f'Output: {video}', flush=True)
    if a.dry_run:
        return
    rife = a.rife.resolve()
    model = (rife.parent / a.model).resolve()
    ffmpeg = shutil.which('ffmpeg')
    if not rife.is_file() or not model.is_dir() or not ffmpeg:
        p.error('RIFE executable, model directory or FFmpeg not found; check --rife and --model')
    if out.exists() or video.exists():
        p.error('Output already exists; rename or remove it before rerunning')
    with tempfile.TemporaryDirectory(prefix='rife_input_') as tmp:
        inp = Path(tmp)
        for j, (_, f) in enumerate(frames):
            dest = inp / f'{j+1:08d}.png'
            try:
                dest.hardlink_to(f)
            except OSError:
                shutil.copyfile(f, dest)
        out.mkdir()
        subprocess.run([str(rife), '-i', str(inp), '-o', str(out), '-m', str(model), '-n', str(n), '-f', '%08d.png'], cwd=rife.parent, check=True)
    actual = sorted(f.name for f in out.glob('*.png'))
    if actual != [f'{i:08d}.png' for i in range(1, n+1)]:
        raise RuntimeError(f'Unexpected RIFE output sequence ({len(actual)} PNGs); expected {n} starting at 1')
    subprocess.run([ffmpeg, '-n', '-hide_banner', '-framerate', str(a.output_fps), '-start_number', '1', '-i', str(out / '%08d.png'), '-c:v', 'libx264', '-crf', str(a.crf), '-pix_fmt', 'yuv420p', str(video)], check=True)
    print(f'Done: {video}')


if __name__ == '__main__':
    main()
