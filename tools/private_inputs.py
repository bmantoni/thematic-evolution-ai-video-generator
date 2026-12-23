"""Capture private transfer bytes and simulate private snapshot publication offline.

Use owner-controlled local folders without concurrent writers. Windows
Python sends captured bytes on stdin. The container CLI reads /bundle.
"""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess
import sys
import tempfile
from threading import RLock
from uuid import uuid4
from types import MappingProxyType
from typing import Mapping

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from render_settings import DEFAULT_LIMITS


@dataclass(frozen=True)
class Snapshot:
    manifest_sha256: str
    manifest: bytes
    payloads: Mapping[str, bytes]


def _check(condition):
    if not condition:
        raise ValueError('Unsafe or changed private bundle')


def _component(name):
    _check(name and name not in ('.', '..') and not name.endswith((' ', '.'))
           and not re.search(r'[\x00-\x1f<>:"/\\|?*]', name)
           and not re.fullmatch(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]',
                                name.split('.')[0].rstrip(), re.I))


def _host_path(raw):
    path = PureWindowsPath(raw)
    _check(path.is_absolute() and re.fullmatch('[A-Za-z]:', path.drive)
           and len(path.parts) > 1)
    for part in path.parts[1:]:
        _component(part)
    return path


def _safe(info, directory):
    _check(not getattr(info, 'st_file_attributes', 0) & 0x400)
    _check(info.st_ino and (stat.S_ISDIR(info.st_mode) if directory else
                           stat.S_ISREG(info.st_mode) and info.st_nlink == 1))


def _identity(info):
    return info.st_dev, info.st_ino


def _stamp(info):
    return _identity(info), info.st_size, info.st_mtime_ns, (info.st_birthtime_ns if os.name == "nt" else info.st_ctime_ns)


def _capture(directory):
    root = Path(directory)
    _check(root.is_absolute() and root.parent != root and '..' not in root.parts)
    if os.name == 'nt':
        _host_path(os.fspath(directory))
    files = {}
    remaining = DEFAULT_LIMITS.max_bundle_bytes
    records = []
    with ExitStack() as stack:
        def pin(path, is_dir, parent=None):
            before = path.lstat()
            _safe(before, is_dir)
            if os.name == 'nt':
                fd = None if is_dir else os.open(path, os.O_RDONLY | os.O_BINARY)
            else:
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                if is_dir:
                    flags |= os.O_DIRECTORY
                fd = os.open(path if parent is None else path.name, flags, dir_fd=parent)
            if fd is not None:
                stack.callback(os.close, fd)
                opened = os.fstat(fd)
                _safe(opened, is_dir)
                _check(_identity(before) == _identity(opened))
            records.append((path, before, is_dir, fd))
            return fd

        parent = None
        for ancestor in reversed(root.parents):
            parent = pin(ancestor, True, parent)
        root_fd = pin(root, True, parent)
        first_bundle_record = len(records) - 1

        def visit(path, fd, prefix):
            nonlocal remaining
            seen = set()
            with os.scandir(path if os.name == 'nt' else fd) as entries:
                for entry in entries:
                    part = entry.name
                    _component(part)
                    _check(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}', part))
                    _check(part.lower() not in seen)
                    seen.add(part.lower())
                    name = prefix + part
                    _check(len(name) <= 240 and name.count('/') < 4)
                    _check(len(records) - first_bundle_record <= 4 * (DEFAULT_LIMITS.max_references + 3))
                    child = path / part
                    initial = child.lstat()
                    is_dir = stat.S_ISDIR(initial.st_mode)
                    _safe(initial, is_dir)
                    opened = pin(child, is_dir, fd)
                    _check(_stamp(initial) == _stamp(records[-1][1]))
                    if is_dir:
                        visit(child, opened, name + '/')
                    else:
                        _check(initial.st_size <= remaining)
                        with os.fdopen(opened, 'rb', closefd=False) as stream:
                            data = stream.read(initial.st_size + 1)
                        _check(len(data) == initial.st_size)
                        remaining -= len(data)
                        files[name] = data
            _check(seen)

        visit(root, root_fd, '')
        for index, (path, before, is_dir, fd) in enumerate(records):
            current = path.lstat()
            _safe(current, is_dir)
            _check(_identity(current) == _identity(before))
            if index >= first_bundle_record:
                _check(_stamp(current) == _stamp(before))
            if not is_dir:
                opened = os.fstat(fd)
                _safe(opened, False)
                _check(_stamp(opened) == _stamp(before))
    return files


