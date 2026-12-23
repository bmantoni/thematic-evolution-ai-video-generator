"""Causal candidate selection and offline reporting."""
import json
import unittest

import numpy as np

from tools import scene_selection as selection, stabilization as s
from tests import test_frame_analysis as source


def metrics(i, change, **updates):
    row = dict(frame=i, seconds=i/4, change=change, consistency=.4, fine=2, mid=5,
               zoom=1, rotation=0, pan_x=0, pan_y=0)
    row.update(updates)
    return row


class SearchTests(unittest.TestCase):
    def test_first_eligible_frame_wins_even_if_later_score_is_higher(self):
        search = selection.Search(None)
        search.rate(metrics(1, 20), .5)
        early = search.rate(metrics(2, 15, fine=1.5), .45)
        self.assertEqual(search.choice, 2)
        late = search.rate(metrics(3, 3), .8)
        self.assertGreater(late['score'], early['score'])
        self.assertFalse(late['chosen'])
        self.assertEqual(search.choice, 2)

    def test_sensitivity_is_independent(self):
        search = selection.Search(None)
        for i, change in enumerate((100, 84, 79, 70)):
            search.rate(metrics(i, change), .5)
        self.assertEqual(search.choices, {.15: 1, .2: 2, .25: 3})

    def test_abstain_on_noise_flat_unstable_or_same_scene(self):
        for novelty, kwargs in [(0, {}), (.5, dict(fine=20)), (.5, dict(mid=0)),
                                (.4, dict(consistency=None)), (.5, dict(consistency=-.2)),
                                (.8, dict(fine=.01))]:
            search = selection.Search(None)
            search.rate(metrics(1, 20), .5)
            search.rate(metrics(2, 5, **kwargs), novelty)
            self.assertIsNone(search.choice)

    def test_camera_only_and_uniform_brightness_do_not_count_as_new_scene(self):
        image = np.random.default_rng(4).uniform(0, 200, (100, 200)).astype(np.float32)
        search = selection.Search(image)
        row = metrics(1, 15, pan_x=.04)
        shifted = np.roll(image, -8, axis=1) + 15
        self.assertLess(search.observe(row, shifted)['novelty'], .001)
        self.assertEqual(selection.difference(image, np.zeros_like(image)), 0)

    def test_fresh_reference_and_skip_cap_at_each_boundary(self):
        a = np.tile(np.arange(128, dtype=np.float32), (96, 1))
        b = 128 - a
        frames = [(metrics(i, v), img) for i, (v, img) in
                  enumerate([(0, a), (20, b), (10, b), (3, b), (20, b), (1, b)])]
        windows = selection.windows([(.25, .75), (1, .5)], [{}]*6, 4)
        first, second = s.replay(frames, windows, 8)
        self.assertEqual((first['choice'], first['skipped']), (2, 1))
        self.assertIsNone(second['choice'])
        self.assertEqual(second['skipped'], 0)

    def test_invalid_or_authored_windows(self):
        for ranges in [[(0, 1)], [(.1, .01)], [(.25, 1), (1, .5)], [(.5, 2)], [(1, float('nan'))]]:
            with self.assertRaises(ValueError):
                selection.windows(ranges, [{}]*8, 4)
        for i in [2, 3, 4]:
            cues = [{} for _ in range(8)]
            cues[i]['hold_anchor'] = i - 1
            with self.assertRaises(ValueError):
                selection.windows([(.5, .5)], cues, 4)
        with self.assertRaises(ValueError):
            s.replay([], [], 1)


class Reports(unittest.TestCase):
    def test_picks_are_display_only_and_no_overwrites(self):
        fixture = source.Report()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        args = ('A </script>', fixture.bundle, fixture.folder, fixture.target, [(.25, .25)], .5)
        before = s.study(*args)['searches'][0]
        path = fixture.root / 'marks.json'
        path.write_text(json.dumps(dict(job='job1', picks=[1], notes={'1': 'Look here'})))
        run = s.study(*args, path)
        after = run['searches'][0]
        self.assertEqual(before['thresholds'], after['thresholds'])
        self.assertIsNone(after['choice'])
        self.assertEqual(after['picks'], [1])
        s.save([run], fixture.target)
        self.assertIn('Look here', (fixture.target / 'candidates-1.csv').read_text())
        html = (fixture.target / 'index.html').read_text(encoding='utf8')
        self.assertNotIn('A </script>', html)
        self.assertNotIn('/*RUN_DATA*/', html)
        with self.assertRaises(FileExistsError):
            s.save([run], fixture.target)
