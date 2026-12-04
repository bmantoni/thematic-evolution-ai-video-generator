"""Durable, per-frame checkpoints for recursive FLUX runs."""
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from PIL import Image

VERSION = 1


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def signature(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def write_json(path, value):
    pending = path.with_name(f'.{path.name}.{uuid4().hex}.pending')
    with pending.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(pending, path)


def publish(source, target):
    """Publish a staged file atomically, refusing to replace an existing path."""
    if os.name == 'nt':
        source.rename(target)
    else:
        os.link(source, target)
        source.unlink()


@contextmanager
def run_lock(root):
    """Release the lock automatically when the rendering process exits."""
    path = root / '.render.lock'
    with path.open('a+b') as stream:
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError(f'Another process holds the render lock for {root}') from exc
        yield


def read_png(path, size):
    with Image.open(path) as image:
        if image.format != 'PNG' or image.mode != 'RGB' or image.size != size:
            raise ValueError(f'Unexpected PNG format, mode or size: {path}')
        image.verify()
    with Image.open(path) as image:
        return image.copy()


class Checkpoint:
    def __init__(self, root):
        self.root = root
        self.directory = root / '.checkpoint'
        self.manifest = root / 'checkpoint.json'

    def initialize(self, compatibility, starter):
        self.directory.mkdir()
        starter.save(self.root / 'starter.png')
        self.size = starter.size
        write_json(self.manifest, {
            'version': VERSION,
            'compatibility': compatibility,
            'size': list(self.size),
            'starter_sha256': digest(self.root / 'starter.png'),
        })

    def load(self, compatibility=None):
        if not self.manifest.is_file():
            raise RuntimeError(f'No initialized checkpoint in {self.root}')
        manifest = json.loads(self.manifest.read_text(encoding='utf-8'))
        if manifest['version'] != VERSION:
            raise ValueError('Unsupported checkpoint version')
        saved = manifest['compatibility']
        if compatibility is not None:
            changed = [key for key in saved.keys() | compatibility.keys()
                       if saved.get(key) != compatibility.get(key)]
            if changed:
                raise ValueError('Incompatible resume configuration: ' + ', '.join(sorted(changed)))
        self.size = tuple(manifest['size'])
        starter = self.root / 'starter.png'
        if digest(starter) != manifest['starter_sha256']:
            raise ValueError(f'Starter checksum mismatch: {starter}')
        return read_png(starter, self.size), saved

    def frame(self, index):
        return self.root / f'frame_{index:06d}.png'

    def record(self, index):
        return self.directory / f'{index:06d}.json'

    def write_frame(self, index, image):
        target = self.frame(index)
        if target.exists() or self.record(index).exists():
            raise FileExistsError(f'Frame or checkpoint already exists: {target}')
        staged = self.directory / f'{index:06d}-{uuid4().hex}.png'
        with staged.open('xb') as stream:
            image.save(stream, format='PNG')
            stream.flush()
            os.fsync(stream.fileno())
        read_png(staged, self.size)
        write_json(self.record(index), {'sha256': digest(staged), 'staged': staged.name})
        publish(staged, target)

    def validate(self, count, *, recover=False):
        """Return the length of the verified prefix, optionally recovering a pending frame."""
        slots = {i for i in range(count) if self.frame(i).exists() or self.record(i).exists()}
        expected = {self.frame(i).name for i in range(count)}
        extra = {path.name for path in self.root.glob('frame_*.png')} - expected
        if extra:
            raise ValueError(f'Unexpected generated frame: {min(extra)}')
        for index in range(count):
            target, record = self.frame(index), self.record(index)
            try:
                if not record.exists():
                    if target.exists():
                        raise FileExistsError(f'Untracked frame already exists: {target}')
                    if any(slot > index for slot in slots):
                        raise ValueError('missing frame before later outputs')
                    return index
                entry = json.loads(record.read_text(encoding='utf-8'))
                staged_name = entry['staged']
                if not isinstance(staged_name, str) or not staged_name.startswith(f'{index:06d}-') or Path(staged_name).name != staged_name:
                    raise ValueError('invalid staging filename')
                staged = self.directory / staged_name
                candidate = target if target.exists() or not recover else staged
                if digest(candidate) != entry['sha256']:
                    raise ValueError('checksum mismatch')
                read_png(candidate, self.size)
                if candidate == staged:
                    publish(staged, target)
            except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
                if not recover or any(slot > index for slot in slots):
                    raise ValueError(f'Invalid frame {index}: {exc}') from exc
                if isinstance(exc, FileExistsError):
                    raise
                for path in (target, record):
                    if path.exists():
                        path.rename(self.directory / f'quarantine-{uuid4().hex}-{path.name}')
                print(f'Frame {index} failed checkpoint validation ({exc}); retrying from this frame.', flush=True)
                return index
        return count

