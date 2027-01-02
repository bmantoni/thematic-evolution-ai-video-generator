"""Inside the pinned image, rehearse both templates or animate one public still."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def check_weights(root, models):
    if json.loads((root/'ok.json').read_bytes()) != models:
        raise ValueError('Wrong inventory mounted')
    for _, _, source, kind, size, sha in models:
        path = root/kind/Path(source).name
        with path.open('rb') as stream:
            if path.stat().st_size != size or hashlib.file_digest(stream, 'sha256').hexdigest() != sha:
                raise ValueError(f'Invalid weight {path.name}')


def rehearse(worker, root, models):
    check_weights(Path('/weights'), models)
    required = {node['class_type'] for name in ('single', 'pair')
                for node in json.loads((root/(name+'.json')).read_bytes()).values()}
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [sys.executable, 'main.py', '--cpu', '--base-directory', tmp,
               '--listen', '127.0.0.1', '--port', '8188', '--offline',
               '--disable-auto-launch', '--disable-all-custom-nodes']
        server = subprocess.Popen(cmd, cwd='/opt/ComfyUI', stdout=subprocess.DEVNULL)
        try:
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError('ComfyUI exited during CPU rehearsal')
                try:
                    stats = worker.request('system_stats')
                    break
                except OSError:
                    time.sleep(1)
            else:
                raise TimeoutError('CPU startup timeout')
            if stats['system']['comfyui_version'] != '0.46.0':
                raise ValueError('Wrong ComfyUI version')
            missing = required - worker.request('object_info').keys()
            if missing:
                raise ValueError(f'Missing nodes {sorted(missing)}')
        finally:
            server.terminate()
            server.wait(timeout=15)


def main(mode, inventory):
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root))
    import worker
    from ltx import package
    import shutil

    models = json.loads((root/'models.json').read_bytes())
    if hashlib.sha256(json.dumps(models).encode()).hexdigest() != inventory:
        raise ValueError('Wrong release inventory')
    story = json.loads((root/'porcelain-passage.json').read_bytes())
    scene = story['scenes'][0]
    # A standalone animation probe. No discovery, private guides or story execution.
    shot = dict(guide_frames=[0], direction=' '.join([story['style'], scene['prompt'], scene['elaboration']]))
    template = json.loads((root/'single.json').read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        inputs = package(folder, template, shot, 0, [root/'wolf1.png'])
        if mode == 'rehearse':
            rehearse(worker, root, models)
            return
        if mode != 'render':
            raise ValueError('Unknown preview operation')
        for name in inputs:
            shutil.copyfile(folder/'inputs'/name, worker.ROOT/name)
    worker.render(models, inputs)
    # Keep the extra endpoint for continuity, encode the first 96 frames at 24 fps.
    import imageio_ffmpeg
    import zipfile
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(worker.ROOT/'frames.zip') as archive:
            for i in range(96):
                name = f'frame_{i:03d}.png'
                (Path(tmp)/name).write_bytes(archive.read(name))
        output = worker.ROOT/'preview.mp4'
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ffmpeg, '-v', 'error', '-framerate', '24', '-i', tmp+'/frame_%03d.png',
                        '-vf', 'crop=1792:1008:0:8', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                        '-threads', '2', '-movflags', '+faststart', str(output)], check=True)
        subprocess.run([ffmpeg, '-v', 'error', '-xerror', '-i', str(output), '-f', 'null', '-'], check=True)
        (worker.ROOT/'preview.json').write_text(json.dumps(dict(
            inventory=inventory, sha256=worker.sha(output), size=output.stat().st_size)))


if __name__ == '__main__':
    main(*sys.argv[1:])
