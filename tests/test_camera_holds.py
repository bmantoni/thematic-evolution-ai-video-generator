"""Default blend compatibility, source-frame scheduling and camera-only holds."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import chain_flux
import precision_feedback
from checkpoint_store import Checkpoint
from render_validation import validate_storyboard
from storyboard_timing import hold_frames
from tests.test_checkpoint_resume import FakeComfy, WORKFLOW
from tools import cloud_render, render_progress
from tools.feedback_probe import FeedbackProbe


def read(path):
    return json.loads(path.read_bytes())


class HoldTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'starter.png'
        rng = np.random.default_rng(123)
        Image.fromarray(rng.integers(0, 256, (48, 64, 3), dtype=np.uint8)).save(self.src)
        self.board = dict(start_image=self.src.name, duration=2, generation_fps=4, output_fps=24,
                          timeline=[dict(seconds=0, zoom=1, seed=45, seed_mode='increment',
                                         denoise=.5, feedback_blend=.48)])
        self.first = self.board['timeline'][0]

    def render(self, name, *, resume=False, probe=None, stop=None):
        args = ['--storyboard', str(self.root / 'board.json'), '--workflow', str(WORKFLOW),
                '--skip-interpolation', '--output', str(self.root / name)]
        if resume:
            args.append('--resume')
        (self.root / 'board.json').write_text(json.dumps(self.board))
        api = FakeComfy()
        uploads = []
        def request(req, timeout):
            result = api.request(req, timeout)
            if '/upload/image' in req.full_url:
                uploads.append(api.input.copy())
            return result

        publish = Checkpoint.write_frame
        def write(cp, index, image):
            if index == stop:
                raise KeyboardInterrupt
            publish(cp, index, image)

        with patch.object(chain_flux.shutil, 'which', return_value=None), \
                patch.object(chain_flux.urllib.request, 'urlopen', side_effect=request), \
                patch.object(Checkpoint, 'write_frame', write):
            chain_flux.main(args, probe=probe)
        return api, uploads

    def frames(self, name):
        return [f.read_bytes() for f in sorted((self.root / name).glob('frame_*.png'))]

    def validate(self):
        return validate_storyboard(self.board, self.src.read_bytes(), {})

    def test_starter_skips_all_sampling_preserving_duration(self):
        self.first['hold'] = dict(anchor='starter', seconds=2)
        plan = self.validate()
        self.assertEqual((plan.generated_frames, plan.output_frames), (8, 48))
        self.assertEqual(render_progress.sampling_steps(plan, self.board), 0)
        api, uploads = self.render('still')
        self.assertEqual((api.samplers, uploads), ([], []))
        self.assertEqual(self.frames('still'), [self.src.read_bytes()]*8)

    def test_generated_anchor_release_and_seed_clock(self):
        self.board['timeline'] += [
            dict(seconds=.25, hold=dict(seconds=1)),
            dict(seconds=.5, prompt='landscape', steps=12, color_reference='current'),
            dict(seconds=1.25, prompt='cracks', denoise=.62)]
        plan = self.validate()
        self.assertEqual(render_progress.sampling_steps(plan, self.board), 2*20+3*12)
        api, uploads = self.render('out')
        self.assertEqual([s['seed'] for s in api.samplers], [45, 46, 50, 51, 52])
        self.assertEqual(api.prompts[2:], ['cracks']*3)
        self.assertEqual(api.samplers[2]['denoise'], .62)
        frames = self.frames('out')
        self.assertEqual(frames[1:5], [frames[1]]*4)
        with Image.open(self.root / 'out/frame_000004.png') as held:
            self.assertEqual(uploads[2].tobytes(), held.tobytes())
        self.assertNotEqual(frames[4], frames[5])

    def test_uses_one_resample_and_releases_from_last_view(self):
        self.first.update(hold=dict(anchor='starter', seconds=1.25), pan_x=.5/64)
        self.board['timeline'].append(dict(seconds=1.25, pan_x=0))
        _, uploads = self.render('pan')
        with Image.open(self.src) as src, Image.open(self.root/'pan/frame_000004.png') as p:
            # Four half-pixel pans add up to a lossless two-pixel shift.
            np.testing.assert_array_equal(np.asarray(src)[:, 2:], np.asarray(p)[:, :-2])
            self.assertEqual(uploads[0].tobytes(), p.tobytes())

    def test_checkpoint_rebuilds_moving_hold_and_preserves_reference(self):
        self.first.update(hold=dict(seconds=1.5), zoom=1.012, rotation=2,
                          luminance_coherence=.12, color_coherence=.2)
        self.board['timeline'].append(dict(seconds=.5, pan_y=.03, color_reference='current'))
        self.render('full')
        for index in (1, 3, 5, 6):
            name = f'stop{index}'
            with self.assertRaises(KeyboardInterrupt):
                self.render(name, stop=index)
            api, _ = self.render(name, resume=True)
            self.assertEqual(len(api.samplers), 2)
            self.assertEqual(self.frames(name), self.frames('full'))
        self.first['hold']['seconds'] = 1
        with self.assertRaisesRegex(ValueError, 'Incompatible resume'):
            self.render('full', resume=True)

    def test_unified_hold_and_adjacent_cues(self):
        self.board.update(storyboard_version=2, music=dict(enabled=False, bpm=120))
        self.first.update(hold=dict(anchor='starter', seconds=.5))
        self.board['timeline'].append(dict(bar=1, beat=2, hold=dict(seconds=1.5)))
        self.validate()
        api, _ = self.render('beats')
        self.assertEqual([s['seed'] for s in api.samplers], [47])

    def test_invalid_hold_fails_before_output(self):
        for spec in (2, {}, dict(seconds=True), dict(seconds=-2), dict(seconds=3),
                     dict(seconds=1, anchor='other'), dict(seconds=.25), dict(seconds=1, foo=1)):
            self.first['hold'] = spec
            with self.assertRaises(ValueError):
                self.validate()
            with self.assertRaises(ValueError):
                self.render('invalid')
        self.assertFalse((self.root / 'invalid').exists())
        for anchor in ('generated', 'starter'):
            with self.assertRaises(ValueError):
                hold_frames([dict(seconds=0, hold=dict(seconds=1)),
                             dict(seconds=.5, hold=dict(seconds=1, anchor=anchor))], 8, 4)

    def test_no_fake_generation_in_probe(self):
        self.first.update(hold=dict(anchor='starter', seconds=.5), luminance_coherence=.12)
        probe = FeedbackProbe(self.root/'probe', [0, 2], simulated=True)
        self.render('capture', probe=probe)
        first = probe.root/'frame_000000'
        self.assertEqual(read(first/'settings.json')['hold_anchor'], -1)
        self.assertFalse((first/'raw.png').exists())
        from tools.blend_replay import read_frame
        with self.assertRaisesRegex(ValueError, 'Held frames'):
            read_frame(first)
        frame = probe.root/'frame_000002'
        self.assertEqual(read(frame/'settings.json')['feedback_algorithm'], 'guarded-v1')
        _, _, _, outputs = read_frame(frame)
        with Image.open(frame/'corrected.png') as image:
            np.testing.assert_array_equal(outputs['stable'], np.asarray(image))

    def test_new_default_and_historical_resume(self):
        # Build an empty legacy checkpoint with the same inputs and no algorithm marker.
        init = Checkpoint.initialize
        def legacy(cp, config, *args):
            config.pop('feedback_algorithm')
            return init(cp, config, *args)
        for strength in (0, .12):
            self.first['luminance_coherence'] = strength
            old, new = f'old{strength}', f'new{strength}'
            with patch.object(Checkpoint, 'initialize', legacy), self.assertRaises(KeyboardInterrupt):
                self.render(old, stop=0)
            self.render(old, resume=True)
            self.render(new)
            self.assertEqual(read(self.root/new/'checkpoint.json')['compatibility']['feedback_algorithm'],
                             'guarded-v1')
            self.assertNotEqual(self.frames(old)[0], self.frames(new)[0])
            with Image.open(self.src) as src:
                generated = Image.blend(src, Image.new('RGB', src.size, (45, 128, 180)), .75)
                if not strength:
                    expected = Image.blend(src, generated, .48)
                else:
                    expected = precision_feedback.stabilize(generated, np.asarray(src, np.float32),
                                                            src, .48, 0, strength, guarded=False)
                with Image.open(self.root/old/'frame_000000.png') as frame:
                    self.assertEqual(expected.tobytes(), frame.tobytes())

    def test_older_release_explains_holds(self):
        pin = dict(mode='release', release=read(WORKFLOW.parent/'engine-versions.json')['v1.3.0'])
        with self.assertRaisesRegex(ValueError, 'predates camera holds'):
            cloud_render.check_release_limits(pin, self.validate(), 2)
