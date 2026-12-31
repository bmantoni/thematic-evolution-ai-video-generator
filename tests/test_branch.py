"""Offline branch previews use synthetic source PNGs only."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from checkpoint_store import Checkpoint, digest, signature
from tools import cloud_render, frame_analysis


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == 'linux', 'Native bundle verification')
class BranchTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.bundle = self.root / "artist's bundle"
        self.folder = self.root / 'parent job'
        self.folder.mkdir()
        self.bundle.mkdir()
        board = dict(start_image='starter.png', duration=16, generation_fps=4, output_fps=24,
                     interpolation=dict(enabled=True),
                     timeline=[dict(seconds=0, prompt='wolf'), dict(seconds=10, prompt='cavern')])
        (self.bundle / 'board.json').write_text(json.dumps(board))
        Image.new('RGB', (96, 64)).save(self.bundle / 'starter.png')
        data, plan, crf, _, _ = cloud_render.prepare(self.bundle, local_scenes=True)
        self.request = dict(id='ab123456', mode='release', plan=vars(plan), crf=crf,
                            manifest=data.manifest_sha256)
        (self.folder / 'request.json').write_text(json.dumps(self.request))
        frames = {}
        for i in range(64):
            frame = self.folder / f'frame_{i:06d}.png'
            Image.new('RGB', (96, 64), (i*3, 120, 140)).save(frame)
            frames[frame.name] = digest(frame)
        (self.folder / 'report.json').write_text(json.dumps(dict(request=self.request, frames=frames)))

    def cli(self, *args, error=False):
        proc = subprocess.run([sys.executable, '-B', ROOT / 'visualizer', 'branch', *args],
                              cwd=ROOT, text=True, capture_output=True,
                              env={**os.environ, 'XDG_CONFIG_HOME': str(self.root)})
        self.assertEqual(proc.returncode, 2 if error else 0, proc.stderr)
        self.assertNotIn('Traceback', proc.stderr)
        return proc.stderr if error else proc.stdout

    def test_pick_and_check_downloaded_job(self):
        before = {f: digest(f) for f in self.root.glob('*/*') if f.is_file()}
        out = self.root / 'study'
        self.cli('ab123', '--root', self.root, '--bundle', self.bundle, '--seed', '204039',
                 '--view', out, '--after-frame', '39')
        page = (out / 'index.html').read_text()
        runs, _ = json.JSONDecoder().raw_decode(page.split('const runs=', 1)[1])
        self.assertEqual(len(runs[0]['rows']), 64)
        self.assertEqual(runs[0]['cut'], 39)
        command = shlex.split(runs[0]['branch'])
        self.assertEqual(command[:2], ['./visualizer', 'branch'])
        preview = self.cli(*command[2:], '39')
        for expected in ('Keep 40 source frames through #39 at 9.750s', '#40 at 10.000s',
                         '24 FLUX calls', '384 frames at 24 FPS', '204039', 'No Modal cost'):
            self.assertIn(expected, preview)
        self.assertEqual(before, {f: digest(f) for f in self.root.glob('*/*')
                                  if f.is_file() and f.parent != out})

    def test_local_checkpoint_and_original_seeds(self):
        (self.folder / 'report.json').unlink()
        shutil.copytree(self.bundle, self.folder / 'inputs')
        self.request.update(mode='local')
        (self.folder / 'request.json').write_text(json.dumps(self.request))
        root = self.folder / 'generation'
        root.mkdir()
        shutil.copy(self.bundle / 'board.json', root / 'storyboard.json')
        cues = frame_analysis.dry_run(root / 'storyboard.json', self.request)
        (root / 'plan.json').write_text(json.dumps(cues))
        cp = Checkpoint(root)
        starter = self.bundle / 'starter.png'
        with Image.open(starter) as image:
            cp.initialize({'plan': signature(cues)}, image, dict(source_sha256=digest(starter),
                          local=True, resolution=None, effective_size=list(image.size)))
        for i in range(64):
            with Image.open(self.folder / f'frame_{i:06d}.png') as image:
                cp.write_frame(i, image)
        check = [self.folder, '--after-frame', '62', '--check']
        preview = self.cli(*check)
        self.assertIn('Keep the original seeds', preview)
        self.assertIn('First new frame #63', preview)
        (root / 'plan.json').write_text('[]')
        self.assertIn('checkpoint settings', self.cli(*check, error=True))

    def test_blocks_wrong_inputs_and_missing_sources(self):
        args = [self.folder, '--after-frame', '0']
        self.assertIn('--bundle', self.cli(*args, error=True))
        args += ['--bundle', self.bundle]
        self.assertIn('New ending estimate $', self.cli(*args, '--modal'))
        png = self.folder / 'frame_000000.png'
        png.write_bytes(b'changed')
        self.assertIn('Hash mismatch', self.cli(*args, error=True))
        png.unlink()
        self.assertIn('Missing saved file', self.cli(*args, error=True))
        with (self.bundle / 'board.json').open('a') as file:
            file.write(' ')
        self.assertIn('differ', self.cli(*args, error=True))

    def test_report_and_frame_dimensions_must_match(self):
        args = [self.folder, '--bundle', self.bundle, '--after-frame', '39']
        path = self.folder / 'report.json'
        report = json.loads(path.read_bytes())
        frame = self.folder / 'frame_000017.png'
        Image.new('RGB', (64, 96)).save(frame)
        report['frames'][frame.name] = digest(frame)
        path.write_text(json.dumps(report))
        self.assertIn('Invalid frame', self.cli(*args, error=True))
        report['request']['id'] = 'other'
        path.write_text(json.dumps(report))
        self.assertIn('different job', self.cli(*args, error=True))

    def test_edit_manual_cue_and_require_an_earlier_cut(self):
        original = self.bundle / 'board.json'
        old = original.read_bytes()
        edited = json.loads(old)
        edited['timeline'][1].update(prompt='trees', zoom=1.02, steps=16)
        path = self.root / 'revised board.json'
        path.write_text(json.dumps(edited))
        args = [self.folder, '--bundle', self.bundle, '--storyboard', path, '--after-frame']
        preview = self.cli(*args, '39', '--check')
        self.assertIn('Change at #40 (10.000s): prompt, steps, zoom', preview)
        self.assertIn('--after-frame 39', self.cli(*args, '40', error=True))
        edited['timeline'][0].update(prompt='revised opening')
        path.write_text(json.dumps(edited))
        self.assertIn('fresh render', self.cli(*args, '39', error=True))
        self.assertEqual(original.read_bytes(), old)

    def test_reject_conflicting_edits(self):
        args = [self.folder, '--bundle', self.bundle, '--after-frame', '39']
        self.assertIn('No future scene', self.cli(*args, '--scene', 'night', error=True))
        self.assertIn('nonempty', self.cli(*args, '--scene', ' ', error=True))
        self.assertIn('either', self.cli(*args, '--scene', 'night', '--storyboard', 'other', error=True))
        board = json.loads((self.bundle / 'board.json').read_bytes())
        path = self.root / 'board.json'
        for change, message in [({'seconds': 9}, 'timing'), ({'seed': 33}, '--seed'),
                                ({'steps': -1}, 'steps'), ({'reference_image': 'new.png'}, 'reference')]:
            with self.subTest(change=change):
                updated = dict(board['timeline'][1], **change)
                path.write_text(json.dumps(dict(board, timeline=[board['timeline'][0], updated])))
                self.assertIn(message, self.cli(*args, '--storyboard', path, error=True))

    def test_render_requires_explicit_local_cut(self):
        for flags in (['--after-frame', '39'], ['--after-frame', '39', '--modal'],
                      ['--local', '--view', self.root / 'study']):
            self.assertIn('requires --local and --after-frame',
                          self.cli(self.folder, '--render', *flags, error=True))
        self.assertIn('new output folder', self.cli(
            self.folder, '--bundle', self.bundle, '--after-frame', '39', '--local', '--render',
            '--output', self.folder, error=True))

    def test_bounds_and_existing_folders(self):
        for n in (-1, 63, 64):
            self.assertIn('Leave at least one', self.cli(self.folder, '--after-frame', str(n), error=True))
        self.assertIn('64-bit', self.cli(self.folder, '--seed', str(2**64), '--after-frame', '0', error=True))
        self.assertIn('new viewer', self.cli(self.folder, '--view', self.folder / 'nested',
                                             '--bundle', self.bundle, error=True))
