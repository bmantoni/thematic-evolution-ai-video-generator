"""One submission per take. Reconnection never goes through a submit method."""
import hashlib
import json
import os
from pathlib import Path
import time
from urllib.parse import urlencode
import uuid
import zipfile

from tools.hybrid_discovery import save, save_json
from tools.reference_replay import read, digest
from tools.z_image import LocalComfy

ROOT = Path(__file__).parent/'ltx'
MODELS = read(ROOT/'models.json')
MODEL_ID = hashlib.sha256(json.dumps(MODELS).encode()).hexdigest()
WEIGHTS = 'visualizer-ltx-2-3-' + MODEL_ID[:12]
TIMEOUT = 900
RESOURCES = dict(gpu='L40S', cpu=(2, 4), memory=(16384, 32768))
APP = 'visualizer-custom'


def update(folder, job, **values):
    job.update(values)
    save_json(folder/'job.json', job)


def wait_for(check, description, timeout):
    start = time.monotonic()
    last = -30
    while True:
        value = check()
        if value is not None:
            return value
        elapsed = time.monotonic() - start
        if elapsed >= timeout:
            raise TimeoutError('Still waiting. Reconnect with --resume. No new job was started by this wait.')
        if elapsed-last >= 30:
            print(f'{description} · {elapsed:.0f}s elapsed', flush=True)
            last = elapsed
        time.sleep(3)


class Local:
    def __init__(self, port):
        self.client = LocalComfy(port)
        self.port = port

    def start(self, folder, job):
        graph = read(folder/'inputs/workflow-api.json')
        stats = self.client.request('system_stats')
        version = stats['system']['comfyui_version']
        for node in graph.values():
            if node['class_type'] == 'LoadImage':
                inputs = node['inputs']
                inputs['image'] = self.client.upload((folder/'inputs'/inputs['image']).read_bytes())
        update(folder, job, status='submitting', port=self.port, comfy=version, submitted_graph=graph)
        task = self.client.request('prompt', json.dumps({'prompt': graph}).encode())['prompt_id']
        update(folder, job, status='running', task=task)

    def collect(self, folder, job):
        if not job.get('task'):
            raise ValueError('Unconfirmed local submission. Check ComfyUI history before varying the seed.')
        client = LocalComfy(job['port'])
        task = job['task']
        result = wait_for(lambda: client.request('history/'+task).get(task),
                          'Local ComfyUI '+task, 3600)
        if result['status']['status_str'] != 'success' or result['prompt'][2] != job['submitted_graph']:
            raise RuntimeError('Local job failed or returned a different graph. No automatic retry.')
        images = result['outputs']['20']['images']
        if len(images) != 97:
            raise ValueError('Incomplete local shot')
        frames = {}
        for i, image in enumerate(images):
            data = client.request('view?'+urlencode(image))
            name = f'frame_{i:03d}.png'
            save(folder/'run'/name, data)
            frames[name] = hashlib.sha256(data).hexdigest()
        return dict(workflow_sha256=job['inputs']['workflow-api.json'], frames=frames)


class Cloud:
    def __init__(self):
        import modal
        self.api = modal

    def start(self, folder, job):
        image = os.getenv('VISUALIZER_LTX_IMAGE')
        if not image or not image.startswith('im-'):
            raise ValueError('Set VISUALIZER_LTX_IMAGE to the tested LTX sandbox image ID')
        env = os.getenv('MODAL_ENVIRONMENT', 'visualizer-dev')
        volume = self.api.Volume
        weights = volume.from_name(WEIGHTS, environment_name=env, version=2)
        if json.loads(b''.join(weights.read_file('/ok.json'))) != MODELS:
            raise ValueError('Unverified model inventory')
        sizes = {entry.path.lstrip('/'):entry.size for entry in weights.iterdir('/', recursive=True)}
        if any(sizes.get(kind+'/'+Path(name).name) != size for _,_,name,kind,size,_ in MODELS):
            raise ValueError('Missing or incomplete LTX models')
        app = self.api.App.lookup(APP, environment_name=env)
        ident = job['name']
        update(folder, job, environment=env, image=image, worker=digest(ROOT/'worker.py'))
        volume.objects.create(ident, version=2, environment_name=env)
        scratch = volume.from_name(ident, environment_name=env, version=2)
        with scratch.batch_upload() as upload:
            for name in job['inputs']:
                upload.put_file(folder/'inputs'/name, '/'+name)
        for name, expected in job['inputs'].items():
            if hashlib.sha256(b''.join(scratch.read_file('/'+name))).hexdigest() != expected:
                raise ValueError('Upload mismatch. No sandbox started.')
        update(folder, job, status='submitting')
        box = self.api.Sandbox.create(
            'python','-I','-u','-c',(ROOT/'worker.py').read_text(),json.dumps(MODELS),
            json.dumps(job['inputs']), app=app, name=ident, image=self.api.Image.from_id(image),
            volumes={'/weights':weights.with_mount_options(read_only=True), '/results':scratch},
            timeout=TIMEOUT, block_network=True, **RESOURCES)
        update(folder, job, status='running', task=box.object_id)

    def collect(self, folder, job):
        env, name = job['environment'], job['name']
        volume = self.api.Volume.from_name(name, environment_name=env, version=2)
        def complete():
            return any(p.path.strip('/') == 'receipt.json' for p in volume.iterdir('/'))
        if not complete():
            if job.get('task'):
                box = self.api.Sandbox.from_id(job['task'])
            else:
                box = self.api.Sandbox.from_name(APP, name, environment_name=env, include_terminated=True)
                update(folder, job, task=box.object_id, status='running')
            code = wait_for(box.poll, 'Modal '+job['task'], TIMEOUT+60)
            if code:
                raise RuntimeError(f'Modal shot exited with {code}. No paid retry.')
            wait_for(lambda: True if complete() else None, 'Waiting for final files', 90)
        receipt = json.loads(b''.join(volume.read_file('/receipt.json')))
        archive = folder/'frames.part'
        with archive.open('wb') as out:
            for chunk in volume.read_file('/frames.zip'):
                out.write(chunk)
        if digest(archive) != receipt['archive_sha256']:
            raise ValueError('Incomplete download. Use --resume.')
        with zipfile.ZipFile(archive) as z:
            for i in range(97):
                key = f'frame_{i:03d}.png'
                save(folder/'run'/key, z.read(key))
        archive.unlink()
        return receipt


def backend(name, port):
    return Cloud() if name == 'modal' else Local(port)


def identity():
    return 'ltx-shot-'+uuid.uuid4().hex
