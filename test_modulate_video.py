"""Tests for beat scheduling, transforms, and the modulation CLI."""
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

from modulate_video import schedule, transform, values

ROOT = Path(__file__).resolve().parent


class MusicalTimingTests(unittest.TestCase):
    def test_validated_134_bpm_grid_and_output_frame(self):
        config = json.loads((ROOT / 'music_modulation.json').read_text())['music']
        events = schedule(config, 300)
        first = events[0]
        self.assertAlmostEqual(first[0], 16 * 60 / 134)
        self.assertEqual(first[1], 'saturation_pulse')
        self.assertEqual(math.floor(first[0] * 24 + .5), 172)
        self.assertEqual(values(events, 171 / 24, 24)['saturation_pulse'], 0)
        self.assertAlmostEqual(values(events, 172 / 24, 24)['saturation_pulse'], .35)
        self.assertEqual([(round(t * 134 / 240) + 1, strength)
                          for t, _, strength, _, _, manual in events if manual],
                         [(81, -25), (97, 30)])
        self.assertFalse(any(left <= t < right for t, *_, manual in events if not manual
                             for left, right in config['exclude_ranges']))

    def test_recurring_rules_use_offset_meter_and_half_open_exclusions(self):
        config = {'bpm': 120, 'beats_per_bar': 3, 'offset_seconds': .5,
                  'exclude_ranges': [[2, 3.5]],
                  'modulations': [{'every_bars': 1, 'effect': 'hue_pulse', 'strength': 10},
                                  {'every_bars': 2, 'effect': 'brightness_pulse', 'strength': .2}]}
        events = schedule(config, 5)
        self.assertEqual([(t, effect, manual) for t, effect, *_, manual in events],
                         [(3.5, 'brightness_pulse', False), (3.5, 'hue_pulse', False)])
        self.assertEqual(schedule(dict(config, enabled=False), 5), [])

    def test_manual_events_override_same_effect_and_ignore_exclusions(self):
        config = {'bpm': 120, 'offset_seconds': .5, 'exclude_ranges': [[4.5, 5]],
                  'modulations': [{'every_bars': 1, 'effect': 'hue_pulse', 'strength': 10},
                                  {'every_bars': 1, 'effect': 'brightness_pulse', 'strength': .2}],
                  'events': [{'bar': 2, 'effect': 'hue_pulse', 'strength': -20},
                             {'seconds': 4.5, 'effect': 'hue_pulse', 'strength': 25},
                             {'seconds': 6, 'effect': 'hue_pulse', 'strength': 100}]}
        events = schedule(config, 6)
        self.assertEqual([(t, effect, strength, manual) for t, effect, strength, _, _, manual in events],
                         [(2.5, 'brightness_pulse', .2, False), (2.5, 'hue_pulse', -20, True),
                          (4.5, 'hue_pulse', 25, True)])

    def test_attack_cosine_decay_and_overlapping_impulses(self):
        config = {'bpm': 120, 'events': [
            {'seconds': 1.06, 'effect': 'hue_pulse', 'strength': 20, 'attack_beats': 2, 'decay_beats': 4},
            {'seconds': 2.1, 'effect': 'hue_pulse', 'strength': -5},
        ]}
        events = schedule(config, 5)
        for time, expected in [(1, 0), (1.1, 0), (1.6, 10), (2.1, 15),
                               (3.1, 10), (4.1, 0)]:
            with self.subTest(time=time):
                self.assertAlmostEqual(values(events, time, 10)['hue_pulse'], expected)
        self.assertEqual(values(events, 2.1, 10)['zoom_pulse'], 0)


class TransformTests(unittest.TestCase):
    def test_zero_modulation_preserves_pixels(self):
        frame = np.arange(60, dtype=np.uint8).reshape(4, 5, 3)
        np.testing.assert_array_equal(transform(frame, values([], 0, 24)), frame)

    def test_hue_saturation_and_brightness_pixels(self):
        frame = np.array([[[0, 0, 200]]], dtype=np.uint8)
        for effect, amount, expected in [
            ('hue_pulse', -120, [200, 0, 0]),
            ('hue_pulse', 120, [0, 200, 0]),
            ('saturation_pulse', -.5, [100, 100, 200]),
            ('brightness_pulse', .5, [0, 0, 255]),
        ]:
            with self.subTest(effect=effect, amount=amount):
                result = transform(frame, dict(values([], 0, 24), **{effect: amount}))
                np.testing.assert_allclose(result[0, 0], expected, atol=1)
                self.assertEqual(result.dtype, np.uint8)
        np.testing.assert_array_equal(frame, [[[0, 0, 200]]])

    def test_zoom_and_rotation_keep_dimensions_and_cover_corners(self):
        frame = np.full((11, 19, 3), 24, dtype=np.uint8)
        frame[4:7, 8:11] = 220
        for effect in ({'zoom_pulse': .25}, {'rotation_pulse': 30}):
            with self.subTest(effect=effect):
                result = transform(frame, dict(values([], 0, 24), **effect))
                self.assertEqual(result.shape, frame.shape)
                self.assertEqual(result.dtype, frame.dtype)
                self.assertFalse(np.array_equal(result, frame))
                self.assertGreaterEqual(int(result.min()), 24)
                np.testing.assert_array_equal(result[5, 9], frame[5, 9])


@unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg is required for the video integration test')
class VideoIntegrationTests(unittest.TestCase):
    def test_cli_preserves_frame_count_and_rate_with_and_without_separate_audio(self):
        root = Path(tempfile.mkdtemp(prefix='music-modulation-test-'))
        source, audio = root / 'input.mp4', root / 'master.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi',
                        '-i', 'testsrc2=size=64x48:rate=24000/1001',
                        '-frames:v', '19', '-c:v', 'libx264', str(source)], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                        'sine=frequency=440:duration=0.4', str(audio)], check=True)
        original = source.read_bytes()
        config = root / 'music.json'
        config.write_text(json.dumps({'music': {'bpm': 134, 'events': [
            {'seconds': .1, 'effect': 'hue_pulse', 'strength': 18},
        ]}}), encoding='utf-8')
        for separate_audio in (False, True):
            with self.subTest(separate_audio=separate_audio):
                output = root / f'output-{separate_audio}.mp4'
                command = [sys.executable, '-B', str(ROOT / 'modulate_video.py'),
                           str(source), '--config', str(config), '--output', str(output)]
                if separate_audio:
                    command.extend(['--audio', str(audio)])
                result = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                capture = cv2.VideoCapture(str(output))
                try:
                    self.assertTrue(capture.isOpened())
                    self.assertAlmostEqual(capture.get(cv2.CAP_PROP_FPS), 24000 / 1001, places=3)
                    count = 0
                    while capture.read()[0]:
                        count += 1
                    self.assertEqual(count, 19)
                finally:
                    capture.release()
                repeated = subprocess.run(command, capture_output=True, text=True)
                self.assertNotEqual(repeated.returncode, 0)
        self.assertEqual(source.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
