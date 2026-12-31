"""Hybrid glide carries the actual shot endpoint across chapter boundaries."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from tools import hybrid_glide as glide
from tools.hybrid_discovery import save_json
from tools.hybrid_handoff import bind, load
from tools.hybrid_production import resolve
from tools.hybrid_story import signature
from tools.reference_replay import digest, read


def motion(advance, approach=1.8):
    return dict(fps=24, height=1008, width=1792,
                motion=[[x, abs(x), 1.] for x in [approach]*96 + advance])


class Glide(unittest.TestCase):
    def test_single_budget_across_four_shots(self):
        path = glide.path_for_chapter(motion([0]*383))
        self.assertEqual(len(path), 384)
        self.assertEqual(path[0], 1.)
        self.assertAlmostEqual(path[-1], 1.18)
        self.assertTrue(np.all(np.diff(path) > 0))
        np.testing.assert_array_equal(glide.path_for_chapter(motion([2]*95)), 1.)

    def test_brief_obstruction_between_forward_moves_preserves_framing(self):
        data = motion([0]*30 + [6]*6 + [0]*18 + [8]*5 + [0]*36)
        data['motion'][132:150] = [[-7, 32, .12]]*18
        path = glide.path_for_chapter(data)
        self.assertGreater(path[30], 1.)
        np.testing.assert_array_equal(path[30:60], path[30])
        self.assertGreater(path[-1], path[59])
        self.assertEqual(data['motion'][140], [-7, 32, .12])
        data['motion'][150] = [-3, 5, .9]
        with self.assertRaisesRegex(ValueError, 'Tracking lost'):
            glide.path_for_chapter(data)

    def test_isolated_tracking_dip_between_still_frames(self):
        data = motion([0.1]*95)
        expected = glide.path_for_chapter(data)
        data['motion'][128] = [.5, 6., .32]
        np.testing.assert_allclose(glide.path_for_chapter(data), expected)
        self.assertEqual(data['motion'][128], [.5, 6., .32])

    def test_no_interpolation_for_a_cut_or_two_lost_steps(self):
        for count, speed, quality in [(2, 5, .3), (1, 45, .31), (1, 1, .01)]:
            data = motion([0]*95)
            data['motion'][128:128+count] = [[0, speed, quality]]*count
            with self.assertRaisesRegex(ValueError, 'Tracking lost'):
                glide.path_for_chapter(data)

    def test_ambiguous_motion_gaps_still_require_review(self):
        for length, travel in [(25, 30), (9, .2)]:
            data = motion([8]*95)
            data['motion'][120:120+length] = [[0, travel, .05]]*length
            with self.assertRaisesRegex(ValueError, 'Tracking lost'):
                glide.path_for_chapter(data)

    def test_no_invented_camera_on_pullback_or_still_approach(self):
        for data in (motion([0]*95, 0), motion([0]*40+[-1.]*55), motion([0]*93)):
            with self.assertRaises(ValueError):
                glide.path_for_chapter(data)

    def test_handoff_uses_reframed_endpoint_and_matching_movie(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = root/'.visualizer'
            store.mkdir()
            prefix = root/'prefix.mp4'
            prefix.write_bytes(b'opening')
            src = root/'cut'
            src.mkdir()
            film = src/'film.mp4'
            film.write_bytes(b'film')
            cut = dict(version=1, through=96, takes=['one'],
                       production=dict(prefix=dict(path=prefix.name, frames=96, sha256=digest(prefix))))
            save_json(store/f'cut-{signature(cut)}.json', cut)
            save_json(src/'cut.json', dict(cut, film_sha256=digest(film)))
            endpoint = store/'frame_096.png'
            pixels = np.random.default_rng(1).integers(0,256,(48,64,3),dtype=np.uint8)
            cv2.imwrite(str(endpoint), pixels)

            def encode(frames, output, raw):
                self.assertEqual(len(list(frames)),96)
                output.write_bytes(b'new')

            def join(cmd, cwd, check):
                (cwd/'result/finished.mp4').write_bytes(b'joined')

            with (patch.object(glide,'inspect',return_value=('reuse',endpoint)),
                  patch.object(glide,'inspect_video',return_value=np.arange(192)/24),
                  patch.object(glide,'measure',return_value=motion([0]*95)),
                  patch.object(glide.cv2,'VideoCapture') as video,
                  patch.object(glide,'encode',side_effect=encode),
                  patch.object(glide.subprocess,'run',side_effect=join)):
                video.return_value.read.return_value = (True, pixels[8:-8])
                result = root/'out'
                glide.finish_chapter(film,result)
                with self.assertRaisesRegex(ValueError,'new output'):
                    glide.finish_chapter(film,result)

            folder = result/'handoff'
            data = read(result/'glide.json')
            endpoint_image = glide.reframe(pixels[8:-8],data['magnification'][-1])
            np.testing.assert_array_equal(cv2.imread(str(folder/endpoint.name)),endpoint_image)
            self.assertEqual(set(read(folder/'receipt.json')['frames']),
                             {'frame_084.png','frame_094.png','frame_096.png'})
            binding = bind(folder,root,False)
            _, _, info = load(binding,root,(64,32))
            self.assertEqual(info['film_sha256'],digest(result/'finished.mp4'))
            decisions = dict(version=2, guides={}, handoff=binding, prefix=dict(sha256=digest(prefix)))
            with self.assertRaisesRegex(ValueError,'matches this glide'):
                resolve(dict(resolution=[64,32],shots=[]),decisions,root)
            (folder/endpoint.name).write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Changed handoff'):
                load(binding,root,(64,32))
