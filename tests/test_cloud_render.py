"""Exercise the local command without Modal credentials or a GPU."""
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import zipfile

from tools import cloud_render as cloud
from tests.test_engine_releases import private_candidate
from tools import engine_registry as registry
from tools.private_inputs import Snapshot


class Store:
    def __init__(self):
        self.files = {}
        self.batches = []

    @contextmanager
    def batch_upload(self):
        self.batches.append([])
        yield self

    def put_file(self, source, key):
        self.batches[-1].append(key)
        self.files[key.lstrip('/')] = source.read()

    def read_file(self, key):
        yield self.files[key]


class CloudRender(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.store = Store()
        self.plan = cloud.RenderPlan(64, 32, 4, 24, 2, 12, .5, True)
        self.data = Snapshot('a' * 64, b'{}', {'one.png': b'private payload'})
        self.request = dict(id='test', image='im-private', plan=vars(self.plan), timeout=3600, crf=17)

    def test_default_and_explicit_pin_survive_promotion(self):
        old = private_candidate()
        new = dict(old, image='im-next', engine='b' * 40)
        state = registry.promote(registry.initial(), old)
        with patch.object(registry, 'read', return_value=('original', state)) as read:
            code, pin = cloud.select_engine(False, 'default')
            read.assert_called_once()
        self.assertEqual(pin['release'], registry.digest(old))
        self.assertEqual(pin['inventory'], old['inventory'])
        self.assertEqual(pin['redux'], old['redux'])
        with zipfile.ZipFile(io.BytesIO(code)) as archive:
            self.assertEqual(set(archive.namelist()), set(cloud.RUNNER))
        promoted = registry.promote(state, new)
        with patch.object(registry, 'read', return_value=('later', promoted)):
            self.assertEqual(cloud.select_engine(False, 'default')[1]['image'], 'im-next')
            self.assertEqual(cloud.select_engine(False, pin['release'])[1]['engine'], old['engine'])
        modal = MagicMock()
        box = modal.Sandbox.create.return_value
        box.object_id, box.returncode = 'sandbox', 0
        with (patch.object(cloud, 'verified_mount'), patch.object(cloud, 'upload'),
              patch.object(registry, 'read', side_effect=AssertionError)):
            cloud.launch(modal, {**self.request, **pin}, code, self.data, self.path)
        modal.Image.from_id.assert_called_once_with(old['image'])

    def test_release_bootstrap_loads_image_modules_in_isolation(self):
        image = self.path / 'image'
        image.mkdir()
        (image / 'render_inputs.py').write_text("marker = 'from image'")
        # Execute the actual isolated bootstrap with a probe in place of GPU work.
        program = cloud.bootstrap(cloud.package(cloud.RUNNER), dict(mode='release'))
        program = program.replace("root = '/tmp/visualizer'", f"root = {str(self.path / 'worker')!r}")
        program = program.replace("from deploy.proof.render_job import PROOF",
                                  f"from pathlib import Path; PROOF = Path({str(image)!r})")
        program = program.replace("run({'mode': 'release'}, engine)",
                                  "import render_inputs; print(render_inputs.marker, engine.name)")
        self.assertEqual(subprocess.check_output([sys.executable, '-I', '-c', program],
                                                text=True).strip(), 'from image image')

    def test_legacy_and_missing_releases_stop_before_upload(self):
        for flags in ([], ['--release', 'c' * 64], ['--release', 'bad']):
            with (patch.object(registry, 'read', return_value=('rev', registry.initial())),
                  patch.object(sys, 'argv', ['render', '--bundle', 'test', '--render',
                                             '--seconds', '120', *flags]),
                  patch.object(sys, 'stderr', io.StringIO()), patch.object(cloud, 'prepare') as prepare,
                  patch.object(cloud, 'launch') as launch, self.assertRaises(SystemExit)):
                cloud.main()
            prepare.assert_not_called()
            launch.assert_not_called()

    def test_development_is_explicit_and_offline(self):
        with patch.object(registry, 'read', side_effect=AssertionError):
            code, pin = cloud.select_engine(True, 'default')
        self.assertEqual(pin['mode'], 'dev')
        self.assertEqual(pin['engine'], hashlib.sha256(code).hexdigest())
        self.assertIn('chain_flux.py', zipfile.ZipFile(io.BytesIO(code)).namelist())

    def test_upload_manifest_last_and_readback_before_compute(self):
        cloud.upload(self.store, 'test', self.data)
        self.assertEqual(self.store.batches, [['/test/one.png'], ['/test/manifest.json']])
        with patch.object(self.store, 'read_file', return_value=[b'bad']), self.assertRaises(ValueError):
            cloud.upload(self.store, 'test', self.data)

    def test_only_engine_code_in_command(self):
        code = cloud.package()
        with zipfile.ZipFile(io.BytesIO(code)) as z:
            self.assertEqual(set(z.namelist()), set(cloud.ENGINE))
        self.assertEqual(code, cloud.package())
        program = cloud.bootstrap(code, self.request)
        compile(program, '<worker>', 'exec')
        self.assertNotIn('private payload', program)

    def test_dry_run_requires_no_remote_calls(self):
        dest = self.path / 'output'
        args = ['render', '--dev', '--bundle', 'bundle', '--output', str(dest)]
        with (patch.object(sys, 'argv', args), patch.object(cloud, 'check_tools'),
              patch.object(cloud, 'prepare', return_value=(self.data, self.plan, 17)),
              patch.object(cloud, 'launch') as launch):
            cloud.main()
            launch.assert_not_called()
            self.assertFalse(dest.exists())

    def test_render_requires_explicit_timeout_and_new_output_folder(self):
        base = ['render', '--bundle', 'bundle', '--output', str(self.path), '--render']
        for extra in ([], ['--seconds', '0'], ['--seconds', '3601'], ['--seconds', '3600']):
            with (patch.object(sys, 'argv', base + extra), patch.object(sys, 'stderr', io.StringIO()),
                  patch.object(cloud, 'prepare') as prepare, self.assertRaises(SystemExit)):
                cloud.main()
            prepare.assert_not_called()

    def test_single_bounded_sandbox_on_failure(self):
        modal = MagicMock()
        box = modal.Sandbox.create.return_value
        box.object_id = 'sandbox'
        box.returncode = 1
        box.stderr.read.return_value = 'failed'
        with (patch.object(cloud, 'verified_mount'), patch.object(cloud, 'upload'),
              self.assertRaisesRegex(RuntimeError, 'No retry')):
            cloud.launch(modal, self.request, cloud.package(), self.data, self.path)
        modal.Sandbox.create.assert_called_once()
        opts = modal.Sandbox.create.call_args.kwargs
        self.assertEqual(opts['gpu'], 'L40S')
        self.assertEqual(opts['timeout'], 3600)
        self.assertTrue(opts['block_network'])
        self.assertNotIn('secrets', opts)

    def test_lost_monitor_leaves_existing_sandbox_running(self):
        modal = MagicMock()
        box = modal.Sandbox.create.return_value
        box.object_id = 'existing'
        box.returncode = None
        box.stdout.__iter__.side_effect = ConnectionError
        with (patch.object(cloud, 'verified_mount'), patch.object(cloud, 'upload'),
              self.assertRaises(ConnectionError)):
            cloud.launch(modal, self.request, cloud.package(), self.data, self.path)
        modal.Sandbox.create.assert_called_once()
        self.assertIs(modal.Sandbox.create.call_args.kwargs['app'], modal.App.lookup.return_value)
        box.terminate.assert_not_called()
        self.assertEqual((self.path / 'sandbox.txt').read_text(), 'existing')

    def test_failed_upload_cannot_start_sandbox(self):
        modal = MagicMock()
        with (patch.object(cloud, 'verified_mount'), patch.object(cloud, 'upload', side_effect=ValueError),
              self.assertRaises(ValueError)):
            cloud.launch(modal, self.request, cloud.package(), self.data, self.path)
        modal.Sandbox.create.assert_not_called()

    def stage(self):
        data = io.BytesIO()
        hashes = {}
        with zipfile.ZipFile(data, 'w') as archive:
            for i in range(2):
                name = f'frame_{i:06}.png'
                content = str(i).encode()
                archive.writestr(name, content)
                hashes[name] = hashlib.sha256(content).hexdigest()
        self.store.files['test/frames.zip'] = data.getvalue()
        self.store.files['test/complete.json'] = json.dumps(
            dict(request=self.request, frames=hashes, generation_seconds=3)).encode()

    def test_retrieve_twice_never_starts_gpu_or_overwrites_changed_frame(self):
        self.stage()
        (self.path / 'request.json').write_text(json.dumps(self.request))
        modal = MagicMock()
        with (patch.object(sys, 'argv', ['render', '--retrieve', '--output', str(self.path)]),
              patch.dict(sys.modules, modal=modal), patch.object(cloud, 'check_tools'),
              patch.object(registry, 'read', side_effect=AssertionError),
              patch.object(cloud, 'volume', return_value=self.store), patch.object(cloud, 'finish')):
            cloud.main()
            cloud.main()
            modal.Sandbox.create.assert_not_called()
            changed = self.path / 'frame_000000.png'
            changed.write_bytes(b'changed')
            with self.assertRaises(FileExistsError):
                cloud.main()
            self.assertEqual(changed.read_bytes(), b'changed')

    def test_wrong_job_rejected_before_download(self):
        self.stage()
        with self.assertRaisesRegex(ValueError, 'Different render'):
            cloud.retrieve(self.store, dict(self.request, timeout=1800), self.path)
        self.assertFalse((self.path / 'frames.zip').exists())

    def test_finish_requires_video_verification(self):
        with (patch.object(subprocess, 'run') as local,
              patch.object(cloud, 'verify_video', side_effect=ValueError) as verify,
              self.assertRaises(ValueError)):
            cloud.finish(self.path, self.plan, 17, Path('rife'))
        self.assertIn('--video-name', local.call_args.args[0])
        verify.assert_called_once_with(self.path / 'finished.mp4', self.plan)
