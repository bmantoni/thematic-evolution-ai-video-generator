"""Progress comes from original engine messages, without a live GPU."""
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

from render_validation import RenderPlan
from tools import render_progress as progress


class ProgressTests(unittest.TestCase):
    plan = RenderPlan(1536, 864, 4, 24, 120, 720, 30, True)

    def test_preflight_distinguishes_limit_and_estimate(self):
        with redirect_stdout(StringIO()) as output:
            progress.preview(self.plan, 3600, {'duration': 30})
        self.assertIn('33:24', output.getvalue())
        self.assertIn('$1.23–$1.36', output.getvalue())
        self.assertIn('$2.21–$2.44', output.getvalue())
        self.assertIn('storage', output.getvalue())
        self.assertNotIn('Warning', output.getvalue())

    def test_limit_warning_and_unset_limit(self):
        with redirect_stdout(StringIO()) as output:
            progress.preview(self.plan, 600, {'duration': 30})
        self.assertIn('Warning', output.getvalue())
        self.assertIn('Full render estimate $1.23–$1.36', output.getvalue())
        self.assertIn(progress.compute_cost(600), output.getvalue())
        with redirect_stdout(StringIO()) as output:
            progress.preview(self.plan, None, {'duration': 30})
        self.assertNotIn('At that limit', output.getvalue())

    def test_step_changes_follow_storyboard_frames(self):
        board = dict(duration=30, timeline=[dict(seconds=15, steps=10),
                                           dict(seconds=5, steps=30)])
        self.assertEqual(progress.sampling_steps(self.plan, board), 20*20 + 40*30 + 60*10)

    def test_ending_inherits_step_count_and_excludes_camera_holds(self):
        board = dict(duration=30, timeline=[
            dict(seconds=5, steps=10),
            dict(seconds=12, hold=dict(anchor='generated', seconds=1)),
            dict(seconds=15, steps=30)])
        # Frame 48 generates the anchor. Only 49–51 skip FLUX.
        self.assertEqual(progress.sampling_steps(self.plan, board, start=40), 17*10 + 60*30)
        self.assertEqual(progress.sampling_steps(self.plan, board, start=50), 8*10 + 60*30)

    def test_batched_logs_exclude_first_frame_and_wait_for_success(self):
        with redirect_stdout(StringIO()) as output, patch.object(progress.time, 'monotonic',
                                                               side_effect=[0, 75, 75, 75, 80]):
            job = progress.Progress(4, 80)
            job.monitor(['Started fra', 'me 1/4 at 0.0s\nStarted frame 2/4 at 50.0s\n',
                         'Started frame 3/4 at 55.0s\nStarted frame 3/4 at 55.0s\n'])
            self.assertEqual(output.getvalue().count('2/4 (50%)'), 1)
            self.assertIn('~00:10 left | 5.0s/frame', output.getvalue())
            self.assertIn('may exceed runtime limit', output.getvalue())
            self.assertNotIn('100%', output.getvalue())
            job.complete()
        self.assertIn('4/4 (100%)', output.getvalue())

    def test_camera_only_time_does_not_set_flux_estimates(self):
        with redirect_stdout(StringIO()) as output:
            job = progress.Progress(8, held={3, 4, 5})
            for frame, stamp in enumerate([0, 30, 40, 50, 50.1, 50.2, 50.3, 60.3], 1):
                job.frame_started(frame, stamp)
        lines = output.getvalue().splitlines()
        self.assertIn('~00:30 left', lines[2])
        self.assertIn('Camera hold', lines[3])
        self.assertIn('measuring frame time', lines[6])
        self.assertIn('10.0s/frame', lines[7])

    def test_local_rolling_window(self):
        with redirect_stdout(StringIO()) as output:
            job = progress.Progress(10)
            for frame, stamp in enumerate([0, 60, 100, 103, 106, 109, 112, 115], 1):
                job.frame_started(frame, stamp)
        last = output.getvalue().splitlines()[-1]
        self.assertIn('~00:09 left | 3.0s/frame', last)
        self.assertNotIn('$', last)
