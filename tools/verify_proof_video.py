"""Validate the retrieved private preview without Modal credentials."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deploy.proof import render_job as job


def decode(video):
    stream, = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", video], timeout=15))["streams"]
    if (stream["codec_name"], stream["width"], stream["height"], stream["avg_frame_rate"],
            int(stream["nb_frames"]), float(stream["duration"])) != ("h264", 1024, 576, "24/1", 24, 1.0):
        raise ValueError("Incorrect preview stream")
    pixels = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", video,
        "-vf", "scale=1:1", "-fps_mode", "passthrough", "-frames:v", "25",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], timeout=15)
    if len(pixels) != 72:
        raise ValueError("Expected 24 decoded frames")
    return pixels


if __name__ == "__main__":
    path = Path(os.environ["RUNNER_TEMP"]) / "preview.mp4"
    decode(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    folder = job.job_id(os.environ["GITHUB_RUN_ID"])
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as summary:
        summary.write(f"""### Private GPU proof passed

Four recursive FLUX steps with seed 12345. Decoded 24 H.264 frames at 1024×576, 24 FPS, one second.

- Workflow `{os.environ['GITHUB_SHA']}`
- Engine `{job.ENGINE}` in `{job.IMAGE}`
- Private output `{job.OUTPUTS}/{folder}/preview.mp4`
- SHA-256 `{digest}`

Check Modal shutdown and usage before review. No artifact was published.
""")
