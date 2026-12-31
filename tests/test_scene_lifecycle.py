"""Exercise the scene clock through the same recursive loop as ordinary storyboards."""
import json
import unittest
from unittest.mock import Mock, patch

import numpy as np

import precision_feedback
from checkpoint_store import Checkpoint
from storyboard_timing import split_storyboard
from tests import test_camera_holds as camera
from tools import cloud_render
from tools.scene_lifecycle import schedule
from tools.scene_readiness import CLIP, TIMING
from tools.scene_selection import Search


class Scenes(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch('tools.scene_readiness.mode', return_value=TIMING))
        self.case = camera.HoldTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.board = self.case.board
        self.events = [dict(seconds=0, scene='wolf', seed_mode='increment', seed=45),
                       dict(seconds=3, scene='cavern', elaboration_prompt='veins of light')]
        self.board.update(duration=6, timeline=self.events)

    def log(self, name):
        return json.loads((self.case.root / name / 'adaptive-holds.json').read_bytes())

    def run_scene(self, name, **kwargs):
        def signal(search, row, image):
            row.update(change=12 if row['frame'] == 12 else 6, consistency=.3, fine=2, mid=5)
            return search.rate(row, .6)
        with patch.object(Search, 'observe', signal):
            return self.case.render(name, **kwargs)[0]

    def test_smooth_opening_new_scene_and_release_without_extra_calls(self):
        api = self.run_scene('scenes')
        self.assertEqual([s['seed'] for s in api.samplers], list(range(45, 69)))
        self.assertEqual(api.prompts[:16], ['wolf']*12 + ['cavern']*4)
        self.assertEqual(api.prompts[16], 'veins of light')
        self.assertEqual(api.prompts[-1], 'cavern')
        first, second = self.log('scenes')
        self.assertEqual([r['choice'] for r in (first, second)], [0, 15])
        for window in (first, second):
            self.assertEqual(window['skipped'], 0)
            steps = window['evolution']
            self.assertEqual(list(dict.fromkeys(s['phase'] for s in steps)),
                             ['settle', 'elaborate', 'release'])
            self.assertLess(steps[-1]['anchor_weight'], steps[2]['anchor_weight'])
        self.assertEqual(first['evolution'][-1]['frame'], 11)
        # Ease out of the opening toward the milder start of the new ramp.
        self.assertGreater(first['evolution'][-1]['denoise'], first['evolution'][-3]['denoise'])
        self.assertLess(first['evolution'][-1]['denoise'], api.samplers[12]['denoise'])

    def test_resume_reconstructs_the_same_scene_and_guidance(self):
        self.events[0].update(zoom=1.01, pan_y=.02, rotation=1.0)
        self.run_scene('all')
        for stop in [6, 13, 17, 23]:
            name = f'partial{stop}'
            with self.assertRaises(KeyboardInterrupt):
                self.run_scene(name, stop=stop)
            api = self.run_scene(name, resume=True)
            self.assertEqual(len(api.samplers), 24-stop)
            self.assertEqual(self.case.frames(name), self.case.frames('all'))
            self.assertEqual(self.log(name), self.log('all'))
        self.events[1]['elaboration_prompt'] = 'fireflies'
        with self.assertRaisesRegex(ValueError, 'Incompatible resume'):
            self.run_scene('all', resume=True)

    def test_abstain_when_there_is_no_change(self):
        self.board['duration'] = 9
        with patch('tools.scene_selection.difference', return_value=0):
            api, _ = self.case.render('still')
        self.assertEqual(api.prompts[12:], ['cavern']*24)
        tail = self.log('still')[1]
        self.assertIsNone(tail['choice'])
        self.assertEqual(len(tail['rows']), 16)

    def test_legacy_and_manual_holds(self):
        self.events[0]['hold'] = dict(anchor='starter', seconds=1)
        api = self.run_scene('manual')
        self.assertEqual(len(api.samplers), 20)
        self.assertEqual([w['first'] for w in self.log('manual')], [12])
        self.board['timeline'] = [dict(seconds=0, prompt='wolf'), dict(seconds=3, prompt='cavern')]
        self.case.render('legacy')
        self.assertFalse((self.case.root / 'legacy' / 'adaptive-holds.json').exists())
        self.board['scene_stabilization'] = True
        self.run_scene('implicit')
        window, = self.log('implicit')
        self.assertEqual(window['choice'], 13)
        self.assertEqual(window['evolution'][0]['prompt'], 'cavern')

    def test_musical_clock_explicit_sampling_and_short_cues(self):
        self.board.update(storyboard_version=2, music=dict(enabled=True, bpm=120),
                          timeline=[dict(bar=1, scene='forest'), dict(bar=2, scene='stone', denoise=.6),
                                    dict(seconds=3, feedback_blend=.4), dict(seconds=5.75, scene='sky')])
        _, rows, _ = split_storyboard(self.board)
        self.assertEqual([e['seconds'] for e in rows if not e.get('_scene_step')], [0, 2, 3, 5.75])
        self.assertFalse(any('denoise' in e for e in rows if 2 < e['seconds'] < 5.75))
        self.assertFalse(any('feedback_blend' in e for e in rows if 3 < e['seconds'] < 5.75))
        self.assertEqual(rows[0]['seed_mode'], 'random')
        self.assertEqual(rows[1]['denoise'], .6)
        self.assertNotIn('prompt', self.board['timeline'][0])
        self.case.render('music')
        self.assertEqual([(w['first'], w['end']) for w in self.log('music')], [(0, 8), (8, 23)])

    def test_reference_guidance_does_not_restart_a_transition(self):
        plan = [dict(prompt='a', denoise=.5) for _ in range(64)]
        for i in range(32, 46):
            plan[i].update(redux_reference='pattern', prompt=str(i))
        events = [dict(seconds=8, reference_image='pattern', elaboration_prompt='glow'),
                  dict(seconds=8.5, prompt='b'), dict(seconds=11, prompt='c'),
                  dict(seconds=11.5, reference_image=None),
                  dict(seconds=12, prompt='d', elaboration_prompt='sparkle'), dict(seconds=15, prompt='e')]
        plan[48]['prompt'] = 'd'
        plan[60]['prompt'] = 'e'
        schedule(events, plan, 4)
        self.assertEqual([(i, s['end'], s['frames']) for i, e in enumerate(plan)
                          if (s := e.get('adaptive_hold'))], [(32, 48, 8), (48, 60, 8)])

    def test_detect_a_denoise_surge_and_respect_a_manual_window(self):
        plan = [dict(prompt='unchanged', denoise=.4 if i < 5 else .8) for i in range(20)]
        plan[11]['adaptive_hold'] = dict(end=16, frames=3)
        schedule([dict(seconds=1.25, denoise=.8), dict(seconds=3, prompt='new',
                  elaboration_prompt='moving')], plan, 4, infer=True)
        self.assertEqual(plan[5]['adaptive_hold']['end'], 11)
        self.assertEqual(plan[11]['adaptive_hold'], dict(end=16, frames=3))
        self.assertNotIn('adaptive_hold', plan[12])

    def test_scene_defaults_match_explicit_palette_and_brightness(self):
        with patch.object(precision_feedback, 'stabilize', wraps=precision_feedback.stabilize) as apply:
            auto = self.run_scene('defaults')
        self.assertEqual([call.args[4:6] for call in apply.call_args_list],
                         [(.58, .16)] * 12 + [(.32, .12)] * 12)
        self.events[0].update(color_coherence=.58, luminance_coherence=.16)
        self.events[1].update(color_coherence=.32, luminance_coherence=.12)
        manual = self.run_scene('manual')
        self.assertEqual(manual.samplers, auto.samplers)
        self.assertEqual(self.log('defaults'), self.log('manual'))
        self.assertEqual(self.case.frames('defaults'), self.case.frames('manual'))

    def test_independent_controls_persist_including_zero(self):
        self.events[0].update(color_coherence=0)
        self.events += [dict(seconds=4, color_reference='current', luminance_coherence=0),
                        dict(seconds=5, scene='river', color_coherence=.27)]
        self.run_scene('overrides')
        plan = json.loads((self.case.root / 'overrides' / 'plan.json').read_bytes())
        self.assertEqual([(c['color_coherence'], c.get('luminance_coherence', 0)) for c in plan],
                         [(0, .16)] * 12 + [(0, .12)] * 4 + [(0, 0)] * 4 + [(.27, 0)] * 4)
        self.assertEqual(plan[16]['color_reference'], 'current')

    def test_music_and_ordinary_prompts_keep_their_settings(self):
        self.board.update(storyboard_version=2, music=dict(enabled=True, bpm=120),
                          scene_stabilization=True, timeline=[
                              dict(bar=1, prompt='forest', luminance_coherence=.08),
                              dict(bar=2, scene='cave'), dict(bar=3, scene='river')])
        _, rows, _ = split_storyboard(self.board)
        self.assertNotIn('color_coherence', rows[0])
        self.assertEqual([(e['seconds'], e['color_coherence']) for e in rows if 'scene' in e],
                         [(2, .32), (4, .32)])
        self.assertFalse(any('luminance_coherence' in e for e in rows[1:]))
        for cue in self.board['timeline'][1:]:
            cue['prompt'] = cue.pop('scene')
            cue['elaboration_prompt'] = 'shimmer'
        self.assertFalse(any('color_coherence' in e for e in split_storyboard(self.board)[1]))

    def test_pre_coherence_checkpoint_keeps_the_original_feedback(self):
        # Build a real interrupted prefix as written before coherence defaults.
        init = Checkpoint.initialize

        def legacy_init(cp, compatibility, *args, **kwargs):
            compatibility.pop('scene_defaults')
            init(cp, compatibility, *args, **kwargs)

        with patch('chain_flux.SCENE_DEFAULTS', 'coherence-v1'), \
                patch('storyboard_timing.OPENING_COHERENCE', {}), \
                patch('storyboard_timing.TRANSITION_COHERENCE', {}), \
                patch.object(Checkpoint, 'initialize', legacy_init):
            self.run_scene('original')
            with self.assertRaises(KeyboardInterrupt):
                self.run_scene('old', stop=14)
        resumed = self.run_scene('old', resume=True)
        self.assertEqual(len(resumed.samplers), 10)
        self.assertEqual(self.case.frames('old'), self.case.frames('original'))
        self.assertEqual(self.log('old'), self.log('original'))
        self.events[0]['color_coherence'] = .3
        with self.assertRaisesRegex(ValueError, 'Incompatible resume'):
            self.run_scene('old', resume=True)

    def test_transition_hands_off_to_destination_then_elaboration(self):
        self.board.update(duration=9, scene_stabilization=True)
        self.events[1].update(transition_prompt='iris curls', scene='spiral', elaboration_prompt='sparkles')
        self.events.append(dict(seconds=7, scene='cavern'))
        api = self.run_scene('bridge')
        self.assertEqual(api.prompts[12:21], ['iris curls']*6 + ['spiral', 'spiral', 'sparkles'])
        self.assertEqual(api.prompts[28], 'cavern')
        self.assertEqual(len(api.samplers), 36)
        first, spiral, cave = self.log('bridge')
        self.assertEqual((first['end'], spiral['first'], spiral['choice'], spiral['end'],
                          cave['first']), (12, 12, 19, 28, 28))
        self.assertTrue(all(not r['chosen'] for r in spiral['rows'][:6]))
        plan = json.loads((self.case.root / 'bridge/plan.json').read_bytes())
        for field, values in dict(denoise=(.52, .72, .52), feedback_blend=(.72, .87, .72),
                                  zoom=(1.015, 1.046, 1.015)).items():
            self.assertEqual(tuple(plan[i][field] for i in (12, 18, 26)), values)
        self.assertTrue(all('redux_reference' not in row for row in plan))
        self.assertEqual([s['seed'] for s in api.samplers], list(range(45, 81)))

    def test_reference_pulse_reaches_the_sampler_and_clears_before_next_scene(self):
        import redux_reference
        self.board.update(duration=8)
        self.events[1].update(reference_image='starter.png', transition_prompt='iris curls')
        self.events.append(dict(seconds=7, scene='river'))
        with patch.object(redux_reference, 'add_branch', wraps=redux_reference.add_branch) as apply:
            self.run_scene('guided')
        strengths = [.25, .42, .65, .90, 1.12, 1.30, 1.45, 1.45, 1.32, 1.10, .86, .63, .42, .22]
        self.assertEqual([call.args[2] for call in apply.call_args_list], strengths)
        plan = json.loads((self.case.root / 'guided/plan.json').read_bytes())
        self.assertEqual([i for i, row in enumerate(plan) if 'redux_reference' in row], list(range(12, 26)))
        self.assertEqual((plan[18]['denoise'], plan[18]['feedback_blend']), (.72, .87))
        self.assertEqual(plan[26]['zoom'], 1.015)
        self.assertEqual([row['first'] for row in self.log('guided')], [0, 12, 28])
        # A comparison against the same cues without Redux must isolate that one variable.
        del self.events[1]['reference_image']
        self.run_scene('text')
        plain = json.loads((self.case.root / 'text/plan.json').read_bytes())
        self.assertEqual(plain, [{k: v for k, v in row.items()
                                  if k not in ('redux_reference', 'reference_strength')} for row in plan])

    def test_single_tick_uses_destination_and_releases_before_fractional_cue(self):
        self.events[1].update(transition_prompt='turn', reference_image='starter.png')
        self.events.append(dict(seconds=3.1, scene='sky', zoom=1.02, reference_image='starter.png',
                                reference_strength=.4))
        self.run_scene('accent')
        plan = json.loads((self.case.root / 'accent/plan.json').read_bytes())
        self.assertEqual(plan[12]['prompt'], 'cavern')
        self.assertEqual(plan[13]['prompt'], 'sky')
        self.assertEqual(plan[13]['reference_strength'], .4)
        self.assertEqual(plan[13]['zoom'], 1.02)

    def test_short_transition_scales_to_the_generation_clock(self):
        self.events[1]['transition_prompt'] = 'turn'
        self.board['duration'] = 8
        for fps in (2, 4, 8):
            self.board['generation_fps'] = fps
            _, events, _ = split_storyboard(self.board)
            prompts = [(e['seconds'], e['prompt']) for e in events if 'prompt' in e]
            self.assertEqual(prompts, [(0, 'wolf'), (3, 'turn'), (4.5, 'cavern')])
            self.assertEqual(events[-1]['seconds'], 6.5)

    def test_explicit_camera_reference_and_sampling_take_priority(self):
        self.events[0].update(zoom=1, rotation=.2)
        self.events[1].update(denoise=.58, feedback_blend=.67, reference_image='starter.png',
                              reference_strength=.4)
        self.events.append(dict(seconds=4, reference_strength=.9, zoom=1.1))
        self.events.append(dict(seconds=5, reference_image=None))
        self.run_scene('explicit')
        plan = json.loads((self.case.root / 'explicit/plan.json').read_bytes())
        self.assertEqual([v['zoom'] for v in plan], [1]*16 + [1.1]*8)
        self.assertTrue(all(v['rotation'] == .2 for v in plan))
        self.assertTrue(all((v['denoise'], v['feedback_blend']) == (.58, .67) for v in plan[12:]))
        self.assertEqual([v.get('reference_strength') for v in plan[12:]], [.4]*4 + [.9]*4 + [None]*4)

    def test_short_musical_transition_preserves_next_beat_and_explicit_hold(self):
        self.board.update(storyboard_version=2, music=dict(enabled=True, bpm=120), duration=4,
                          timeline=[dict(bar=1, scene='wolf'),
                                    dict(bar=2, scene='spiral', reference_image='starter.png',
                                         transition_prompt='iris'),
                                    dict(bar=2, beat=3, scene='valley', hold=dict(seconds=.75))])
        api = self.run_scene('short')
        self.assertEqual(api.prompts[8:13], ['iris', 'spiral', 'spiral', 'spiral', 'valley'])
        self.assertEqual(len(api.samplers), 14)
        plan = json.loads((self.case.root / 'short/plan.json').read_bytes())
        self.assertNotIn('redux_reference', plan[12])
        self.assertEqual(plan[13]['hold_anchor'], 12)
        self.assertEqual(plan[12]['zoom'], 1.015)

    def test_resume_in_a_bridge_and_after_its_peak(self):
        self.events[1].update(transition_prompt='curling light')
        self.run_scene('new')
        for i in (14, 19):
            name = f'bridge{i}'
            with self.assertRaises(KeyboardInterrupt):
                self.run_scene(name, stop=i)
            self.run_scene(name, resume=True)
            self.assertEqual(self.case.frames(name), self.case.frames('new'))
            self.assertEqual(self.log(name), self.log('new'))
        self.events[1]['transition_prompt'] = 'purple smoke'
        with self.assertRaisesRegex(ValueError, 'Incompatible resume'):
            self.run_scene('new', resume=True)

    def test_coherence_only_checkpoint_keeps_old_curve(self):
        with patch('chain_flux.SCENE_DEFAULTS', 'coherence-v1'):
            old = self.run_scene('old-curve')
            with self.assertRaises(KeyboardInterrupt):
                self.run_scene('prefix', stop=13)
        self.assertEqual(old.samplers[12]['denoise'], .78)
        self.run_scene('prefix', resume=True)
        self.assertEqual(self.case.frames('prefix'), self.case.frames('old-curve'))

    def test_transition_prompt_requires_a_later_scene(self):
        for cue in (dict(seconds=0, scene='a'), dict(seconds=1, prompt='b')):
            self.board['timeline'] = [dict(cue, transition_prompt='noise')]
            with self.assertRaisesRegex(ValueError, 'transition_prompt'):
                split_storyboard(self.board)

    def fake_clip(self, matches):
        # Synthetic cosine scores let us force a transient hit or a late
        # arrival without loading model weights or issuing generation calls.
        fake = Mock()
        fake.timings.return_value = {'provider': 'cpu'}
        fake.text.side_effect = lambda s: np.array([1., 0.]) if s == 'wolf' else np.array([0., 1.])

        def image(path):
            i = int(path.stem.split('_')[-1])
            return np.array([.18, .30] if i in matches else [.30, .19])

        fake.image.side_effect = image
        self.enterContext(patch('tools.scene_readiness.mode', return_value=CLIP))
        self.enterContext(patch('tools.scene_readiness.Clip', return_value=fake))
        return fake

    def test_wrong_subject_and_isolated_hits_do_not_stabilize(self):
        self.fake_clip({15, 17})
        self.events.append(dict(seconds=5, scene='sunrise'))
        api = self.run_scene('wrong')
        _, missed, last = self.log('wrong')
        self.assertIsNone(missed['choice'])
        self.assertNotIn('evolution', missed)
        self.assertEqual(api.prompts[12:20], ['cavern']*8)
        self.assertEqual(api.prompts[20:], ['sunrise']*4)
        self.assertEqual(last['first'], 20)
        self.assertEqual(len(api.samplers), 24)
        self.assertEqual(missed['rows'][3]['readiness']['consecutive'], 1)
        self.assertEqual(missed['rows'][4]['readiness']['consecutive'], 0)

    def test_late_confirmation_survives_resume_without_new_calls(self):
        self.fake_clip({19, 20, 21})
        self.run_scene('confirmed')
        _, decision = self.log('confirmed')
        self.assertEqual(decision['choice'], 20)
        self.assertEqual(decision['rows'][-1]['readiness']['consecutive'], 2)
        with self.assertRaises(KeyboardInterrupt):
            self.run_scene('incoming', stop=20)
        with patch('tools.scene_readiness.mode', return_value=TIMING):
            api = self.run_scene('incoming', resume=True)
        self.assertEqual(len(api.samplers), 4)
        self.assertEqual(self.log('incoming'), self.log('confirmed'))
        self.assertEqual(self.case.frames('incoming'), self.case.frames('confirmed'))

    def test_destination_must_improve_over_baseline(self):
        self.fake_clip(set(range(11, 24)))
        self.run_scene('already')
        _, window = self.log('already')
        self.assertIsNone(window['choice'])
        self.assertEqual(window['rows'][3]['readiness']['gain'], 0.)

    def test_semantics_cannot_override_motion_or_take_the_last_ticks(self):
        matches = set(range(12, 24))
        self.fake_clip(matches)
        with patch('tools.scene_selection.difference', return_value=0.):
            self.case.render('static')
        self.assertIsNone(self.log('static')[1]['choice'])
        matches.difference_update(range(12, 21))
        self.run_scene('late')
        _, window = self.log('late')
        self.assertIsNone(window['choice'])
        self.assertIn('room', window['rows'][-1]['reason'])

    def test_bridge_never_counts_as_confirmation(self):
        self.events[1]['transition_prompt'] = 'amber opening'
        fake = self.fake_clip(set(range(12, 24)))
        self.run_scene('arrival')
        _, window = self.log('arrival')
        self.assertEqual(window['choice'], 18)
        self.assertEqual([c.args[0] for c in fake.text.call_args_list], ['wolf', 'cavern'])
        self.assertEqual([c.args[0].stem for c in fake.image.call_args_list],
                         ['frame_000011', 'frame_000017', 'frame_000018'])

    def test_scene_scale_pinned_across_resume(self):
        initialize = Checkpoint.initialize

        def legacy_init(cp, compatibility, *args):
            compatibility.pop('scene_grid_1024_from')
            initialize(cp, compatibility, *args)

        for legacy in [False, True]:
            name = 'native' if legacy else 'scaled'
            with patch.object(Checkpoint, 'initialize', legacy_init if legacy else initialize):
                with self.assertRaises(KeyboardInterrupt):
                    self.run_scene(name, stop=14)
            with patch('tools.adaptive_holds.analysis_image', side_effect=lambda img: img) as grid:
                self.run_scene(name, resume=True)
                self.assertEqual(grid.called, not legacy)

    def test_old_choreography_checkpoint_keeps_its_original_choice(self):
        with patch('chain_flux.SCENE_DEFAULTS', 'choreography-v1'):
            self.run_scene('prior')
            with self.assertRaises(KeyboardInterrupt):
                self.run_scene('earlier', stop=13)
        self.assertEqual(self.log('prior')[1]['choice'], 13)
        fake = self.fake_clip(set())
        self.run_scene('earlier', resume=True)
        fake.image.assert_not_called()
        self.assertEqual(self.log('earlier'), self.log('prior'))
        self.assertEqual(self.case.frames('earlier'), self.case.frames('prior'))

    def test_model_corruption_is_reported_before_any_generation(self):
        with patch('tools.scene_readiness.MODEL', self.case.root), \
                patch('tools.scene_readiness.mode', return_value=CLIP):
            with self.assertRaisesRegex(ValueError, 'model asset'):
                self.case.render('bad-model')
        self.assertFalse((self.case.root / 'bad-model').exists())

    def test_invalid_requests(self):
        for edit in [dict(scene=' '), dict(elaboration_prompt=''), dict(transition_prompt=' '),
                     dict(prompt='ambiguous'),
                     dict(seconds=6), dict(seconds=0)]:
            self.events[1] = dict(dict(seconds=3, scene='rock'), **edit)
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                self.case.render('bad')
        self.events[1] = dict(seconds=3, elaboration_prompt='alone')
        with self.assertRaises(ValueError):
            split_storyboard(self.board)
        self.board['scene_stabilization'] = 1
        with self.assertRaisesRegex(ValueError, 'boolean'):
            split_storyboard(self.board)

    def test_local_bundle_only(self):
        self.events[1]['transition_prompt'] = 'iris becomes a tunnel'
        (self.case.root / 'board.json').write_text(json.dumps(self.board))
        *_, board = cloud_render.prepare(self.case.root, local_scenes=True)
        self.assertEqual(board, self.board)
        self.assertNotEqual(cloud_render.local_engine(board), cloud_render.local_engine({}))
        with self.assertRaises(ValueError):
            cloud_render.prepare(self.case.root)
