import json
import shutil
import subprocess
import sys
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

    def test_project_checks(self):
        root = ROOT / ".engineering"
        policy = json.loads((root / "policy.json").read_text())
        files = {path: (ROOT / path).read_bytes().decode() for path in policy["inputs"]}
        files["samples/seed1.png"] = {"blob": policy["stages"][0]["expected"]["seed_blob"]}
        for stage in policy["stages"][:2]:
            output = stage.get("output")
            self.board["timeline"][0]["seed"] = 90210
            candidate = dict(path=output, content=json.dumps(self.board) if output else None)
            code = (root / (stage["name"] + ".py")).read_text()
            code = code.replace('"/opt/proof"', repr(ROOT.as_posix()))
            raw = subprocess.check_output([sys.executable, "-I", "-B", "-c", code],
                    input=json.dumps(dict(files=files, candidate=candidate)).encode(), timeout=15)
            self.assertEqual(json.loads(raw), stage["expected"])

    def test_fixture_and_alternative_seed(self):
        example = json.loads((ROOT / ".engineering/fixture.json").read_text())
        contract(example)
        for seed in (True, -1, 2**64, "12345"):
            example["timeline"][0]["seed"] = seed
            with self.assertRaises(ValueError):
                contract(example)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg")
    def test_offline_video(self):
        self.board["timeline"][0]["seed"] = 90210
        self.board["music"]["bpm"] = 134
        self.assertEqual(verify(self.board)["frames"], 24)
