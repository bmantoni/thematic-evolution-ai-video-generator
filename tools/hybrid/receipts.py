"""Read completed takes without constructing a model workflow or an adapter."""
from PIL import Image

from tools.hybrid.files import digest, read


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
