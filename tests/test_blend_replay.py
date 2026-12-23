"""Offline frequency analysis with synthetic inputs and recorded float checkpoints."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from precision_feedback import stabilize
from tools.blend_replay import METHODS, alternatives, gray, read_frame, replay
from tools.feedback_probe import FeedbackProbe


def edge(x):
    values = np.where(np.arange(128) < x, 45., 205.)
    return np.broadcast_to(values[None, :, None], (64, 128, 3)).astype(np.float32)


class FrequencyBands(unittest.TestCase):
    def test_identical_images_and_endpoints_are_unchanged(self):
        x, y = edge(60), edge(64)
        for weight, other in ((0, y), (1, y), (.4, x)):
            mix = x + weight * (other - x)
            result = dict(alternatives(x, other, mix, weight))
            self.assertEqual(set(result), set(METHODS) - {'current'})
            for out in result.values():
                np.testing.assert_array_equal(mix, out)

    def test_preserves_chroma_and_limits_overshoot_before_correction(self):
        rng = np.random.default_rng(4)
        a, b = rng.uniform(0, 255, (2, 48, 64, 3)).astype(np.float32)
        mix = a + .42 * (b - a)
        for name, out in alternatives(a, b, mix, .42):
            with self.subTest(name=name):
                self.assertTrue(np.isfinite(out).all())
                self.assertTrue(out.min() >= -1e-4 and out.max() <= 255.0001)
                self.assertTrue(np.all(gray(out) <= np.maximum(gray(a), gray(b)) + 1e-4))
                self.assertTrue(np.all(gray(out) >= np.minimum(gray(a), gray(b)) - 1e-4))
                self.assertLess(np.abs(np.diff(out - mix, axis=2)).max(), 1e-4)

    def test_guarded_choices_avoid_added_edge_reversals(self):
        a = edge(60)
        for shift in (1, 4, 10):
            b = edge(60 + shift)
            out = dict(alternatives(a, b, (a+b)/2, .5))
            for key in ('guarded', 'stable'):
                self.assertGreaterEqual(np.diff(out[key], axis=1).min(), -1e-4)
            if shift == 1:
                self.assertGreater(out['stable'][32, 60, 0], 125)
            else:
                self.assertLess(np.diff(out['local'], axis=1).min(), -1)

    def test_guard_limits_but_does_not_remove_all_weak_contours(self):
        for contrast in (20, 40, 80):
            for shift in (2, 4, 8):
                a, b = (45 + contrast*(edge(x)-45)/160 for x in (60, 60+shift))
                out = dict(alternatives(a, b, (a+b)/2, .5))
                self.assertGreater(np.diff(out['stable'], axis=1).min(), -2)

    def test_flat_patch_with_one_noisy_source(self):
        a = edge(128)
        b = a + np.random.default_rng(3).normal(0, 10, (64, 128, 1)).astype(np.float32)
        mix = (a+b)/2
        for x, y in ((a, b), (b, a)):
            out = dict(alternatives(x, y, mix, .5))
            np.testing.assert_allclose(out['stable'], mix, atol=1e-5)


class CapturedBlend(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.capture, self.target = self.root/'capture', self.root/'report'
        probe = FeedbackProbe(self.capture, [0, 1, 3], simulated=True)
        probe.validate(4, self.root/'render')
        rng = np.random.default_rng(9)
        ref = rng.integers(0, 256, (48, 64, 3), dtype=np.uint8)
        cue = dict(zoom=1.01, rotation=0, pan_x=0, pan_y=0, denoise=.4, feedback_blend=.48,
                   color_coherence=.32, luminance_coherence=.12)
        for i in sorted(probe.frames):
            camera = rng.uniform(0, 255, ref.shape).astype(np.float32)
            gen = rng.integers(0, 256, ref.shape, dtype=np.uint8)
            stages = dict(camera=camera, generated=gen, reference=ref)
            stages['corrected'] = stabilize(gen, camera, ref, .48, .32, .12, stages=stages, guarded=False)
            probe.save(i, cue, stages)
        self.frame = self.capture/'frame_000000'

    def test_exact_replay_and_gaps(self):
        replay(self.capture, self.target, [('Test', 0, 0, 25, 30)], 4)
        with (self.target/'measurements.csv').open() as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 3*2*len(METHODS))
        for r in rows:
            self.assertEqual(bool(r['change']), r['frame'] == '1')
        with Image.open(self.frame/'corrected.png') as a, \
                Image.open(self.target/self.frame.name/'current.png') as b:
            np.testing.assert_array_equal(np.asarray(a), np.asarray(b))
        html = (self.target/'index.html').read_text()
        self.assertNotIn('__STUDY__', html)
        self.assertIn('"simulated"', html)
        with self.assertRaises(FileExistsError):
            replay(self.capture, self.target, [], 4)

    def test_mismatched_capture_fails_before_report(self):
        cue = self.frame/'settings.json'
        settings = json.loads(cue.read_text())
        settings['feedback_blend'] = .9
        cue.write_text(json.dumps(settings))
        with self.assertRaisesRegex(ValueError, 'Blend mismatch'):
            replay(self.capture, self.target, [], 4)
        self.assertFalse(self.target.exists())

    def test_bad_bounds_and_non_float_input(self):
        with self.assertRaises(ValueError):
            replay(self.capture, self.capture/'inside', [], 4)
        with self.assertRaises(ValueError):
            replay(self.capture, self.target, [('Too big', 0, 0, 80, 60)], 4)
        cue = self.frame/'settings.json'
        cue.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'floating-point'):
            read_frame(self.frame)
