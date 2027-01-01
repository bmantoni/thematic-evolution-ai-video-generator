"""Catch broken paths when curating the public storyboards."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from tools.cloud_render import prepare
from tools.hybrid_story import compile_story

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / 'samples'


class SampleTests(unittest.TestCase):
    def test_catalog_assets(self):
        guide = (SAMPLES / 'README.md').read_text(encoding='utf8')
        for path in SAMPLES.glob('*.json'):
            with self.subTest(board=path.name):
                self.assertIn(f']({path.name})', guide)
                board = json.loads(path.read_bytes())
                if 'scenes' in board:
                    compile_story(board, path.parent)
                    continue
                starter = SAMPLES / board['start_image']
                self.assertEqual(starter.parent, SAMPLES / 'starters')
                self.assertTrue(starter.is_file(), starter)
                for cue in board['timeline']:
                    ref = cue.get('reference_image')
                    if ref:
                        self.assertTrue((SAMPLES / ref).is_file() or (ROOT / ref).is_file(), ref)

    def test_porcelain_passage_release_example(self):
        # Work from a copy containing only the two documented inputs.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'starters').mkdir()
            shutil.copy(SAMPLES / 'starters/wolf1.png', root / 'starters')
            board = Path(shutil.copy(SAMPLES / 'porcelain-passage.json', root))
            plan = compile_story(json.loads(board.read_bytes()), root)
            self.assertEqual(plan['frames'], 2880)
            self.assertEqual(len(plan['shots']), 30)
            self.assertEqual([s['begin'] // 24 for s in plan['scenes'][1:]],
                             [0, 8, 12, 24, 32, 44, 56, 64, 80, 96, 112, 116])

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
