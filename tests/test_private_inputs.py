from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from tools import private_inputs as inputs


class CaptureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.root = self.parent / 'private'
        self.root.mkdir()
        (self.root / 'refs').mkdir()
        data = io.BytesIO()
        Image.new('RGB', (64, 32), 'blue').save(data, 'PNG')
        board = {'duration': 1, 'start_image': 'start.png',
                 'timeline': [{'seconds': 0, 'reference_image': 'refs/ref.png'}]}
        self.files = {'start.png': data.getvalue(), 'refs/ref.png': data.getvalue(),
                      'board.json': json.dumps(board).encode()}
        for name, content in self.files.items():
            (self.root / name).write_bytes(content)
        self.manifest = {'version': 1, 'storyboard': 'board.json', 'starter': 'start.png',
                         'references': ['refs/ref.png'],
                         'sha256': {name: hashlib.sha256(value).hexdigest()
                                    for name, value in self.files.items()}}
        self.raw = json.dumps(self.manifest, indent=3).encode() + b'\r\n'
        (self.root / 'manifest.json').write_bytes(self.raw)

    def rejected(self, root=None):
        with self.assertRaisesRegex(ValueError, '^Private input capture or validation failed$'):
            inputs.capture_bundle(root or self.root)

    def test_publication_uses_original_digest_and_separate_stores(self):
        storage = inputs.PrivateStorage()
        digest = hashlib.sha256(self.raw).hexdigest()
        prefix = 'snapshots/' + digest + '/'
        storage.outputs.create(prefix + 'manifest.json', b'unrelated')
        writes = []
        create = storage.inputs.create

        def record(key, data):
            if key == prefix + 'manifest.json':
                self.assertEqual(storage.inputs.inventory(prefix), self.files)
            writes.append(key)
            return create(key, data)

        with patch.object(storage.inputs, 'create', side_effect=record):
            self.assertEqual(inputs.upload_bundle(self.root, storage), digest)
            self.assertEqual(writes[-1], prefix + 'manifest.json')
            self.assertEqual(len(writes), len(self.files) + 1)
            self.assertEqual(inputs.upload_bundle(self.root, storage), digest)
            self.assertEqual(len(writes), len(self.files) + 1)
        selected = inputs.select_snapshot(storage, digest)
        self.assertEqual(selected.manifest, self.raw)
        self.assertEqual(selected.payloads, self.files)
        self.assertEqual(storage.outputs.inventory(''), {prefix + 'manifest.json': b'unrelated'})
        with self.assertRaises(TypeError):
            selected.payloads['board.json'] = b'changed'

    def test_interruption_at_every_write_and_safe_resume(self):
        digest = hashlib.sha256(self.raw).hexdigest()
        prefix = 'snapshots/' + digest + '/'
        count = len(self.files) + 1
        for index in range(count):
            for after in (False, True):
                with self.subTest(index=index, after=after):
                    storage = inputs.PrivateStorage()
                    create = storage.inputs.create
                    calls = []

                    def interrupt(key, data):
                        current = len(calls)
                        calls.append(key)
                        if current == index and not after:
                            raise OSError('synthetic interruption')
                        result = create(key, data)
                        if current == index:
                            raise OSError('synthetic lost acknowledgement')
                        return result

                    with patch.object(storage.inputs, 'create', side_effect=interrupt):
                        with self.assertRaisesRegex(ValueError, '^Private snapshot publication failed$'):
                            inputs.upload_bundle(self.root, storage)
                    self.assertEqual(len(calls), index + 1)
                    partial = storage.inputs.inventory(prefix)
                    if index == count - 1 and after:
                        self.assertEqual(inputs.select_snapshot(storage, digest).payloads, self.files)
                    else:
                        self.assertNotIn('manifest.json', partial)
                        with self.assertRaises(ValueError):
                            inputs.select_snapshot(storage, digest)
                    self.assertEqual(inputs.upload_bundle(self.root, storage), digest)
                    self.assertEqual(inputs.select_snapshot(storage, digest).payloads, self.files)
                    for name, data in partial.items():
                        self.assertEqual(storage.inputs.read(prefix + name), data)

    def test_conflicting_partial_or_committed_objects_are_preserved(self):
        digest = hashlib.sha256(self.raw).hexdigest()
        prefix = 'snapshots/' + digest + '/'
        for existing in ({'board.json': b'other'}, {'extra': b'other'},
                         {'manifest.json': self.raw},
                         {**self.files, 'manifest.json': self.raw + b' '},
                         {**self.files, 'board.json': b'other', 'manifest.json': self.raw},
                         {**self.files, 'extra': b'other', 'manifest.json': self.raw}):
            with self.subTest(case=list(existing)):
                storage = inputs.PrivateStorage()
                for name, data in existing.items():
                    storage.inputs.create(prefix + name, data)
                with self.assertRaises(ValueError):
                    inputs.upload_bundle(self.root, storage)
                with self.assertRaisesRegex(ValueError, '^Private snapshot unavailable or invalid$'):
                    inputs.select_snapshot(storage, digest)
                self.assertEqual(storage.inputs.inventory(prefix), existing)

    def test_damaged_persisted_payload_prevents_manifest_creation(self):
        storage = inputs.PrivateStorage()
        create = storage.inputs.create
        digest = hashlib.sha256(self.raw).hexdigest()
        prefix = 'snapshots/' + digest + '/'

        def damage(key, data):
            return create(key, b'changed' if key.endswith('/board.json') else data)

        with patch.object(storage.inputs, 'create', side_effect=damage):
            with self.assertRaises(ValueError):
                inputs.upload_bundle(self.root, storage)
        self.assertIsNone(storage.inputs.read(prefix + 'manifest.json'))
        with self.assertRaises(ValueError):
            inputs.select_snapshot(storage, digest)

    def test_conditional_creation_conflict_preserves_winner(self):
        digest = hashlib.sha256(self.raw).hexdigest()
        prefix = 'snapshots/' + digest + '/'
        for name in ('board.json', 'manifest.json'):
            with self.subTest(name=name):
                storage = inputs.PrivateStorage()
                create = storage.inputs.create

                def compete(key, data):
                    if key == prefix + name:
                        create(key, b'competing bytes')
                    return create(key, data)

                with patch.object(storage.inputs, 'create', side_effect=compete):
                    with self.assertRaises(ValueError):
                        inputs.upload_bundle(self.root, storage)
                self.assertEqual(storage.inputs.read(prefix + name), b'competing bytes')
                with self.assertRaises(ValueError):
                    inputs.select_snapshot(storage, digest)

    def test_concurrent_identical_uploads_commit_once(self):
        storage = inputs.PrivateStorage()
        digest = hashlib.sha256(self.raw).hexdigest()
        with patch.object(storage.inputs, 'create', wraps=storage.inputs.create) as create:
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: inputs.upload_bundle(self.root, storage), range(2)))
            self.assertEqual(results, [digest, digest])
            self.assertEqual(create.call_count, len(self.files) + 1)
        self.assertEqual(inputs.select_snapshot(storage, digest).manifest, self.raw)

    def test_new_manifest_is_a_distinct_snapshot_and_bad_pins_fail(self):
        storage = inputs.PrivateStorage()
        first = inputs.upload_bundle(self.root, storage)
        (self.root / 'manifest.json').write_bytes(self.raw + b' ')
        second = inputs.upload_bundle(self.root, storage)
        self.assertNotEqual(first, second)
        self.assertEqual(inputs.select_snapshot(storage, first).manifest, self.raw)
        self.assertEqual(inputs.select_snapshot(storage, second).manifest, self.raw + b' ')
        for pin in ('../' + first, first.upper(), '0' * 64, ''):
            with self.assertRaises(ValueError):
                inputs.select_snapshot(storage, pin)

    def test_invalid_capture_and_aliased_stores_cannot_publish(self):
        storage = inputs.PrivateStorage()
        storage.outputs = storage.inputs
        with self.assertRaises(ValueError):
            inputs.upload_bundle(self.root, storage)
        self.assertEqual(storage.inputs.inventory(''), {})
        storage = inputs.PrivateStorage()
        (self.root / 'board.json').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            inputs.upload_bundle(self.root, storage)
        self.assertEqual(storage.inputs.inventory(''), {})

    def test_original_bytes_survive_source_replacement(self):
        snapshot = inputs.capture_bundle(self.root)
        for name in [*self.files, 'manifest.json']:
            (self.root / name).write_bytes(b'changed')
        self.assertEqual(snapshot.manifest, self.raw)
        self.assertEqual(snapshot.manifest_sha256, hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(snapshot.payloads, self.files)
        with self.assertRaises(TypeError):
            snapshot.payloads['start.png'] = b'changed'

    def test_missing_extra_and_mismatch(self):
        extra = self.root / 'extra.png'
        extra.write_bytes(b'extra')
        self.rejected()
        extra.unlink()
        reference = self.root / 'refs/ref.png'
        reference.unlink()
        self.rejected()
        reference.write_bytes(b'changed')
        self.rejected()

    def test_bad_storyboard_with_matching_digest(self):
        data = b'{}'
        (self.root / 'board.json').write_bytes(data)
        self.manifest['sha256']['board.json'] = hashlib.sha256(data).hexdigest()
        (self.root / 'manifest.json').write_text(json.dumps(self.manifest))
        self.rejected()

    def test_host_names_and_ancestors(self):
        self.assertEqual(inputs._host_path(r'C:\Private Inputs\bundle').name, 'bundle')
        for name in ('CON.png', 'com1.txt', 'LPT².png', 'aux .png', 'file.', 'x:y',
                     'NUL', 'a ', '..', 'dir/name', 'x\\y'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                inputs._component(name)
        for path in (r'C:relative', r'\\server\share\bundle', r'C:\bad.\bundle',
                     r'C:\..\bundle', r'\\?\C:\bundle', r'C:\AUX\bundle'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                inputs._host_path(path)
        (self.root / 'CON.png').write_bytes(b'x')
        with patch.object(inputs, '_validate') as validate:
            self.rejected()
            validate.assert_not_called()

    def test_simulated_windows_reparse_and_junction(self):
        original = Path.lstat
        for target in (self.parent, self.root, self.root / 'refs', self.root / 'start.png'):
            def attributes(path):
                info = original(path)
                if path == target:
                    return SimpleNamespace(st_file_attributes=0x400, st_mode=info.st_mode,
                                           st_ino=info.st_ino, st_nlink=info.st_nlink)
                return info
            with self.subTest(target=target.name), patch.object(Path, 'lstat', attributes), \
                    patch.object(inputs, '_validate') as validate:
                self.rejected()
                validate.assert_not_called()

    def test_links_and_unsafe_ancestor(self):
        alias = self.parent / 'alias'
        alias.symlink_to(self.parent, target_is_directory=True)
        self.rejected(alias / self.root.name)
        self.rejected(self.root / '..' / self.root.name)
        target = self.root / 'start.png'
        outside = self.parent / 'other.png'
        os.link(target, outside)
        self.rejected()
        target.unlink()
        target.symlink_to(outside)
        self.rejected()
        target.unlink()
        target.write_bytes(self.files['start.png'])
        (self.root / 'refs').rename(self.parent / 'outside')
        (self.root / 'refs').symlink_to(self.parent / 'outside', target_is_directory=True)
        self.rejected()

    def test_replaced_between_inspection_and_open(self):
        original = os.open
        replacement = self.parent / 'replacement'
        replacement.write_bytes(self.files['start.png'])
        def swap(path, flags, *args, **kwargs):
            if path == 'start.png' and replacement.exists():
                replacement.replace(self.root / path)
            return original(path, flags, *args, **kwargs)
        with patch.object(os, 'open', side_effect=swap):
            self.rejected()
        self.assertFalse(replacement.exists())

    def test_docker_boundary_runs_real_validator_in_process(self):
        def simulate(command, **kwargs):
            self.assertEqual(command[:3], ['docker', 'run', '--rm'])
            self.assertIn('--network=none', command)
            self.assertIn('--read-only', command)
            self.assertIn('--pull=never', command)
            self.assertEqual(command[-4:], ['local-validator', '-B', 'tools/private_inputs.py',
                                            '--validate-stdin'])
            self.assertFalse(any(arg.startswith(('--mount', '--volume', '-v', '--env', '-e'))
                                 for arg in command))
            self.assertNotIn(str(self.root), ' '.join(command))
            self.assertIs(kwargs['stderr'], subprocess.DEVNULL)
            self.assertTrue(kwargs['check'])
            hashes = inputs._worker(io.BytesIO(kwargs['input']))
            return subprocess.CompletedProcess(command, 0, json.dumps(hashes).encode())
        with patch.object(subprocess, 'run', side_effect=simulate) as run:
            snapshot = inputs.capture_bundle(self.root, image='local-validator')
            run.assert_called_once()
        self.assertEqual(snapshot.payloads, self.files)
        self.assertEqual(snapshot.manifest, self.raw)

    def test_mismatched_validator_response_fails_closed(self):
        hashes = dict(self.manifest['sha256'], **{'manifest.json': '0' * 64})
        with patch.object(subprocess, 'run', return_value=SimpleNamespace(stdout=json.dumps(hashes))):
            with self.assertRaises(ValueError):
                inputs.capture_bundle(self.root, image='local-validator')
        with patch.object(subprocess, 'run') as run:
            with self.assertRaises(ValueError):
                inputs.capture_bundle(self.root, image='--privileged')
            run.assert_not_called()
