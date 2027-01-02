"""Check the decoded film clock and duration independently of finishing."""
import json
import math
import subprocess

import numpy as np


def inspect_video(path):
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                            'stream=codec_type:frame=best_effort_timestamp_time',
                            '-of', 'json', str(path)], check=True, capture_output=True)
    data = json.loads(probe.stdout)
    if [s['codec_type'] for s in data['streams']] != ['video']:
        raise ValueError('Use a silent film with one video stream. Finish before adding audio.')
    return np.array([float(x['best_effort_timestamp_time']) for x in data['frames']])


def check_times(timestamps, fps, frames):
    if (len(timestamps) != frames or not frames or not np.isfinite(timestamps).all()
            or not np.allclose(timestamps-timestamps[0], np.arange(frames)/fps,
                               rtol=0., atol=.002)):
        raise ValueError('Expected a complete constant-rate film')


def validate_timing(video, count, fps):
    times = inspect_video(video)
    check_times(times, fps, count)
    if abs(times[0]) > .002:
        raise ValueError('Expected the film to start at zero')
    # Presentation timestamps do not tell us how long the last frame stays on screen.
    duration = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1', str(video)], text=True).strip()
    if not duration or duration == 'N/A':
        raise ValueError('Expected a video stream with a known duration')
    if not math.isclose(float(duration), count / fps, abs_tol=.002):
        raise ValueError('Film duration differs from the frame clock')
