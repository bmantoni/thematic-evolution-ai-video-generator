"""Interpolate a completed recursive FLUX render using RIFE ncnn Vulkan."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4

from checkpoint_store import Checkpoint, publish, signature


def rife_path(executable, path):
    """Windows RIFE launched through WSL needs Windows paths for data arguments."""
    if sys.platform == 'linux' and executable.suffix.lower() == '.exe':
        if not shutil.which('wslpath'):
            raise RuntimeError('Use native Linux RIFE or run Windows RIFE from WSL')
        return subprocess.check_output(['wslpath', '-w', str(path)], text=True).rstrip('\r\n')
    return str(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('experiment', type=Path)
    p.add_argument('--source-fps', type=Fraction)
    p.add_argument('--output-fps', type=Fraction)
    p.add_argument('--rife', type=Path, default=Path(shutil.which('rife-ncnn-vulkan.exe') or shutil.which('rife-ncnn-vulkan') or 'rife-ncnn-vulkan.exe'))
    p.add_argument('--model', default='rife-v4')
    p.add_argument('--crf', type=int, default=17)
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--video-name', help='Fixed output filename inside the experiment directory')
    a = p.parse_args()
    root = a.experiment.resolve()
    checkpoint = Checkpoint(root)
    frames = []
    config = {'generation_fps': 4, 'output_fps': 24}
    if checkpoint.manifest.is_file():
        try:
            _, config = checkpoint.load()
            plan = json.loads((root / 'plan.json').read_text(encoding='utf-8'))
            if signature(plan) != config['plan']:
                raise ValueError('Archived plan checksum mismatch')
            if checkpoint.validate(len(plan)) != len(plan):
                raise ValueError('Generation is incomplete; resume it before interpolating')
        except (OSError, ValueError, RuntimeError) as exc:
            p.error(str(exc))
        frames = [(index, checkpoint.frame(index)) for index in range(len(plan))]
    elif checkpoint.directory.exists():
        p.error('Checkpoint initialization is incomplete')
    else:
        source = root / 'frames' if (root / 'frames').is_dir() else root
        for path in source.glob('*.png'):
            match = re.fullmatch(r'(?:frame_)?(\d+)\.png', path.name)
            if match:
                frames.append((int(match[1]), path))
    if a.source_fps is None:
        a.source_fps = Fraction(str(config['generation_fps']))
    if a.output_fps is None:
        a.output_fps = Fraction(str(config['output_fps']))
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
    if out.exists() or video.exists():
        attempt = uuid4().hex
        out = root / f'interpolated_{label}fps-{attempt}'
        video = root / f'interpolated_{label}fps-{attempt}.mp4'
    if a.video_name:
        if Path(a.video_name).name != a.video_name or Path(a.video_name).suffix.lower() != '.mp4':
            p.error('--video-name must be an MP4 filename')
        video = root / a.video_name
        if video.exists():
            p.error(f'Output already exists: {video}')
    print(f'{len(frames)} frames at {a.source_fps} FPS -> {n} frames at {a.output_fps} FPS; duration {float(n/a.output_fps):.3f}s', flush=True)
    print(f'Output: {video}', flush=True)
    if a.dry_run:
        return
    rife = a.rife.resolve()
    model = (rife.parent / a.model).resolve()
    ffmpeg = shutil.which('ffmpeg')
    if not rife.is_file() or not model.is_dir() or not ffmpeg:
        p.error('RIFE executable, model directory or FFmpeg not found; check --rife and --model')
    with tempfile.TemporaryDirectory(prefix='rife_input_') as tmp:
        inp = Path(tmp)
        for j, (_, f) in enumerate(frames):
            dest = inp / f'{j+1:08d}.png'
            try:
                dest.hardlink_to(f)
            except OSError:
                shutil.copyfile(f, dest)
        out.mkdir()
        subprocess.run([str(rife), '-i', rife_path(rife, inp), '-o', rife_path(rife, out),
                        '-m', rife_path(rife, model), '-n', str(n), '-f', '%08d.png'],
                       cwd=rife.parent, check=True)
    actual = sorted(f.name for f in out.glob('*.png'))
    if actual != [f'{i:08d}.png' for i in range(1, n+1)]:
        raise RuntimeError(f'Unexpected RIFE output sequence ({len(actual)} PNGs); expected {n} starting at 1')
    staged_video = out / 'encoded.mp4'
    subprocess.run([ffmpeg, '-n', '-hide_banner', '-framerate', str(a.output_fps), '-start_number', '1', '-i', str(out / '%08d.png'), '-c:v', 'libx264', '-crf', str(a.crf), '-pix_fmt', 'yuv420p', str(staged_video)], check=True)
    publish(staged_video, video)
    print(f'Done: {video}')


if __name__ == '__main__':
    main()
