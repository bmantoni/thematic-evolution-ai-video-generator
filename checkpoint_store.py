"""Durable, per-frame checkpoints for recursive FLUX runs."""
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from PIL import Image

VERSION = 2


class IncompatibleFrame(ValueError):
    """A frame belongs to different inputs or dimensions and must be preserved."""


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
        if image.size != size:
            raise IncompatibleFrame(f'Unexpected PNG size {image.size}, expected {size}: {path}')
        if image.format != 'PNG' or image.mode != 'RGB':
            raise ValueError(f'Unexpected PNG format or mode: {path}')
        image.verify()
    with Image.open(path) as image:
        return image.copy()


class Checkpoint:
    def __init__(self, root):
        self.root = root
        self.directory = root / '.checkpoint'
        self.manifest = root / 'checkpoint.json'

    def initialize(self, compatibility, starter, inputs=None):
        self.size = starter.size
        self.inputs = inputs
        if inputs is not None and inputs['effective_size'] != list(self.size):
            raise ValueError('Starter size does not match effective resolution')
        self.directory.mkdir()
        starter.save(self.root / 'starter.png')
        manifest = {
            'version': VERSION if inputs is not None else 1,
            'compatibility': compatibility,
            'size': list(self.size),
            'starter_sha256': digest(self.root / 'starter.png'),
        }
        if inputs is not None:
            manifest['inputs'] = inputs
        self.identity = signature(manifest) if inputs is not None else None
        write_json(self.manifest, manifest)

    def load(self, compatibility=None, *, allow_legacy_interpolation=False):
        if not self.manifest.is_file():
            raise RuntimeError(f'No initialized checkpoint in {self.root}')
        manifest = json.loads(self.manifest.read_text(encoding='utf-8'))
        if manifest['version'] not in (1, VERSION):
            raise ValueError('Unsupported checkpoint version')
        self.inputs = None
        self.identity = None
        if manifest['version'] == VERSION:
            inputs = manifest.get('inputs')
            if not isinstance(inputs, dict) or not {'source_sha256', 'local', 'resolution', 'effective_size'} <= inputs.keys():
                raise ValueError('Missing checkpoint input identity')
            if inputs['effective_size'] != manifest['size']:
                raise ValueError('Checkpoint effective resolution mismatch')
            requested = inputs['resolution']
            if requested is not None and (not isinstance(requested, list) or len(requested) != 3 or
                                          requested[:2] != manifest['size']):
                raise ValueError('Checkpoint requested resolution mismatch')
            self.inputs = inputs
            self.identity = signature(manifest)
        saved = manifest['compatibility']
        if compatibility is not None:
            keys = saved.keys() | compatibility.keys()
            # Older manifests did not record interpolation. The renderer also
            # compares the archived storyboard whenever it is available.
            if allow_legacy_interpolation and 'interpolation' not in saved:
                keys.discard('interpolation')
            changed = [key for key in keys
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
        if image.size != self.size or image.mode != 'RGB':
            raise IncompatibleFrame(
                f'Frame {index} has {image.mode} size {image.size}, expected RGB {self.size}'
            )
        target = self.frame(index)
        if target.exists() or self.record(index).exists():
            raise FileExistsError(f'Frame or checkpoint already exists: {target}')
        staged = self.directory / f'{index:06d}-{uuid4().hex}.png'
        with staged.open('xb') as stream:
            image.save(stream, format='PNG')
            stream.flush()
            os.fsync(stream.fileno())
        read_png(staged, self.size)
        entry = {'sha256': digest(staged), 'staged': staged.name}
        if self.identity is not None:
            entry['identity'] = self.identity
        write_json(self.record(index), entry)
        publish(staged, target)

    def import_prefix(self, source, hashes):
        """Preserve encoded PNG bytes. Never call the sampler for an imported frame."""
        import shutil
        for i, expected in enumerate(hashes):
            target = self.frame(i)
            staged = self.directory / f'{i:06d}-{uuid4().hex}.png'
            shutil.copyfile(source / target.name, staged)
            if digest(staged) != expected:
                raise IncompatibleFrame(f'Changed source PNG at frame {i}')
            read_png(staged, self.size)
            write_json(self.record(i), dict(sha256=expected, staged=staged.name, identity=self.identity))
            publish(staged, target)

    def check_prefix(self, hashes):
        # Tail recovery may replace a damaged generated frame, never a kept one.
        for i, expected in enumerate(hashes):
            entry = json.loads(self.record(i).read_bytes())
            if (entry.get('identity') != self.identity or entry.get('sha256') != expected
                    or digest(self.frame(i)) != expected):
                raise IncompatibleFrame(f'Changed preserved frame {i}')

    def validate(self, count, *, recover=False):
        """Return the length of the verified prefix, optionally recovering a pending frame."""
        slots = {i for i in range(count) if self.frame(i).exists() or self.record(i).exists()}
        expected = {self.frame(i).name for i in range(count)}
        extra = {path.name for path in self.root.glob('frame_*.png')} - expected
        if extra:
            raise ValueError(f'Unexpected generated frame: {min(extra)}')
        # A surviving PNG can reveal an incompatible run even if its record
        # cannot be decoded. Defer all recovery writes until the scan succeeds.
        def check_size(path, index):
            try:
                with Image.open(path) as image:
                    if image.size != self.size:
                        raise IncompatibleFrame(
                            f'Invalid frame {index}: size {image.size} does not match {self.size}'
                        )
            except (OSError, SyntaxError):
                pass  # Handle unreadable images through normal tail recovery.

        pending = []
        damaged = None
        prefix = count
        for index in range(count):
            target, record = self.frame(index), self.record(index)
            if target.exists():
                check_size(target, index)
            try:
                if not record.exists():
                    if target.exists():
                        raise FileExistsError(f'Untracked frame already exists: {target}')
                    if any(slot > index for slot in slots):
                        raise ValueError('missing frame before later outputs')
                    prefix = index
                    break
                entry = json.loads(record.read_text(encoding='utf-8'))
                if not isinstance(entry, dict):
                    raise ValueError('invalid checkpoint record')
                if entry.get('identity') != self.identity:
                    raise IncompatibleFrame('checkpoint input identity mismatch')
                staged_name = entry['staged']
                if not isinstance(staged_name, str) or not staged_name.startswith(f'{index:06d}-') or Path(staged_name).name != staged_name:
                    raise ValueError('invalid staging filename')
                staged = self.directory / staged_name
                candidate = target if target.exists() or not recover else staged
                if candidate == staged:
                    check_size(staged, index)
                if digest(candidate) != entry['sha256']:
                    raise ValueError('checksum mismatch')
                read_png(candidate, self.size)
                if candidate == staged:
                    pending.append((staged, target))
            except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
                if isinstance(exc, IncompatibleFrame) or not recover or any(slot > index for slot in slots):
                    raise ValueError(f'Invalid frame {index}: {exc}') from exc
                if isinstance(exc, FileExistsError):
                    raise
                damaged = (target, record, str(exc))
                prefix = index
                break
        for staged, target in pending:
            publish(staged, target)
        if damaged is not None:
            target, record, reason = damaged
            for path in (target, record):
                if path.exists():
                    path.rename(self.directory / f'quarantine-{uuid4().hex}-{path.name}')
            print(f'Frame {prefix} failed checkpoint validation ({reason}); retrying from this frame.', flush=True)
        return prefix

