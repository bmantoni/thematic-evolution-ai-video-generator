"""Transformation timing is local to one shot and keeps the original cue frames."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from tools import transformation_continuity as tc
from tools.reference_replay import read


class TransformationContinuity(unittest.TestCase):
    def setUp(self):
        self.burst = np.tile([.3, 5.], 48)

    def test_even_slow_or_isolated_changes_stay_untouched(self):
        for changes in [np.zeros(96), np.linspace(0, 12, 96), np.tile([0., .9], 48),
                        np.r_[np.zeros(50), 19., np.zeros(44)]]:
            self.assertEqual(tc.plan_shot(changes)['edits'], [])

    def test_both_phases_and_inclusive_endpoint(self):
        for delta in (self.burst, self.burst[::-1], self.burst[:-1]):
            result = tc.plan_shot(delta)
            self.assertGreater(len(result['weak']), 40)
            expected = 1 if delta[0] < 1 else 2
            self.assertEqual(result['weak'][0], expected)
            self.assertTrue(all(min(n,a,b) >= 0 and max(n,a,b) <= len(delta)
                                for n,a,b,t in result['edits']))

    def test_keys_protection_cuts_and_monotone_clock(self):
        x = self.burst.copy()
        x[40] = 70
        x[60:80:2] = 1.
        x[61:80:2] = np.linspace(5,17,10)
        plan = tc.plan_shot(x, [15,56,96], [(18,33)])
        times = np.arange(97, dtype=float)
        for i, a, b, fraction in plan['edits']:
            self.assertNotIn(i, plan['locks'])
            self.assertFalse(18 <= i <= 33)
            self.assertFalse(any(a < k < b for k in plan['locks']))
            self.assertLessEqual(b-a, 2)
            times[i] = a + fraction*(b-a)
        self.assertIn(40, plan['locks'])
        self.assertIn(41, plan['locks'])
        self.assertTrue(np.all(np.diff(times) > 0))
        self.assertLessEqual(np.max(abs(times-np.arange(97))), 6.001)
        self.assertGreater(np.max(abs(times-np.arange(97))), 0.2)

    def test_guide_bisects_pattern_without_being_removed(self):
        delta = np.zeros(96)
        delta[52:62] = [.1, 7.]*5
        result = tc.plan_shot(delta, [56])
        self.assertEqual(result['weak'], [53,55,57,59,61])
        self.assertEqual(result['edits'][1], [55,54,56,.5])
        self.assertEqual(tc.plan_shot(delta, [], [(0,96)])['edits'], [])

    def test_protects_plain_movie_edges_and_bad_inputs(self):
        for changes in ([-1]*96, [np.nan]*96, [0]*94):
            with self.assertRaises(ValueError):
                tc.plan_shot(changes)
        with self.assertRaises(ValueError):
            tc.plan_shot(self.burst, [97])
        with self.assertRaises(ValueError):
            list(tc.analyze(None,96,{},[],[(40,20)]))

    def test_copy_regions_align_to_decodable_boundaries(self):
        result = tc.regions([0,34,96,192,200,240,384], [dict(start=96),dict(start=288)], 480)
        self.assertEqual(result, [(0,96,False),(96,384,True),(384,480,False)])

    def test_dry_run_then_noop_is_byte_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            movie = root/'film.mp4'
            movie.write_bytes(b'silent')
            with (patch.object(tc,'inspect_video',return_value=np.arange(96)/24),
                  patch.object(tc,'analyze',return_value=[dict(start=0, edits=[])]),
                  patch.object(tc,'render') as render):
                tc.finish(movie,root/'preview')
                self.assertEqual(read(root/'preview/plan.json')['frames'],96)
                self.assertFalse((root/'preview/finished.mp4').exists())
                tc.finish(movie,root/'final',rife='unused')
                self.assertEqual((root/'final/finished.mp4').read_bytes(),movie.read_bytes())
                with self.assertRaisesRegex(ValueError,'new output'):
                    tc.finish(movie,root/'final')
                render.assert_not_called()

    def test_changed_glide_is_rejected_before_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'glide.json').write_text('{}')
            (root/'handoff').mkdir()
            (root/'handoff/receipt.json').write_text('{"film_sha256": "wrong"}')
            (root/'finished.mp4').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Changed glide'):
                tc.sources(root/'finished.mp4',96)

    def test_changed_final_shot_refreshes_motion_but_keeps_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'glide.json').write_text('{}')
            original = root/'handoff'
            original.mkdir()
            frames = {}
            for i in (84,94,96):
                p = tc.frame_path(original,i)
                p.write_bytes(b'original')
                frames[p.name] = tc.digest(p)
            tc.save_json(original/'receipt.json', dict(frames=frames, film_sha256='old'))
            out = root/'out'
            out.mkdir()
            with patch.object(tc.cv2, 'VideoCapture') as mock:
                mock.return_value.get.return_value = 192
                mock.return_value.read.return_value = True, np.zeros((8,8,3), np.uint8)
                tc.export_handoff(root/'finished.mp4',out/'finished.mp4','new',True)
            result = read(out/'handoff/receipt.json')
            self.assertEqual(result['film_sha256'], 'new')
            for i in (84,94,96):
                path = tc.frame_path(out/'handoff',i)
                self.assertEqual(tc.digest(path), result['frames'][path.name])
                self.assertEqual(path.read_bytes()==b'original', i == 96)

    def test_archive_must_match_prefix_and_preserve_guide_positions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            movie = root/'stage/film.mp4'
            movie.parent.mkdir()
            movie.write_bytes(b'current')
            opening = root/'opening.mp4'
            opening.write_bytes(b'earlier')
            take = root/'.visualizer/key'
            take.mkdir(parents=True)
            tc.save_json(take/'job.json',dict(positions=[0,40,96]))
            cut = dict(takes=['key'],production=dict(prefix=dict(path=opening.name,
                       frames=96,sha256=tc.digest(opening))))
            tc.save_json(movie.parent/'cut.json',dict(cut,film_sha256=tc.digest(movie)))
            tc.save_json(take.parent/f'cut-{tc.signature(cut)}.json',cut)
            with patch.object(tc,'inspect',return_value=('reuse',None)):
                self.assertEqual(tc.sources(movie,192)[96],(take/'run',[0,40,96],None))
                opening.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError,'Opening'):
                    tc.sources(movie,192)
