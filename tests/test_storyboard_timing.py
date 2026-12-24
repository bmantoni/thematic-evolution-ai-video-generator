"""Unified timing, compatibility, and stage-routing regression tests."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import chain_flux
from modulate_video import BloomPersistence, PROVENANCE_TAG, modulation_config, schedule, source_metadata, transform, values
from storyboard_timing import MusicalClock, generation_due, output_frame, split_storyboard
from tests.test_checkpoint_resume import FakeComfy

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


class TimingTests(unittest.TestCase):
    def test_musical_clock_duration_offset_and_frame_rounding(self):
        clock = MusicalClock.from_config({'bpm': 120, 'beats_per_bar': 3, 'offset_seconds': .25}, strict=True)
        moment = clock.seconds_at({'bar': 2, 'beat': 2.5})
        self.assertEqual(moment, clock.seconds_at({'seconds': 2.5}))
        self.assertEqual(clock.seconds_at({'bar': 1}), .25)
        self.assertFalse(generation_due(.16, 0, 4))
        self.assertTrue(generation_due(.16, 1, 4))
        self.assertEqual(output_frame(.16, 24), 4)
        self.assertEqual(output_frame(.125, 4), 1)
        config = {'storyboard_version': 2, 'duration_bars': 2, 'music': {'bpm': 120, 'beats_per_bar': 3,
                   'offset_seconds': .25, 'exclude_ranges': [[{'bar': 2}, {'bar': 3}]]}}
        self.assertEqual(split_storyboard(config)[0], 3)
        self.assertEqual(split_storyboard(config)[2]['exclude_ranges'], [[1.75, 3.25]])

    def test_invalid_and_ambiguous_timing(self):
        base = {'storyboard_version': 2, 'duration': 10, 'music': {'bpm': 134}}
        for update in ({'duration_bars': 4}, {'duration': 0}, {'duration': float('nan')},
                       {'music': {'bpm': True}}, {'music': {'bpm': 134, 'beats_per_bar': 3.5}},
                       {'music': {'bpm': 134, 'events': []}}, {'storyboard_version': 3}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                split_storyboard({**base, **update})
        for trigger in ({'bar': 0}, {'bar': 1.5}, {'bar': 2, 'beat': 5},
                        {'seconds': 2, 'bar': 1}, {'seconds': 2, 'beat': 1},
                        {'beat': 1}, {'seconds': '2'}, {'bar': 2, 'effects': [{'seconds': 1}]}):
            with self.subTest(trigger=trigger), self.assertRaises(ValueError):
                split_storyboard({**base, 'timeline': [trigger]})

    def test_mixed_entries_route_only_their_own_controls(self):
        config = {'storyboard_version': 2, 'duration': 6, 'music': {
            'bpm': 120, 'modulations': [{'every_bars': 1, 'effect': 'hue_pulse', 'strength': 10}]},
            'timeline': [
                {'bar': 2, 'denoise': .8, 'color_reference': 'current',
                 'effects': [{'effect': 'hue_pulse', 'strength': -20}]},
                {'seconds': 2, 'denoise': .7},
                {'bar': 3, 'effects': [{'effect': 'brightness_pulse', 'strength': .2}]},
            ]}
        _, generation, music = split_storyboard(config)
        self.assertEqual(generation, [{'seconds': 2, 'denoise': .8, 'color_reference': 'current'},
                                      {'seconds': 2, 'denoise': .7}])
        self.assertEqual([(t, e, s, manual) for t, e, s, _, _, manual in schedule(music, 6)],
                         [(2, 'hue_pulse', -20, True), (4, 'brightness_pulse', .2, True),
                          (4, 'hue_pulse', 10, False)])

    def test_production_schedule_and_bloom_afterimage_match_legacy(self):
        legacy = load('docs/examples/music_modulation_bloom.json')['music']
        unified = modulation_config(load('samples/storyboard_unified_134bpm.json'))
        old, new = schedule(legacy, 301), schedule(unified, 301)
        self.assertEqual(old, new)
        self.assertEqual(old, schedule(modulation_config({'music': legacy}), 301))
        self.assertEqual(legacy['bloom_persistence_seconds'], unified['bloom_persistence_seconds'])
        a = BloomPersistence(legacy['bloom_persistence_seconds'], 24)
        b = BloomPersistence(unified['bloom_persistence_seconds'], 24)
        for frame in range(5500, 5510):
            image = np.zeros((32, 32, 3), dtype=np.uint8)
            x = 3 if frame < 5505 else 20
            image[10:19, x:x+7] = [255, 201, 170]
            before = transform(image, values(old, frame/24, 24), a)
            after = transform(image, values(new, frame/24, 24), b)
            np.testing.assert_array_equal(before, after)


class PipelineTests(unittest.TestCase):
    def test_full_run_routes_generation_then_interpolation_then_modulation(self):
        root = Path(tempfile.mkdtemp(prefix='unified-routing-'))
        starter = root / 'starter.png'
        Image.new('RGB', (32, 32), 'gold').save(starter)
        (root / 'rife-v4').mkdir()
        rife = root / 'rife.exe'
        rife.touch()
        story = root / 'story.json'
        story.write_text(json.dumps({
            'storyboard_version': 2, 'duration': 1, 'start_image': str(starter),
            'interpolation': {'enabled': True, 'rife': str(rife)},
            'music': {'bpm': 120}, 'timeline': [
                {'bar': 1, 'prompt': 'seed'},
                {'bar': 1, 'beat': 2, 'prompt': 'climax', 'denoise': .8,
                 'effects': [{'effect': 'bloom_pulse', 'strength': 21}]},
            ],
        }), encoding='utf-8')
        out = root / 'render'
        args = ['chain_flux.py', '--storyboard', str(story), '--workflow',
                str(ROOT / 'flux-fp16-image-to-image.json'), '--output', str(out), '--modulate']
        api = FakeComfy()
        with patch.object(sys, 'argv', args), patch.object(chain_flux.shutil, 'which', return_value='ffmpeg'), \
                patch.object(chain_flux.urllib.request, 'urlopen', side_effect=api.request), \
                patch.object(chain_flux.subprocess, 'run') as run:
            def stage(command, **kwargs):
                if command[0] == 'ffmpeg':
                    Path(command[-1]).touch()
            run.side_effect = stage
            chain_flux.main()
        self.assertEqual(api.prompts, ['seed', 'seed', 'climax', 'climax'])
        self.assertEqual(len(list(out.glob('frame_*.png'))), 4)
        concat, modulation = [call.args[0] for call in run.call_args_list][1:]
        self.assertEqual(Path(concat[1]).name, 'interpolate_frames.py')
        self.assertEqual(concat[-2:], ['--video-name', 'interpolated_24fps.mp4'])
        self.assertEqual(Path(modulation[1]).name, 'modulate_video.py')
        self.assertEqual(Path(modulation[2]), out / 'interpolated_24fps.mp4')
        self.assertEqual(json.loads(Path(modulation[4]).read_text()), json.loads(story.read_text()))

    @unittest.skipUnless(shutil.which('ffmpeg'), 'Requires FFmpeg')
    def test_modulation_only_reuses_input_and_rejects_tagged_output(self):
        root = Path(tempfile.mkdtemp(prefix='unified-modulation-'))
        source, output, config = (root / name for name in ('source.mp4', 'modulated.mp4', 'story.json'))
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=32x32:rate=24',
                        '-frames:v', '8', '-c:v', 'libx264', str(source)], check=True)
        original = source.read_bytes()
        config.write_text(json.dumps({'storyboard_version': 2, 'duration': 1, 'music': {'bpm': 134},
                                     'timeline': [{'bar': 1, 'effects': [{'effect': 'bloom_pulse', 'strength': 21}]}]}))
        cli = [sys.executable, '-B', str(ROOT / 'modulate_video.py')]
        subprocess.run([*cli, str(source), '--config', str(config), '--output', str(output)],
                       check=True, capture_output=True)
        self.assertEqual(source.read_bytes(), original)
        self.assertIn(PROVENANCE_TAG + '=', source_metadata('ffmpeg', output))
        result = subprocess.run([*cli, str(output), '--config', str(config)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('already modulated', result.stderr)
        self.assertFalse((root / 'modulated_modulated.mp4').exists())


if __name__ == '__main__':
    unittest.main()
