"""Verified, immutable LTX takes shared by adjacent production records."""
import hashlib
from pathlib import Path
import tempfile
import time

from PIL import Image

from tools.hybrid_discovery import save_json
from tools.hybrid_ltx import graph_for_shot, package
from tools.hybrid_story import signature
from tools.reference_replay import read, digest
from tools import shot_backend as backend


def settings(shot, seed):
    template = read(backend.ROOT/('single.json' if len(shot['guide_frames']) == 1 else 'pair.json'))
    if seed is not None:
        template['13']['inputs']['noise_seed'] = seed
    return template


def fingerprint(path):
    with Image.open(path) as im:
        if im.size not in ((1792, 1008), (1792, 1024)):
            raise ValueError(f'Expected a 1792 x 1008 guide or padded LTX frame: {path}')
        return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()


def inputs(shot, folder):
    result = []
    for frame in shot['guide_frames'][1:]:
        item = shot['guides'][str(frame)]
        path = folder/item['path']
        if digest(path) != item['sha256']:
            raise ValueError('Changed guide. Review again before animating.')
        result.append(path)
    return result


def identify(shot, seed, source, guides):
    # The filename prefix depends on the chapter offset, but has no visual effect.
    graph = graph_for_shot(settings(shot, seed), shot, 0)
    return signature([backend.MODEL_ID, graph, source, guides])


def verify(folder, job, receipt):
    if (receipt['workflow_sha256'] != job['inputs']['workflow-api.json']
            or len(receipt['frames']) != 97):
        raise ValueError('Mismatched workflow or frame count')
    for i in range(97):
        name = f'frame_{i:03d}.png'
        frame = folder/'run'/name
        if digest(frame) != receipt['frames'][name]:
            raise ValueError(f'Frame verification failed: {frame}')
        with Image.open(frame) as image:
            if image.size != (1792, 1024) or image.format != 'PNG':
                raise ValueError(f'Unexpected frame format: {frame}')
            image.verify()
    return folder/'run/frame_096.png'


def inspect(folder):
    if not folder.exists():
        return 'new', None
    job = read(folder/'job.json')
    if job['key'] != folder.name:
        raise ValueError('Take identity changed')
    if job['status'] != 'complete':
        return job['status'], None
    path = folder/'run/receipt.json'
    if digest(path) != job['receipt']:
        raise ValueError('Changed shot receipt. No automatic regeneration.')
    return 'reuse', verify(folder, job, read(path))


def prepare(folder, shot, index, seed, paths, provider, source, guides):
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        staged = Path(tmp)/'take'
        template = settings(shot, seed)
        hashes = package(staged, template, shot, index, paths)
        if [fingerprint(p) for p in paths] != [source, *guides]:
            raise ValueError('Shot inputs changed during preparation')
        job = dict(key=folder.name, name=backend.identity(), status='prepared', provider=provider,
                   created=time.time(), model_set=backend.MODEL_ID, inputs=hashes,
                   direction=shot['direction'], seed=template['13']['inputs']['noise_seed'],
                   source=source, guides=guides, positions=shot['guide_frames'])
        (staged/'run').mkdir()
        save_json(staged/'job.json', job)
        # Only a complete, nonempty directory can win this reservation.
        staged.rename(folder)
    return job


def execute(folder, job, port, *, reconnect):
    if reconnect:
        if job['status'] not in ('submitting', 'running'):
            raise ValueError('No submitted job to reconnect to')
        client = backend.backend(job['provider'], port)
    else:
        try:
            client = backend.backend(job['provider'], port)
            client.start(folder, job)
        except Exception:
            if job['status'] == 'prepared':
                # No submission was attempted. Retain preflight diagnostics but free this key.
                folder.rename(folder.parent/('unsubmitted-'+job['name']))
            raise
    receipt = client.collect(folder, job)
    endpoint = verify(folder, job, receipt)
    path = folder/'run/receipt.json'
    save_json(path, receipt)
    backend.update(folder, job, status='complete', receipt=digest(path), completed=time.time())
    return endpoint
