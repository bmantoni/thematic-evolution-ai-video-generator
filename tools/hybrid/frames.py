"""Validate, crop and compare image handoffs and archived endpoints."""
import hashlib
import io
import zipfile

from PIL import Image

from tools.hybrid.files import digest, read


def png(data, size, *, crop=False):
    with Image.open(io.BytesIO(data)) as img:
        img = img.convert('RGB')
        w, h = size
        if crop and img.size == (w, h+16):
            img = img.crop((0, 8, w, h+8))
        if img.size != (w, h):
            raise ValueError(f'Expected {w} x {h} image, got {img.size}')
        buf = io.BytesIO()
        img.save(buf, 'PNG')
        return buf.getvalue()


def endpoint(state, folder, index, size, *, padded=False):
    cache = state['cache']
    root = folder / cache['path']
    manifest = root/'manifest.json'
    if digest(manifest) != cache['sha256']:
        raise ValueError('Cached source changed')
    m = read(manifest)
    shot = m['shots'][index]
    def verified(key):
        name = shot[key]
        path = (root/name).resolve()
        if not path.is_relative_to(root.resolve()) or digest(path) != m['files'][name]:
            raise ValueError(f'Changed cached {key}')
        return path
    with zipfile.ZipFile(verified('archive')) as archive:
        data = archive.read('frame_096.png')
    if hashlib.sha256(data).hexdigest() != read(verified('receipt'))['frames']['frame_096.png']:
        raise ValueError('Wrong endpoint')
    if padded:
        return png(data, (size[0], size[1]+16))
    return png(data, size, crop=True)


def pixels(data):
    # Different versions of libpng can compress identical pixels differently.
    with Image.open(io.BytesIO(data)) as im:
        return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()
