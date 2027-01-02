"""Submit and reconnect to one bounded Modal LTX sandbox."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

from tools.hybrid.files import digest, save
from tools.hybrid.providers.shots import APP, MODELS, RESOURCES, ROOT, TIMEOUT, WEIGHTS, update, wait_for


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
