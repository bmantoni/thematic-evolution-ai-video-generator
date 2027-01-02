"""Offline checks for automatic timing. No renderer, credentials or media downloads."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from tools.hybrid.finishing.easing import automatic
from tools.hybrid.finishing.motion import check_times, constraints, finish, joins


def film(values):
    return dict(fps=24, width=1792, height=1008,
                motion=[[v, abs(v), .95] for v in values])


class AutomaticTiming(unittest.TestCase):
    def test_speed_steps_use_the_whole_path_without_crossing_locks(self):
        data = film([3]*96 + [.6]*96 + [22]*68 + [0]*28 + [2]*95)
        edit = automatic(data)
        self.assertEqual(len(edit['windows']), 1)
        events = edit['windows'][0]['events']
        self.assertEqual([e['frame'] for e in events], [96, 192, 260, 288])
        source = np.array(edit['source'])
        self.assertTrue(np.all(np.diff(source) > 0))
        self.assertEqual((source[0],source[-1]), (0,383))
        distance = np.r_[0., np.cumsum(np.array(data['motion'])[:,1])]
        before = np.diff(distance)
        after = np.diff(np.interp(source, np.arange(len(source)), distance))
        self.assertLess(after.max(), before.max())
        self.assertLess(np.max(np.abs(np.diff(after))), 5.)
        self.assertEqual(joins(data)[1], dict(frame=192, before=.6, after=22.))
        self.assertLess(np.searchsorted(source, 192), 192)

    def test_protection_and_scene_arrivals_at_bar_and_beat(self):
        data = film([3]*96+[.6]*96+[21]*72+[.1]*24+[2]*95)
        board = dict(duration=16, music=dict(bpm=120,beats_per_bar=4),
                     scenes=[dict(seconds=0),dict(bar=5),dict(bar=7,beat=2),dict(seconds=16)])
        locks, ranges = constraints(24,384,[7.5],[(0,4)],board)
        self.assertEqual(locks,[0,180,192,300,383])
        edit = automatic(data, locks, ranges)
        for i in [*locks,*range(97)]:
            self.assertEqual(edit['source'][i],i)
        for w in edit['windows']:
            self.assertFalse(any(w['start'] < x < w['end'] for x in locks))

    def test_sustained_rest_and_explicit_short_hold(self):
        data = film([5]*60+[0]*48+[4]*24+[0]*12+[12]*72)
        edit = automatic(data, protect=[(132,144)])
        for a,b in [(60,108),(132,144)]:
            self.assertEqual(edit['source'][a:b+1],list(range(a,b+1)))

    def test_unreliable_motion_and_cut_do_not_drive_the_edit(self):
        data = film([3]*220)
        data['motion'][78:82]=[[700,700,.04]]*4
        self.assertEqual(automatic(data)['windows'],[])
        data['motion'][96:102]=[[0,0,0]]*6
        data['change'] = [0]*220
        data['change'][44]=90
        data['motion'][45:76]=[[11,11,.95]]*31
        edit = automatic(data)
        self.assertIn((44,45,'possible cut'), edit['protected'])
        self.assertIn((96,102,'unreliable tracking'), edit['protected'])
        self.assertEqual(edit['source'][44:46],[44,45])
        self.assertIsNone(joins(data)[0]['after'])

    def test_steady_slow_ramp_and_reversal_are_not_accidental_speed_changes(self):
        for values in [[0]*49,[2]*96+[-2]*96, np.linspace(2,8,192)]:
            np.testing.assert_array_equal(automatic(film(values))['source'],np.arange(len(values)+1))

    def test_off_grid_pins_invalid_windows_and_timestamps(self):
        for pins in [[-1],[.01],[4.2]]:
            with self.assertRaises(ValueError):
                constraints(24,96,pins,[])
        for ranges in [[(7,7)],[(2,201)]]:
            with self.assertRaises(ValueError):
                automatic(film([2]*200),protect=ranges)
        with self.assertRaises(ValueError):
            constraints(24,96,[],[],dict(duration=4,scenes=[dict(bar=2)]))
        with self.assertRaises(ValueError):
            check_times(np.array([0.,.03,.083]),24,3)

    def test_dry_run_creates_only_the_plan_and_never_overwrites(self):
        data = film([1]*48+[6]*47)
        with tempfile.TemporaryDirectory() as root:
            src = Path(root)/'clip.mp4'
            src.write_bytes(b'original')
            out = Path(root)/'result'
            with patch('tools.hybrid.finishing.motion.inspect_video',return_value=np.arange(96)/24), \
                    patch('tools.hybrid.finishing.motion.measure',return_value=data), \
                    patch('tools.hybrid.finishing.motion.render',side_effect=AssertionError):
                finish(src,out)
                self.assertEqual(list(out.iterdir()),[out/'plan.json'])
                self.assertTrue(json.loads((out/'plan.json').read_text())['windows'])
                with self.assertRaises(ValueError):
                    finish(src,out)
                self.assertEqual(src.read_bytes(),b'original')
