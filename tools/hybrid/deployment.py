"""Manual GitHub operations for the v2 animation environment."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from tools.hybrid.files import digest, signature
from tools.hybrid.providers import releases, shots

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT/'deploy/hybrid'
ENV = 'visualizer-dev'
CONTEXT = ('deploy/hybrid/Dockerfile', 'deploy/hybrid/install.py', 'deploy/hybrid/preview.py',
           'deploy/proof/requirements.lock', 'tools/ltx/worker.py', 'tools/ltx/single.json',
           'tools/ltx/pair.json', 'tools/hybrid/providers/ltx.py', 'samples/starters/wolf1.png',
           'samples/porcelain-passage.json')


def authorize(operation, env, inputs, sha):
    approvals = {'provision': 'approve_transfer', 'build': 'approve_deploy',
                 'deploy': 'approve_deploy', 'render': 'approve_render'}
    expected = dict(GITHUB_REPOSITORY='bmantoni/thematic-evolution-ai-video-generator',
                    GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_REF='refs/heads/main',
                    GITHUB_ACTOR='bmantoni', GITHUB_TRIGGERING_ACTOR='bmantoni',
                    GITHUB_RUN_ATTEMPT='1', GITHUB_SHA=sha, MODAL_ENVIRONMENT=ENV)
    required = dict(reviewed_sha=sha, engine='hybrid', bounds_confirmed='true')
    required[approvals[operation]] = 'true'
    target = inputs.get('target')
    if operation == 'provision':
        required['access_confirmed'] = 'true'
    else:
        required['target'] = target
        pattern = {'render': 'default|[0-9a-f]{64}', 'build': 'candidate',
                   'deploy': 'candidate|promote:[0-9a-f]{64}'}[operation]
        if not isinstance(target, str) or not re.fullmatch(pattern, target):
            raise ValueError('Invalid hybrid target')
    if (inputs != required or not re.fullmatch('[0-9a-f]{40}', sha)
            or not re.fullmatch('[1-9][0-9]*', env['GITHUB_RUN_ID'])
            or any(env.get(k) != v for k, v in expected.items())
            or not all(env.get(k, '').strip() for k in ('MODAL_TOKEN_ID', 'MODAL_TOKEN_SECRET'))):
        raise ValueError('Missing reviewed hybrid approval')
    return target


def volume(api, name, *, create=False):
    return api.Volume.from_name(name, environment_name=ENV, version=2, create_if_missing=create)


def sandbox(api, app, image, command, **kwargs):
    box = api.Sandbox.create('python', '-I', '-u', *command, app=app, image=image, **kwargs)
    print('Started', box.object_id, flush=True)
    box.wait(raise_on_termination=False)
    if box.returncode != 0:
        raise RuntimeError(f'Sandbox exited with {box.returncode}. Check Modal logs. No retry.')


def provision(api, app):
    models = volume(api, shots.WEIGHTS, create=True)
    if not any(e.path.strip('/') == 'ok.json' for e in models.iterdir('/')):
        if sum(row[4] for row in shots.MODELS) > 40_000_000_000:
            raise ValueError('Above approved transfer size')
        sandbox(api, app, api.Image.debian_slim(python_version='3.12'),
                ['-c', (DEPLOY/'download.py').read_text(), json.dumps(shots.MODELS)],
                volumes={'/weights': models}, cpu=(1, 2), memory=(4096, 8192), timeout=900)
    releases.verified(models, shots.MODELS)
    return f'Verified {shots.WEIGHTS} with inventory {shots.MODEL_ID}'


def stage(folder):
    for name in CONTEXT:
        shutil.copyfile(ROOT/name, folder/Path(name).name)
    (folder/'models.json').write_text(json.dumps(shots.MODELS))
    return signature({p.name: digest(p) for p in folder.iterdir()})


def build(api, app, sha):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        context = stage(folder)
        image = api.Image.from_dockerfile(folder/'Dockerfile', context_dir=folder,
                                          platform='linux/amd64', gpu=None)
        result = image.build(app)
        if not re.fullmatch('im-[a-zA-Z0-9_-]+', result.object_id):
            raise ValueError('Invalid built image')
        return releases.descriptor(sha, result.object_id, context)


def mount(api, item):
    weights = volume(api, item['volume'])
    return releases.verified(weights, item['models']).with_mount_options(read_only=True)


def deploy(api, app, sha, target, built):
    candidate = target == 'candidate'
    catalog = volume(api, releases.CATALOG, create=candidate)
    if candidate:
        item = json.loads(built)
        with tempfile.TemporaryDirectory() as tmp:
            if (item != releases.descriptor(sha, item['image'], stage(Path(tmp)))
                    or not re.fullmatch('im-[a-zA-Z0-9_-]+', item['image'])):
                raise ValueError('Build inputs changed')
        key = signature(item)
    else:
        key, item = releases.resolve(catalog, target.removeprefix('promote:'))
    sandbox(api, app, api.Image.from_id(item['image']),
            ['/opt/ltx/preview.py', 'rehearse', item['inventory']],
            volumes={'/weights': mount(api, item)}, timeout=360, cpu=(2, 4),
            memory=(8192, 16384), block_network=True)
    if candidate:
        if any(e.path.strip('/') == key+'.json' for e in catalog.iterdir('/')):
            releases.resolve(catalog, key)
        else:
            releases.write_json(catalog, key, item)
    else:
        releases.write_json(catalog, 'default', key, replace=True)
    return (f"{'Candidate' if candidate else 'Default'} {key} at {item['commit']} "
            f"on {item['image']} with inventory {item['inventory']}")


def render(api, app, target, run):
    catalog = volume(api, releases.CATALOG)
    key, item = releases.resolve(catalog, target)
    weights = mount(api, item)
    name = 'visualizer-ltx-preview-'+run
    api.Volume.objects.create(name, environment_name=ENV, version=2)
    output = volume(api, name)
    releases.write_json(output, 'binding', dict(run=run, release=key, descriptor=item))
    print('Bound', name, 'to', key, flush=True)
    sandbox(api, app, api.Image.from_id(item['image']),
            ['/opt/ltx/preview.py', 'render', item['inventory']],
            volumes={'/weights': weights, '/results': output}, block_network=True,
            timeout=shots.TIMEOUT, **shots.RESOURCES)
    receipt = releases.read_json(output, 'preview')
    sha = hashlib.sha256()
    size = 0
    for chunk in output.read_file('/preview.mp4'):
        size += len(chunk)
        sha.update(chunk)
    if not size or receipt != dict(sha256=sha.hexdigest(), size=size, inventory=item['inventory']):
        raise ValueError('Preview verification failed')
    return f"Verified release {key} in {name}/preview.mp4, SHA-256 {sha.hexdigest()}"


def main(operation, env):
    inputs = json.loads(Path(env['GITHUB_EVENT_PATH']).read_bytes())['inputs']
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    target = authorize(operation, env, inputs, head)
    import modal
    app = modal.App.lookup(shots.APP, environment_name=ENV, create_if_missing=operation == 'provision')
    if operation == 'provision':
        result = provision(modal, app)
    elif operation == 'build':
        item = build(modal, app, head)
        with Path(env['GITHUB_OUTPUT']).open('a') as output:
            print('built='+json.dumps(item), file=output)
        return
    elif operation == 'deploy':
        result = deploy(modal, app, head, target, env.get('BUILT'))
    else:
        result = render(modal, app, target, env['GITHUB_RUN_ID'])
    with Path(env['GITHUB_STEP_SUMMARY']).open('a') as out:
        print(result, file=out)


if __name__ == '__main__':
    main(sys.argv[1], os.environ)
