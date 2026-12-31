"""Verify and reassemble a private hybrid production from cached assets only."""
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import subprocess
import zipfile


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def validate_timeline(manifest, positions):
    count = manifest['frame_count']
    if count < 2 or len(positions) != count or positions[0] != 0 or positions[-1] != count - 1:
        raise ValueError('Wrong timing length or endpoints')
    if any(not math.isfinite(x) or x <= y for x, y in zip(positions[1:], positions)):
        raise ValueError('Timing must advance monotonically')
    required = {str(i) for i, x in enumerate(positions) if abs(x - round(x)) >= .001}
    if set(manifest['samples']) != required:
        raise ValueError('Missing or unexpected interpolation samples')
    offset = 0
    for shot in manifest['shots']:
        if shot['start'] != offset or shot['frames'] != 96:
            raise ValueError(f'Expected a four-second shot at frame {offset}')
        offset += shot['frames']
    if offset != count:
        raise ValueError('Shot durations do not cover the film')


def verify(root, expected=None):
    root = root.resolve()
    path = root / 'manifest.json'
    if expected and digest(path) != expected:
        raise ValueError('Manifest digest mismatch')
    m = read(path)
    if (m['version'], m['width'], m['height'], m['fps']) != (1, 1792, 1008, 24):
        raise ValueError('Unsupported reference format')
    assets = {}
    for name, wanted in m['files'].items():
        p = (root / name).resolve()
        if not p.is_relative_to(root) or '\\' in name or PurePosixPath(name).is_absolute():
            raise ValueError(f'Invalid asset path: {name}')
        if not p.is_file() or digest(p) != wanted:
            raise ValueError(f'Missing or changed asset: {name}')
        assets[name] = p
    motion = read(assets[m['motion']])
    positions = motion['source']
    validate_timeline(m, positions)
    for frame, name in m['samples'].items():
        if name != f'cache/{frame}.png' or name not in assets:
            raise ValueError(f'Invalid cached sample {frame}')
    for shot in m['shots']:
        receipt = read(assets[shot['receipt']])
        graph = read(assets[shot['workflow']])
        if (receipt['workflow_sha256'] != m['files'][shot['workflow']] or
                receipt['archive_sha256'] != m['files'][shot['archive']]):
            raise ValueError(f"Shot {shot['start']} conflicts with its receipt")
        names = {n['inputs']['image'] for n in graph.values() if n['class_type'] == 'LoadImage'}
        if {assets[g].name for g in shot['guides'].values()} != names:
            raise ValueError('Guide images differ from the workflow')
        for frame, key in shot['guides'].items():
            want = {'0': 'start.png', '96': 'end.png'}.get(frame, f'guide-{frame}.png')
            if assets[key].name != want or assets[key].parent != assets[shot['workflow']].parent:
                raise ValueError(f'Wrong guide binding at {frame}')
        if graph['3']['inputs']['text'] != shot['prompt']:
            raise ValueError('Prompt differs from workflow')
        with zipfile.ZipFile(assets[shot['archive']]) as z:
            for i in range(shot['frames'] + 1):
                name = f'frame_{i:03d}.png'
                if hashlib.sha256(z.read(name)).hexdigest() != receipt['frames'][name]:
                    raise ValueError(f"Bad frame in {shot['archive']}: {name}")
    return m, assets, positions


def shot_frames(m, assets):
    for shot in m['shots']:
        with zipfile.ZipFile(assets[shot['archive']]) as z:
            # The final guide at 96 belongs to the next interval.
            for i in range(shot['frames']):
                yield z.read(f'frame_{i:03d}.png')


def finished_frames(m, assets, positions, assembly):
    import cv2

    video = cv2.VideoCapture(str(assembly))
    index = -1
    try:
        for n, t in enumerate(positions):
            key = m['samples'].get(str(n))
            if key:
                frame = cv2.imread(str(assets[key]))
            else:
                while index < round(t):
                    ok, current = video.read()
                    if not ok:
                        raise ValueError('Incomplete assembled video')
                    index += 1
                frame = current
            if frame is None or frame.shape != (m['height'], m['width'], 3):
                raise ValueError(f'Bad sample for output frame {n}')
            yield frame.tobytes()
    finally:
        video.release()


def encode(frames, path, raw, encoder='ffmpeg'):
    args = (['-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1792x1008', '-r', '24', '-i', '-']
            if raw else ['-framerate', '24', '-f', 'image2pipe', '-c:v', 'png', '-i', '-',
                         '-vf', 'crop=1792:1008:0:8'])
    cmd = [encoder, '-v', 'error', '-n', *args, '-an', '-c:v', 'libx264', '-crf', '14',
           '-preset', 'fast', '-threads', '6', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', './' + path.name]
    with subprocess.Popen(cmd, cwd=path.parent, stdin=subprocess.PIPE) as writer:
        for frame in frames:
            writer.stdin.write(frame)
    if writer.returncode:
        raise RuntimeError(f'Failed to encode {path.name}')


def replay(bundle, output, expected=None, *, encoder='ffmpeg'):
    m, assets, positions = verify(bundle, expected)
    print(f"Verified {len(assets)} assets, {len(m['shots'])} shots and {len(m['samples'])} samples", flush=True)
    if output is None:
        return
    output.mkdir(parents=True, exist_ok=False)
    assembly = output / 'assembly.mp4'
    encode(shot_frames(m, assets), assembly, False, encoder)
    final = output / 'finished.mp4'
    encode(finished_frames(m, assets, positions, assembly), final, True, encoder)
    different = []
    for p in (assembly, final):
        actual = digest(p)
        print(p.name, actual)
        if actual != m['reference'][p.stem]:
            different.append(p.name)
    if different:
        raise ValueError('Different encoded bytes in ' + ', '.join(different) +
                         '. Check FFmpeg and OpenCV versions and compare decoded frames.')
    print('Both files match their reference hashes.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--output', type=Path, help='Replay in a new folder. Omit to verify only.')
    parser.add_argument('--sha256', help='Expected SHA-256 of the captured manifest')
    args = parser.parse_args()
    try:
        replay(args.bundle, args.output, args.sha256)
    except (ValueError, KeyError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        parser.exit(1, f'Reference replay failed: {exc}\n')


if __name__ == '__main__':
    main()