def _digest(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def _staged_bundle(files):
    with tempfile.TemporaryDirectory() as scratch:
        parent = Path(scratch).resolve()
        root = parent / 'bundle'
        root.mkdir()
        for name, data in files.items():
            for part in name.split('/'):
                _component(part)
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(data)
        yield root


def _validate(files, *, local_scenes=False):
    from render_inputs import validate_bundle
    with _staged_bundle(files) as root:
        result = validate_bundle(root, root.parent / 'job', local_scenes=local_scenes)
        return {'manifest.json': result.manifest_sha256, **result.hashes}


def _wire(files):
    header = json.dumps([[key, len(value)] for key, value in files.items()]).encode('ascii')
    return b'\n'.join((header, b''.join(files.values())))


def _worker(stream, *, local_scenes=False):
    header = stream.readline(32768)
    _check(header.endswith(b'\n'))
    files = {}
    remaining = DEFAULT_LIMITS.max_bundle_bytes
    for name, size in json.loads(header):
        _check(name not in files and type(size) is int and 0 <= size <= remaining)
        files[name] = stream.read(size)
        _check(len(files[name]) == size)
        remaining -= size
    _check(not stream.read(1))
    return _validate(files, local_scenes=local_scenes)


def _docker(files, image, *, local_scenes=False):
    _check(isinstance(image, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/:@-]*', image))
    command = ['docker', 'run', '--rm', '-i', '--pull=never', '--network=none',
               '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
               '--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=96m', '--entrypoint=python',
               image, '-B', 'tools/private_inputs.py', '--validate-stdin']
    if local_scenes:
        command.append('--local-scenes')
    result = subprocess.run(command, input=_wire(files), stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, check=True, timeout=180)
    return json.loads(result.stdout)


def capture_bundle(directory, *, image=None, make_manifest=None, local_scenes=False):
    """Return verified immutable bytes only. Windows requires a local Linux image."""
    try:
        _check(os.name != 'nt' or image is not None)
        files = _capture(directory)
        if make_manifest and 'manifest.json' not in files:
            files['manifest.json'] = make_manifest(files)
        if image is None:
            verified = _validate(files, local_scenes=local_scenes)
        elif local_scenes:
            # Older Docker validators still handle ordinary local boards.
            from storyboard_timing import uses_scenes
            name = json.loads(files['manifest.json'])['storyboard']
            board = json.loads(files[name].decode('utf-8-sig'))
            verified = _docker(files, image, local_scenes=uses_scenes(board))
        else:
            verified = _docker(files, image)
        _check(verified == {name: _digest(data) for name, data in files.items()})
        manifest = files.pop('manifest.json')
        return Snapshot(_digest(manifest), manifest, MappingProxyType(files))
    except Exception:
        raise ValueError('Private input capture or validation failed') from None


class MemoryStore:
    """Simulate strongly consistent reads and atomic create-only object writes."""

    def __init__(self):
        self._objects = {}
        self._lock = RLock()
        self._store_id = uuid4().hex
        self._versions = {}
        self._generation = 0

    def create(self, key, data):
        _check(type(data) is bytes)
        with self._lock:
            if key in self._objects:
                return False
            self._generation += 1
            self._versions[key] = self._generation
            self._objects[key] = data
            return True

    def read(self, key):
        with self._lock:
            return self._objects.get(key)

    def inventory(self, prefix):
        with self._lock:
            return {key[len(prefix):]: data for key, data in self._objects.items()
                    if key.startswith(prefix)}


    def _job_inventory(self, prefix):
        # Read directly under the store lock so the final comparison and removal
        # have no intervening listing, callback or release of the lock.
        with self._lock:
            return tuple(sorted(
                (key, self._versions[key], len(data), _digest(data))
                for key, data in self._objects.items() if key.startswith(prefix)))

    def _remove_job_if_unchanged(self, preview):
        with self._lock:
            prefix = 'jobs/' + preview.job_id + '/'
            _check(preview.store_id == self._store_id and preview.objects
                   and self._job_inventory(prefix) == preview.objects)
            for key, _, _, _ in preview.objects:
                del self._objects[key]
                del self._versions[key]


class PrivateStorage:
    """Independent offline stores. Only the input store participates in publication."""

    def __init__(self):
        self.inputs = MemoryStore()
        self.outputs = MemoryStore()


def _snapshot_prefix(digest):
    _check(isinstance(digest, str) and re.fullmatch(r'[0-9a-f]{64}', digest))
    return 'snapshots/' + digest + '/'


def _create_matching(store, key, data):
    # A competing writer may have created this object after the initial read.
    # A conditional miss is safe only when the persisted bytes agree exactly.
    if not store.create(key, data):
        _check(store.read(key) == data)


def upload_bundle(directory, storage, *, image=None):
    """Publish captured bytes and return the original manifest digest privately.

    Matching partial uploads can be resumed. Conflicting objects are preserved.
    The simulator serializes the final inventory check and commit per input store.
    """
    snapshot = capture_bundle(directory, image=image)
    try:
        store = storage.inputs
        _check(store is not storage.outputs)
        digest = snapshot.manifest_sha256
        prefix = _snapshot_prefix(digest)
        marker = prefix + 'manifest.json'
        complete = {**snapshot.payloads, 'manifest.json': snapshot.manifest}
        with store._lock:
            existing = store.inventory(prefix)
            if 'manifest.json' in existing:
                _check(existing == complete)
                return digest
            _check(all(snapshot.payloads.get(name) == data
                       for name, data in existing.items()))
            for name, data in sorted(snapshot.payloads.items()):
                if name not in existing:
                    _create_matching(store, prefix + name, data)
            # Read the whole persisted inventory before making a commit visible.
            # This also rejects missing, extra and silently damaged objects.
            _check(store.inventory(prefix) == snapshot.payloads)
            _create_matching(store, marker, snapshot.manifest)
            _check(store.inventory(prefix) == complete)
        return digest
    except Exception:
        raise ValueError('Private snapshot publication failed') from None


def _snapshot_files(storage, digest):
    _check(storage.inputs is not storage.outputs)
    files = dict(storage.inputs.inventory(_snapshot_prefix(digest)))
    _check(all(type(name) is str and type(data) is bytes for name, data in files.items()))
    _check(_digest(files['manifest.json']) == digest)
    return files


@contextmanager
def staged_snapshot(storage, digest, limits):
    """Stage one immutable inventory for CPU validation by the private binder."""
    files = _snapshot_files(storage, digest)
    _check(len(files) <= limits.max_references + 3)
    _check(sum(map(len, files.values())) <= limits.max_bundle_bytes)
    with _staged_bundle(files) as root:
        yield root, {name: _digest(data) for name, data in files.items()}


def select_snapshot(storage, digest, *, image=None):
    """Return a pinned, independently validated copy of a complete input snapshot."""
    try:
        _check(os.name != 'nt' or image is not None)
        files = _snapshot_files(storage, digest)
        manifest = files['manifest.json']
        verified = _validate(files) if image is None else _docker(files, image)
        _check(verified == {name: _digest(data) for name, data in files.items()})
        del files['manifest.json']
        return Snapshot(digest, manifest, MappingProxyType(files))
    except Exception:
        raise ValueError('Private snapshot unavailable or invalid') from None


def _unique_fields(pairs):
    result = dict(pairs)
    _check(len(result) == len(pairs))
    return result


def _output_name(name):
    # Restrict simulated keys to portable ASCII, excluding DOS short-name aliases.
    _check(type(name) is str and len(name) <= 1024)
    parts = name.split('/')
    for part in parts:
        _check(re.fullmatch(r'[A-Za-z0-9_.-]{1,255}', part))
        _component(part)
    return parts


def _job_files(store, prefix, job_id, pin):
    objects = store.inventory(prefix)
    raw = store.read(prefix + 'inventory.json')
    _check(type(raw) is bytes and len(raw) <= 4 * 1024 * 1024
           and _digest(raw) == pin and objects.get('inventory.json') == raw)
    inventory = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_fields)
    _check(type(inventory) is dict and set(inventory) == {'version', 'job_id', 'files'}
           and type(inventory['version']) is int and inventory['version'] == 1
           and inventory['job_id'] == job_id)
    files = inventory['files']
    _check(type(files) is dict and files and set(objects) == set(files) | {'inventory.json'})
    seen = {'inventory.json': ('inventory.json', False)}
    payloads = {}
    for name, record in files.items():
        parts = _output_name(name)
        # Reject case aliases even in intermediate directories, and file/dir conflicts.
        for i in range(1, len(parts) + 1):
            path = '/'.join(parts[:i])
            entry = (path, i < len(parts))
            prior = seen.setdefault(path.lower(), entry)
            _check(prior == entry and path.lower() != 'inventory.json')
        _check(type(record) is dict and set(record) == {'size', 'sha256'}
               and type(record['size']) is int and record['size'] >= 0)
        data = store.read(prefix + name)
        _check(type(data) is bytes and data == objects[name]
               and len(data) == record['size'] and _digest(data) == record['sha256'])
        payloads[name] = data
    return objects, payloads


def _destination_parent(destination, stack):
    _check(destination.is_absolute() and destination.parent != destination
           and '..' not in destination.parts)
    _component(destination.name)
    if os.name == 'nt':
        _host_path(str(destination))
    fd = None
    chain = []
    for path in reversed(destination.parents):
        info = path.lstat()
        _safe(info, True)
        if os.name != 'nt':
            fd = os.open(path if fd is None else path.name,
                         os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            stack.callback(os.close, fd)
            _check(_identity(os.fstat(fd)) == _identity(info))
        chain.append((path, _identity(info)))
    # Keep Linux staging and publication relative to the pinned parent even if
    # an ancestor is renamed. Unsupported platforms fail closed.
    parent = destination.parent if fd is None else Path('/proc/self/fd') / str(fd)
    return parent, chain


def _publish_job(stage, target):
    if os.name == 'nt':
        # Windows rename fails when the target already exists.
        os.rename(stage, target)
        return
    import ctypes
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                       ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    # AT_FDCWD, RENAME_NOREPLACE. Never fall back to replacing an empty directory.
    if rename(-100, os.fsencode(stage), -100, os.fsencode(target), 1):
        raise OSError(ctypes.get_errno(), 'Private publication failed')


def _stage_job(stage, payloads):
    directories = {stage: _identity(stage.lstat())}
    written = {}
    for name, data in payloads.items():
        path = stage / name
        for folder in reversed(path.parents):
            if folder != stage and stage not in folder.parents:
                continue
            if folder not in directories:
                folder.mkdir(mode=0o700)
                info = folder.lstat()
                _safe(info, True)
                directories[folder] = _identity(info)
            current = folder.lstat()
            _safe(current, True)
            _check(_identity(current) == directories[folder])
        with path.open('xb') as stream:
            _check(stream.write(data) == len(data))
            stream.flush()
            info = os.fstat(stream.fileno())
            _safe(info, False)
            written[path] = (_identity(info), data)
    return directories, written


def _verify_stage(stage, directories, written):
    pending = [stage]
    found = set()
    while pending:
        folder = pending.pop()
        info = folder.lstat()
        _safe(info, True)
        _check(_identity(info) == directories[folder])
        for path in folder.iterdir():
            found.add(path)
            if path in directories:
                pending.append(path)
                continue
            identity, data = written[path]
            before = path.lstat()
            _safe(before, False)
            _check(_identity(before) == identity and before.st_size == len(data))
            with path.open('rb') as stream:
                _check(_identity(os.fstat(stream.fileno())) == identity
                       and hashlib.file_digest(stream, 'sha256').hexdigest() == _digest(data))
            _check(_stamp(path.lstat()) == _stamp(before))
    _check(found == (set(directories) - {stage}) | set(written))


@dataclass(frozen=True)
class CleanupPreview:
    """Private owner-only listing. Each object is (key, version, size, sha256)."""

    store_id: str
    job_id: str
    inventory_sha256: str
    objects: tuple

    @property
    def confirmation(self):
        selection = ['delete-private-output-job-v1', self.store_id, self.job_id,
                     self.inventory_sha256, self.objects]
        return _digest(json.dumps(selection, separators=(',', ':')).encode('utf-8'))


def cleanup_job(storage, job_id, inventory_sha256, *, confirm=None):
    """Preview one output job, or remove it with the exact preview.confirmation.

    Use the same trusted inventory digest as retrieval. Keep the returned listing
    private. Success with confirmation returns the listing of removed objects.
    Inputs are never eligible because no authoritative reference index exists.
    Public receipts live outside jobs/ and are never selected.
    """
    try:
        _check(type(job_id) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}', job_id))
        _component(job_id)
        _check(type(inventory_sha256) is str and re.fullmatch(r'[0-9a-f]{64}', inventory_sha256))
        store = storage.outputs
        _check(store is not storage.inputs)
        prefix = 'jobs/' + job_id + '/'
        with store._lock:
            listing = store._job_inventory(prefix)
            objects, _ = _job_files(store, prefix, job_id, inventory_sha256)
            _check(listing and listing == store._job_inventory(prefix))
            _check({key[len(prefix):]: (size, digest) for key, _, size, digest in listing}
                   == {name: (len(data), _digest(data)) for name, data in objects.items()})
            preview = CleanupPreview(store._store_id, job_id, inventory_sha256, listing)
        if confirm is not None:
            _check(type(confirm) is str and confirm == preview.confirmation)
            _check(storage.outputs is store and storage.inputs is not store)
            store._remove_job_if_unchanged(preview)
        return preview
    except Exception:
        raise ValueError('Private job cleanup failed') from None


def retrieve_job(storage, job_id, inventory_sha256, destination):
    """Retrieve one simulated job into a fresh absolute path in an owner-only parent.

    Supply a trusted digest independently of the output store. Under jobs/<id>/,
    inventory.json is UTF-8 JSON with version 1, job_id and a nonempty files map
    from relative slash paths to {size, sha256}. Only payloads are published.
    The parent must already exist on Windows or Linux with /proc and renameat2.
    """
    try:
        _check(type(job_id) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}', job_id))
        _component(job_id)
        _check(type(inventory_sha256) is str and re.fullmatch(r'[0-9a-f]{64}', inventory_sha256))
        store = storage.outputs
        _check(store is not storage.inputs)
        prefix = 'jobs/' + job_id + '/'
        destination = Path(destination)
        with ExitStack() as stack:
            parent, chain = _destination_parent(destination, stack)
            target = parent / destination.name
            _check(not os.path.lexists(target))
            with store._lock:
                objects, payloads = _job_files(store, prefix, job_id, inventory_sha256)
                with tempfile.TemporaryDirectory(dir=parent, prefix='private-job-') as temp:
                    stage = Path(temp) / 'result'
                    stage.mkdir(mode=0o700)
                    directories, written = _stage_job(stage, payloads)
                    _check(store.inventory(prefix) == objects)
                    _verify_stage(stage, directories, written)
                    for path, identity in chain:
                        info = path.lstat()
                        _safe(info, True)
                        _check(_identity(info) == identity)
                    _publish_job(stage, target)
        return destination
    except Exception:
        raise ValueError('Private job retrieval failed') from None


def simulate_upload(directory):
    storage = PrivateStorage()
    pin = upload_bundle(directory, storage)
    _check(select_snapshot(storage, pin).manifest_sha256 == pin)
    _check(upload_bundle(directory, storage) == pin)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['simulate-upload']:
            simulate_upload('/bundle')
            print('Simulated upload, selection and repeat passed. No remote upload or render.')
        else:
            _check(sys.argv[1:] in (['--validate-stdin'], ['--validate-stdin', '--local-scenes']))
            print(json.dumps(_worker(sys.stdin.buffer, local_scenes='--local-scenes' in sys.argv)))
    except Exception:
        raise SystemExit('Private input validation failed') from None
