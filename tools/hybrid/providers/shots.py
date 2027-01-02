"""LTX workload identity, resource limits and shared job lifecycle."""
import hashlib
import json
from pathlib import Path
import time
import uuid

from tools.hybrid.files import save_json
from tools.hybrid.models import animation_rows

ROOT = Path(__file__).resolve().parents[2]/'ltx'
MODELS = animation_rows()
MODEL_ID = hashlib.sha256(json.dumps(MODELS).encode()).hexdigest()
WEIGHTS = 'visualizer-ltx-2-3-' + MODEL_ID[:12]
TIMEOUT = 900
RESOURCES = dict(gpu='L40S', cpu=(2, 4), memory=(16384, 32768))
APP = 'visualizer-custom'


def update(folder, job, **values):
    job.update(values)
    save_json(folder/'job.json', job)


def wait_for(check, description, timeout):
    start = time.monotonic()
    last = -30
    while True:
        value = check()
        if value is not None:
            return value
        elapsed = time.monotonic() - start
        if elapsed >= timeout:
            raise TimeoutError('Still waiting. Reconnect with --resume. No new job was started by this wait.')
        if elapsed-last >= 30:
            print(f'{description} · {elapsed:.0f}s elapsed', flush=True)
            last = elapsed
        time.sleep(3)


def identity():
    return 'ltx-shot-'+uuid.uuid4().hex
