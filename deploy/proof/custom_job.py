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


# The engine already publishes each PNG and its record atomically on local disk.
# Notify the parent at that boundary, including for the last frame. This keeps
# the pinned image unchanged and avoids waiting for the next ComfyUI prompt.
ENGINE_MAIN = """
import chain_flux as engine
write = engine.Checkpoint.write_frame
def publish(self, index, image):
    write(self, index, image)
    print('Saved frame', index, flush=True)
engine.Checkpoint.write_frame = publish
engine.main()
"""

BASE = ('checkpoint.json', 'starter.png', 'workflow.json', 'plan.json', 'run_config.json')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sync_results():
    # A sandbox can be killed before normal shutdown commits its Volume.
    subprocess.run(['sync', str(job.OUTPUT_ROOT)], check=True, timeout=30)


def save_frame(output, destination, request, index):
    if index == 0:
        hashes = {}
        for name in BASE:
            data = (output / name).read_bytes()
            job.write_new(destination, name, data)
            hashes[name] = digest(data)
        job.write_new(destination, 'resume.json', json.dumps(dict(request=request, files=hashes)).encode())
    name = f'frame_{index:06}.png'
    data = (output / name).read_bytes()
    record = (output / '.checkpoint' / f'{index:06}.json').read_bytes()
    if digest(data) != json.loads(record)['sha256']:
        raise ValueError('Changed checkpoint frame')
    job.write_new(destination, name, data)
    job.write_new(destination, f'record_{index:06}.json', record)


def restore(read, output, count, original):
    """Copy a fixed set of data files into fresh local storage and verify it."""
    from checkpoint_store import Checkpoint, signature
    raw = read('resume.json')
    header = json.loads(raw)
    if header['request'] != original or not 0 < count <= original['plan']['generated_frames']:
        raise ValueError('Checkpoint does not match this attempt')
    output.mkdir()
    (output / '.checkpoint').mkdir()
    for name in BASE:
        data = read(name)
        if digest(data) != header['files'][name]:
            raise ValueError(f'Changed checkpoint file: {name}')
        job.write_new(output, name, data)
    cp = Checkpoint(output)
    _, pins = cp.load()
    plan = json.loads((output / 'plan.json').read_bytes())
    if (signature(plan) != pins['plan'] or len(plan) != original['plan']['generated_frames']
            or signature(json.loads((output / 'workflow.json').read_bytes())) != pins['workflow']
            or cp.size != (original['plan']['width'], original['plan']['height'])):
        raise ValueError('Checkpoint settings differ from the render plan')
    binding = hashlib.sha256(raw)
    for index in range(count):
        record = read(f'record_{index:06}.json')
        binding.update(record)
        job.write_new(cp.directory, cp.record(index).name, record)
        name = cp.frame(index).name
        job.write_new(output, name, read(name))
    if cp.validate(count) != count:
        raise ValueError('Incomplete checkpoint')
    return binding.hexdigest()


def restore_parent(request, output, destination):
    source = request['resume']
    prior = job.OUTPUT_ROOT / source['id']
    def read(name):
        return (prior / name).read_bytes()
    original = json.loads(read('resume.json'))['request']
    expected = {**original, 'id': request['id'], 'resume': source}
    if original['id'] != source['id'] or expected != request:
        raise ValueError('Incompatible continuation')
    count = source['count']
    if restore(read, output, count, original) != source['binding']:
        raise ValueError('Checkpoint changed after confirmation')
    for index in range(count):
        save_frame(output, destination, request, index)
    sync_results()


def generate(root, board, starter, output, count, destination, request):
    command = [sys.executable, '-B', '-u', '-c', ENGINE_MAIN, '--skip-interpolation',
               '--storyboard', str(board), '--image', str(starter), '--output', str(output),
               '--server', f'http://{job.HOST}:{job.PORT}']
    if 'resume' in request:
        command.append('--resume')
    started = time.monotonic()
    with subprocess.Popen(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, errors='replace') as process:
        for line in process.stdout:
            if line.startswith('Saved frame '):
                save_frame(output, destination, request, int(line.split()[-1]))
                sync_results()
            match = re.match(r'^Frame (\d+)/(\d+):', line)
            if match:
                print(f'Started frame {match[1]}/{match[2]} at {time.monotonic()-started:.1f}s', flush=True)
        if process.wait():
            raise RuntimeError('Generation failed')
    hashes = {}
    with zipfile.ZipFile(destination / 'frames.zip', 'x', allowZip64=True) as archive:
        for index in range(count):
            name = f'frame_{index:06}.png'
            data = (output / name).read_bytes()
            hashes[name] = hashlib.sha256(data).hexdigest()
            archive.writestr(name, data)
    return dict(frames=hashes, generation_seconds=round(time.monotonic()-started, 3))


def run(request, root):
    from render_inputs import validate_bundle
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
    if 'resume' in request:
        restore_parent(request, output, destination)
    job.check_inventory(job.MODEL_ROOT, job.RECEIPT)
    job.check_inventory(job.REDUX_ROOT, job.REDUX['inventory'], mismatch=54)
    job.SELECTION = {'release': {'redux': job.REDUX}}
    graph = job.discovery_graph(root)
    print('Models and inputs verified. Starting ComfyUI.', flush=True)
    report = job.check_server(graph, gpu=True, on_ready=lambda: generate(
        root, source / manifest['storyboard'], source / manifest['starter'], output,
        validated.plan.generated_frames, destination, request))
    job.write_new(destination, 'complete.json', json.dumps(dict(request=request, **report)).encode())
    sync_results()
    print('Generation complete.', flush=True)
