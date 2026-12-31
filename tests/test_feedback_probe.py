"""Opt-in capture must preserve the exact rendered sequence on both paths."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import chain_flux
from tests.test_checkpoint_resume import FakeComfy, WORKFLOW
from tools.feedback_probe import FeedbackProbe, appearance


class FeedbackCapture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        pixels = np.random.default_rng(17).integers(0, 256, size=(48, 64, 3), dtype=np.uint8)
        Image.fromarray(pixels).save(self.root / 'source.png')

    def render(self, label, luma, probe=None):
        board = self.root / 'board.json'
        event = dict(seconds=0, denoise=.51, seed_mode='random', seed=32,
                     feedback_blend=.63, color_coherence=.4, luminance_coherence=luma,
                     zoom=1.04, rotation=1.2)
        board.write_text(json.dumps(dict(start_image=str(self.root / 'source.png'),
                                         duration=1, generation_fps=4, timeline=[event])))
        api = FakeComfy()
        target = self.root / label
        with patch.object(chain_flux.urllib.request, 'urlopen', side_effect=api.request), \
                patch.object(chain_flux.shutil, 'which', return_value=None):
            chain_flux.main(['--storyboard', str(board), '--output', str(target),
                             '--workflow', str(WORKFLOW)], probe=probe)
        return [f.read_bytes() for f in sorted(target.glob('frame_*.png'))], api.samplers

    def check_path(self, luma):
        capture = self.root / 'probe'
        probe = FeedbackProbe(capture, [0, 2], simulated=True)
        control = self.render('original', luma)
        observed = self.render('observed', luma, probe)
        self.assertEqual(len(control[0]), 4)
        self.assertEqual(control, observed)
        self.assertEqual(sorted(f.name for f in capture.iterdir() if f.is_dir()),
                         ['frame_000000', 'frame_000002'])
        step = capture / 'frame_000002'
        with (step / 'metrics.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertTrue(all(row['source'] == 'simulated' for row in rows))
        self.assertTrue(all(0 <= float(row['hard_edges_pct']) <= 100 for row in rows))
        self.assertEqual((step / 'corrected.png').read_bytes(), observed[0][2])
        self.assertEqual((step / 'raw.png').read_bytes(), (step / 'generated.png').read_bytes())
        self.assertEqual((step / 'chroma.png').exists(), bool(luma))
        if luma:
            x = np.load(step / 'camera.npy')
            y = np.asarray(Image.open(step / 'generated.png'), np.float32)
            from precision_feedback import feedback_mix
            np.testing.assert_array_equal(feedback_mix(x, y, .63), np.load(step / 'blend.npy'))
        else:
            with Image.open(step / 'camera.png') as x, Image.open(step / 'generated.png') as y:
                from precision_feedback import feedback_mix, rgb
                expected = rgb(feedback_mix(x, y, .63))
            np.testing.assert_array_equal(expected, Image.open(step / 'blend.png'))

    def test_channel_endpoints_are_separate_from_brightness(self):
        pixels = np.full((8, 8, 3), (0, 128, 255), np.uint8)
        result = appearance(pixels)
        self.assertEqual(result['zero_channel_pct'], 100)
        self.assertEqual(result['full_channel_pct'], 100)
        self.assertEqual(result['color_span'], 255)
        self.assertEqual([result[f'zero_{c}_pct'] for c in ('red', 'green', 'blue')], [100, 0, 0])
        for key in ('near_black_pct', 'near_white_pct', 'hard_edges_pct'):
            self.assertEqual(result[key], 0)
        with self.assertRaisesRegex(ValueError, '8-bit RGB'):
            appearance(pixels.astype(np.float32))

    def test_hard_edges_count_the_five_pixel_neighborhood(self):
        pixels = np.zeros((8, 10, 3), np.uint8)
        pixels[:, 5:] = 99
        self.assertEqual(appearance(pixels)['hard_edges_pct'], 0)
        pixels[:, 5:] = 100
        self.assertEqual(appearance(pixels)['hard_edges_pct'], 40)
        pixels[:, 5:] = 255
        result = appearance(pixels)
        self.assertEqual(result['near_black_pct'], 50)
        self.assertEqual(result['near_white_pct'], 50)

    def test_float_path(self):
        self.check_path(.15)

    def test_byte_path(self):
        self.check_path(0)

    def test_selection_and_destinations(self):
        out = self.root / 'render'
        capture = self.root / 'capture'
        for values in ([], [4], [-1]):
            with self.assertRaises(ValueError):
                FeedbackProbe(capture, values).validate(4, out)
        with self.assertRaises(ValueError):
            FeedbackProbe(out / 'probe', [1]).validate(4, out)
        capture.mkdir()
        with self.assertRaises(FileExistsError):
            FeedbackProbe(capture, [1]).validate(4, out)
        self.assertFalse(out.exists())
