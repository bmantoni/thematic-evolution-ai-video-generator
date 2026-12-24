"""Exercise the portable launcher without contacting ComfyUI, GitHub or Modal."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import interpolate_frames
from tools import cloud_render

ROOT = Path(__file__).resolve().parents[1]


class PlatformTests(unittest.TestCase):
    def test_scene_preview_needs_no_report_tools_or_model(self):
        # Copy only the pinned checkout modules. A hidden dependency on a
        # developer report would break a clean installation or a worker.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in (*cloud_render.ENGINE, *cloud_render.LOCAL_SCENE_FILES):
                if name.startswith('deploy/') or name.startswith('.engineering/'):
                    continue
                destination = root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes((ROOT / name).read_bytes())
            board = ROOT / 'samples/storyboard_wolf.json'
            reference = 'references/fractal_colors_1.jpg'
            (root / 'references').mkdir()
            (root / reference).write_bytes((ROOT / reference).read_bytes())
            command = ("import chain_flux, tools.scene_readiness as check; "
                       "check.mode = lambda: check.TIMING; "
                       "chain_flux.main()")
            result = subprocess.run(
                [sys.executable, '-B', '-c', command, '--dry-run', '--skip-interpolation',
                 '--storyboard', str(board)], cwd=root, capture_output=True, text=True,
                env={**os.environ, 'PYTHONPATH': ''})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('timing-v1', result.stdout)
            self.assertIn('63 15.75 ', result.stdout)

    def test_setup_without_site_packages_reports_dependencies(self):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run([sys.executable, '-S', 'visualizer', 'setup'],
                                    cwd=ROOT, capture_output=True, text=True,
                                    env={**os.environ, 'XDG_CONFIG_HOME': temp, 'APPDATA': temp, 'PYTHONPATH': ''})
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('Pillow', result.stderr)
            self.assertNotIn('Traceback', result.stderr)

    @unittest.skipUnless(sys.platform == 'linux', 'Linux performs native bundle validation')
    def test_check_without_docker_and_no_replacement(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / 'bundle with spaces'
            folder.mkdir()
            command = [sys.executable, '-B', str(ROOT / 'visualizer'), 'check', '--bundle', folder.name]

            def check(*args):
                return subprocess.run([*command, *args], cwd=temp, capture_output=True, text=True)

            board = dict(start_image='starter.png', duration=1)
            (folder / 'board.json').write_text(json.dumps(board))
            expected = folder / 'manifest.json'
            self.assertNotEqual(check('--create-manifest').returncode, 0)
            self.assertFalse(expected.exists())
            Image.new('RGB', (64, 32)).save(folder / 'starter.png')
            snapshot, *_ = cloud_render.prepare(folder)
            self.assertFalse(expected.exists())
            result = check('--create-manifest')
            self.assertEqual(result.returncode, 0, result.stderr)
            original = expected.read_bytes()
            self.assertEqual(snapshot.manifest, original)
            self.assertEqual(check().returncode, 0)
            self.assertNotEqual(check('--create-manifest').returncode, 0)
            Image.new('RGB', (64, 32), 'red').save(folder / 'starter.png')
            self.assertNotEqual(check().returncode, 0)
            with self.assertRaises(ValueError):
                cloud_render.prepare(folder)
            self.assertEqual(original, expected.read_bytes())

    def test_wsl_windows_worktree_reads_public_registry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / '.git').write_text('gitdir: C:/Users/owner/project/.git/worktrees/demo\n')
            with (patch.object(cloud_render, 'ROOT', root), patch.object(sys, 'platform', 'linux'),
                  patch.object(cloud_render.registry, 'read_public', return_value='remote'),
                  patch.object(cloud_render.registry, 'read', side_effect=AssertionError)):
                self.assertEqual(cloud_render.read_registry(), 'remote')

    def test_translate_only_for_windows_rife_under_linux(self):
        with (patch.object(sys, 'platform', 'linux'),
              patch('shutil.which', return_value='/usr/bin/wslpath'),
              patch('subprocess.check_output', return_value='D:/Project files/frames\n') as convert):
            path = Path('Project files') / 'frames'
            self.assertEqual(interpolate_frames.rife_path(Path('rife'), path), str(path))
            convert.assert_not_called()
            self.assertEqual(interpolate_frames.rife_path(Path('rife.EXE'), path), 'D:/Project files/frames')
            convert.assert_called_once_with(['wslpath', '-w', str(path)], text=True)
        with patch.object(sys, 'platform', 'win32'):
            self.assertEqual(interpolate_frames.rife_path(Path('rife.exe'), path), str(path))
