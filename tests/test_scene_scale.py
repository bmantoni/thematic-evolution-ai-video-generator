"""Scale controls for automatic scene selection. No model or renderer needed."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import cv2
import numpy as np

from checkpoint_store import Checkpoint, digest
from tools import branch, scene_replay
from tools.adaptive_holds import AdaptiveHolds
from tools.scene_selection import analysis_image


class AnalysisScale(unittest.TestCase):
    def test_aspect_ratio_and_native_small_inputs(self):
        for shape in [(576, 1024), (640, 360), (128, 128)]:
            x = np.zeros(shape, np.float32)
            self.assertIs(analysis_image(x), x)
        for shape, expected in [((1008, 1792), (576, 1024)), ((1536, 864), (1024, 576)),
                                ((1536, 1536), (1024, 1024)), ((1080, 1920), (576, 1024))]:
            x = analysis_image(np.full(shape, 42, np.float32))
            self.assertEqual(x.shape, expected)
            self.assertEqual(x.dtype, np.float32)
            np.testing.assert_allclose(x, 42, atol=.001)

    def test_full_search_and_replay(self):
        # A textured vertical split changes to a horizontal split, then settles.
        y, x = np.indices((576, 1024))
        tiles = ((x // 4 + y // 4) % 2) * 42
        scenes = [(35 + tiles + 112 * mask).astype(np.uint8)
                  for mask in (x > 512, y > 288)]
        for width in (1024, 1536, 1792):
            with self.subTest(width=width), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                images = [cv2.resize(im, (width, width*9//16), interpolation=cv2.INTER_NEAREST)
                          for im in scenes]
                frames = {}
                plan = []
                for i in range(5):
                    p = root / f'frame_{i:06d}.png'
                    self.assertTrue(cv2.imwrite(str(p), images[int(i > 0)]))
                    frames[p.name] = digest(p)
                    plan.append(dict(zoom=1, rotation=0, pan_x=0, pan_y=0, denoise=.6,
                                     feedback_blend=.8, prompt='waves'))
                plan[1]['adaptive_hold'] = dict(end=5, frames=4, evolution='scene-v1',
                                                elaboration_prompt='ripples')
                parent = SimpleNamespace(folder=root, report=dict(frames=frames), cues=plan,
                                         plan=SimpleNamespace(generation_fps=4))
                (native, scaled), = scene_replay.compare(parent)
                self.assertEqual(scaled['choice'], 2)
                self.assertEqual(scaled['evolution'][0]['prompt'], 'ripples')
                if width == 1024:
                    self.assertEqual(native, scaled)
                    parent.report['scenes'] = dict(matcher=dict(model='clip-b32-v1'))
                    with self.assertRaisesRegex(ValueError, 'original CPU scene model'):
                        scene_replay.compare(parent)
                    del parent.report['scenes']
                self.assertEqual({p.name: digest(p) for p in root.iterdir()}, frames)
                (root / 'frame_000003.png').write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'Changed source frame 3'):
                    scene_replay.compare(parent)

    def test_grid_applies_to_whole_search_only_on_new_scene_cues(self):
        image = np.ones((864, 1536), np.uint8)
        with tempfile.TemporaryDirectory() as tmp:
            cp = Checkpoint(Path(tmp))
            cv2.imwrite(str(cp.frame(0)), image)
            cv2.imwrite(str(cp.frame(1)), image)
            for boundary, evolution, width in [(None, 'scene-v1', 1536), (2, 'scene-v1', 1536),
                                               (1, 'scene-v1', 1024), (0, 'settle-v1', 1536)]:
                spec = dict(evolution=evolution, end=5, frames=4)
                plan = [{}, dict(adaptive_hold=spec, zoom=1, rotation=0, pan_x=0, pan_y=0)]
                selector = AdaptiveHolds(plan, {}, cp, 0, 4, grid_from=boundary)
                selector.observe(1, restoring=True)
                self.assertEqual(selector.previous.shape[1], width)
                self.assertEqual(selector.search.reference.shape[1], width)

    def test_branch_inherits_earlier_grid_and_uses_new_grid_after_cut(self):
        report = dict(frames={f'frame_{i:06d}.png': 'hash' for i in range(5)})
        for first, expected in [(None, 4), (0, 0), (2, 2), (5, 4)]:
            if first is not None:
                report['scene_grid_1024_from'] = first
            take = branch.take_settings(dict(id='take'), report, [dict(seed=i) for i in range(6)], 4, None)
            self.assertEqual(take['scene_grid_1024_from'], expected)
