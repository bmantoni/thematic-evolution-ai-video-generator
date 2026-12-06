"""Tests for opt-in eased camera rates at generation frame boundaries."""

from ast import literal_eval
import contextlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import chain_flux

ROOT = Path(__file__).resolve().parents[1]


def plan(timeline, *, easing=None, unified=False):
    storyboard = {'duration': 3, 'generation_fps': 4, 'timeline': timeline}
    if easing is not None:
        storyboard['camera_easing'] = easing
    if unified:
        storyboard.update(storyboard_version=2, music={'bpm': 120})
    root = Path(tempfile.mkdtemp(prefix='camera-plan-'))
    config = root / 'storyboard.json'
    config.write_text(json.dumps(storyboard), encoding='utf-8')
    argv = ['chain_flux.py', '--storyboard', str(config), '--dry-run',
            '--workflow', str(ROOT / 'flux-fp16-image-to-image.json')]
    output = io.StringIO()
    with patch.object(sys, 'argv', argv), contextlib.redirect_stdout(output):
        chain_flux.main()
    return [literal_eval(line.split(' ', 2)[2]) for line in output.getvalue().splitlines()]


class CameraEasingTests(unittest.TestCase):
    def test_first_frame_is_direct_and_camera_channels_ease_together(self):
        timeline = [{'seconds': 0, 'zoom': 1.05, 'pan_x': .02, 'rotation': -8},
                    {'seconds': .8, 'zoom': 1.30, 'pan_x': -.02, 'pan_y': .04,
                     'rotation': 8, 'prompt': 'new theme', 'denoise': .5}]
        eased = plan(timeline, easing={'duration_seconds': 1})
        self.assertEqual(eased[0]['zoom'], 1.05)
        self.assertEqual(eased[4]['zoom'], 1.05)
        self.assertEqual(eased[4]['prompt'], 'new theme')
        self.assertEqual(eased[4]['denoise'], .5)
        self.assertAlmostEqual(eased[6]['zoom'], math.sqrt(1.05 * 1.30))
        self.assertAlmostEqual(eased[6]['pan_x'], 0)
        self.assertAlmostEqual(eased[6]['pan_y'], .02)
        self.assertAlmostEqual(eased[6]['rotation'], 0)
        self.assertEqual(eased[8]['zoom'], 1.30)
        self.assertEqual(eased[8]['rotation'], 8)
        self.assertEqual(plan(timeline)[4]['zoom'], 1.30)

    def test_larger_scale_change_has_higher_mid_ramp_rate(self):
        def samples(target):
            return plan([{'seconds': 0, 'zoom': 1.05}, {'seconds': 1, 'zoom': target}],
                        easing={'duration_seconds': 1})

        large, small = samples(1.30), samples(1.10)
        def rate(frames, a, b):
            return math.log(frames[b]['zoom'] / frames[a]['zoom'])
        self.assertGreater(rate(large, 5, 6), rate(small, 5, 6))
        self.assertGreater(rate(large, 5, 6), rate(large, 4, 5))
        self.assertGreater(rate(large, 6, 7), rate(large, 7, 8))

    def test_retarget_is_continuous_and_repeated_targets_do_not_restart(self):
        timeline = [{'seconds': 0, 'zoom': 1.05}, {'seconds': 1, 'zoom': 1.30},
                    {'seconds': 1.25, 'zoom': 1.30}, {'seconds': 1.5, 'zoom': 1}]
        eased = plan(timeline, easing={'duration_seconds': 1})
        uninterrupted = plan(timeline[:2], easing={'duration_seconds': 1})
        self.assertEqual(eased[6]['zoom'], uninterrupted[6]['zoom'])
        self.assertLess(eased[7]['zoom'], eased[6]['zoom'])
        self.assertEqual(eased[10]['zoom'], 1)

    def test_beats_and_seconds_produce_identical_camera_plan(self):
        timeline = [{'bar': 1, 'zoom': 1.02}, {'bar': 1, 'beat': 3, 'zoom': 1}]
        beats = plan(timeline, easing={'duration_beats': 2}, unified=True)
        seconds = plan(timeline, easing={'duration_seconds': 1}, unified=True)
        self.assertEqual(beats, seconds)

    def test_invalid_camera_durations_are_rejected(self):
        for config in ({}, {'duration_beats': 2, 'duration_seconds': 1},
                       {'duration_seconds': 0}, {'duration_seconds': '1'},
                       {'duration_seconds': float('inf')}, {'duration_beats': 2}):
            with self.subTest(config=config), self.assertRaises(ValueError):
                chain_flux.camera_easing_seconds({'camera_easing': config})


if __name__ == '__main__':
    unittest.main()
