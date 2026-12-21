"""Network-isolated GPU worker. Only the trusted engine package is executable."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

from deploy.proof import render_job as job


def generate(root, board, starter, output, count, destination):
    command = [sys.executable, '-B', '-u', 'chain_flux.py', '--skip-interpolation',
               '--storyboard', str(board), '--image', str(starter), '--output', str(output),
               '--server', f'http://{job.HOST}:{job.PORT}']
    started = time.monotonic()
    with subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors='replace') as process:
        for line in process.stdout:
            match = re.match(r'^Frame (\d+)/(\d+):', line)
            if match:
                # Preserve finished source frames even if a later GPU step fails.
                index = int(match[1]) - 2
                if index >= 0:
                    name = f'frame_{index:06}.png'
                    job.write_new(destination, name, (output / name).read_bytes())
                print(f'Started frame {match[1]}/{match[2]} at {time.monotonic()-started:.1f}s', flush=True)
        if process.wait():
            raise RuntimeError('Generation failed')
    hashes = {}
    with zipfile.ZipFile(destination / 'frames.zip', 'x', allowZip64=True) as archive:
        for index in range(count):
            name = f'frame_{index:06}.png'
            data = (output / name).read_bytes()
            if index == count - 1:
                job.write_new(destination, name, data)
            hashes[name] = hashlib.sha256(data).hexdigest()
            archive.writestr(name, data)
    return dict(frames=hashes, generation_seconds=round(time.monotonic()-started, 3))


def run(request):
    from render_inputs import validate_bundle
    root = Path(__file__).resolve().parents[2]
    key = request['id']
    incoming = Path('/work/bundle')
    shutil.copytree(Path('/inputs') / key, incoming)
    destination = job.OUTPUT_ROOT / key
    destination.mkdir()
    output = Path('/work/generated')
    validated = validate_bundle(incoming, output, expected_manifest_sha256=request['manifest'])
    if vars(validated.plan) != request['plan']:
        raise ValueError('Render plan changed')
    # Use the verified bytes. Never import code or load a workflow from the bundle.
    manifest = json.loads((incoming / 'manifest.json').read_bytes())
    source = Path('/work/inputs')
    for name, data in {manifest['storyboard']: validated.storyboard_bytes,
                       manifest['starter']: validated.starter_bytes, **validated.references}.items():
        location = source / name
        location.parent.mkdir(parents=True, exist_ok=True)
        job.write_new(location.parent, location.name, data)
    job.check_inventory(job.MODEL_ROOT, job.RECEIPT)
    job.check_inventory(job.REDUX_ROOT, job.REDUX['inventory'], mismatch=54)
    job.SELECTION = {'release': {'redux': job.REDUX}}
    graph = job.discovery_graph(root)
    print('Models and inputs verified. Starting ComfyUI.', flush=True)
    report = job.check_server(graph, gpu=True, on_ready=lambda: generate(
        root, source / manifest['storyboard'], source / manifest['starter'], output,
        validated.plan.generated_frames, destination))
    job.write_new(destination, 'complete.json', json.dumps(dict(request=request, **report)).encode())
    subprocess.run(['sync', str(job.OUTPUT_ROOT)], check=True, timeout=30)
    print('Generation complete.', flush=True)
