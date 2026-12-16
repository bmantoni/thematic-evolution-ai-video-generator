"""Routing and checkpoint regression tests for pre-FLUX color pulses."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from PIL import Image

import chain_flux
from modulate_video import modulation_config, schedule
from storyboard_timing import split_storyboard
from tests.test_checkpoint_resume import FakeComfy, WORKFLOW


class FeedbackPulseTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='flux-color-test-'))
        self.starter = self.root / 'starter.png'
        Image.new('RGB', (32, 32), (210, 75, 25)).save(self.starter)
        self.board = {
            'storyboard_version': 2, 'duration': 2, 'generation_fps': 4,
            'start_image': str(self.starter), 'music': {'bpm': 120},
            'timeline': [
                {'bar': 1, 'feedback_blend': 0, 'color_coherence': .5, 'seed': 123},
                {'seconds': .32, 'effects': [{'effect': 'hue_pulse', 'strength': 60,
                                              'decay_beats': 1, 'stage': 'pre_flux'}]},
                {'seconds': 1, 'effects': [{'effect': 'saturation_pulse', 'strength': .4}]},
            ],
        }

    def render(self, name, *, resume=False, interrupt_at=None):
        storyboard = self.root / 'storyboard.json'
        storyboard.write_text(json.dumps(self.board), encoding='utf-8')
        output = self.root / name
        args = ['chain_flux.py', '--storyboard', str(storyboard), '--output', str(output),
                '--workflow', str(WORKFLOW)]
        if resume:
            args.append('--resume')
        api = FakeComfy(interrupt_at)
        uploads = []

        def request(req, timeout):
            response = api.request(req, timeout)
            if urlsplit(req.full_url).path == '/upload/image':
                uploads.append(api.input.tobytes())
            return response

        with patch.object(sys, 'argv', args), patch.object(chain_flux.shutil, 'which', return_value=None), \
                patch.object(chain_flux.urllib.request, 'urlopen', side_effect=request):
            chain_flux.main()
        return uploads, json.loads((output / 'plan.json').read_text())

    def test_pulse_changes_only_flux_upload_at_generation_frame_boundaries(self):
        tinted, plan = self.render('tinted')
        post = schedule(modulation_config(self.board), 2)
        self.assertEqual([event[1] for event in post], ['saturation_pulse'])
        self.board['timeline'][1]['effects'][0].pop('stage')
        original, standard = self.render('standard')
        self.assertEqual([event[1] for event in schedule(modulation_config(self.board), 2)],
                         ['hue_pulse', 'saturation_pulse'])
        self.assertEqual([index for index, (a, b) in enumerate(zip(tinted, original)) if a != b], [1, 2])
        self.assertEqual(plan[1]['pre_flux_color']['hue_pulse'], 60)
        self.assertAlmostEqual(plan[2]['pre_flux_color']['hue_pulse'], 30)
        self.assertTrue(all('pre_flux_color' not in frame for frame in standard))
        # With blend zero, the direct tint must never enter the saved frame.
        for a, b in zip(sorted((self.root / 'tinted').glob('frame_*.png')),
                        sorted((self.root / 'standard').glob('frame_*.png'))):
            self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_resume_keeps_the_same_resolved_pulse(self):
        original, _ = self.render('original')
        with self.assertRaises(KeyboardInterrupt):
            self.render('partial', interrupt_at=2)
        resumed, _ = self.render('partial', resume=True)
        self.assertEqual(resumed, original[2:])

    def test_luminance_resume_and_legacy_plan(self):
        start, pulse, end = self.board['timeline']
        _, original = self.render('legacy')
        start['luminance_coherence'] = 0
        _, disabled = self.render('disabled')
        self.assertEqual(original, disabled)
        start.update(luminance_coherence=.15, feedback_blend=.55)
        end['luminance_coherence'] = 0
        uploads, plan = self.render('precision')
        self.assertEqual(plan[3]['luminance_coherence'], .15)
        self.assertNotIn('luminance_coherence', plan[4])
        with self.assertRaises(KeyboardInterrupt):
            self.render('interrupted', interrupt_at=2)
        start['luminance_coherence'] = .2
        with self.assertRaisesRegex(ValueError, 'Incompatible resume configuration'):
            self.render('interrupted', resume=True)
        start['luminance_coherence'] = .15
        resumed, _ = self.render('interrupted', resume=True)
        self.assertEqual(resumed, uploads[2:])

    def test_luminance_range(self):
        for value in (-.1, 1.1, True, None, '0.15', float('nan')):
            self.board['timeline'][0]['luminance_coherence'] = value
            with self.assertRaisesRegex(ValueError, 'luminance_coherence'):
                self.render('invalid')

    def test_luminance_uses_reference_and_rounds_once(self):
        import numpy as np
        from precision_feedback import stabilize
        pixels = np.full((2, 2, 3), 100, dtype=np.float32)
        generated = Image.new('RGB', (2, 2), (101,)*3)
        reference = Image.new('RGB', (2, 2), (201,)*3)
        result = stabilize(generated, pixels, reference, .75, 0, .15)
        self.assertEqual(result.getpixel((0, 0)), (116,)*3)
        same = stabilize(generated, pixels, generated, 1, .8, 1)
        self.assertEqual(same.tobytes(), generated.tobytes())

    def test_rejects_unsupported_pre_flux_effect(self):
        self.board['timeline'][1]['effects'][0]['effect'] = 'bloom_pulse'
        with self.assertRaisesRegex(ValueError, 'only supports'):
            split_storyboard(self.board)


if __name__ == '__main__':
    unittest.main()
