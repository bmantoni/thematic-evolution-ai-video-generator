"""Recovery tests with real engine subprocesses and offline provider doubles."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import subprocess
from pathlib import Path
import sys
import tempfile
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from PIL import Image

from deploy.proof import custom_job as runner
from tools import cloud_render as cloud, jobs, resume_render as recovery


class Store:
    def __init__(self, root):
        self.root = root

    def read_file(self, name):
        yield (self.root / name).read_bytes()

    def listdir(self, key):
        return [SimpleNamespace(path=str(path)) for path in (self.root / key).iterdir()]


class Comfy(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())

    def do_POST(self):
        body = self.rfile.read(int(self.headers['Content-Length']))
        if self.path == '/prompt':
            if len(self.server.seeds) == self.server.stop:
                self.send_error(503)
                return
            graph = json.loads(body)['prompt']
            self.server.seeds.append(graph['56:52']['inputs']['seed'])
            self.reply({'prompt_id': 'job'})
        else:
            self.reply({'name': 'input.png'})

    def do_GET(self):
        if self.path.startswith('/view?'):
            buf = io.BytesIO()
            Image.new('RGB', (64, 32), (self.server.seeds[-1] % 256, 120, 60)).save(buf, 'PNG')
            self.reply(buf.getvalue())
        else:
            self.reply({'job': {'outputs': {'9': {'images': [{'filename': 'out.png'}]}}}})


class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder = self.root / 'original'
        self.folder.mkdir()
        self.enterContext(patch.object(jobs.preferences, 'location', return_value=self.root / 'config.json'))
        self.modal = MagicMock()
        self.modal.Sandbox.from_id.return_value.poll.return_value = 137
        self.inputs = self.root / 'private'
        self.enterContext(patch.object(cloud, 'volume', side_effect=lambda modal, name:
            Store(self.inputs if name == cloud.INPUTS else self.root)))
        self.request = dict(id='first', timeout=300, mode='dev', plan=dict(generated_frames=4))
        (self.folder / 'sandbox.txt').write_text('sb-existing')
        self.enterContext(patch.object(sys, 'stdin', io.StringIO()))
        self.enterContext(patch.object(sys.stdin, 'isatty', return_value=True))

    def test_running_success_unknown_and_complete_never_restart(self):
        with patch.object(cloud, 'launch') as launch, patch.object(cloud, 'download') as download:
            self.modal.Sandbox.from_id.return_value.poll.return_value = None
            recovery.continue_cloud(self.modal, self.folder, self.request, None)
            self.modal.Sandbox.from_id.return_value.poll.return_value = 0
            with self.assertRaisesRegex(ValueError, 'finished'):
                recovery.continue_cloud(self.modal, self.folder, self.request, None)
            (self.folder / 'sandbox.txt').unlink()
            with self.assertRaisesRegex(ValueError, 'unknown'):
                recovery.continue_cloud(self.modal, self.folder, self.request, None)
            (self.root / 'first').mkdir()
            (self.root / 'first/complete.json').write_text(json.dumps(dict(request=self.request)))
            recovery.continue_cloud(self.modal, self.folder, self.request, None)
            download.assert_called_once()
            launch.assert_not_called()
            self.modal.Dict.from_name.assert_not_called()

    def test_changed_runner_and_legacy_pngs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Incompatible'):
            recovery.pinned_code(self.request)
        (self.root / 'first').mkdir()
        (self.root / 'first/frame_000000.png').touch()
        with self.assertRaisesRegex(ValueError, 'PNG-only'):
            recovery.continue_cloud(self.modal, self.folder, self.request, None)

    @unittest.skipUnless(sys.platform == 'linux', 'native Linux bundle checks')
    def test_interrupted_engine_reuses_verified_frames(self):
        bundle = self.root / 'inputs'
        bundle.mkdir()
        board = bundle / 'board.json'
        starter = bundle / 'starter.png'
        Image.new('RGB', (64, 32), 'navy').save(starter)
        Image.new('RGB', (64, 32), 'pink').save(bundle / 'ref.png')
        board.write_text(json.dumps(dict(start_image='starter.png', duration=1, generation_fps=4,
            output_fps=4, timeline=[dict(seconds=0, seed=82, seed_mode='random', feedback_blend=.7,
                                         luminance_coherence=.1, reference_image='ref.png'),
                                    dict(seconds=.25, color_reference='current'),
                                    dict(seconds=.75, reference_image=None)])))
        data, plan, crf, _, _ = cloud.prepare(bundle)
        _, pin = cloud.select_engine(True, 'default')
        self.request.update(**pin, manifest=data.manifest_sha256, plan=vars(plan), crf=crf)
        first = self.root / 'first'
        first.mkdir()
        (self.inputs / 'first').mkdir(parents=True)
        for name, value in {**data.payloads, 'manifest.json': data.manifest}.items():
            (self.inputs / 'first' / name).write_bytes(value)
        server = self.enterContext(HTTPServer(('127.0.0.1', 0), Comfy))
        self.enterContext(patch.object(runner.job, 'PORT', server.server_port))
        self.enterContext(patch.object(runner.job, 'OUTPUT_ROOT', self.root))
        sync = self.enterContext(patch.object(runner, 'sync_results'))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        server.stop = None
        server.seeds = []
        def generate(request):
            dest = self.root / request['id']
            dest.mkdir(exist_ok=True)
            work = self.root / ('work-' + request['id'])
            if 'resume' in request:
                runner.restore_parent(request, work, dest)
            return runner.generate(cloud.ROOT, board, starter, work, 4, dest, request)
        expected = generate(dict(self.request, id='baseline'))
        seeds = server.seeds
        server.seeds = []
        server.stop = 2
        with self.assertRaisesRegex(RuntimeError, 'Generation failed'):
            generate(self.request)
        kept = [(first / f'frame_{i:06}.png').read_bytes() for i in range(2)]
        self.assertEqual(len(server.seeds), 2)
        self.assertEqual(sync.call_count, 6)
        server.stop = None
        def resume():
            recovery.continue_cloud(self.modal, self.folder, self.request, None)
        with (patch('builtins.input', return_value='') as answer,
              patch.object(cloud, 'launch') as launch, patch.object(cloud, 'download')):
            resume()
            launch.assert_not_called()
            self.modal.Dict.from_name.assert_not_called()
            answer.return_value = 'yes'
            resume()
            resume()
            launch.assert_called_once()
            child = launch.call_args.args[1]
            self.assertEqual(child['resume']['count'], 2)
            self.assertEqual(child['timeout'], 300)
            claims = self.modal.Dict.from_name.return_value
            claims.put.assert_called_once_with('first', child['id'], skip_if_exists=True)
            claims.put.return_value = False
            (self.folder / 'continuation.json').unlink()
            resume()
            launch.assert_called_once()
        with self.assertRaisesRegex(ValueError, 'changed after confirmation'):
            generate(dict(child, id='different', resume=dict(child['resume'], binding='incorrect')))
        actual = generate(child)
        self.assertEqual(server.seeds, seeds)
        self.assertEqual(actual['frames'], expected['frames'])
        self.assertEqual(kept, [(first / f'frame_{i:06}.png').read_bytes() for i in range(2)])
        with patch.object(cloud, 'finish_job') as finish:
            recovery.continue_cloud(self.modal, self.folder, child, None)
            finish.assert_called_once()
        (self.inputs / 'first/manifest.json').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'input manifest changed'):
            resume()
        (first / 'frame_000000.png').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'Invalid frame'):
            resume()

    def local_server(self):
        server = self.enterContext(HTTPServer(('127.0.0.1', 0), Comfy))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        server.stop = None
        server.seeds = []
        popen = subprocess.Popen

        def local(command, *args, **kwargs):
            if str(cloud.ROOT / 'chain_flux.py') in command:
                command = [*command, '--server', f'http://127.0.0.1:{server.server_port}']
                kwargs['stderr'] = subprocess.DEVNULL
            return popen(command, *args, **kwargs)

        self.enterContext(patch.object(subprocess, 'Popen', side_effect=local))
        self.enterContext(patch.object(cloud, 'modal_client', side_effect=AssertionError))
        self.enterContext(patch.object(cloud, 'check_tools'))
        return server

    @unittest.skipUnless(sys.platform == 'linux', 'native Linux bundle checks')
    def test_branch_control_and_resume_after_parent_removed(self):
        import random
        from checkpoint_store import digest
        from tools import branch

        server = self.local_server()
        self.enterContext(patch.object(cloud, 'finish_job'))
        bundle = self.root / 'bundle'
        bundle.mkdir()
        Image.new('RGB', (64, 32), 'purple').save(bundle / 'start.png')
        board = dict(storyboard_version=2, start_image='start.png', duration=16,
                     generation_fps=4, output_fps=24, interpolation=dict(enabled=True),
                     music=dict(enabled=False, bpm=120),
                     timeline=[dict(seconds=0, scene='waves', elaboration_prompt='ripples'),
                               dict(seconds=5, scene='rocks'), dict(seconds=10, scene='forest')])
        (bundle / 'board.json').write_text(json.dumps(board))
        original = self.root / 'local'
        with patch.object(sys, 'argv', ['render', '--local', '--render', '--bundle', str(bundle),
                                       '--output', str(original)]):
            cloud.main()
        parent = jobs.receipt(original)
        source = sorted(original.glob('frame_*.png'))
        hashes = [digest(p) for p in source]
        self.assertEqual(len(hashes), 64)

        def take(path, cut, *options):
            with patch.object(sys, 'argv', ['branch', parent['id'][:12], '--local', '--render',
                                           '--output', str(path), '--after-frame', str(cut), *options]):
                branch.main()

        # The first cut is in an evolving hold. Replaying feedback should reproduce
        # a deterministic control through both subsequent transitions.
        control = self.root / 'control'
        original_seeds = server.seeds.copy()
        server.seeds.clear()
        take(control, 6)
        self.assertEqual(server.seeds, original_seeds[7:])
        self.assertEqual(hashes, [digest(p) for p in sorted(control.glob('frame_*.png'))])
        self.assertEqual((original / 'generation/adaptive-holds.json').read_bytes(),
                         (control / 'generation/adaptive-holds.json').read_bytes())

        child = self.root / 'new'
        server.seeds.clear()
        server.stop = 3
        with self.assertRaises(SystemExit):
            take(child, 39, '--seed', '204039')
        receipt = jobs.receipt(child)
        self.assertNotEqual(parent['id'], receipt['id'])
        self.assertEqual(receipt['branch']['parent'], parent['id'])
        self.assertEqual(receipt['branch']['hashes'], hashes[:40])
        self.assertEqual(receipt['plan']['output_frames'], 384)
        self.assertEqual(hashes, [digest(p) for p in source])
        for path in source[:40]:
            self.assertFalse(path.samefile(child / path.name))
        self.assertEqual(len(server.seeds), 3)
        server.stop = None
        kept = child / 'frame_000039.png'
        kept.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Kept frame 39'):
            recovery.resume(None, child, receipt, None)
        self.assertEqual(len(server.seeds), 3)
        kept.write_bytes(source[39].read_bytes())
        original.rename(self.root / 'unavailable')
        bundle.rename(self.root / 'unavailable-inputs')
        with patch.object(sys, 'argv', ['resume', receipt['id'][:12]]):
            jobs.main('resume')
        self.assertEqual(server.seeds, [random.Random(f'204039:{i}').getrandbits(64)
                                        for i in range(40, 64)])
        self.assertEqual([digest(child / p.name) for p in source[:40]], hashes[:40])
        self.assertEqual(len(list(child.glob('frame_*.png'))), 64)
        result = json.loads((child / 'generation/plan.json').read_bytes())
        expected = json.loads((control / 'generation/plan.json').read_bytes())
        for cue, seed in zip(expected[40:], server.seeds, strict=True):
            cue['seed'] = seed
        self.assertEqual(result, expected)

    @unittest.skipUnless(sys.platform == 'linux', 'native Linux bundle checks')
    def test_revise_scene_then_branch_again_with_edited_settings(self):
        from checkpoint_store import digest
        from tools import branch

        server = self.local_server()
        self.enterContext(patch.object(cloud, 'finish_job'))
        bundle = self.root / 'musical'
        bundle.mkdir()
        Image.new('RGB', (64, 32), 'purple').save(bundle / 'start.png')
        board = dict(storyboard_version=2, start_image='start.png', duration_bars=8,
                     generation_fps=4, output_fps=24, interpolation=dict(enabled=True),
                     music=dict(enabled=True, bpm=120, beats_per_bar=4),
                     timeline=[dict(bar=1, scene='waves', elaboration_prompt='ripples'),
                               dict(bar=6, beat=2, scene='forest', transition_prompt='a path',
                                    elaboration_prompt='trees sway',
                                    effects=[dict(effect='brightness_pulse', strength=.1)])])
        (bundle / 'board.json').write_text(json.dumps(board))
        original = self.root / 'local'
        with patch.object(sys, 'argv', ['render', '--local', '--render', '--bundle', str(bundle),
                                       '--output', str(original)]):
            cloud.main()

        def take(parent, child, *options):
            with patch.object(sys, 'argv', ['branch', str(parent), '--local', '--render',
                                           '--output', str(child), '--after-frame', '41', *options]):
                branch.main()

        original_files = {p: digest(p) for p in original.rglob('*') if p.is_file()}
        first = self.root / 'first-edit'
        server.seeds.clear()
        take(original, first, '--scene', 'a city', '--transition-prompt', 'a bridge',
             '--elaboration-prompt', 'a train passes', '--seed', '204039')
        self.assertEqual(len(server.seeds), 22)
        seeds = server.seeds.copy()
        proposal = json.loads((first / 'inputs/board.json').read_bytes())
        self.assertEqual(proposal['timeline'][0], board['timeline'][0])
        cue = proposal['timeline'][1]
        self.assertEqual((cue['bar'], cue['beat'], cue['scene']), (6, 2, 'a city'))
        self.assertEqual(cue['effects'], board['timeline'][1]['effects'])
        self.assertEqual(json.loads((first / 'effects.json').read_bytes()), proposal)
        receipt = jobs.receipt(first)
        self.assertEqual(receipt['branch']['parent_manifest'], jobs.receipt(original)['manifest'])
        self.assertNotEqual(receipt['manifest'], jobs.receipt(original)['manifest'])
        self.assertEqual(receipt['branch']['changes'][0]['frame'], 42)
        # A nested revision must replay even the kept search on the original grid.
        self.assertEqual(receipt['branch']['scene_grid_1024_from'], 0)
        plan = json.loads((first / 'generation/plan.json').read_bytes())
        self.assertEqual(plan[42]['prompt'], 'a bridge')
        self.assertEqual(plan[42]['adaptive_hold']['elaboration_prompt'], 'a train passes')
        self.assertEqual(plan[48]['prompt'], 'a city')
        for i in range(42):
            name = f'frame_{i:06d}.png'
            self.assertEqual(digest(first / name), digest(original / name))
        self.assertEqual(original_files, {p: digest(p) for p in original.rglob('*') if p.is_file()})

        edited = self.root / 'variation.json'
        second = self.root / 'second-edit'
        server.seeds.clear()
        # Easing anticipates a change of denoise in the last two frames of the opening.
        cue['denoise'] = .7
        edited.write_text(json.dumps(proposal))
        with patch.object(sys, 'stderr', io.StringIO()) as error, self.assertRaises(SystemExit):
            take(first, second, '--storyboard', str(edited))
        self.assertIn('--after-frame 39', error.getvalue())
        self.assertFalse(second.exists())
        self.assertFalse(server.seeds)
        del cue['denoise']
        cue.update(zoom=1.02, steps=18)
        edited.write_text(json.dumps(proposal))
        server.stop = 2
        with self.assertRaises(SystemExit):
            take(first, second, '--storyboard', str(edited))
        server.stop = None
        edited.unlink()
        first.rename(self.root / 'moved')
        with patch.object(sys, 'argv', ['resume', str(second)]):
            jobs.main('resume')
        self.assertEqual(server.seeds, seeds)
        self.assertEqual(json.loads((second / 'inputs/board.json').read_bytes()), proposal)
        self.assertEqual(json.loads((second / 'effects.json').read_bytes()), proposal)
        revised = json.loads((second / 'generation/plan.json').read_bytes())
        self.assertEqual(plan[:42], revised[:42])
        for job in (original, self.root / 'moved', second):
            saved = json.loads((job / 'generation/checkpoint.json').read_bytes())
            self.assertEqual(saved['compatibility']['scene_grid_1024_from'], 0)
        self.assertEqual((revised[42]['steps'], revised[42]['zoom']), (18, 1.02))

    @unittest.skipUnless(sys.platform == 'linux', 'native Linux bundle checks')
    def test_local_cli_recovers_with_original_inputs_after_restart(self):
        bundle = self.root / 'local-source'
        bundle.mkdir()
        Image.new('RGB', (64, 32), 'purple').save(bundle / 'start.png')
        (bundle / 'board.json').write_text(json.dumps(dict(start_image='start.png', duration=1,
            generation_fps=4, output_fps=4, timeline=[dict(seconds=0, seed=27, seed_mode='random')])))
        server = self.local_server()
        server.stop = 2
        output = self.root / 'local'
        with (patch.object(sys, 'argv', ['render', '--local', '--render', '--bundle', str(bundle),
                                         '--output', str(output)]), self.assertRaises(subprocess.CalledProcessError)):
            cloud.main()
        frame = output / 'generation/frame_000001.png'
        before = frame.stat().st_mtime_ns, frame.read_bytes()
        (bundle / 'board.json').write_text('{}')
        server.stop = None
        key = jobs.receipt(output)['id']
        with (patch.object(sys, 'argv', ['resume', key[:12]]), patch.object(cloud, 'finish_job') as finish):
            jobs.main('resume')
            finish.assert_called_once()
        self.assertEqual(len(server.seeds), 4)
        self.assertEqual((frame.stat().st_mtime_ns, frame.read_bytes()), before)
        self.assertEqual(len(list(output.glob('frame_*.png'))), 4)

    def test_release_pins_allow_promotion_but_not_changed_engine(self):
        original = dict(mode='release', release='a' * 64, registry='older', image='im-first')
        with patch.object(cloud, 'select_engine', return_value=(b'runner', dict(original, registry='newer'))) as select:
            self.assertEqual(recovery.pinned_code(original), b'runner')
            select.assert_called_with(False, original['release'])
            with self.assertRaisesRegex(ValueError, 'Incompatible'):
                recovery.pinned_code(dict(original, image='im-other'))
