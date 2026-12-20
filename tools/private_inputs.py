"""Capture private transfer bytes and simulate private snapshot publication offline.

On Windows use a trusted local Linux image with the project as its working
 directory and Python on PATH. Only the captured bytes cross Docker stdin.
"""
from contextlib import ExitStack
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
    return _identity(info), info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _windows_open(path, directory, stack, expected):
    # Keep every ancestor open without FILE_SHARE_DELETE. OPEN_REPARSE_POINT
    # applies to the final component, so acquire the chain from the drive down.
    import ctypes as c
    from ctypes import wintypes as w
    import msvcrt

    class Information(c.Structure):
        _fields_ = [('attributes', w.DWORD), ('created', w.FILETIME),
                    ('accessed', w.FILETIME), ('written', w.FILETIME),
                    ('volume', w.DWORD), ('high', w.DWORD), ('low', w.DWORD),
                    ('links', w.DWORD), ('index_high', w.DWORD), ('index_low', w.DWORD)]

    api = c.WinDLL('kernel32', use_last_error=True)
    create = api.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    handle = create(str(path), 0x80 if directory else 0x80000000,
                    3 if directory else 1, None, 3, 0x02200000, None)
    if handle == w.HANDLE(-1).value:
        raise c.WinError(c.get_last_error())
    close = api.CloseHandle
    close.argtypes = [w.HANDLE]
    try:
        query = api.GetFileInformationByHandle
        query.argtypes = [w.HANDLE, c.POINTER(Information)]
        info = Information()
        _check(query(handle, c.byref(info)))
        _check(not info.attributes & 0x400 and bool(info.attributes & 0x10) == directory)
        _check(directory or info.links == 1)
        _check((info.volume, (info.index_high << 32) | info.index_low) == _identity(expected))
        final = api.GetFinalPathNameByHandleW
        final.argtypes = [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD]
        final.restype = w.DWORD
        buf = c.create_unicode_buffer(32768)
        _check(0 < final(handle, buf, len(buf), 0) < len(buf))
        _check(buf.value.removeprefix('\\\\?\\').lower() == str(path).lower())
        if directory:
            stack.callback(close, handle)
            handle = None
            return None
        fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        handle = None
        stack.callback(os.close, fd)
        return fd
    finally:
        if handle is not None:
            close(handle)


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
                fd = _windows_open(path, is_dir, stack, before)
            else:
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                if is_dir:
                    flags |= os.O_DIRECTORY
                fd = os.open(path if parent is None else path.name, flags, dir_fd=parent)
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


def _validate(files):
    from render_inputs import validate_bundle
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
        result = validate_bundle(root, parent / 'job')
        return {'manifest.json': result.manifest_sha256, **result.hashes}


def _wire(files):
    header = json.dumps([[key, len(value)] for key, value in files.items()]).encode('ascii')
    return b'\n'.join((header, b''.join(files.values())))


def _worker(stream):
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
    return _validate(files)


def _docker(files, image):
    _check(isinstance(image, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/:@-]*', image))
    command = ['docker', 'run', '--rm', '-i', '--pull=never', '--network=none',
               '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
               '--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=96m', '--entrypoint=python',
               image, '-B', 'tools/private_inputs.py', '--validate-stdin']
    result = subprocess.run(command, input=_wire(files), stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, check=True, timeout=180)
    return json.loads(result.stdout)


def capture_bundle(directory, *, image=None):
    """Return verified immutable bytes only. Windows requires a local Linux image."""
    try:
        _check(os.name != 'nt' or image is not None)
        files = _capture(directory)
        verified = _validate(files) if image is None else _docker(files, image)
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

    def create(self, key, data):
        _check(type(data) is bytes)
        with self._lock:
            if key in self._objects:
                return False
            self._objects[key] = data
            return True

    def read(self, key):
        with self._lock:
            return self._objects.get(key)

    def inventory(self, prefix):
        with self._lock:
            return {key[len(prefix):]: data for key, data in self._objects.items()
                    if key.startswith(prefix)}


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


def select_snapshot(storage, digest, *, image=None):
    """Return a pinned, independently validated copy of a complete input snapshot."""
    try:
        _check(storage.inputs is not storage.outputs)
        _check(os.name != 'nt' or image is not None)
        files = storage.inputs.inventory(_snapshot_prefix(digest))
        manifest = files['manifest.json']
        _check(_digest(manifest) == digest)
        verified = _validate(files) if image is None else _docker(files, image)
        _check(verified == {name: _digest(data) for name, data in files.items()})
        del files['manifest.json']
        return Snapshot(digest, manifest, MappingProxyType(files))
    except Exception:
        raise ValueError('Private snapshot unavailable or invalid') from None


if __name__ == '__main__':
    try:
        _check(sys.argv[1:] == ['--validate-stdin'])
        print(json.dumps(_worker(sys.stdin.buffer)))
    except Exception:
        raise SystemExit('Private input validation failed') from None
