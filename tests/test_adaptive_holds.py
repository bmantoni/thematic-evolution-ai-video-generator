"""Adaptive holds on the local recursive rendering path."""
import io
import json
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from tools.adaptive_holds import schedule
from tools.scene_selection import Search
from tests import test_camera_holds as camera
from tests.test_checkpoint_resume import FakeComfy, png_bytes


SPEC = dict(search_seconds=1.25, hold_seconds=1)


class AdaptiveRender(unittest.TestCase):
    def setUp(self):
        self.case = camera.HoldTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.events = self.case.board['timeline']
        self.events.extend([dict(seconds=.25, adaptive_hold=SPEC.copy()),
                            dict(seconds=1.5, prompt='new scene', denoise=.74)])

    def decisions(self, name):
        return json.loads((self.case.root / name / 'adaptive-holds.json').read_bytes())

    def selected(self, name, **kwargs):
        # Keep the real selector, camera and checkpoint code. Give the fake
        # sampler a reliably visible transition and a 50% drop on the next tick.
        def signal(search, row, image):
            row.update(change=12 if row['frame'] == 1 else 6, consistency=.3, fine=2, mid=5)
            return search.rate(row, .6)
        with patch.object(Search, 'observe', signal):
            return self.case.render(name, **kwargs)

    def test_real_selector_uses_new_layout_and_persists_an_anchor(self):
        # Switch the large-scale shape while retaining a textured surface.
        y, x = np.indices((48, 64))
        texture = ((x // 3 + y // 3) % 2) * 40
        scenes = [Image.fromarray((40 + texture + 110 * mask).astype('uint8')).convert('RGB')
                  for mask in (x > 32, y > 24)]
        self.case.first.update(feedback_blend=1)
        original = FakeComfy.request

        def generate(api, req, timeout):
            if '/view?' in req.full_url:
                return io.BytesIO(png_bytes(scenes[int(len(api.samplers) > 1)]))
            return original(api, req, timeout)

        with patch.object(FakeComfy, 'request', generate):
            api, _ = self.case.render('real')
        window, = self.decisions('real')
        self.assertEqual((window['choice'], window['skipped']), (2, 3))
        self.assertEqual(len(api.samplers), 5)
        self.assertTrue(window['rows'][-1]['chosen'])
        self.assertEqual(window['rows'][-1]['easing'], 1)

    def test_anchor_camera_and_new_prompt_on_release(self):
        api, uploads = self.selected('auto')
        self.assertEqual([v['seed'] for v in api.samplers], [45, 46, 47, 51, 52])
        self.assertEqual(api.prompts[-2:], ['new scene']*2)
        frames = self.case.frames('auto')
        self.assertEqual(frames[2:6], [frames[2]]*4)
        with Image.open(io.BytesIO(frames[5])) as last_held:
            self.assertEqual(uploads[-2].tobytes(), last_held.tobytes())
        window, = self.decisions('auto')
        self.assertEqual((window['choice'], window['skipped']), (2, 3))

    def test_recovery_before_during_and_after_hold(self):
        self.case.first.update(zoom=1.015, rotation=2, pan_y=.02, luminance_coherence=.1)
        self.selected('reference')
        for i in (1, 2, 3, 5, 6, 7):
            name = f'interrupt{i}'
            with self.assertRaises(KeyboardInterrupt):
                self.selected(name, stop=i)
            api, _ = self.selected(name, resume=True)
            self.assertEqual([v['seed'] for v in api.samplers],
                             [45+j for j in (0, 1, 2, 6, 7) if j >= i])
            self.assertEqual(self.case.frames(name), self.case.frames('reference'))
            self.assertEqual(self.decisions(name), self.decisions('reference'))
        self.events[1]['adaptive_hold']['hold_seconds'] = .5
        with self.assertRaisesRegex(ValueError, 'Incompatible resume'):
            self.selected('reference', resume=True)

    def test_abstention_does_not_change_pixels(self):
        with patch('tools.scene_selection.difference', return_value=0):
            api, _ = self.case.render('pass')
        self.assertEqual(len(api.samplers), 8)
        self.assertIsNone(self.decisions('pass')[0]['choice'])
        self.events.pop(1)
        self.case.render('off')
        self.assertEqual(self.case.frames('off'), self.case.frames('pass'))
        self.assertFalse((self.case.root/'off'/'adaptive-holds.json').exists())

    def test_search_stops_at_boundary_and_rearms(self):
        self.events[1]['adaptive_hold'] = dict(search_seconds=1, hold_seconds=1)
        self.events.append(dict(seconds=1.25, adaptive_hold=dict(search_seconds=.75, hold_seconds=.75)))
        def signal(search, row, image):
            row.update(change=12 if row['frame'] in (1, 5) else 6, consistency=.3, fine=2, mid=5)
            return search.rate(row, .6)
        with patch.object(Search, 'observe', signal):
            api, _ = self.case.render('two')
        self.assertEqual([(w['choice'], w['skipped']) for w in self.decisions('two')], [(2, 2), (6, 1)])
        self.assertEqual([v['seed'] for v in api.samplers], [45, 46, 47, 50, 51])

    def test_elaboration_runs_generation_and_releases_on_time(self):
        self.case.first.update(prompt='spiral', denoise=.7, feedback_blend=.85)
        self.events[1]['adaptive_hold']['elaboration_prompt'] = 'light traces the rim'
        api, uploads = self.selected('living')
        self.assertEqual([r['seed'] for r in api.samplers], list(range(45, 53)))
        self.assertEqual(api.prompts, ['spiral']*3 + ['light traces the rim']*2 +
                         ['spiral'] + ['new scene']*2)
        decision, = self.decisions('living')
        self.assertEqual((decision['choice'], decision['skipped']), (2, 0))
        steps = decision['evolution']
        self.assertEqual([r['phase'] for r in steps], ['settle', 'elaborate', 'release'])
        self.assertEqual([r['denoise'] for r in steps],
                         [r['denoise'] for r in api.samplers[3:6]])
        self.assertLess(steps[0]['denoise'], steps[-1]['denoise'])
        self.assertLess(steps[0]['feedback_blend'], steps[-1]['feedback_blend'])
        self.assertGreater(steps[0]['anchor_weight'], steps[-1]['anchor_weight'])
        self.assertEqual(api.samplers[6]['denoise'], .74)
        # Check the actual recursive upload against the selected anchor and
        # previous generated frame. This board has an identity camera.
        from precision_feedback import feedback_mix, rgb
        frames = self.case.frames('living')
        with Image.open(io.BytesIO(frames[2])) as anchor, Image.open(io.BytesIO(frames[3])) as prev:
            expected = rgb(feedback_mix(prev, anchor, steps[1]['anchor_weight']))
            self.assertEqual(expected.tobytes(), uploads[4].tobytes())
            self.assertNotEqual(expected.tobytes(), prev.tobytes())
        with Image.open(io.BytesIO(frames[5])) as last:
            self.assertEqual(last.tobytes(), uploads[6].tobytes())
        plan = json.loads((self.case.root/'living'/'plan.json').read_bytes())
        self.assertEqual(plan[3]['denoise'], .7)

    def test_moving_anchor_restored_in_any_phase(self):
        self.case.first.update(zoom=1.019, pan_x=.01, rotation=1.2,
                               luminance_coherence=.10, color_coherence=.2)
        spec = self.events[1]['adaptive_hold']
        spec['elaboration_prompt'] = 'small ripples'
        self.selected('full')
        for i in (2, 3, 4, 5, 6):
            name = f'rebuild{i}'
            with self.assertRaises(KeyboardInterrupt):
                self.selected(name, stop=i)
            api, _ = self.selected(name, resume=True)
            self.assertEqual([r['seed'] for r in api.samplers], list(range(45+i, 53)))
            self.assertEqual(self.case.frames(name), self.case.frames('full'))
            self.assertEqual(self.decisions(name), self.decisions('full'))
        spec['elaboration_prompt'] = 'different prompt'
        with self.assertRaisesRegex(ValueError, 'Incompatible resume'):
            self.selected('full', resume=True)

    def test_elaboration_abstention_and_validation(self):
        spec = self.events[1]['adaptive_hold']
        for invalid in ('', '  ', None, True, [], {}):
            spec['elaboration_prompt'] = invalid
            with self.assertRaisesRegex(ValueError, 'elaboration_prompt'):
                self.case.render('bad')
        spec['elaboration_prompt'] = 'faint reflection'
        with patch('tools.scene_selection.difference', return_value=0):
            api, _ = self.case.render('pass')
        self.assertNotIn('faint reflection', api.prompts)
        self.events.pop(1)
        self.case.render('baseline')
        self.assertEqual(self.case.frames('pass'), self.case.frames('baseline'))

    def test_mixed_windows_keep_earlier_camera_hold(self):
        self.events[1]['adaptive_hold'] = dict(search_seconds=1, hold_seconds=1)
        self.events.append(dict(seconds=1.25, adaptive_hold=dict(search_seconds=.75,
                                hold_seconds=.75, elaboration_prompt='ripples')))
        def signal(search, row, image):
            row.update(change=12 if row['frame'] in (1, 5) else 6, consistency=.3, fine=2, mid=5)
            return search.rate(row, .6)
        with patch.object(Search, 'observe', signal):
            api, _ = self.case.render('mixed')
        decisions = self.decisions('mixed')
        self.assertEqual([(d['choice'], d['skipped']) for d in decisions], [(2, 2), (6, 0)])
        self.assertEqual([v['seed'] for v in api.samplers], [45, 46, 47, 50, 51, 52])
        from tools.hold_easing import boundaries
        plan = json.loads((self.case.root/'mixed'/'plan.json').read_bytes())
        self.assertEqual(boundaries(plan, decisions), [(1, 2, 5)])

    def test_explicit_hold_conflict_and_bad_settings_fail_before_render(self):
        self.events.append(dict(seconds=.75, hold=dict(seconds=.5)))
        with self.assertRaisesRegex(ValueError, 'explicit holds'):
            self.case.render('invalid')
        self.events.pop()
        for spec in (None, {}, dict(SPEC, hold_seconds=True), dict(SPEC, hold_seconds=.1),
                     dict(SPEC, search_seconds=-1), dict(SPEC, search_seconds=2),
                     dict(SPEC, extra=2), dict(hold_seconds=.5, search_seconds=.5)):
            self.events[1]['adaptive_hold'] = spec
            with self.assertRaises(ValueError):
                self.case.render('invalid')
        self.assertFalse((self.case.root / 'invalid').exists())

    def test_static_plan_has_policy_only_for_opted_in_frames(self):
        plan = [{} for _ in range(8)]
        schedule(self.events, plan, 4)
        self.assertEqual([i for i, v in enumerate(plan) if v], [1])
        self.assertEqual(plan[1]['adaptive_hold'], dict(algorithm='first-ready-v1', end=6, frames=4))
        with self.assertRaises(ValueError):
            self.case.validate()  # Hosted bundle policy has no adaptive holds yet.
