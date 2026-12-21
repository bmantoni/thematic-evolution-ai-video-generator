"""Validate the retrieved private preview without Modal credentials."""
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def verify_video(video, plan):
    """Read a finished local video against a validated RenderPlan without modifying it.

    Presentation timestamps and stream duration are integer ticks. Compare them
    as fractions so rounded decimal metadata cannot hide a cadence error.
    Only a content-free result crosses the private verification boundary.
    """
    try:
        path = Path(video).resolve(strict=True)
        if not path.is_file():
            raise ValueError('Expected a regular video file')
        count = plan.output_frames
        rate = Fraction(plan.output_fps)
        duration = Fraction(count, 1) / rate
        size = (plan.width, plan.height)
        if count < 1 or rate <= 0 or float(duration) != plan.duration_seconds:
            raise ValueError('Inconsistent render plan')
        probe = subprocess.run([
            'ffprobe', '-v', 'error', '-protocol_whitelist', 'file',
            '-select_streams', 'v', '-show_frames', '-show_streams',
            '-show_entries',
            'stream=width,height,avg_frame_rate,time_base,duration_ts,start_pts,nb_frames:'
            'frame=width,height,pts', '-of', 'json', str(path)],
            capture_output=True, check=True, timeout=120)
        if probe.stderr:
            raise ValueError('Decoder reported an error')
        data = json.loads(probe.stdout)
        stream, = data['streams']
        frames = data['frames']
        tick = Fraction(stream['time_base'])
        if (tick <= 0 or (stream['width'], stream['height']) != size
                or Fraction(stream['avg_frame_rate']) != rate
                or int(stream['start_pts']) != 0
                or int(stream['duration_ts']) * tick != duration
                or int(stream.get('nb_frames', count)) != count
                or len(frames) != count):
            raise ValueError('Incorrect video stream')
        for index, frame in enumerate(frames):
            if ((frame['width'], frame['height']) != size
                    or frame['pts'] * tick != Fraction(index, 1) / rate):
                raise ValueError('Incorrect decoded frame')

        # Independently decode with fatal errors and no frame duplication or
        # dropping. One RGB pixel per frame keeps the captured output small.
        decoded = subprocess.run([
            'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file',
            '-i', str(path), '-map', '0:v:0', '-vf', 'scale=1:1',
            '-fps_mode', 'passthrough', '-frames:v', str(count + 1),
            '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'],
            capture_output=True, check=True, timeout=120)
        if decoded.stderr or len(decoded.stdout) != count * 3:
            raise ValueError('Incorrect decoded frame count')
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError,
            ArithmeticError, RuntimeError):
        pass
    else:
        return {'verified': True, 'decoded_frames': count}
    raise ValueError('Private video verification failed')


def decode(video, *, benchmark=False):
    duration = 5 if benchmark else 1
    count = 24 * duration
    stream, = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", video], timeout=15))["streams"]
    if (stream["codec_name"], stream["width"], stream["height"], stream["avg_frame_rate"],
            int(stream["nb_frames"]), float(stream["duration"])) != ("h264", 1024, 576, "24/1", count, duration):
        raise ValueError("Incorrect preview stream")
    pixels = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", video,
        "-vf", "scale=1:1", "-fps_mode", "passthrough", "-frames:v", str(count + 1),
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], timeout=15)
    if len(pixels) != count * 3:
        raise ValueError(f"Expected {count} decoded frames")
    return pixels


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from deploy.proof import render_job as job

    path = Path(os.environ["RUNNER_TEMP"]) / "preview.mp4"
    benchmark = sys.argv[1:] == ["benchmark"]
    selection = json.loads(os.environ["SELECTION"]) if sys.argv[1:] == ["released"] else None
    decode(path, benchmark=benchmark)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    folder = job.job_id(os.environ["GITHUB_RUN_ID"])
    with job.selected(selection), Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as summary:
        summary.write(f"""### Private GPU proof passed

{20 if benchmark else 4} recursive FLUX steps with seed 12345. Decoded {120 if benchmark else 24} H.264 frames at 1024×576, 24 FPS.

- Workflow `{os.environ['GITHUB_SHA']}`
- Engine `{job.ENGINE}` in `{job.IMAGE}`
- Private output `{job.OUTPUTS}/{folder}/preview.mp4`
- SHA-256 `{digest}`

Check Modal shutdown and usage before review. No artifact was published.
""")
        if job.storyboard() == job.REDUX_BOARD:
            print("\nRedux proof with both references and luminance coherence 0.15. "
                  "See the render log for per-frame measurements.", file=summary)
        if selection:
            print(f"\nRelease `{selection['pin']['release']}` for run `{selection['pin']['root']}`", file=summary)
