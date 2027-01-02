"""Resolve an immutable LTX deployment before submitting any new work."""
import hashlib
import io
import json
from pathlib import Path
import re

from tools.hybrid.files import digest, signature
from tools.hybrid.providers import shots


CATALOG = 'visualizer-ltx-releases'
VERSIONS = Path(__file__).resolve().parents[1]/'versions.json'


def contracts():
    files = {name: digest(shots.ROOT/name) for name in ('single.json', 'pair.json', 'worker.py')}
    files['ltx.py'] = digest(Path(__file__).with_name('ltx.py'))
    return files


def descriptor(sha, image, context):
    return dict(version=1, commit=sha, image=image, context=context, contracts=contracts(),
                models=shots.MODELS, inventory=shots.MODEL_ID, volume=shots.WEIGHTS)


def read_json(volume, key):
    return json.loads(b''.join(volume.read_file('/'+key+'.json')))


def write_json(volume, key, value, *, replace=False):
    data = io.BytesIO(json.dumps(value, sort_keys=True).encode())
    with volume.batch_upload(force=replace) as batch:
        batch.put_file(data, '/'+key+'.json')
    if read_json(volume, key) != value:
        raise ValueError('Could not confirm deployment record')


def resolve(catalog, key, *, local=False):
    if local and key.startswith('v'):
        versions = json.loads(VERSIONS.read_bytes())
        if key not in versions:
            raise ValueError(f'Unknown hybrid version {key}. Use a listed version or your deployment ID.')
        key = versions[key]
        if not re.fullmatch('[0-9a-f]{64}', key):
            raise ValueError('A version must pin an exact hybrid release')
    if key == 'default':
        key = read_json(catalog, 'default')
    if not re.fullmatch('[0-9a-f]{64}', key):
        raise ValueError('Expected a full hybrid release ID')
    item = read_json(catalog, key)
    inventory = hashlib.sha256(json.dumps(item['models']).encode()).hexdigest()
    if (signature(item) != key or item['version'] != 1 or item['inventory'] != inventory
            or item['volume'] != 'visualizer-ltx-2-3-' + inventory[:12]
            or not re.fullmatch('im-[a-zA-Z0-9_-]+', item['image'])):
        raise ValueError('Inconsistent hybrid release')
    if local and (item['contracts'] != contracts() or inventory != shots.MODEL_ID):
        raise ValueError(f"Local worker, templates or weights differ. Use release commit {item['commit']}.")
    return key, item


def verified(volume, rows):
    if read_json(volume, 'ok') != rows:
        raise ValueError('Unverified model inventory')
    sizes = {entry.path.lstrip('/'): entry.size for entry in volume.iterdir('/', recursive=True)}
    if any(sizes.get(kind+'/'+Path(name).name) != size for _, _, name, kind, size, _ in rows):
        raise ValueError('Missing or incomplete LTX models')
    return volume
