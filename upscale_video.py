"""Upscale a finished constant-frame-rate video with a local Real-ESRGAN x4 model."""

import argparse
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

# Windows ComfyUI's embedded interpreter can omit the script directory.
if sys.flags.isolated:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from checkpoint_store import digest, publish, run_lock, write_json

CHUNK_FRAMES = 240
VERSION = 1


@dataclass(frozen=True)
class Video:
    width: int
    height: int
    fps: Fraction
    frames: int
    audio: int


def probe(path):
    result = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)
    ])
    streams = json.loads(result)['streams']
    try:
        video = next(stream for stream in streams
                     if stream['codec_type'] == 'video' and not stream.get('disposition', {}).get('attached_pic'))
        fps = Fraction(video['r_frame_rate'])
        frames = int(video['nb_frames'])
        if fps <= 0 or frames <= 0 or fps != Fraction(video['avg_frame_rate']):
            raise ValueError
    except (StopIteration, KeyError, ValueError, ZeroDivisionError) as exc:
        raise ValueError(f'Expected a constant-frame-rate video with a known frame count: {path}') from exc
    return Video(video['width'], video['height'], fps, frames,
                 sum(stream['codec_type'] == 'audio' for stream in streams))


def make_upscaler(model_path, video, scale):
    # Keep inference dependencies optional for generation, modulation, and --help.
    import torch
    from torch.nn import functional as F
    from spandrel import ModelLoader

    if not torch.cuda.is_available():
        raise RuntimeError('CUDA is unavailable in this Python environment')
    model = ModelLoader().load_from_file(str(model_path)).eval()
    if model.scale != 4:
        raise ValueError('Use a Real-ESRGAN model with native 4x scaling')
    model.cuda().half()
    model.model.to(memory_format=torch.channels_last)

    @torch.inference_mode()
    def upscale(raw):
        image = torch.frombuffer(bytearray(raw), dtype=torch.uint8).reshape(video.height, video.width, 3)
        image = image.permute(2, 0, 1).unsqueeze(0).to(device='cuda', dtype=torch.float16) / 255
        result = torch.empty((1, 3, video.height * scale, video.width * scale),
                             dtype=torch.float16, device='cuda')
        tile, halo = 256, 24
        for y in range(0, video.height, tile):
            for x in range(0, video.width, tile):
                end_y, end_x = min(y + tile, video.height), min(x + tile, video.width)
                top, left = max(0, y - halo), max(0, x - halo)
                bottom, right = min(video.height, end_y + halo), min(video.width, end_x + halo)
                patch = image[:, :, top:bottom, left:right].contiguous(memory_format=torch.channels_last)
                patch = model(patch)
                if scale == 2:
                    patch = F.avg_pool2d(patch, 2)
                result[:, :, y*scale:end_y*scale, x*scale:end_x*scale] = patch[
                    :, :, (y-top)*scale:(end_y-top)*scale, (x-left)*scale:(end_x-left)*scale]
        return (result[0].permute(1, 2, 0).clamp(0, 1)*255).round().byte().contiguous().cpu().numpy().tobytes()

    return upscale


def encode_chunk(source, pending, video, target, start, count, upscale):
    seek = f'{float(start / video.fps):.9f}'
    decode = ['ffmpeg', '-v', 'error', '-ss', seek, '-i', str(source),
              '-map', '0:V:0', '-frames:v', str(count), '-fps_mode', 'passthrough',
              '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    encode = ['ffmpeg', '-v', 'error', '-n', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
              '-s', f'{target.width}x{target.height}', '-r', str(video.fps), '-i', 'pipe:0',
              '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-bf', '0', '-pix_fmt', 'yuv420p',
              '-video_track_timescale', str(video.fps.numerator), str(pending)]
    frame_bytes = video.width * video.height * 3
    with subprocess.Popen(decode, stdout=subprocess.PIPE) as reader, subprocess.Popen(
        encode, stdin=subprocess.PIPE
    ) as writer:
        try:
            for index in range(count):
                raw = reader.stdout.read(frame_bytes)
                if len(raw) != frame_bytes:
                    raise RuntimeError(f'Could not decode source frame {start + index}')
                writer.stdin.write(upscale(raw))
            writer.stdin.close()
            if reader.wait() != 0 or writer.wait() != 0:
                raise RuntimeError(f'FFmpeg failed encoding chunk beginning at frame {start}')
        finally:
            for process in (reader, writer):
                if process.poll() is None:
                    process.kill()


