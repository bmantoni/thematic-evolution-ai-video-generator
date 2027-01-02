import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from tests.test_hybrid_discovery import Client, Encoder
from tests.test_hybrid_ltx import template
from tools.hybrid import direction as director, handoff
from tools.hybrid.cli import main
from tools.hybrid.discovery.choices import Review, discover, proposal
from tools.hybrid.discovery.search import collect, context, direction
from tools.hybrid.files import digest, read, save_json, signature
from tools.hybrid.frames import pixels
from tools.hybrid.providers.ltx import graph_for_shot
from tools.hybrid.records import resolve
from tools.hybrid.story import TRANSITIONS, compile_story


class Director(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.story = self.root/'story.json'
        self.record = self.root/'story.production.json'
        Image.new('RGB', (32, 16), 'blue').save(self.root/'start.png')
        self.state = dict(version=1, guides={})
        self.target = dict(bar=7, transition='evolution', transition_seconds=12,
                           prompt='A paper grove', camera='Travel along the spine.',
                           elaboration='Pages flutter.')
        self.board = dict(duration=16, starter='start.png', style='Charcoal',
                          music=dict(bpm=120), resolution=[32, 16],
                          scenes=[dict(seconds=0, prompt='A folded book'), self.target])
        save_json(self.story, self.board)

    def plan(self):
        return resolve(compile_story(self.board, self.root), self.state, self.root)

    def cli(self, command, *args):
        with patch('sys.argv', ['visualizer', str(self.story), '--json', *args]), \
                patch('sys.stdout', new_callable=io.StringIO) as out:
            main(command)
            return json.loads(out.getvalue())

    def test_direction_per_beat_and_discovery(self):
        prompts = set()
        for kind in TRANSITIONS:
            self.target['transition'] = kind
            plan = director.direct(self.plan())
            shots = plan['shots']
            self.assertEqual([s['end'] for s in shots], [96, 192, 288, 384])
            self.assertEqual(len({s['direction'] for s in shots}), 4)
            for shot in shots:
                self.assertIn('Charcoal', shot['direction'])
                self.assertIn('Travel along the spine', shot['direction'])
            self.assertIn('Pages flutter', shots[-1]['direction'])
            ctx = context(plan, self.state, self.story, self.record)
            prompts.add(direction(ctx, 1))
            self.assertNotEqual(direction(ctx, 1), direction(ctx, 3))
        self.assertEqual(len(prompts), 4)

    def test_guide_density_positions_and_endpoint_constraints(self):
        for kind in TRANSITIONS:
            for shots in range(1, 5):
                for count in range(1, 7):
                    times = director.offsets(kind, 96*shots, count)
                    self.assertEqual(sorted(set(times)), times)
                    self.assertTrue(all(t > 0 and not t % 8 for t in times))
                    self.assertEqual(times[-1], 96*shots)
                    for t in times:
                        if t % 96:
                            self.assertIn(96*(1+t//96), times)
        self.assertEqual(director.offsets('morph', 96, 5), [32, 48, 56, 72, 96])
        self.assertEqual(director.offsets('evolution', 192, 3), [96, 128, 192])
        self.assertGreater(director.guide_limit('morph', 1, [.5]*4),
                           director.guide_limit('morph', 1, [.01]*4))

    def test_ramp_crosses_the_join_and_whole_shot_bounds_survive(self):
        for kind in TRANSITIONS:
            expected = [64, 96, 128, 192]
            self.assertEqual(director.offsets(kind, 192, 4), expected)
            self.assertEqual(director.offsets(kind, 288, 5), [96, 128, 160, 192, 288])
            self.assertEqual(director.offsets(kind, 192, 2), [96, 192])
        self.assertEqual(director.offsets('morph', 192, 4, legacy=True), [56, 96, 152, 192])

    def test_new_production_uses_automatic_timing_without_a_note(self):
        self.target.update(bar=5, transition='morph', transition_seconds=8)
        save_json(self.story, self.board)
        plan = self.cli('discover', '--guide', '0=start.png')
        state = read(self.record)
        self.assertEqual(state['version'], 3)
        ctx = context(plan, state, self.story, self.record)
        discover(ctx, self.record, Client(), 4, Encoder())
        plan = self.cli('review', '--select', '1,2,3,4')
        self.assertEqual(plan['discovery']['timing']['4'], [0, 64, 96, 128, 192])
        a, b, *rest = plan['shots']
        self.assertEqual(a['guide_frames'], [0, 64, 96])
        self.assertEqual(b['guide_frames'], [0, 32, 96])
        self.assertEqual(a['guides']['96'], b['guides']['0'])
        self.assertIn('Reshape connected contours', a['direction'])
        self.assertIn('Ease any change', b['direction'])
        self.assertIn('Continue', b['direction'])
        self.assertNotIn('Reshape connected contours', rest[0]['direction'])
        self.assertEqual(plan, self.cli('plan'))

    def test_guide_budget_preserves_fast_phrases_and_legacy_schedules(self):
        distances = [.5] * 6
        for kind in TRANSITIONS:
            for shots in (1, 2):
                self.assertEqual(director.guide_limit(kind, shots, distances, version=3),
                                 director.guide_limit(kind, shots, distances, version=2))
        self.assertEqual(director.guide_limit('morph', 4, distances, version=2), 5)
        self.assertEqual(director.guide_limit('morph', 4, distances, version=3), 4)

    def test_long_morph_uses_whole_shots_and_allows_extra_artist_guides(self):
        self.target.pop('transition_seconds')
        self.target.update(bar=9, transition='morph', prompt='A grove')
        save_json(self.story, self.board)
        plan = self.cli('discover', '--guide', '0=start.png')
        ctx = context(plan, read(self.record), self.story, self.record)

        class LaterArrival(Encoder):
            def image(self, path):
                x = int(path.stem) * .31
                return np.array([np.cos(x), np.sin(x)])

        discover(ctx, self.record, Client(), 6, LaterArrival())
        automatic = self.cli('plan')
        self.assertEqual(len(automatic['discovery']['automatic']), 4)
        self.assertEqual(automatic['discovery']['automatic'][-1], 5)
        self.assertTrue(all(s['guide_frames'] == [0, 96] for s in automatic['shots']))
        chosen = self.cli('review', '--select', '1,2,3,4,5')
        self.assertEqual(chosen['discovery']['selected'], [1,2,3,4,5])
        self.assertEqual(self.cli('review', '--restore')['discovery']['selected'],
                         automatic['discovery']['automatic'])

    def test_strength_preserves_endpoints_and_respects_guidance(self):
        plan = self.plan()
        plan['director'] = 2
        shot = dict(behavior='morph', cue=1, layout_change=.1, guides={
            '64':dict(origin='chosen'), '96':dict(origin='automatic')})
        def weight():
            return director.guide_strength(plan, shot, [0,64,96])[0]
        self.assertEqual(weight(),.5)
        shot['layout_change'] = .3
        self.assertEqual(weight(),.75)
        shot['behavior'] = 'evolution'
        self.assertEqual(weight(),.5)
        shot['guides']['64']['origin'] = 'manual'
        self.assertEqual(weight(),1.)

    def test_animation_edit_reuses_proposal_and_can_return_to_legacy_take(self):
        self.target.update(bar=5, transition='morph', transition_seconds=8)
        save_json(self.story, self.board)
        save_json(self.record, self.state)
        discover(context(self.plan(), self.state, self.story, self.record),
                 self.record, Client(), 4, Encoder())
        original = self.cli('review', '--select', '1,2,3,4')
        self.assertEqual(original['shots'][0]['guide_frames'],[0,56,96])
        self.assertEqual(original['shots'][0]['middle_strength'],1)
        prior = digest(proposal(self.record))
        note = 'Paper fibers unwind from the page into branching twigs.'
        self.target['transformation'] = note
        save_json(self.story, self.board)
        with patch('tools.hybrid.providers.z_image.LocalComfy.generate', side_effect=AssertionError):
            revised = self.cli('plan')
        self.assertEqual(prior,digest(proposal(self.record)))
        self.assertEqual(revised['discovery']['selected'],[1,2,3,4])
        for i, t in enumerate([64,32]):
            shot = revised['shots'][i]
            self.assertEqual(shot['guide_frames'], [0,t,96])
            self.assertIn(note,shot['direction'])
            self.assertEqual(shot['discovery_intent'],original['shots'][i]['intent'])
            self.assertNotEqual(shot['intent'],original['shots'][i]['intent'])
        self.assertEqual(revised['shots'][2:], original['shots'][2:])
        del self.target['transformation']
        save_json(self.story, self.board)
        self.assertEqual(self.cli('plan'),original)

    def test_invalid_animation_notes_fail_before_use(self):
        for cue, note in [(0,'wrong cue'), (1,'  '), (1,[])]:
            with self.subTest(cue=cue, note=note), self.assertRaises(ValueError):
                board = json.loads(json.dumps(self.board))
                board['scenes'][cue]['transformation'] = note
                compile_story(board,self.root)

    def test_stop_proposal_requires_progress_and_continuity(self):
        base = dict(detail=.5, composition=.6, continuity=1., gain=0, margin=-.1, ready=False)
        candidate = dict(base, detail=.7, gain=.02, margin=-.08)
        def suggest(**changes):
            return director.suggest_stop([base, dict(candidate, **changes)], [1], 0, 192)
        self.assertFalse(suggest()['fits'])
        for change in [dict(detail=.2), dict(continuity=.1), dict(gain=-.05), dict(ready=True)]:
            self.assertIsNone(suggest(**change))

    def test_stop_restore_and_graph(self):
        ctx = context(self.plan(), self.state, self.story, self.record)
        discover(ctx, self.record, Client(), 4, Encoder())
        old = self.cli('plan')
        self.cli('review', '--select', '1,3')
        result = self.cli('review', '--stop-at', '3')
        self.assertEqual(result, self.cli('plan'))
        first, settle, resume, end = result['shots']
        self.assertEqual(first['guide_frames'], [0, 32, 96])
        self.assertEqual(settle['behavior'], 'elaboration')
        self.assertIn('rediscover from actual endpoint', resume['needs'])
        self.assertIn('choose destination', resume['needs'])
        self.assertEqual(resume['end'], 288)
        self.assertEqual(end['end'], 384)
        graph = template()
        graph['31'] = dict(class_type='LoadImage', inputs={})
        for k, strength in [('34', .7), ('35', 1.)]:
            graph[k] = dict(class_type='LTXVAddGuide', inputs=dict(strength=strength))
        rendered = graph_for_shot(graph, first, 0)
        self.assertEqual([rendered[k]['inputs']['strength'] for k in ['102','103','34','35']],
                         [.35,.5,.7,1.])
        self.assertEqual(rendered['3']['inputs']['text'], first['direction'])
        self.assertEqual(old, self.cli('review', '--restore'))

    def test_reject_short_stop(self):
        self.target.update(bar=5, transition_seconds=8)
        save_json(self.story, self.board)
        discover(context(self.plan(), self.state, self.story, self.record), self.record, Client(), 4, Encoder())
        view = Review(self.plan(), self.state, self.story, self.record)
        with self.assertRaisesRegex(ValueError, 'three shots'):
            view.save(None, view.info()['revision'], stop=1)
        self.assertFalse(view.override.exists())

    def test_cached_legacy_candidates_reopen_without_generation(self):
        from tools.hybrid.discovery.search import STRENGTHS
        plan = self.plan()
        ctx = context(plan, self.state, self.story, self.record)
        key = signature(['z-image-1', plan['shots'][0]['intent'], pixels(ctx['source']), STRENGTHS])
        (ctx['directory'].parent/key).mkdir(parents=True)
        ctx = context(plan, self.state, self.story, self.record)
        self.assertTrue(ctx['legacy'])
        discover(ctx, self.record, Client(), 4, Encoder())
        self.assertEqual(read(proposal(self.record))['key'], key)
        self.assertEqual(self.cli('plan')['discovery']['selected'], [1, 2, 3])

    def make_run(self, offset):
        run = self.root/'run'
        run.mkdir()
        frames = {}
        rng = np.random.default_rng(5)
        image = rng.integers(0, 255, (192, 320, 3), dtype='uint8')
        for i in [84, 94, 96]:
            path = run/f'frame_{i:03}.png'
            im = np.roll(image, 0 if i == 84 else offset, axis=1)
            Image.fromarray(np.pad(im, ((8,8),(0,0),(0,0)))).save(path)
            frames[path.name] = digest(path)
        save_json(run/'receipt.json', dict(frames=frames))
        self.board['resolution'] = [320, 192]
        save_json(self.story, self.board)
        return run

    def test_motion_seed_only_changes_first_discovery_input(self):
        run = self.make_run(3)
        plan = self.cli('discover', '--from-shot', str(run))
        self.assertTrue(plan['handoff']['projected'])
        self.assertEqual(plan, self.cli('plan'))
        ctx = context(plan, read(self.record), self.story, self.record)
        client = Client()
        def generate(source, *args):
            client.calls.append(source)
            return source, {}
        client.generate = generate
        paths = collect(ctx, client, 3)
        self.assertNotEqual(pixels(client.calls[0]), pixels(paths[0].read_bytes()))
        self.assertEqual(pixels(paths[0].read_bytes()), plan['handoff']['pixels'])
        self.assertEqual(client.calls[1], paths[1].read_bytes())
        (run/'frame_096.png').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Changed handoff'):
            handoff.load(read(self.record)['handoff'], self.root, (320, 192))

    def test_split_discovery_keeps_original_projection_across_hosts(self):
        plan = self.cli('discover', '--from-shot', str(self.make_run(3)))
        state = read(self.record)
        first = context(plan, state, self.story, self.record)
        client = Client()
        client.generate = lambda source, *args: (source, {})
        paths = collect(first, client, 3)
        self.assertNotEqual(first['projected'], first['source'])
        # A second platform estimates different motion from the same verified frames.
        with patch.object(handoff, 'forecast', return_value=(first['source'], first['source'], {})):
            other = context(plan, state, self.story, self.record)
            self.assertEqual(other['key'], first['key'])
            self.assertEqual(other['projected'], first['projected'])
            self.assertEqual(collect(other, None, 3), paths)
            state['handoff']['project'] = False
            exact = context(plan, state, self.story, self.record)
            self.assertNotEqual(exact['key'], first['key'])
            self.assertEqual(exact['projected'], first['source'])
        first['motion'].with_suffix('.png').write_bytes(first['source'])
        state['handoff']['project'] = True
        with self.assertRaisesRegex(ValueError,'Changed discovery motion image'):
            context(plan, state, self.story, self.record)

    def test_manual_images_keep_their_positions_and_weight(self):
        plan = self.cli('discover', '--guide', '0=start.png', '--guide', '40=start.png',
                        '--guide', '96=start.png')
        shot = plan['shots'][0]
        self.assertEqual(shot['guide_frames'], [0, 40, 96])
        self.assertEqual(shot['start_from'], 'manual guide')
        self.assertEqual(shot['middle_strength'], 1.)

    def test_different_depths_can_agree_on_travel(self):
        import cv2
        rng = np.random.default_rng(12)
        image = rng.integers(0, 255, (288, 512, 3), dtype='uint8')
        def encode(frame):
            out = io.BytesIO()
            Image.fromarray(frame).save(out, 'PNG')
            return out.getvalue()
        image = cv2.GaussianBlur(image, (0, 0), 1.25)
        y, x = np.mgrid[0:288, 0:512].astype('float32')
        slope = .008 + .032*((x-256)**2+(y-144)**2)/(256**2)
        larger = cv2.remap(image, x-slope*(x-256), y-slope*(y-144), cv2.INTER_LINEAR)
        before, after = encode(image), encode(larger)
        with patch('cv2.estimateAffinePartial2D', return_value=(None, None)):
            source, seed, info = handoff.forecast(before, after, after, {})
        self.assertEqual(info['model'], 'radial')
        self.assertGreater(info['transform'][0][0], 1.)
        self.assertNotEqual(pixels(source), pixels(seed))

    def test_no_projection_or_no_motion_preserves_exact_view(self):
        run = self.make_run(0)
        for project in [True, False]:
            binding = handoff.bind(run, self.root, project)
            a, b, info = handoff.load(binding, self.root, (320, 192))
            self.assertFalse(info['projected'])
            self.assertEqual(a, b)
