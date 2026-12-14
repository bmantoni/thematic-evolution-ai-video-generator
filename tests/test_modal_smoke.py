"""Simulated inference, real recursive renderer, H.264 encoder and decoder."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import chain_flux
from test_checkpoint_resume import FakeComfy, WORKFLOW
from verify_smoke import verify


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
class Smoke(unittest.TestCase):
    def test_preview(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "job"
            api = FakeComfy()
            args = ["chain_flux.py", "--storyboard", str(WORKFLOW.parent / "samples/modal_smoke.json"),
                    "--workflow", str(WORKFLOW), "--output", str(out)]
            with patch.object(sys, "argv", args), patch.object(
                    chain_flux.urllib.request, "urlopen", side_effect=api.request):
                chain_flux.main()
            self.assertEqual([s["seed"] for s in api.samplers], [12345] * 4)
            self.assertEqual(len(list(out.glob("frame_*.png"))), 4)
            video = out / "preview.mp4"
            result = verify(video)
            self.assertEqual(result["frames"], 24)
            self.assertEqual(len(result["sha256"]), 64)
            print("Simulated inference, decoded preview", result)
            video.write_bytes(video.read_bytes()[:30])
            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                verify(video)

    def test_missing_and_oversized(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "preview.mp4"
            with self.assertRaises(ValueError):
                verify(path)
            with path.open("wb") as stream:
                stream.truncate(10 * 1024**2 + 1)
            with self.assertRaises(ValueError):
                verify(path)
