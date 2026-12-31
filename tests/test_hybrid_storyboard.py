import unittest

from tools.hybrid_storyboard import compile_board, schedule


class HybridStudy(unittest.TestCase):
    def test_roles(self):
        plan = compile_board(dict(duration=32, timeline=[
            dict(seconds=0, scene='bud'), dict(seconds=4, scene='petals',
                transition_prompt='uncurl', elaboration_prompt='dew'),
            dict(seconds=12, scene='stone'), dict(seconds=16, scene='tower'),
            dict(seconds=24, scene='city')]))
        shots = plan['shots']
        self.assertEqual([s['direction'] for s in shots],
                         ['uncurl','dew','stone','tower','tower','city','city','city'])
        self.assertEqual([s['start'] for s in shots], list(range(0, 768, 96)))
        self.assertEqual(shots[-1]['end'], plan['frames'])

    def test_clock(self):
        seconds = dict(duration=8, timeline=[dict(seconds=0, scene='a'),dict(seconds=4,scene='b')])
        bars = dict(duration=8, music=dict(bpm=120), timeline=[
            dict(bar=1,scene='a'),dict(bar=3,scene='b')])
        self.assertEqual(compile_board(seconds), compile_board(bars))

    def test_guide_schedule(self):
        plan = compile_board(dict(duration=8, timeline=[
            dict(seconds=0,scene='a'),dict(seconds=4,scene='b')]))
        with self.assertRaises(ValueError):
            schedule(plan, {})
        result = schedule(plan, {'96':dict(image='end',via=['a','b','c','d'])})
        self.assertEqual(result[0]['guide_frames'], [0,32,48,56,72,96])
        self.assertEqual(result[1]['guide_frames'], [0])

    def test_reject_off_grid(self):
        for times in ([1],[0,3],[0,0],[0,12],[0,8,4]):
            with self.assertRaises(ValueError):
                compile_board(dict(duration=8, timeline=[dict(seconds=s,scene='test') for s in times]))
