"""Offline issue 39 fixture. Read one storyboard JSON object from stdin."""
import ast
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import chain_flux


def check(ok, message):
    if not ok:
        raise ValueError(message)


def contract(board):
    required = {"storyboard_version", "start_image", "duration", "generation_fps",
                "output_fps", "music", "interpolation", "timeline"}
    check(isinstance(board, dict) and set(board) == required, "Unexpected storyboard settings")
    check(board["start_image"] == "samples/seed1.png", "Unexpected image")
    for key, value in dict(storyboard_version=2, duration=1, generation_fps=4, output_fps=24).items():
        check(type(board[key]) in (int, float) and board[key] == value, key)
    music = board["music"]
    check(isinstance(music, dict) and set(music) == {"enabled", "bpm"} and music["enabled"] is False
          and type(music["bpm"]) in (int, float) and 0 < music["bpm"] <= 1000, "Invalid music")
    check(board["interpolation"] == {"enabled": False}
          and board["interpolation"]["enabled"] is False, "Interpolation must be disabled")
    check(isinstance(board["timeline"], list) and len(board["timeline"]) == 1, "One initial event")
    event = board["timeline"][0]
    demo = json.loads((ROOT / "storyboard_unified_demo.json").read_text())
    first = demo["timeline"][0]
    check(isinstance(event, dict) and type(event.get("seed")) is int
          and 0 <= event["seed"] < 2**64, "Expected an unsigned seed")
    target = dict(seconds=0, seed=event["seed"], seed_mode="fixed", zoom=1, feedback_blend=1,
                  color_coherence=0, denoise=first["denoise"], prompt=first["prompt"])
    check(set(target) - {"feedback_blend", "color_coherence"} <= set(event) <= set(target)
          and all(v == target[k] and type(v) is not bool for k, v in event.items()), "Unapproved timeline")
    return event


COLORS = [(200, 30, 30), (20, 180, 40), (30, 40, 205), (230, 195, 40)]


class Fixture:
    def __init__(self, seed):
        self.seed = seed
        self.previous = chain_flux.fit_starter(ROOT / "samples/seed1.png")
        check(self.previous.size == (1024, 576), "Seed dimensions")
        self.sequence = []

    def __call__(self, request, timeout):
        path = request.selector
        step, phase = divmod(len(self.sequence), 4)
        check(step < 4 and request.host == "127.0.0.1:8188", "Unexpected request")
        self.sequence.append(phase)
        if phase == 0:
            check(path == "/upload/image", "Expected an upload")
            image = Image.open(io.BytesIO(request.data[request.data.index(b"\x89PNG"):])).convert("RGB")
            check(image.size == self.previous.size and image.tobytes() == self.previous.tobytes(),
                  "Input did not match the previous output")
            response = {"name": f"input-{step}.png"}
        elif phase == 1:
            check(path == "/prompt", "Expected generation")
            graph = json.loads(request.data)["prompt"]
            check(graph["56:57"]["inputs"]["image"] == f"input-{step}.png"
                  and graph["56:52"]["inputs"]["seed"] == self.seed, "Incorrect sampler input")
            response = {"prompt_id": str(step)}
        elif phase == 2:
            check(path == f"/history/{step}", "Wrong job")
            response = {str(step): {"outputs": {"9": {"images": [{"filename": f"{step}.png"}]}}}}
        else:
            check(path.startswith(f"/view?filename={step}.png&"), "Wrong result")
            self.previous = Image.new("RGB", (1024, 576), COLORS[step])
            data = io.BytesIO()
            self.previous.save(data, "PNG")
            return io.BytesIO(data.getvalue())
        return io.BytesIO(json.dumps(response).encode())


def inspect_video(video):
    stream, = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", video], timeout=15))["streams"]
    check((stream["codec_name"], stream["width"], stream["height"], stream["avg_frame_rate"],
           int(stream["nb_frames"]), float(stream["duration"])) ==
          ("h264", 1024, 576, "24/1", 24, 1.0), "Incorrect preview stream")
    pixels = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", video,
        "-vf", "scale=1:1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], timeout=15)
    check(len(pixels) == 72 and all(abs(value - COLORS[i // 18][i % 3]) <= 10
                                    for i, value in enumerate(pixels)), "Expected six frames per color")


def verify(board):
    seed = contract(board)["seed"]
    fixture = Fixture(seed)
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(ROOT):
        path = Path(tmp) / "storyboard.json"
        out = Path(tmp) / "result"
        path.write_text(json.dumps(board), encoding="utf-8")
        args = ["chain_flux.py", "--storyboard", str(path), "--output", str(out)]
        with patch("urllib.request.urlopen", fixture), contextlib.redirect_stdout(io.StringIO()) as log:
            with patch.object(sys, "argv", args + ["--dry-run"]):
                chain_flux.main()
            lines = log.getvalue().splitlines()
            check(len(lines) == 4 and not fixture.sequence and not out.exists(), "Invalid dry run")
            for i, line in enumerate(lines):
                index, t, settings = line.split(" ", 2)
                check(int(index) == i and float(t) == i / 4 and ast.literal_eval(settings)["seed"] == seed,
                      "Dry-run timing or seed")
            with patch.object(sys, "argv", args):
                chain_flux.main()
        check(len(fixture.sequence) == 16, "Expected four complete cycles")
        inspect_video(out / "preview.mp4")
    return dict(fixture=True, recursive_inputs=4, fixed_seed=True, frames=24, fps=24,
                width=1024, height=576, seconds=1, codec="h264", repeats=6)


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin))))
