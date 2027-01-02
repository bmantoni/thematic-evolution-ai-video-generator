"""Offline inventory, provider compatibility and CLI checks without model downloads."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import scene_readiness
from tools.hybrid import models
from tools.hybrid.providers import shots


class HybridModels(unittest.TestCase):
    def test_source_pins_and_destinations(self):
        self.assertEqual(models.INVENTORY['version'], 1)
        self.assertEqual(set(models.WEIGHTS), {
            'z-image', 'qwen', 'vae', 'clip-vision', 'clip-text', 'clip-tokenizer',
            *models.ANIMATION})
        for name, entry in models.WEIGHTS.items():
            with self.subTest(name=name):
                self.assertIn(entry['group'], ('discovery', 'ranking', 'animation'))
                self.assertRegex(entry['revision'], r'^[0-9a-f]{40}$')
                self.assertEqual(Path(entry['source']).name, models.filename(name))
        for entry in [*models.WEIGHTS.values(), models.INVENTORY['reference'],
                      models.INVENTORY['finishing']]:
            for key in ('use', 'license', 'repository', 'revision'):
                self.assertTrue(entry[key])
        for stage, count in zip(models.STAGES, [3, 3, 3, 11, 2], strict=True):
            files = models.files(stage)
            self.assertEqual(len(files), count)
            for path, item in files.items():
                self.assertFalse(Path(path).is_absolute())
                self.assertNotIn('..', Path(path).parts)
                self.assertGreater(item['bytes'], 0)
                self.assertRegex(item['sha256'], r'^[0-9a-f]{64}$')

    def test_shared_clip_installer_matches_inventory(self):
        assets = models.files('ranking')
        self.assertEqual({a['source']: a['sha256'] for a in assets.values()},
                         scene_readiness.ASSETS)
        for path, asset in assets.items():
            self.assertEqual(path, Path(asset['source']).name)
            self.assertEqual(f"https://huggingface.co/{asset['repository']}/resolve/{asset['revision']}",
                             scene_readiness.BASE)

    def test_saved_takes_and_modal_volume_still_match(self):
        self.assertEqual(shots.MODEL_ID,
                         'b6331c0930db4675b9d3edbb96b982b5183f211de9e5e0de3fcb5a5f8547828e')
        self.assertEqual(shots.WEIGHTS, 'visualizer-ltx-2-3-b6331c0930db')
        for _, _, source, kind, _, _ in shots.MODELS:
            self.assertIn(f'{kind}/{Path(source).name}', models.files('animation'))

    def test_check_reports_size_digest_and_normalizes_only_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'example'
            expected = dict(bytes=2, sha256=hashlib.sha256(b'a\n').hexdigest())
            self.assertEqual(models.check(path, expected), 'missing')
            path.write_bytes(b'a\r\n')
            self.assertIsNone(models.check(path, expected, text=True))
            self.assertEqual(models.check(path, expected), 'wrong size')
            path.write_bytes(b'b\n')
            self.assertEqual(models.check(path, expected), 'checksum mismatch')
            path.write_bytes(b'a\n')
            self.assertIsNone(models.check(path, expected))

    def test_cli_needs_only_python_and_does_not_install(self):
        def run(*args):
            return subprocess.run([sys.executable, '-S', 'visualizer', 'models', *args],
                                  capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
        listing = run('discovery')
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertIn('vae/ae.safetensors', listing.stdout)
        self.assertNotIn('gemma', listing.stdout)
        self.assertEqual(run('animation', '--check').returncode, 2)
        with tempfile.TemporaryDirectory() as folder:
            result = run('discovery', '--check', folder)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stdout.count('missing  '), 3)
            self.assertEqual(list(Path(folder).iterdir()), [])
