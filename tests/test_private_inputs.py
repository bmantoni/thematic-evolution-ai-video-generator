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


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.dest = self.parent / 'download'
        self.storage = inputs.PrivateStorage()
        self.store = self.storage.outputs
        self.prefix = 'jobs/demo/'
        self.storage.inputs.create('snapshots/shared/source', b'private')
        self.store.create('jobs/demo2/video.mp4', b'other')
        self.store.create('receipts/demo.json', b'public')
        self.original = self.parent / 'original'
        self.original.write_bytes(b'original')
        self.receipt = self.parent / 'receipt.json'
        self.receipt.write_bytes(b'receipt')
        self.files = {'video.mp4': b'video', 'frames/one.png': b'frame'}
        self.prepare(self.files)

    def tearDown(self):
        self.assertEqual(self.original.read_bytes(), b'original')
        self.assertEqual(self.receipt.read_bytes(), b'receipt')
        self.assertEqual(self.storage.inputs.inventory(''), {'snapshots/shared/source': b'private'})
        self.assertEqual(self.store.read('jobs/demo2/video.mp4'), b'other')
        self.assertEqual(self.store.read('receipts/demo.json'), b'public')

    def prepare(self, files, job='demo'):
        for key in list(self.store._objects):
            if key.startswith(self.prefix):
                del self.store._objects[key]
        self.records = {}
        for name, data in files.items():
            self.store.create(self.prefix + name, data)
            self.records[name] = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        self.inventory = {'version': 1, 'job_id': job, 'files': self.records}
        self.pin_inventory()

    def pin_inventory(self, raw=None):
        if raw is None:
            raw = json.dumps(self.inventory).encode()
        key = self.prefix + 'inventory.json'
        self.store._objects.pop(key, None)
        self.assertTrue(self.store.create(key, raw))
        self.pin = hashlib.sha256(raw).hexdigest()

    def reject(self, **kwargs):
        args = dict(job_id='demo', inventory_sha256=self.pin, destination=self.dest)
        args.update(kwargs)
        with self.assertRaisesRegex(ValueError, '^Private job retrieval failed$'):
            inputs.retrieve_job(self.storage, **args)
        self.assertFalse(any(self.parent.glob('private-job-*')))

    def test_storage_failures_do_not_disclose_private_details(self):
        import contextlib
        import traceback

        detail = 'synthetic-sensitive-storage-detail'
        for operation, message in (
                (lambda: inputs.retrieve_job(self.storage, 'demo', self.pin, self.dest),
                 'Private job retrieval failed'),
                (lambda: inputs.cleanup_job(self.storage, 'demo', self.pin),
                 'Private job cleanup failed')):
            with self.subTest(message=message):
                output = io.StringIO()
                with patch.object(self.store, 'read', side_effect=OSError(detail)) as read, \
                        contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    try:
                        operation()
                    except ValueError as error:
                        self.assertEqual(str(error), message)
                        self.assertNotIn(detail, traceback.format_exc())
                    else:
                        self.fail('Storage failure was ignored')
                read.assert_called()
                self.assertEqual(output.getvalue(), '')
                self.assertFalse(self.dest.exists())

    def test_cleanup_preview_and_exact_conditional_removal(self):
        before = self.store.inventory('')
        preview = inputs.cleanup_job(self.storage, 'demo', self.pin)
        self.assertEqual(self.store.inventory(''), before)
        self.assertEqual(preview.store_id, self.store._store_id)
        self.assertEqual(preview.job_id, 'demo')
        self.assertEqual(preview.inventory_sha256, self.pin)
        self.assertEqual(preview.objects, tuple(sorted(
            (key, self.store._versions[key], len(data), hashlib.sha256(data).hexdigest())
            for key, data in before.items() if key.startswith(self.prefix))))
        self.assertEqual(preview, inputs.cleanup_job(self.storage, 'demo', self.pin))
        self.assertRegex(preview.confirmation, r'^[0-9a-f]{64}$')
        for bad in ('', True, self.pin, 'demo', preview.confirmation + '0'):
            with self.assertRaises(ValueError):
                inputs.cleanup_job(self.storage, 'demo', self.pin, confirm=bad)
            self.assertEqual(self.store.inventory(''), before)
        removed = inputs.cleanup_job(self.storage, 'demo', self.pin,
                                     confirm=preview.confirmation)
        self.assertEqual(removed, preview)
        self.assertEqual(self.store.inventory(''), {
            key: data for key, data in before.items() if not key.startswith(self.prefix)})
        with self.assertRaises(ValueError):
            inputs.cleanup_job(self.storage, 'demo', self.pin, confirm=preview.confirmation)
        self.prepare(self.files)
        recreated = self.store.inventory('')
        self.assertEqual(recreated, before)
        with self.assertRaises(ValueError):
            inputs.cleanup_job(self.storage, 'demo', self.pin, confirm=preview.confirmation)
        self.assertEqual(self.store.inventory(''), recreated)

    def test_cleanup_is_bound_to_store_and_exact_selection(self):
        preview = inputs.cleanup_job(self.storage, 'demo', self.pin)
        other = inputs.PrivateStorage()
        for key, data in self.store.inventory('').items():
            other.outputs.create(key, data)
        self.assertEqual(other.outputs._versions, self.store._versions)
        before = other.outputs.inventory('')
        with self.assertRaises(ValueError):
            inputs.cleanup_job(other, 'demo', self.pin, confirm=preview.confirmation)
        self.assertEqual(other.outputs.inventory(''), before)
        raw = json.dumps(dict(self.inventory, job_id='second')).encode()
        for name, data in self.files.items():
            self.store.create('jobs/second/' + name, data)
        self.store.create('jobs/second/inventory.json', raw)
        second_pin = hashlib.sha256(raw).hexdigest()
        inputs.cleanup_job(self.storage, 'second', second_pin)
        before = self.store.inventory('')
        for job, pin in [('second', second_pin), ('demo', second_pin),
                         ('../receipts', self.pin), ('demo/', self.pin),
                         ('../snapshots/shared', self.pin), ('', self.pin)]:
            with self.assertRaises(ValueError):
                inputs.cleanup_job(self.storage, job, pin, confirm=preview.confirmation)
            self.assertEqual(self.store.inventory(''), before)
        with patch.object(self.storage, 'inputs', self.store):
            with self.assertRaises(ValueError):
                inputs.cleanup_job(self.storage, 'demo', self.pin, confirm=preview.confirmation)
        self.assertEqual(self.store.inventory(''), before)

    def test_cleanup_refuses_changed_or_incomplete_inventory(self):
        for change in ('missing', 'extra', 'corrupt', 'new_inventory'):
            with self.subTest(change=change):
                self.prepare(self.files)
                preview = inputs.cleanup_job(self.storage, 'demo', self.pin)
                key = self.prefix + 'video.mp4'
                if change == 'missing':
                    del self.store._objects[key]
                elif change == 'extra':
                    self.store.create(self.prefix + 'extra', b'unlisted')
                elif change == 'corrupt':
                    self.store._objects[key] = b'wrong'
                else:
                    self.prepare({'other.mp4': b'other'})
                before = self.store.inventory('')
                with self.assertRaises(ValueError):
                    inputs.cleanup_job(self.storage, 'demo', self.pin,
                                       confirm=preview.confirmation)
                self.assertEqual(self.store.inventory(''), before)

    def test_cleanup_conditional_remove_rechecks_concurrent_changes(self):
        remove = self.store._remove_job_if_unchanged
        for change in ('added', 'removed', 'changed', 'recreated'):
            with self.subTest(change=change):
                self.prepare(self.files)
                preview = inputs.cleanup_job(self.storage, 'demo', self.pin)
                expected = {}

                def race(selection):
                    key = self.prefix + 'video.mp4'
                    with self.store._lock:
                        if change == 'added':
                            self.store.create(self.prefix + 'late', b'late')
                        elif change == 'removed':
                            del self.store._objects[key]
                        elif change == 'changed':
                            self.store._objects[key] = b'newer'
                        else:
                            data = self.store._objects.pop(key)
                            self.store.create(key, data)
                        expected.update(self.store.inventory(''))
                    remove(selection)

                with patch.object(self.store, '_remove_job_if_unchanged', side_effect=race) as call:
                    with self.assertRaises(ValueError):
                        inputs.cleanup_job(self.storage, 'demo', self.pin,
                                           confirm=preview.confirmation)
                    call.assert_called_once_with(preview)
                self.assertEqual(self.store.inventory(''), expected)

    def test_cleanup_preserves_shared_inputs_and_separate_receipts(self):
        # Both jobs use the same private source. No reference information is
        # available in the output inventory, so cleanup must retain every input.
        shared = self.storage.inputs.inventory('')
        self.store.create('receipts/demo2.json', b'public second')
        preview = inputs.cleanup_job(self.storage, 'demo', self.pin)
        self.store.create('jobs/demo2/later', b'unrelated')
        inputs.cleanup_job(self.storage, 'demo', self.pin, confirm=preview.confirmation)
        self.assertEqual(self.storage.inputs.inventory(''), shared)
        self.assertEqual(self.store.read('jobs/demo2/later'), b'unrelated')
        self.assertEqual(self.store.read('receipts/demo2.json'), b'public second')
        self.assertEqual(self.store.inventory(self.prefix), {})

    def test_only_selected_payloads_and_no_overwrite(self):
        before = self.store.inventory('')
        self.assertEqual(inputs.retrieve_job(self.storage, 'demo', self.pin, self.dest), self.dest)
        self.reject()
        actual = {path.relative_to(self.dest).as_posix(): path.read_bytes()
                  for path in self.dest.rglob('*') if path.is_file()}
        self.assertEqual(actual, self.files)
        self.assertEqual(self.store.inventory(''), before)
        self.reject(destination=self.original)
        self.reject(destination=self.receipt)

    def test_trusted_pin_exact_job_and_strict_inventory(self):
        self.reject(inventory_sha256='0' * 64)
        for job in ('../demo', 'demo/', 'demo2', 'NUL', 'demo:stream'):
            self.reject(job_id=job)
        self.prepare(self.files, job='other')
        self.reject()
        self.prepare({})
        self.reject()
        self.prepare(self.files)
        self.pin_inventory(json.dumps(self.inventory).replace('"version": 1',
                           '"version": 2, "version": 1').encode())
        self.reject()
        for field, value in [('size', 4), ('size', True), ('sha256', '0' * 64)]:
            self.prepare(self.files)
            self.records['video.mp4'][field] = value
            self.pin_inventory()
            self.reject()
        self.assertFalse(self.dest.exists())

    def test_unportable_paths_and_aliases(self):
        for name in ('../original', '/absolute', 'a/../b', 'a//b', './x', 'C:/x',
                     'a\\b', 'x:stream', 'NUL.mp4', 'COM¹.txt', 'aux /x', 'x.',
                     'name ', 'SHORT~1', 'INVENTORY.JSON', 'inventory.json/x',
                     'VIDEO.mp4', 'Frames/two.png', 'video.mp4/child', 'frames'):
            with self.subTest(name=name):
                self.prepare({**self.files, name: b'bad'})
                self.reject()
                self.assertFalse(self.dest.exists())

    def test_incomplete_extra_or_changed_objects(self):
        for name, data in [('frames/one.png', None), ('inventory.json', None),
                           ('video.mp4', b'VIDEO'), ('extra', b'unknown')]:
            self.prepare(self.files)
            if data is None:
                del self.store._objects[self.prefix + name]
            else:
                self.store._objects[self.prefix + name] = data
            self.reject()
        self.assertFalse(self.dest.exists())

    def test_interrupted_read_and_change_after_read(self):
        read = self.store.read
        def interrupted(key):
            if key.endswith('one.png'):
                raise OSError('sensitive diagnostic')
            return read(key)
        with patch.object(self.store, 'read', side_effect=interrupted):
            self.reject()
        def changed(key):
            data = read(key)
            if key.endswith('one.png'):
                self.store._objects[key] = b'other'
            return data
        with patch.object(self.store, 'read', side_effect=changed):
            self.reject()
        self.assertFalse(self.dest.exists())

    def test_linked_parent_dangling_target_and_existing_empty_directory(self):
        alias = self.parent / 'alias'
        alias.symlink_to(self.parent, target_is_directory=True)
        self.reject(destination=alias / 'download')
        self.dest.symlink_to(self.parent / 'absent')
        self.reject()
        self.assertTrue(self.dest.is_symlink())
        self.dest.unlink()
        self.dest.mkdir()
        self.reject()
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_target_created_at_publication_is_preserved(self):
        publish = inputs._publish_job
        identities = []
        def race(stage, target):
            self.dest.mkdir()
            identities.append(self.dest.stat().st_ino)
            publish(stage, target)
        with patch.object(inputs, '_publish_job', side_effect=race):
            self.reject()
        self.assertEqual(identities, [self.dest.stat().st_ino])
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_staged_corruption_and_link_substitution(self):
        write = inputs._stage_job
        for kind in ('changed', 'link', 'extra'):
            def corrupt(stage, files):
                result = write(stage, files)
                path = stage / 'video.mp4'
                if kind == 'changed':
                    path.write_bytes(b'VIDEO')
                elif kind == 'link':
                    path.unlink()
                    path.symlink_to(self.original)
                else:
                    (stage / 'extra').write_bytes(b'extra')
                return result
            with patch.object(inputs, '_stage_job', side_effect=corrupt):
                self.reject()
            self.assertFalse(self.dest.exists())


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

    def test_simulated_upload_checks_manifest_before_success(self):
        inputs.simulate_upload(self.root)
        (self.root / 'start.png').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            inputs.simulate_upload(self.root)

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

    def test_validator_failure_is_sanitized_before_publication(self):
        import contextlib
        import traceback

        storage = inputs.PrivateStorage()
        detail = 'synthetic-sensitive-validator-detail'
        output = io.StringIO()

        def fail(command, **kwargs):
            self.assertEqual(command[-1], '--validate-stdin')
            self.assertIs(kwargs['stderr'], subprocess.DEVNULL)
            self.assertIs(kwargs['stdout'], subprocess.PIPE)
            self.assertNotIn(str(self.root), ' '.join(command))
            raise subprocess.CalledProcessError(1, command, output=detail.encode(),
                                                stderr=detail.encode())

        with patch.object(subprocess, 'run', side_effect=fail) as run, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                inputs.upload_bundle(self.root, storage, image=detail)
            except ValueError as error:
                self.assertEqual(str(error), 'Private input capture or validation failed')
                report = traceback.format_exc()
                self.assertNotIn(detail, report)
                self.assertNotIn(str(self.root), report)
            else:
                self.fail('Validator failure was ignored')
        run.assert_called_once()
        self.assertEqual(output.getvalue(), '')
        self.assertEqual(storage.inputs.inventory(''), {})
        self.assertEqual(storage.outputs.inventory(''), {})

    def test_mismatched_validator_response_fails_closed(self):
        hashes = dict(self.manifest['sha256'], **{'manifest.json': '0' * 64})
        with patch.object(subprocess, 'run', return_value=SimpleNamespace(stdout=json.dumps(hashes))):
            with self.assertRaises(ValueError):
                inputs.capture_bundle(self.root, image='local-validator')
        with patch.object(subprocess, 'run') as run:
            with self.assertRaises(ValueError):
                inputs.capture_bundle(self.root, image='--privileged')
            run.assert_not_called()
