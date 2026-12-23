"""Offline checks for developer-only source frame diagnostics."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image

from tools import frame_analysis as study, scene_selection


class Measurements(unittest.TestCase):
    def test_report_adds_metrics_without_affecting_live_selection(self):
        previous = np.random.default_rng(1).uniform(0, 255, (96, 128)).astype(np.float32)
        image = np.roll(previous, 3, axis=1)
        camera = dict(pan_x=0, pan_y=0, rotation=0, zoom=1)
        with patch('cv2.Canny', side_effect=AssertionError('offline only')):
            live = scene_selection.measure(image, previous, camera)
        report = study.measure(image, previous, camera)
        self.assertEqual(set(report) - set(live), {'edges', 'contrast', 'entropy'})
        self.assertEqual(live, {k: report[k] for k in live})

    def test_flat_and_missing_previous(self):
        gray = np.full((96, 128), 100, np.float32)
        row = study.measure(gray)
        self.assertEqual([row[k] for k in ('fine', 'mid', 'entropy', 'contrast', 'edges')], [0]*5)
        self.assertIsNone(row['change'])
        self.assertIsNone(row['consistency'])

    def test_blur_reduces_texture_and_contrast(self):
        gray = np.random.default_rng(23).integers(0, 256, (96, 128)).astype(np.float32)
        sharp = study.measure(gray)
        blur = study.measure(cv2.GaussianBlur(gray, (0, 0), 2))
        for k in ('fine', 'mid', 'edges', 'entropy', 'contrast'):
            self.assertLess(blur[k], sharp[k], k)

    def test_camera_pan_compensates_translation(self):
        before = np.random.default_rng(9).integers(0, 256, (96, 128)).astype(np.float32)
        after = np.roll(before, -4, axis=1)
        cue = dict(zoom=1, rotation=0, pan_x=4/128, pan_y=0)
        row = study.measure(after, before, cue)
        self.assertEqual(row['change'], 0)
        self.assertEqual(row['consistency'], 1)
        self.assertGreater(study.measure(after, before, dict(cue, pan_x=0))['change'], 10)

    def test_no_peaks_on_plateau_and_short_peak_at_start(self):
        rows = [dict(fine=1, mid=1) for _ in range(8)]
        self.assertEqual(study.candidates(rows, 4), [])
        for i in (0, 5):
            rows[i]['fine'] = 4
        self.assertEqual(study.candidates(rows, 4), [0, 5])


class Report(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / 'A #1'
        self.folder.mkdir()
        self.bundle = self.root / 'bundle'
        self.bundle.mkdir()
        self.target = self.root / 'results'
        board = dict(start_image='starter.png', duration=.5, generation_fps=4,
                     timeline=[dict(seconds=0, denoise=.45, prompt='test', hold=dict(anchor='starter', seconds=.25)),
                               dict(seconds=.25, denoise=.7)])
        def write(folder, name, obj):
            data = json.dumps(obj).encode()
            (folder / name).write_bytes(data)
            return hashlib.sha256(data).hexdigest()
        board_hash = write(self.bundle, 'board.json', board)
        manifest = write(self.bundle, 'manifest.json', {'sha256': {'board.json': board_hash}})
        request = dict(id='job1', manifest=manifest,
                       plan=dict(generated_frames=2, generation_fps=4, width=64, height=32))
        write(self.folder, 'request.json', request)
        frames = {}
        for i in range(2):
            f = self.folder / f'frame_{i:06d}.png'
            Image.new('RGB', (64, 32), (i*10,)*3).save(f)
            frames[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
        write(self.folder, 'report.json', dict(request=request, frames=frames))

    def analyze(self, picks=(1,)):
        return study.analyze('A </script>', self.bundle, self.folder, picks, self.target)

    def test_dry_run_and_report_are_read_only(self):
        def snapshot():
            return {p: p.read_bytes() for path in (self.folder, self.bundle) for p in path.iterdir()}
        before = snapshot()
        run = self.analyze()
        self.assertEqual(run['rows'][0]['hold_anchor'], -1)
        self.assertNotIn('hold_anchor', run['rows'][1])
        self.assertEqual(run['rows'][1]['denoise'], .7)
        self.assertEqual(run['path'], '../A%20%231')
        study.save([run], self.target)
        html = (self.target / 'index.html').read_text(encoding='utf8')
        self.assertNotIn('A </script>', html)
        self.assertNotIn('/*RUN_DATA*/', html)
        self.assertIn('True,False', (self.target / 'run-1.csv').read_text())
        with self.assertRaises(FileExistsError):
            study.save([run], self.target)
        self.assertEqual(before, snapshot())

    def test_annotations_are_bound_to_one_render(self):
        run = self.analyze([])
        for data in [dict(job='other'), dict(job='job1', picks=[2]),
                     dict(job='job1', notes={'-1': 'test'})]:
            with self.assertRaises(ValueError):
                study.annotate(run, data)
        study.annotate(run, dict(job='job1', phases={'0': 'Hold'}, notes={'1': 'fur'}, picks=[1]))
        study.save([run], self.target)
        self.assertIn('Hold,fur,True', (self.target / 'run-1.csv').read_text())

    def test_changed_storyboard_and_frame_rejected(self):
        (self.folder / 'frame_000001.png').write_bytes(b'edited')
        with self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            self.analyze()
        (self.bundle / 'board.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            self.analyze()

    def test_out_of_range_pick(self):
        with self.assertRaisesRegex(ValueError, 'Invalid frame range'):
            self.analyze([2])

    def test_no_report_inside_source(self):
        with patch('sys.stderr'), patch('sys.argv', ['frame_analysis', '--run', 'A', str(self.bundle),
                                str(self.folder), '--report', str(self.folder / 'report')]):
            with self.assertRaises(SystemExit):
                study.main()
