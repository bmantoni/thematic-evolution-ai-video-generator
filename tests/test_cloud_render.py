"""Exercise the local command without Modal credentials or a GPU."""
from contextlib import contextmanager
import hashlib
import io
import importlib.util
import shutil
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
        self.enterContext(patch.object(cloud.preferences, 'location', return_value=self.path / 'prefs.json'))
        self.enterContext(patch.object(sys, 'stdin', io.StringIO()))
        self.store = Store()
        self.plan = cloud.RenderPlan(64, 32, 4, 24, 2, 12, .5, True)
        self.data = Snapshot('a' * 64, b'{}', {'one.png': b'private payload'})
        self.request = dict(id='test', image='im-private', plan=vars(self.plan), timeout=3600, crf=17)

    def test_interactive_modal_requires_confirmation_and_time_limit(self):
        dest = self.path / 'output'
        args = ['render', '--dev', '--bundle', 'bundle', '--output', str(dest)]
        with (patch.object(sys, 'argv', args), patch.object(cloud, 'check_tools'),
              patch.object(cloud, 'prepare', return_value=(self.data, self.plan, 17, None, {'duration': 0.5})),
              patch.dict(sys.modules, modal=MagicMock()),
              patch.object(sys.stdin, 'isatty', return_value=True) as tty,
              patch('builtins.input', return_value='') as prompt,
              patch.object(cloud, 'launch') as launch,
              patch.object(cloud, 'retrieve', return_value={}), patch.object(cloud, 'finish_job') as finish):
            cloud.main()
            prompt.assert_not_called()
            cloud.preferences.location().write_text('{"target":"local","seconds":80}')
            args.extend(['--modal-max-render-time', '90', '--check'])
            cloud.main()
            args.pop()
            tty.return_value = False
            cloud.main()
            prompt.assert_not_called()
            tty.return_value = True
            cloud.main()
            self.assertIn('paid', prompt.call_args.args[0])
            self.assertFalse(dest.exists())
            launch.assert_not_called()
            prompt.return_value = 'yes'
            cloud.main()
            launch.assert_called_once()
            request = launch.call_args.args[1]
            self.assertEqual(request['timeout'], 90)
            self.assertEqual(request['plan']['duration_seconds'], self.plan.duration_seconds)
            self.assertEqual(cloud.preferences.load()['seconds'], 80)
            finish.assert_called_once()

    def test_saved_local_default_with_interactive_confirmation(self):
        root = self.path / 'jobs'
        cloud.preferences.location().write_text(json.dumps(dict(target='local', seconds=120,
                                                                 output_root=str(root))))
        def generate(data, path, dry_run, total=None):
            if not dry_run:
                self.assertTrue((path / 'request.json').exists())
        with (patch.object(sys, 'argv', ['render', '--bundle', 'bundle']),
              patch.object(cloud, 'check_tools'), patch.object(cloud, 'select_engine', side_effect=AssertionError),
              patch.object(cloud, 'prepare', return_value=(self.data, self.plan, 17, None, {'duration': 0.5})),
              patch.object(sys.stdin, 'isatty', return_value=True), patch('builtins.input', return_value='y'),
              patch.object(cloud, 'local_generation', side_effect=generate) as local,
              patch.object(cloud, 'finish_job') as finish):
            cloud.main()
            self.assertEqual([c.kwargs['dry_run'] for c in local.call_args_list], [True, False])
            self.assertEqual(finish.call_args.args[0].parent, root)
            self.assertIsNone(finish.call_args.args[1]['timeout'])

    def test_setup_saves_only_defaults_and_validates_limit(self):
        prefs = cloud.preferences
        with (patch.object(sys, 'argv', ['setup', '--target', 'local', '--output-root', str(self.path),
                                        '--modal-max-render-time', '600']),
              patch.object(prefs.shutil, 'which', return_value='tool')):
            prefs.main()
        with patch.object(sys, 'argv', ['setup', '--seconds', '8401']), self.assertRaises(SystemExit):
            prefs.main()
        self.assertEqual(prefs.load(), dict(target='local', output_root=str(self.path), seconds=600))
        prefs.location().write_text('{"seconds":-50}')
        with self.assertRaises(ValueError):
            prefs.load()

    def test_default_and_explicit_pin_survive_promotion(self):
        old = private_candidate()
        new = dict(old, image='im-next', engine='b' * 40)
        state = registry.promote(registry.initial(), old)
        with patch.object(cloud, 'read_registry', return_value=('original', state)) as read:
            code, pin = cloud.select_engine(False, 'default')
            read.assert_called_once()
        self.assertEqual(pin['release'], registry.digest(old))
        self.assertEqual(pin['inventory'], old['inventory'])
        self.assertEqual(pin['redux'], old['redux'])
        with zipfile.ZipFile(io.BytesIO(code)) as archive:
            self.assertEqual(set(archive.namelist()), set(cloud.RUNNER))
        promoted = registry.promote(state, new)
        with patch.object(cloud, 'read_registry', return_value=('later', promoted)):
            self.assertEqual(cloud.select_engine(False, 'default')[1]['image'], 'im-next')
            self.assertEqual(cloud.select_engine(False, pin['release'])[1]['engine'], old['engine'])
        modal = MagicMock()
        box = modal.Sandbox.create.return_value
        box.object_id, box.returncode = 'sandbox', 0
        with (patch.object(cloud, 'verified_mount'), patch.object(cloud, 'upload'),
              patch.object(cloud, 'read_registry', side_effect=AssertionError)):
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
            with (patch.object(cloud, 'read_registry', return_value=('rev', registry.initial())),
                  patch.object(sys, 'argv', ['render', '--bundle', 'test', '--render',
                                             '--seconds', '120', *flags]),
                  patch.object(sys, 'stderr', io.StringIO()), patch.object(cloud, 'prepare') as prepare,
                  patch.object(cloud, 'launch') as launch, self.assertRaises(SystemExit)):
                cloud.main()
            prepare.assert_not_called()
            launch.assert_not_called()

    def test_development_is_explicit_and_offline(self):
        with patch.object(cloud, 'read_registry', side_effect=AssertionError):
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

    def test_full_hd_requires_capable_engine(self):
        key = json.loads((cloud.ROOT / 'engine-versions.json').read_bytes())['v1.3.0']
        plan = cloud.RenderPlan(1920, 1080, 4, 24, 240, 1440, 60, True)
        with self.assertRaisesRegex(ValueError, 'v1.3.0'):
            cloud.check_release_limits(dict(mode='release', release=key), plan)
        cloud.check_release_limits(dict(mode='dev'), plan)

    def test_dry_run_requires_no_remote_calls(self):
        dest = self.path / 'output'
        args = ['render', '--dev', '--bundle', 'bundle', '--output', str(dest)]
        with (patch.object(sys, 'argv', args), patch.object(cloud, 'check_tools'),
              patch.object(cloud, 'prepare', return_value=(self.data, self.plan, 17, None, {'duration': 0.5})),
              patch.object(cloud, 'launch') as launch):
            cloud.main()
            launch.assert_not_called()
            self.assertFalse(dest.exists())

    def test_render_requires_explicit_timeout_and_new_output_folder(self):
        base = ['render', '--bundle', 'bundle', '--output', str(self.path), '--render']
        for extra in ([], ['--seconds', '0'], ['--seconds', '8401'], ['--seconds', '3600']):
            with (patch.object(sys, 'argv', base + extra), patch.object(sys, 'stderr', io.StringIO()),
                  patch.object(cloud, 'prepare') as prepare, self.assertRaises(SystemExit)):
                cloud.main()
            prepare.assert_not_called()

    def test_single_bounded_sandbox_on_failure(self):
        modal = MagicMock()
        box = modal.Sandbox.create.return_value
        box.object_id = 'sandbox'
        box.returncode = 1
        box.stdout = ['Started frame 2/2 at 10.0s\n']
        output = io.StringIO()
        self.enterContext(patch.object(sys, 'stdout', output))
        box.stderr.read.return_value = 'failed'
        with (patch.object(cloud, 'verified_mount'), patch.object(cloud, 'upload'),
              self.assertRaisesRegex(RuntimeError, 'No retry')):
            cloud.launch(modal, self.request, cloud.package(), self.data, self.path)
        modal.Sandbox.create.assert_called_once()
        self.assertIn('1/2 (50%)', output.getvalue())
        self.assertNotIn('100%', output.getvalue())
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

    def test_local_never_resolves_or_uploads(self):
        for run in (False, True):
            dest = self.path / f'output-{run}'
            args = ['render', '--local', '--bundle', 'bundle', '--output', str(dest)]
            if run:
                args.append('--render')
            def local(data, path, dry_run, total=None):
                self.assertEqual(dry_run, not run)
                if run:
                    self.assertTrue((path / 'request.json').exists())
            with (patch.object(sys, 'argv', args), patch.object(cloud, 'check_tools'),
                  patch.object(cloud, 'prepare', return_value=(self.data, self.plan, 17, b'{}', {'duration': 0.5})),
                  patch.object(cloud, 'select_engine', side_effect=AssertionError),
                  patch.object(cloud, 'launch', side_effect=AssertionError),
                  patch.object(cloud, 'local_generation', side_effect=local) as generate,
                  patch.object(cloud, 'finish_job') as finish):
                cloud.main()
            generate.assert_called_once()
            self.assertEqual(dest.exists(), run)
            self.assertEqual(finish.called, run)
            if run:
                pin = json.loads((dest / 'request.json').read_bytes())
                self.assertEqual(pin['mode'], 'local')
                self.assertEqual(pin['effects_sha256'], hashlib.sha256(b'{}').hexdigest())

    def test_cloud_preserves_effects_when_monitor_disconnects(self):
        dest = self.path / 'output'
        args = ['render', '--dev', '--bundle', 'bundle', '--output', str(dest),
                '--seconds', '600', '--render']
        with (patch.object(sys, 'argv', args), patch.object(cloud, 'check_tools'),
              patch.object(cloud, 'prepare', return_value=(self.data, self.plan, 17, b'{}', {'duration': 0.5})),
              patch.dict(sys.modules, modal=MagicMock()),
              patch.object(cloud, 'launch', side_effect=ConnectionError),
              self.assertRaises(ConnectionError)):
            cloud.main()
        request = json.loads((dest / 'request.json').read_bytes())
        self.assertEqual(cloud.jobs.resolve(request['id'][:12], self.path / 'elsewhere')[0], dest)
        self.assertEqual(hashlib.sha256((dest / 'effects.json').read_bytes()).hexdigest(),
                         request['effects_sha256'])
        with (patch.object(cloud, 'finish'), patch.object(cloud, 'verify_video'),
              patch.object(subprocess, 'run') as encode):
            cloud.finish_job(dest, request, None)
        self.assertIn(str(dest / 'effects.json'), encode.call_args.args[0])
        self.assertIn(str(dest / 'modulated.mp4'), encode.call_args.args[0])

    def test_local_rejects_cloud_controls(self):
        for flags in (['--dev'], ['--seconds', '60'], ['--release', 'default'], ['--retrieve']):
            with (patch.object(sys, 'argv', ['render', '--local', '--bundle', 'test', *flags]),
                  patch.object(sys, 'stderr', io.StringIO()), self.assertRaises(SystemExit)):
                cloud.main()

    def test_changed_effects_cannot_be_used_on_retrieval(self):
        (self.path / 'effects.json').write_bytes(b'changed')
        with patch.object(cloud, 'finish') as encode, self.assertRaisesRegex(ValueError, 'changed'):
            cloud.finish_job(self.path, dict(self.request, effects_sha256='a' * 64), None)
        encode.assert_not_called()

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe') and
                         importlib.util.find_spec('cv2'), 'requires local video tools')
    def test_local_engine_and_finishing_with_simulated_comfy(self):
        from http.server import BaseHTTPRequestHandler, HTTPServer
        from threading import Thread
        from PIL import Image

        buffer = io.BytesIO()
        Image.new('RGB', (64, 32), 'blue').save(buffer, format='PNG')
        png = buffer.getvalue()
        board = dict(storyboard_version=2, start_image='starter.png', duration=1,
                     generation_fps=2, output_fps=4, music=dict(bpm=120),
                     timeline=[dict(seconds=0, effects=[
                         dict(stage='pre_flux', effect='hue_pulse', strength=12),
                         dict(effect='brightness_pulse', strength=.3)])])
        data = Snapshot('a' * 64, b'{"storyboard":"board.json","starter":"starter.png","references":[]}',
                        {'starter.png': png, 'board.json': json.dumps(board).encode()})

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length']))
                self.reply(dict(prompt_id='job') if self.path == '/prompt' else dict(name='in.png'))

            def do_GET(self):
                self.reply(png if self.path.startswith('/view?') else
                           {'job': {'outputs': {'9': {'images': [{'filename': 'out.png'}]}}}})

            def reply(self, value):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(value if isinstance(value, bytes) else json.dumps(value).encode())

        dest = self.path / 'result'
        output = io.StringIO()
        self.enterContext(patch.object(sys, 'stdout', output))
        popen = subprocess.Popen
        with HTTPServer(('127.0.0.1', 0), Handler) as server:
            def invoke(command, *args, **kwargs):
                if str(cloud.ROOT / 'chain_flux.py') in command:
                    command = command + ['--server', f'http://127.0.0.1:{server.server_port}']
                return popen(command, *args, **kwargs)

            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with (patch.object(cloud, 'capture_bundle', return_value=data),
                      patch.object(subprocess, 'Popen', side_effect=invoke),
                      patch.object(sys, 'argv', ['render', '--bundle', 'bundle', '--local',
                                                 '--render', '--output', str(dest)])):
                    cloud.main()
            finally:
                server.shutdown()
                thread.join()
        self.assertIn('Generating 1/2 (50%)', output.getvalue())
        self.assertIn('Generated 2/2 (100%)', output.getvalue())
        self.assertNotIn('estimated compute', output.getvalue())
        self.assertTrue((dest / 'finished.mp4').is_file())
        self.assertTrue((dest / 'modulated.mp4').is_file())
        self.assertEqual(len(list(dest.glob('frame_*.png'))), 2)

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
              patch.object(cloud, 'read_registry', side_effect=AssertionError),
              patch.object(cloud, 'volume', return_value=self.store), patch.object(cloud, 'finish')):
            cloud.main()
            with patch.object(sys, 'argv', ['download', str(self.path)]):
                cloud.jobs.main('download')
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
