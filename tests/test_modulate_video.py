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

from modulate_video import BloomPersistence, schedule, transform, values

ROOT = Path(__file__).resolve().parents[1]


class MusicalTimingTests(unittest.TestCase):
    def test_validated_134_bpm_grid_and_output_frame(self):
        config = json.loads((ROOT / 'docs/examples/music_modulation_bloom.json').read_text())['music']
        events = schedule(config, 300)
        first = events[0]
        self.assertAlmostEqual(first[0], 16 * 60 / 134)
        self.assertEqual(first[1], 'saturation_pulse')
        self.assertEqual(math.floor(first[0] * 24 + .5), 172)
        self.assertEqual(values(events, 171 / 24, 24)['saturation_pulse'], 0)
        self.assertAlmostEqual(values(events, 172 / 24, 24)['saturation_pulse'], .35)
        self.assertEqual([(round(t * 134 / 240) + 1, strength)
                          for t, effect, strength, _, _, manual in events if manual and effect == 'hue_pulse'],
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


    def test_bloom_preset_preserves_baseline_and_peaks_at_bar_129(self):
        preset = json.loads((ROOT / 'docs/examples/music_modulation_bloom.json').read_text())['music']
        self.assertEqual(preset.pop('bloom_persistence_seconds'), .375)
        self.assertEqual([(rule['every_bars'], rule['effect'], rule['strength'])
                          for rule in preset['modulations']],
                         [(4, 'saturation_pulse', .35), (8, 'hue_pulse', 18),
                          (16, 'brightness_pulse', .18)])
        events = schedule(preset, 300)
        bar_seconds = 4 * 60 / 134
        onset = math.floor(124 * bar_seconds * 24 + .5) / 24
        for elapsed, expected in [(-1, 0), (0, 0), (2, 10.5), (4, 21), (6, 10.5), (8, 0)]:
            with self.subTest(bars_since_onset=elapsed):
                amount = values(events, onset + elapsed * bar_seconds, 24)['bloom_pulse']
                self.assertAlmostEqual(amount, expected)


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

    def test_bloom_spreads_highlights_and_leaves_dark_frames_unchanged(self):
        frame = np.full((48, 64, 3), 24, dtype=np.uint8)
        frame[21:27, 29:35] = [255, 200, 20]
        intensities = []
        for strength in (.5, 2):
            result = transform(frame, dict(values([], 0, 24), bloom_pulse=strength))
            self.assertEqual(result.shape, frame.shape)
            self.assertEqual(result.dtype, frame.dtype)
            np.testing.assert_array_equal(result[0, 0], frame[0, 0])
            intensities.append(int(result[24, 28, 0]))
        self.assertLess(24, intensities[0])
        self.assertLess(intensities[0], intensities[1])
        dark = np.full_like(frame, 100)
        np.testing.assert_array_equal(transform(dark, dict(values([], 0, 24), bloom_pulse=2)), dark)

    def test_bloom_afterimage_crosses_cut_and_decays_without_frame_feedback(self):
        old = np.zeros((48, 64, 3), dtype=np.uint8)
        new = old.copy()
        old[20:28, 12:20] = 255
        new[20:28, 44:52] = 255
        pulse = dict(values([], 0, 24), bloom_pulse=21)
        state = BloomPersistence(.125, 24)
        transform(old, pulse, state)
        first, second, third = [transform(new, pulse, state) for _ in range(3)]
        self.assertGreater(first[24, 16, 0], second[24, 16, 0])
        self.assertGreater(second[24, 16, 0], third[24, 16, 0])
        self.assertAlmostEqual(int(third[24, 16, 0]), 191, delta=1)
        self.assertEqual(first[24, 48, 0], 255)
        self.assertEqual(transform(new, pulse)[24, 16, 0], 0)
        np.testing.assert_array_equal(transform(new, values([], 0, 24), state), new)
        self.assertIsNone(state.previous)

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
