"""Exercise verified film replay with synthetic silent clips only."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from tools import film_reference as audit


class Boundaries(unittest.TestCase):
    def test_no_join_or_wrap_in_chapter_speed(self):
        rows = np.array([[30., 2., 11.], [40., 3., 5.], [20., 4., 17.], [50., 6., 9.]])
        motion = [[0, 2, 1], [0, 90, 1], [0, 8, 1]]
        one, two = audit.summarize(rows, motion, [0, 2, 4])
        self.assertEqual([one['median_speed'], two['median_speed']], [2., 8.])
        self.assertEqual([one['incoming_change'], two['incoming_change']], [11., 17.])
        self.assertEqual([one['mean_change'], two['mean_change']], [5., 9.])
        self.assertEqual(one['fine_detail'], 2.5)
        self.assertEqual(two['mean_luma'], 35.)

    def test_reject_partial_or_degenerate_ranges(self):
        for edges in ([1, 4], [0, 3], [0, 2, 2, 4], [0, 5, 4], [0, 1, 4], [0, 2.5, 4]):
            with self.subTest(edges=edges), self.assertRaisesRegex(ValueError, 'boundaries'):
                audit.summarize(np.zeros((4, 3)), np.zeros((3, 3)), edges)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
class Film(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.original = self.clip('original')

    def clip(self, name, filter_='null', fps=24, b_frames=3):
        movie = self.dir / (name + '.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-f', 'lavfi', '-i',
                        f'testsrc2=size=320x180:rate={fps}', '-vf', filter_, '-frames:v', '12',
                        '-an', '-c:v', 'libx264', '-threads', '1', '-crf', '0', '-bf', str(b_frames),
                        str(movie)], check=True)
        return movie

    def test_verified_replay_and_container_difference(self):
        saved = audit.record(self.original, [0, 6, 12])
        self.assertEqual(len(saved['decoded_sha256']), 12)
        self.assertEqual(saved['size'], [320, 180])
        self.assertTrue(audit.compare(self.original, saved))
        repacked = self.dir / 'remux.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(self.original),
                        '-metadata', 'title=Test', '-c', 'copy', str(repacked)], check=True)
        self.assertFalse(audit.compare(repacked, saved))

    def test_detect_changed_frame_and_clock(self):
        saved = audit.record(self.original, None)
        changed = self.clip('changed', "negate=enable='eq(n,5)'")
        with self.assertRaisesRegex(ValueError, 'frame 5 differs'):
            audit.compare(changed, saved)
        with self.assertRaisesRegex(ValueError, 'constant-rate'):
            audit.compare(self.clip('slow', fps=12), saved)

    def test_detect_long_last_frame_with_unchanged_timestamps(self):
        # Without B-frames the last packet is also the final displayed frame.
        source = self.clip('source', b_frames=0)
        held = self.dir / 'held.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(source), '-c', 'copy',
                        '-bsf:v', r'setts=duration=if(eq(N\,11)\,10*DURATION\,DURATION)',
                        str(held)], check=True)
        saved = audit.record(source, None)
        self.assertEqual(audit.frame_hashes(held), saved['decoded_sha256'])
        np.testing.assert_array_equal(audit.inspect_video(source), audit.inspect_video(held))
        with self.assertRaisesRegex(ValueError, 'duration'):
            audit.compare(held, saved)

    def test_never_replace_a_baseline(self):
        record = self.dir / 'ref.json'
        record.write_text('{}')
        with patch.object(sys, 'argv', ['film_reference', str(self.original), '--record', str(record)]), \
                patch.object(audit, 'record', return_value={'frames': 12}), \
                patch.object(sys, 'stderr'), self.assertRaises(SystemExit):
            audit.main()
        self.assertEqual(json.loads(record.read_bytes()), {})
