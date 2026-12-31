"""Checks for an optional offline camera experiment."""
import unittest

import numpy as np

from tools.glide_study import scales


class GlideTests(unittest.TestCase):
    @staticmethod
    def data(values, quality=1.):
        return dict(fps=24, width=1792, height=1008,
                    motion=[[v, abs(v), quality] for v in values])

    def test_prefix_fixed_then_continuous_through_join(self):
        path = scales(self.data([1.8]*24 + [0]*192), 1)
        self.assertEqual(len(path), 217)
        np.testing.assert_array_equal(path[:25], 1)
        steps = np.diff(np.log(path[24:]))
        self.assertTrue(np.all(steps > 0))
        self.assertAlmostEqual(steps[0], 4*steps[-1])
        self.assertAlmostEqual(steps[95], steps[96])
        self.assertAlmostEqual(path[-1], 1.18)

    def test_no_extra_push_when_travel_continues(self):
        np.testing.assert_array_equal(scales(self.data([1.8]*80), 1), 1.)

    def test_compensates_alternating_steps_without_reset(self):
        path = scales(self.data([1.2]*24 + [0, 1.6]*12), 1)
        self.assertGreater(path[25], path[24])
        self.assertEqual(path[25], path[26])
        self.assertGreater(path[27], path[26])
        self.assertLess(path[-1], 1.18)

    def test_refuse_unreliable_approaches_or_invalid_starts(self):
        for motion in [self.data([0]*60), self.data([-2]*60), self.data([2]*60,.4)]:
            with self.assertRaises(ValueError):
                scales(motion, 1)
        motion = self.data([2]*60)
        for start in [0, .25, .999, 2.5, float('nan')]:
            with self.assertRaises(ValueError):
                scales(motion, start)
        motion['motion'][36][2] = .1
        with self.assertRaises(ValueError):
            scales(motion, 1)
