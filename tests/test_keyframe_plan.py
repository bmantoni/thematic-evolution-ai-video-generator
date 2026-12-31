"""Offline guide planning, without model files or a renderer."""
import json
from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from tools.keyframe_plan import plan, positions, shortlist, thin


class FakeEncoder:
    def __init__(self, changed=True):
        self.calls = []
        self.changed = changed

    def text(self, prompt):
        return np.array([1., 0.]) if prompt == 'before' else np.array([0., 1.])

    def image(self, path):
        self.calls.append(path)
        return self.text('after' if self.changed and int(path.stem) >= 2 else 'before')


class TestKeyframes(unittest.TestCase):
    def test_artist_schedule(self):
        self.assertEqual(positions(6, 96, 8), [0, 32, 48, 56, 72, 96])

    def test_order_and_grid(self):
        for stride in (1, 4, 8):
            for blocks in range(1, 20):
                for n in range(2, blocks+2):
                    times = positions(n, blocks*stride, stride)
                    self.assertEqual(len(times), n)
                    self.assertEqual(times, sorted(set(times)))
                    self.assertEqual((times[0], times[-1]), (0, blocks*stride))
                    self.assertTrue(all(t % stride == 0 for t in times))

    def test_unrepresentable(self):
        for args in [(1, 96, 8), (4, 16, 8), (3, 95, 8), (3, 96, 0)]:
            with self.assertRaises(ValueError):
                positions(*args)

    def test_thin_preserves_endpoints(self):
        v = [np.array([x]) for x in [0, 0, 1, 2, 2]]
        self.assertEqual(thin(v, 5), [0, 2, 4])
        self.assertEqual(thin(v, 2), [0, 4])

    def test_rank_and_duplicate_filter(self):
        rows = [dict(frame=i, destination=i, score=i, confirmed=i < 5) for i in range(6)]
        vector = np.eye(6)
        vector[2] = vector[4]
        self.assertEqual(shortlist(rows, vector), [4, 1])

    def test_plan_and_pin(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            images = [f'{i}.png' for i in range(7)]
            rng = np.random.default_rng(33)
            for p in images:
                cv2.imwrite(str(root/p), rng.integers(0, 255, (64, 80), dtype=np.uint8))
            spec = dict(sources=images, first=20, fps=4, outgoing='before', destination='after')
            model = FakeEncoder()
            result = plan(spec, root, model, alternatives=True)
            self.assertEqual(result['status'], 'suggested')
            self.assertEqual(len(model.calls), len(images))
            self.assertGreaterEqual(result['selected'], 23)
            pin = plan(spec, root, FakeEncoder(), pin=22)
            self.assertEqual(pin['status'], 'pinned')
            self.assertEqual(pin['guides'], result['alternatives'][22])
            self.assertEqual(pin['guides'][-1]['playback'], 96)
            self.assertEqual(pin['guides'][-1]['source'], 22)
            self.assertEqual(len(pin['guides'][-1]['sha256']), 64)
            json.dumps(result, allow_nan=False)
            self.assertEqual(plan(spec, root, FakeEncoder(False))['status'], 'needs review')
            with self.assertRaises(ValueError):
                plan(spec, root, model, pin=20)
            with self.assertRaises(ValueError):
                plan(spec, root, model, pin=27)
