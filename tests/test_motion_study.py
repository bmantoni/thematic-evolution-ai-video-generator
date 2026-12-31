"""Offline checks for motion-guided time remapping."""
import unittest

import numpy as np

from tools.motion_study import plan


class MotionStudyTests(unittest.TestCase):
    @staticmethod
    def data(values):
        return {'fps': 24, 'motion': [[x, abs(x), 1.] for x in values]}

    def test_uniform_and_still_stay_on_time(self):
        for speed in [0., 3., -5.]:
            d = self.data([speed]*96)
            np.testing.assert_allclose(plan(d, [(0,4)]), np.arange(97), atol=1e-9)

    def test_fast_arrival_borrows_time_from_hold(self):
        d = self.data([4]*24+[12]*48+[0]*48+[4]*24)
        m = plan(d, [(1,5)])
        np.testing.assert_array_equal(m[:25], np.arange(25))
        np.testing.assert_array_equal(m[120:], np.arange(120,145))
        self.assertTrue(np.all(np.diff(m)>0))
        self.assertLess(m[72],72)
        self.assertGreater(m[96],72)

    def test_two_ramps_are_independent(self):
        d = self.data([2]*24+[12]*48+[2]*24)
        m = plan(d,[(0,2),(2,4)])
        self.assertEqual(m[48],48)
        self.assertTrue(np.all(np.diff(m)>0))
        dist = np.r_[0.,np.cumsum(np.array(d['motion'])[:,0])]
        eased = np.interp(m,np.arange(97),dist)
        self.assertLess(np.max(np.abs(np.diff(eased,n=2))), 6)

    def test_unreliable_flow_does_not_drive_the_clock(self):
        d = self.data([5]*96)
        d['motion'][30:42]=[[400,400,.01]]*12
        np.testing.assert_allclose(plan(d,[(0,4)]),np.arange(97),atol=1e-9)
        for row in d['motion']:
            row[2] = 0.
        np.testing.assert_array_equal(plan(d,[(0,4)]),np.arange(97))

    def test_invalid_ranges_are_rejected(self):
        d = self.data([1]*96)
        for windows in [[(1,3),(2,4)],[(3,2)],[(0,5)],[(-1,2)],[(1,1)]]:
            with self.assertRaises(ValueError):
                plan(d,windows)
