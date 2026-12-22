"""Offline history, worker reattachment and download without provisioning."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from tools import cloud_render as cloud, jobs


class JobTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / 'a custom output'
        self.folder.mkdir()
        self.request = dict(id='a123456789abcdef', mode='release', plan={'generated_frames': 3})
        (self.folder / 'request.json').write_text(json.dumps(self.request))
        (self.folder / 'sandbox.txt').write_text('sb-existing')
        self.enterContext(patch.object(jobs.preferences, 'location', return_value=self.root / 'settings.json'))
        self.enterContext(patch.object(jobs.preferences, 'output_root', return_value=self.root / 'new-root'))
        self.sleep = self.enterContext(patch.object(jobs.time, 'sleep'))
        self.modal = MagicMock()
        self.modal.exception.NotFoundError = LookupError
        self.worker = self.modal.Sandbox.from_id.return_value
        self.worker.poll.return_value = None
        self.store = self.modal.Volume.from_name.return_value
        self.store.read_file.side_effect = FileNotFoundError
        self.store.listdir.return_value = [PathEntry('a123456789abcdef/frame_000000.png'), PathEntry('notes')]
        self.enterContext(patch.dict(sys.modules, modal=self.modal))
        self.enterContext(patch.object(cloud, 'launch', side_effect=AssertionError))
        self.enterContext(patch.object(cloud, 'upload', side_effect=AssertionError))
        self.enterContext(patch.object(cloud, 'select_engine', side_effect=AssertionError))

    def tearDown(self):
        self.modal.Sandbox.create.assert_not_called()
        self.worker.terminate.assert_not_called()
        self.store.batch_upload.assert_not_called()

    def cli(self, command, *args):
        with (patch.object(sys, 'argv', [command, *map(str, args)]),
              redirect_stdout(io.StringIO()) as output):
            jobs.main(command)
        return output.getvalue()

    def test_custom_output_survives_root_change_and_offline_restart(self):
        jobs.remember(self.folder, self.request['id'], 'my bundle')
        (self.folder / 'finished.mp4').touch()
        self.assertIn('my bundle', self.cli('jobs'))
        self.assertIn('finished.mp4', self.cli('status', 'a123'))
        self.assertIn('finished.mp4', self.cli('watch', self.folder))
        self.modal.Volume.from_name.assert_not_called()
        self.modal.Sandbox.from_id.assert_not_called()

    def test_legacy_root_bad_receipt_and_ambiguous_prefix(self):
        other = self.root / 'other'
        other.mkdir()
        receipt = other / 'request.json'
        receipt.write_text('{')
        with redirect_stderr(io.StringIO()):
            self.assertIn('a123456789ab', self.cli('jobs', '--root', self.root))
        receipt.write_text(json.dumps(dict(self.request, id='a12345600000')))
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            jobs.resolve('a123', self.root)
        self.assertEqual(jobs.resolve('a1234567', self.root)[0], self.folder)

    def test_status_once_and_watch_reattach_with_delayed_completion(self):
        self.assertIn('1/3', self.cli('status', self.folder))
        self.sleep.assert_not_called()
        self.worker.poll.side_effect = [None, 0]
        self.store.listdir.side_effect = [LookupError, []]
        data = json.dumps(dict(request=self.request)).encode()
        self.store.read_file.side_effect = [FileNotFoundError, FileNotFoundError, [data]]
        output = self.cli('watch', self.folder)
        self.assertIn('0/3', output)
        self.assertIn('Ready to download', output)
        self.modal.Sandbox.from_id.assert_called_with('sb-existing')
        self.assertEqual(self.sleep.call_count, 2)

    def test_worker_missing_or_failed_never_relaunches(self):
        self.worker.poll.return_value = 137
        self.assertIn('137', self.cli('watch', self.folder))
        (self.folder / 'sandbox.txt').unlink()
        self.assertIn('No worker ID', self.cli('status', self.folder))
        self.store.read_file.side_effect = None
        self.store.read_file.return_value = [json.dumps(dict(request=self.request)).encode()]
        self.assertIn('Ready to download', self.cli('watch', self.folder))

    def test_disconnect_or_wrong_completion_stops(self):
        for failure in (ConnectionError, [b'{"request":{}}']):
            self.store.read_file.side_effect = [failure]
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.cli('watch', self.folder)
        self.sleep.assert_not_called()

    def test_ctrl_c_stops_watch_only(self):
        self.sleep.side_effect = KeyboardInterrupt
        with self.assertRaises(SystemExit) as error:
            self.cli('watch', self.folder)
        self.assertEqual(error.exception.code, 130)

    def test_local_jobs_need_no_modal(self):
        (self.folder / 'request.json').write_text(json.dumps(dict(self.request, mode='local')))
        self.assertIn('Local video incomplete', self.cli('status', self.folder))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.cli('download', self.folder)
        self.modal.Volume.from_name.assert_not_called()

    def test_launcher_lists_legacy_receipts_offline(self):
        import os
        result = subprocess.run([sys.executable, str(cloud.ROOT / 'visualizer'), 'jobs', '--root', str(self.root)],
                                cwd=self.root, text=True, capture_output=True, check=True,
                                env={**os.environ, 'XDG_CONFIG_HOME': str(self.root), 'APPDATA': str(self.root)})
        self.assertIn('a123456789ab', result.stdout)


class PathEntry:
    def __init__(self, path):
        self.path = path
