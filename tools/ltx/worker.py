"""Standalone entry point for one offline LTX sandbox. No provider credentials."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.request import urlopen
import zipfile

ROOT = Path('/results')
WORK = Path('/work')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def request(route, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    from urllib.request import Request
    req = Request('http://127.0.0.1:8188/'+route, data=data, headers={'Content-Type':'application/json'})
    with urlopen(req, timeout=45) as result:
        return json.load(result)


def render(models, hashes):
    from PIL import Image

    start = time.monotonic()
    weights = Path('/weights')
    if json.loads((weights/'ok.json').read_bytes()) != models:
        raise ValueError('Wrong LTX model volume')
    for _, _, name, kind, size, _ in models:
        src = weights/kind/Path(name).name
        if src.stat().st_size != size:
            raise ValueError('Incorrect model size')
        dest = WORK/'models'/kind/src.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(src)
    inputs = WORK/'input'
    inputs.mkdir()
    for name, expected in hashes.items():
        source = ROOT/name
        if sha(source) != expected:
            raise ValueError('Input mismatch')
        if name.endswith('.png'):
            shutil.copyfile(source, inputs/name)
    graph = json.loads((ROOT/'workflow-api.json').read_bytes())
    os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='2')
    cmd = [sys.executable, 'main.py', '--listen', '127.0.0.1', '--port', '8188',
           '--base-directory', str(WORK), '--disable-auto-launch', '--disable-all-custom-nodes',
           '--offline', '--disable-metadata', '--preview-method', 'none']
    server = subprocess.Popen(cmd, cwd='/opt/ComfyUI', stdout=subprocess.DEVNULL,
                              stderr=subprocess.STDOUT)
    try:
        for _ in range(160):
            if server.poll() is not None:
                raise RuntimeError('ComfyUI exited')
            try:
                stats = request('system_stats')
                break
            except OSError:
                time.sleep(1)
        else:
            raise TimeoutError('ComfyUI did not start')
        if stats['system']['comfyui_version'] != '0.46.0':
            raise ValueError('Unexpected ComfyUI version')
        prompt = request('prompt', {'prompt': graph})['prompt_id']
        while time.monotonic()-start < 840:
            result = request('history/'+prompt).get(prompt)
            if result:
                break
            time.sleep(2)
        else:
            raise TimeoutError('LTX generation timeout')
        if result['status']['status_str'] != 'success' or result['prompt'][2] != graph:
            raise RuntimeError('ComfyUI did not finish this workflow')
        images = result['outputs']['20']['images']
        if len(images) != 97:
            raise ValueError('Incomplete LTX sequence')
        frames = {}
        archive = ROOT/'frames.zip'
        with zipfile.ZipFile(archive, 'x') as z:
            for i, image in enumerate(images):
                path = (WORK/'output'/image['subfolder']/image['filename']).resolve()
                if not path.is_relative_to(WORK/'output'):
                    raise ValueError('Unexpected output location')
                with Image.open(path) as im:
                    if im.size != (1792, 1024):
                        raise ValueError('Unexpected frame size')
                    im.verify()
                key = f'frame_{i:03d}.png'
                frames[key] = sha(path)
                z.write(path, key)
        # Publish the receipt last. It is also the reconnect marker.
        receipt = dict(workflow_sha256=hashes['workflow-api.json'], frames=frames,
                       archive_sha256=sha(archive), worker_seconds=time.monotonic()-start)
        (ROOT/'receipt.json').write_text(json.dumps(receipt))
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == '__main__':
    render(json.loads(sys.argv[1]), json.loads(sys.argv[2]))
