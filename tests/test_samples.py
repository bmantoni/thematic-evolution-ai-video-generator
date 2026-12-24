"""Catch broken paths when curating the public storyboards."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from tools.cloud_render import prepare

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / 'samples'


class SampleTests(unittest.TestCase):
    def test_catalog_assets(self):
        guide = (SAMPLES / 'README.md').read_text(encoding='utf8')
        for path in SAMPLES.glob('*.json'):
            with self.subTest(board=path.name):
                self.assertIn(f']({path.name})', guide)
                board = json.loads(path.read_bytes())
                starter = SAMPLES / board['start_image']
                self.assertEqual(starter.parent, SAMPLES / 'starters')
                self.assertTrue(starter.is_file(), starter)
                for cue in board['timeline']:
                    ref = cue.get('reference_image')
                    if ref:
                        self.assertTrue((SAMPLES / ref).is_file() or (ROOT / ref).is_file(), ref)

    @unittest.skipUnless(sys.platform == 'linux', 'Native CLI bundle validation')
    def test_bundled_examples(self):
        for name, starter, refs, count in (
            ('wolf', 'wolf1.png', ['fractal_colors_1.jpg'], 64),
            ('ceramic_panels', 'ceramic_panels.png',
             ['fractal_colors_1.jpg', 'iridescent_bubbles.jpg'], 120),
        ):
            with self.subTest(board=name), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for sub in ('starters', 'references'):
                    (folder / sub).mkdir()
                shutil.copyfile(SAMPLES / f'storyboard_{name}.json', folder / 'board.json')
                shutil.copy(SAMPLES / 'starters' / starter, folder / 'starters')
                for ref in refs:
                    shutil.copy(ROOT / 'references' / ref, folder / 'references')
                _, plan, _, _, board = prepare(folder, local_scenes=name == 'wolf')
                self.assertEqual(plan.generated_frames, count)
                self.assertEqual(('scene' in board['timeline'][0]), name == 'wolf')
