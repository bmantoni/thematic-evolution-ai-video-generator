"""Check the one-second reference preview. Media checks cannot prove GPU execution."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess


def verify(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 10 * 1024**2:
        raise ValueError("Expected a regular preview file up to 10 MiB")
    args = ["-v", "error", "-protocol_whitelist", "file", "-f", "mov", "-i", str(path.resolve())]
    probe = subprocess.run(["ffprobe", *args, "-show_streams", "-of", "json"],
                           check=True, capture_output=True, timeout=30)
    streams = json.loads(probe.stdout)["streams"]
    if len(streams) != 1 or streams[0]["codec_name"] != "h264":
        raise ValueError("Expected a single H.264 stream")
    video = streams[0]
    if (video["width"], video["height"]) != (1024, 576):
        raise ValueError("Expected 1024x576")
    if Fraction(video["avg_frame_rate"]) != 24 or Fraction(video["duration"]) != 1:
        raise ValueError("Expected one second at 24 FPS")
    decoded = subprocess.run(
        ["ffmpeg", "-nostdin", "-xerror", *args, "-map", "0:v:0", "-fps_mode", "passthrough",
         "-frames:v", "25", "-f", "framemd5", "-"],
        check=True, stdout=subprocess.PIPE, timeout=30)
    frames = [line for line in decoded.stdout.splitlines() if line and not line.startswith(b"#")]
    if len(frames) != 24:
        raise ValueError("Expected exactly 24 decoded frames")
    return dict(width=video["width"], height=video["height"], fps=24, duration_seconds=1,
                frames=len(frames), codec="h264", sha256=hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    print(json.dumps(verify(parser.parse_args().preview), sort_keys=True))
