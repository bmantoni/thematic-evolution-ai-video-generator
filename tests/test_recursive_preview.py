import json
import shutil
import unittest

from tools.verify_recursive_preview import ROOT, contract, verify


class RecursivePreview(unittest.TestCase):
    def setUp(self):
        first = json.loads((ROOT / "storyboard_unified_demo.json").read_text())["timeline"][0]
        self.board = dict(storyboard_version=2, start_image="samples/seed1.png", duration=1,
                          generation_fps=4, output_fps=24, music=dict(enabled=False, bpm=120),
                          interpolation=dict(enabled=False), timeline=[
                              dict(seconds=0, seed=12345, seed_mode="fixed", zoom=1, feedback_blend=1,
                                   color_coherence=0, denoise=first["denoise"], prompt=first["prompt"])])

    def test_contract(self):
        contract(self.board)
        for change in (dict(start_image="../seed.png"), dict(duration=True), dict(extra=1),
                       dict(timeline=[dict(self.board["timeline"][0], seed_mode="random")])):
            with self.assertRaises(ValueError):
                contract({**self.board, **change})

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg")
    def test_offline_video(self):
        self.assertEqual(verify(self.board)["frames"], 24)