def run(source, output, model_path, scale):
    if output.exists() or output == source:
        raise FileExistsError(f'Output already exists or matches the input: {output}')
    video = probe(source)
    target = Video(video.width * scale, video.height * scale, video.fps, video.frames, video.audio)
    work = output.with_suffix('.upscale-work')
    work.mkdir(exist_ok=True)
    with run_lock(work):
        manifest = work / 'run.json'
        config = {'version': VERSION, 'source_sha256': digest(source),
                  'model_sha256': digest(model_path), 'scale': scale, 'chunk_frames': CHUNK_FRAMES}
        if manifest.exists():
            if json.loads(manifest.read_text(encoding='utf-8')) != config:
                raise ValueError(f'Upscale checkpoints are incompatible. Choose a different output: {work}')
        else:
            if any(work.glob('chunk-*.mp4')):
                raise ValueError(f'Upscale checkpoints have no manifest: {work}')
            write_json(manifest, config)

        print(f'{video.frames} frames at {video.fps} FPS, {video.width}x{video.height} -> '
              f'{target.width}x{target.height}', flush=True)
        segments = []
        upscale = None
        for start in range(0, video.frames, CHUNK_FRAMES):
            count = min(CHUNK_FRAMES, video.frames - start)
            segment = work / f'chunk-{start:08d}.mp4'
            expected = Video(target.width, target.height, video.fps, count, 0)
            segments.append(segment)
            if segment.exists():
                if probe(segment) != expected:
                    raise ValueError(f'Invalid completed chunk: {segment}')
                print(f'Reused {start + count}/{video.frames} frames', flush=True)
                continue
            if upscale is None:
                upscale = make_upscaler(model_path, video, scale)
            pending = segment.with_name(f'.{segment.stem}-{uuid4().hex}.mp4')
            encode_chunk(source, pending, video, target, start, count, upscale)
            if probe(pending) != expected:
                raise RuntimeError(f'Unexpected frame count or format in {pending}')
            publish(pending, segment)
            print(f'Upscaled {start + count}/{video.frames} frames', flush=True)

        listing = work / f'concat-{uuid4().hex}.txt'
        listing.write_text(''.join(f"file '{path.name}'\n" for path in segments), encoding='ascii')
        pending = output.with_name(f'.{output.stem}-{uuid4().hex}.mp4')
        # Chunks use display-order packets. Rebuild exact frame timestamps on
        # the source's rational grid after concatenation, without re-encoding.
        ticks = video.fps.denominator
        timescale = str(video.fps.numerator)
        timestamps = f'setts=pts=N*{ticks}:dts=N*{ticks}:duration={ticks}:time_base=1/{timescale}'
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-f', 'concat', '-safe', '1',
                        '-i', listing.name, '-i', str(source), '-map', '0:v:0', '-map', '1:a?',
                        '-map_metadata', '1', '-c', 'copy', '-bsf:v', timestamps, '-video_track_timescale', timescale,
                        '-movflags', '+faststart+use_metadata_tags', str(pending)], cwd=work, check=True)
        if probe(pending) != target:
            raise RuntimeError(f'Unexpected final frame count, format, or audio streams: {pending}')
        publish(pending, output)
    print(f'Saved {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path, help='Finished constant-frame-rate input video')
    parser.add_argument('--model', type=Path, required=True, help='Path to a Real-ESRGAN x4plus model file')
    parser.add_argument('--scale', type=int, choices=(2, 4), default=2, help='Output size multiplier (default: 2)')
    parser.add_argument('--output', type=Path, help='Output MP4; defaults to <input>_upscaled_<scale>x.mp4')
    args = parser.parse_args()
    source = args.video.resolve()
    model_path = args.model.resolve()
    output = (args.output or source.with_name(f'{source.stem}_upscaled_{args.scale}x.mp4')).resolve()
    if not all(shutil.which(tool) for tool in ('ffmpeg', 'ffprobe')):
        parser.error('FFmpeg and ffprobe are required on PATH')
    if not source.is_file() or not model_path.is_file():
        parser.error('The input video and model file must exist')
    if output.suffix.lower() != '.mp4' or not output.parent.is_dir():
        parser.error('Output must be an MP4 in an existing directory')
    try:
        run(source, output, model_path, args.scale)
    except (ImportError, OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Upscale failed: {exc}\n')


if __name__ == '__main__':
    main()
