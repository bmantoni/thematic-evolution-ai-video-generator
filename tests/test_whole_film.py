"""Offline whole-film edits use synthetic motion, frames and a real MP4 clock."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from tools.hybrid.finishing.edit import timeline
from tools.glide_study import reframe
from tools.hybrid.files import digest, read
from tools.hybrid.finishing.whole import finish, guide_frames, match_crop, seam_stats


def measurements(speed):
    return dict(fps=24, width=1792, height=1008, change=[1.]*len(speed),
                motion=[[x, abs(x), .98] for x in speed])


def story(camera='Glide forward', transition='evolution'):
    return dict(duration=12, music=dict(bpm=120),
                scenes=[dict(bar=1), dict(bar=7, transition_seconds=8,
                                          camera=camera, transition=transition)])


SEAM = dict(change=8., typical=1., peak=4., anchor=12.)


class WholeFilm(unittest.TestCase):
    def setUp(self):
        self.data = measurements([2]*96 + [.02]*96 + [3]*95)

    def test_glide_carries_stall_and_releases_without_reversing(self):
        edit = timeline(self.data, SEAM, story())
        self.assertEqual(edit['glides'][0]['reason'], 'stalled push')
        z = np.array(edit['magnification'])
        self.assertEqual(z[96], 1.)
        self.assertEqual(z[-1], 1.)
        self.assertGreater(z[150], 1.)
        self.assertLessEqual(z.max(), 1.180001)
        radial = np.array(self.data['motion'])[:,0]
        self.assertTrue(np.all(radial + np.diff(np.log(z))*.62*1008 > 0))

    def test_no_zoom_for_a_hold_pullback_or_missing_release(self):
        for board in (story('Keep the camera fixed'), story('Travel back'), story('', 'journey_outward')):
            self.assertFalse(timeline(self.data, SEAM, board)['glides'])
        for speed in ([2]*96+[0]*191, [2]*96+[0]*120+[-2]*71, [2]*287):
            self.assertFalse(timeline(measurements(speed), SEAM, story())['glides'])
        self.data['motion'][155][2] = .1
        self.assertFalse(timeline(self.data, SEAM, story())['glides'])

    def test_sideways_glide_does_not_authorize_forward_zoom(self):
        for direction in ('Glide sideways along the wall', 'Glide from left to right',
                          'Glide laterally past the buildings', 'Glide to the left'):
            with self.subTest(direction=direction):
                self.assertFalse(timeline(self.data, SEAM, story(direction))['glides'])

    def test_match_only_a_centered_zoom(self):
        image = np.random.default_rng(42).integers(0, 256, (126,224), np.uint8)
        self.assertAlmostEqual(match_crop(image, reframe(image, 1.12)), 1.12)
        self.assertIsNone(match_crop(image, image))
        self.assertIsNone(match_crop(image, 255-image))

    def test_glide_arrives_before_matched_boundary_and_honors_protection(self):
        data = measurements([2]*96+[.1]*191)
        data['jumps'] = {192:1.12}
        board = story()
        board['scenes'][1].update(bar=5,transition_seconds=4)
        edit = timeline(data, SEAM, board)
        zoom = edit['magnification']
        self.assertAlmostEqual(zoom[191], 1.12)
        self.assertEqual(zoom[192], 1.)
        self.assertNotIn(191, edit['samples'])
        self.assertNotIn(192, edit['samples'])
        for opts in (dict(pins=[6]), dict(protect=[(5,7)]), dict(glide=False)):
            self.assertFalse(timeline(data, SEAM, board, **opts)['glides'])

    def test_cadence_nested_in_camera_move_has_one_clock(self):
        self.data['change'][96:192] = [.1,6.]*48
        edit = timeline(self.data, SEAM, story(), guides=[144])
        self.assertEqual(len(edit['cadence']), 1)
        self.assertEqual(len(edit['glides']), 1)
        self.assertNotIn(144, edit['samples'])
        self.assertFalse(any(a < 144 < b for a,b,_ in edit['samples'].values()))
        self.assertTrue(all(w['end'] <= 96 for w in edit['easing']))
        self.assertFalse(timeline(self.data, SEAM, story(), continuity=False)['cadence'])

    def test_wrap_uses_the_actual_opening_and_respects_pins(self):
        still = measurements([0]*287)
        edit = timeline(still, SEAM, story(), loop=True)
        self.assertEqual(list(edit['samples']), list(range(281,288)))
        self.assertTrue(all(a == 280 and b == 0 and 0 < t < 1
                            for a,b,t in edit['samples'].values()))
        for opts in (dict(loop=False), dict(loop=True, protect=[(11,12)]),
                     dict(loop=True, pins=[12]), dict(loop=True, guides=[283])):
            self.assertFalse(timeline(still, SEAM, story(), **opts)['samples'])
        for seam in (dict(SEAM, change=1.),dict(SEAM, change=48.),dict(SEAM, anchor=31.)):
            self.assertFalse(timeline(still, seam, loop=True)['samples'])

    def test_seam_measurements_use_displayed_frames(self):
        imgs = [np.full((10,10), i, dtype=np.uint8) for i in range(20)]
        self.assertEqual(seam_stats(imgs[:8],imgs[-8:]),dict(change=19, typical=1, peak=1, anchor=12))

    def test_cue_locks_and_dramatic_cuts(self):
        data = measurements([2]*50+[10]*50+[2]*187)
        data['change'][155] = 90
        board = story('Static')
        board['scenes'][1].update(bar=5,transition_seconds=4)
        edit = timeline(data, SEAM, board, pins=[2.5], protect=[(4,5)])
        self.assertEqual(edit['pins'], [0,60,192])
        self.assertTrue(edit['easing'])
        for i in [0,60,155,156,192,*range(96,121)]:
            self.assertNotIn(i,edit['samples'])
        for opts in (dict(protect=[(8,4)]),dict(pins=[13]),dict(guides=[288])):
            with self.assertRaises(ValueError):
                timeline(data, SEAM, board, **opts)

    def test_speed_jump_exactly_on_a_fixed_arrival(self):
        data = measurements([1.6]*96+[10.]*95)
        board = dict(duration=8, scenes=[dict(seconds=0), dict(seconds=4)])
        plan = timeline(data, SEAM, board)
        self.assertEqual([w['cue'] for w in plan['cue_easing']], [96])
        self.assertNotIn(96, plan['samples'])
        mapping = np.arange(192, dtype=float)
        for i,(a,b,t) in plan['samples'].items():
            mapping[i] = a + (b-a)*t
        self.assertGreater(np.min(np.diff(mapping)), 0.)
        path = np.r_[0., np.cumsum(np.array(data['motion'])[:,1])]
        speeds = np.diff(np.interp(mapping, np.arange(192), path))
        self.assertLess(abs(speeds[96]-speeds[95]), 1.)
        self.assertEqual(mapping[96], 96)
        self.assertFalse(timeline(data, SEAM, board, protect=[(3,5)])['cue_easing'])
        data['motion'][95][2] = .1
        self.assertFalse(timeline(data, SEAM, board)['cue_easing'])

    def test_saved_guides_account_for_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp)/'film.mp4'
            cut = dict(film_sha256='ok', production=dict(prefix=dict(frames=96)),
                       through=96, shots=[dict(start=0, guides={'0':{}, '48':{}, '96':{}})])
            with patch('tools.hybrid.finishing.whole.read', return_value=cut):
                (video.parent/'cut.json').touch()
                self.assertEqual(guide_frames(video,192,'ok'), [96,144])
                with self.assertRaises(ValueError):
                    guide_frames(video,192,'changed')

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
    def test_render_uses_one_output_clock_and_frame_zero_for_wrap(self):
        from tools.hybrid.finishing.whole import render
        from tools.hybrid.finishing.motion import inspect_video

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'rife-v4.6').mkdir()
            exe = root/'rife'
            exe.touch()
            movie = root/'test.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=1792x1008:r=24',
                            '-frames:v', '96', '-c:v', 'libx264', '-threads', '2', '-preset', 'ultrafast',
                            str(movie)], check=True)
            edit = timeline(measurements([0]*95), SEAM, loop=True)
            calls = []
            real_run = subprocess.run

            def sample(args, **kwargs):
                if args[0] != str(exe):
                    return real_run(args, **kwargs)
                left, right = [Path(args[args.index(opt)+1]) for opt in ('-0', '-1')]
                calls.append((left.name, right.name))
                shutil.copyfile(left, args[args.index('-o')+1])

            with patch('tools.hybrid.finishing.whole.subprocess.run', side_effect=sample):
                render(movie, root/'export.mp4', edit, exe)
            self.assertEqual(calls, [('s88.png','s0.png')]*7)
            np.testing.assert_array_equal(inspect_video(root/'export.mp4'), inspect_video(movie))

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
    def test_preview_and_no_op_export_preserve_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'plain.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=1792x1008:r=24',
                            '-frames:v','96','-c:v','libx264','-threads','2','-preset','ultrafast',
                            str(source)],check=True)
            before = digest(source)
            finish(source, root/'preview', loop=True)
            self.assertEqual(read(root/'preview/plan.json')['seam']['change'], 0)
            self.assertFalse((root/'preview/finished.mp4').exists())
            finish(source, root/'export', rife=root/'unused', loop=True)
            self.assertEqual(digest(root/'export/finished.mp4'), before)
            with self.assertRaises(ValueError):
                finish(source, root/'export')
