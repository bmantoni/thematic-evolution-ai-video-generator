"""Regression checks for offline shape timing with independent camera motion."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from checkpoint_store import Checkpoint, signature
from tools import hold_easing as ease


class Curves(unittest.TestCase):
    def test_anchor_cue_duration_and_source_ticks(self):
        holds = [(32, 40, 48), (48, 52, 60)]
        ticks = np.arange(384)
        for m in ease.MODES:
            sampled = ease.retiming(64, 6, holds, m)
            self.assertTrue(np.all(np.diff(sampled) > 0))
            for k in (0, 32, 40, 46, 48, 52, 58, 60, 63):
                self.assertEqual(sampled[6*k], k*6)
            self.assertEqual(sampled[-1], 383)
            if m != 'wide':
                np.testing.assert_array_equal(sampled[::6], ticks[::6])
            if m == 'original':
                np.testing.assert_array_equal(sampled, ticks)

    def test_eases_into_anchor_and_out_of_hold(self):
        for m in ('locked', 'wide'):
            sampled = ease.retiming(64, 6, [(32, 40, 48)], m)
            self.assertLess(240 - sampled[239], .4)
            # The wider release starts one interval earlier in the held region.
            start = (46 if m == 'wide' else 47) * 6
            self.assertLess(sampled[start+1] - 47*6, .4)
            np.testing.assert_array_equal(sampled[240:start+1], np.arange(240, start+1))
            np.testing.assert_array_equal(sampled[288:], np.arange(288, 384))

    def test_short_and_final_hold_preserve_other_cues(self):
        sampled = ease.retiming(6, 4, [(2, 3, 6)], 'wide')
        np.testing.assert_array_equal(sampled[:9], np.arange(9))
        np.testing.assert_array_equal(sampled[12:], np.arange(12, 24))

    def test_validate_decisions_and_allow_abstention(self):
        plan = [{} for _ in range(10)]
        for first in (1, 5):
            plan[first]['adaptive_hold'] = dict(end=first+4, frames=4)
        first = dict(first=1, end=5, choice=None, skipped=0)
        second = dict(first=5, end=9, choice=6, skipped=2)
        self.assertEqual(ease.boundaries(plan, [first, second]), [(5, 6, 9)])
        for bad in (dict(skipped=3), dict(end=10), dict(choice=5), dict(first=4)):
            with self.assertRaises(ValueError):
                ease.boundaries(plan, [first, dict(second, **bad)])
        with self.assertRaises(ValueError):
            ease.boundaries(plan, [first])

    def test_camera_advances_independently_in_either_direction(self):
        width = 64
        pixels = np.random.default_rng(1).integers(0, 256, (32, width, 3), dtype=np.uint8)
        cue = dict(zoom=1, rotation=0, pan_x=4/width, pan_y=0)
        steps = ease.camera_steps([cue]*5, pixels, 4)
        def frame(i):
            return np.roll(pixels, -i, axis=1)
        for source in (2.2, 6, 9.8):
            got = ease.sample(frame, steps, 6, source)
            np.testing.assert_array_equal(got[:, 10:-10], frame(6)[:, 10:-10])
        self.assertEqual(ease.change(frame(4)[:, :, 0], frame(5)[:, :, 0], steps[5]), 0)


class Inputs(unittest.TestCase):
    def test_wrong_interpolation_and_existing_output_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'run'
            root.mkdir()
            plan = [{}, {'adaptive_hold': dict(end=4, frames=2)}, {}, {}]
            (root/'plan.json').write_text(json.dumps(plan))
            (root/'adaptive-holds.json').write_text(json.dumps([
                dict(first=1, end=4, choice=2, skipped=1)]))
            cp = Checkpoint(root)
            img = Image.new('RGB', (48, 32), 'blue')
            cp.initialize(dict(plan=signature(plan), generation_fps=4, output_fps=8), img)
            for i in range(4):
                cp.write_frame(i, img)
            folder = root/'interpolated_8fps'
            folder.mkdir()
            for i in range(8):
                (img if i != 4 else Image.new('RGB', img.size, 'red')).save(folder/f'{i+1:08d}.png')
            with patch.object(ease, 'encode') as encoder:
                target = Path(tmp)/'report'
                with self.assertRaisesRegex(ValueError, 'source frame 2'):
                    ease.study(root, target)
                self.assertFalse(target.exists())
                for path in (root/'child', Path(tmp)):
                    with self.assertRaisesRegex(ValueError, 'new report'):
                        ease.study(root, path)
                encoder.assert_not_called()
