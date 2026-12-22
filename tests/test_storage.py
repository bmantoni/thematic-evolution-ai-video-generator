"""Offline checks for the Modal storage commands."""
import io
from contextlib import redirect_stdout
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from tools import storage as s


def entry(path, size=12, kind='FILE'):
    return SimpleNamespace(path=path, size=size, type=SimpleNamespace(name=kind), mtime=100)


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.key = 'a' * 32
        self.old = 'issue-39-1234'
        self.inputs = s.cloud.INPUTS
        self.outputs = s.cloud.job.OUTPUTS
        self.files = {
            self.inputs: [entry(self.key + '/references/a.jpg'), entry('shared.json')],
            self.outputs: [entry('/' + self.key + '/complete.json'), entry(self.key + '/frames.zip'),
                           entry('ab' * 16 + '/resume.json'), entry(self.old + '/preview.mp4'),
                           entry(self.old + '/manifest.json'), entry('shared/other'),
                           entry(self.key + '-backup/data')],
        }
        self.removed = []
        self.modal = MagicMock()
        self.modal.exception.NotFoundError = FileNotFoundError
        self.modal.Sandbox.list.return_value = []
        self.modal.Volume.from_name.side_effect = self.volume
        self.out = self.enterContext(redirect_stdout(io.StringIO()))
        self.terminal = self.enterContext(patch('sys.stdin.isatty', return_value=True))
        self.answer = self.enterContext(patch('builtins.input', return_value='delete ' + self.key[:12]))

    def volume(self, name, *, version, environment_name, create_if_missing):
        self.assertEqual((version, environment_name, create_if_missing), (2, 'visualizer-dev', False))
        store = MagicMock()
        store.iterdir.side_effect = lambda path, recursive: iter(self.files[name])

        def remove(path, *, recursive):
            self.assertTrue(recursive)
            self.removed.append((name, path))
            self.files[name] = [e for e in self.files[name] if not e.path.lstrip('/').startswith(path[1:] + '/')]
        store.remove_file.side_effect = remove
        return store

    def test_storage_groups_nested_files_and_ignores_other_paths(self):
        items = s.inventory(self.modal)
        self.assertEqual(set(items), {self.key, 'ab' * 16, self.old})
        s.summary(items)
        self.assertIn('72 bytes total', self.out.getvalue())
        self.assertIn('unfinished or unknown', self.out.getvalue())
        self.assertEqual(self.removed, [])

    def test_only_selected_input_and_output(self):
        s.cleanup(self.modal, 'aaaa')
        self.assertEqual(self.removed, [(v, '/' + self.key) for v in (self.inputs, self.outputs)])
        self.assertEqual(set(s.inventory(self.modal)), {'ab' * 16, self.old})
        self.assertIn('36 bytes removed', self.out.getvalue())

    def test_preview_only_and_noninteractive(self):
        s.cleanup(self.modal, self.key, dry_run=True)
        self.terminal.return_value = False
        s.cleanup(self.modal, self.key)
        self.assertIn(self.inputs + ':/' + self.key + '/', self.out.getvalue())
        self.assertIn('2 files, 24 bytes', self.out.getvalue())
        self.answer.assert_not_called()
        self.assertEqual(self.removed, [])

    def test_no_implicit_confirmation(self):
        for reply in ('', 'yes', 'delete ' + self.old):
            self.answer.return_value = reply
            s.cleanup(self.modal, self.key)
        self.assertEqual(self.removed, [])

    def test_ambiguous_and_unknown(self):
        for selector in ('a', '', '..', 'shared', self.key + '-backup'):
            with self.assertRaises(ValueError):
                s.cleanup(self.modal, selector)
        self.answer.assert_not_called()
        self.assertEqual(self.removed, [])

    def test_old_preview_only_touches_its_output(self):
        self.answer.return_value = 'delete ' + self.old
        s.cleanup(self.modal, self.old)
        self.assertEqual(self.removed, [(self.outputs, '/' + self.old)])

    def test_change_cancels_before_first_delete(self):
        def changed(prompt):
            self.files[self.outputs].append(entry(self.key + '/new'))
            return 'delete ' + self.key[:12]
        self.answer.side_effect = changed
        with self.assertRaisesRegex(ValueError, 'changed'):
            s.cleanup(self.modal, self.key)
        self.assertEqual(self.removed, [])

    def test_active_worker_blocks_cleanup(self):
        self.modal.Sandbox.list.return_value = [object()]
        with self.assertRaisesRegex(ValueError, 'active'):
            s.cleanup(self.modal, self.key)
        self.assertEqual(self.removed, [])

    def test_failed_delete_cannot_report_success(self):
        self.modal.Volume.from_name.side_effect = None
        store = self.modal.Volume.from_name.return_value
        store.iterdir.return_value = [entry(self.key + '/complete.json')]
        with self.assertRaisesRegex(ValueError, 'still visible'):
            s.cleanup(self.modal, self.key)
        self.assertNotIn('Cleaned', self.out.getvalue())
