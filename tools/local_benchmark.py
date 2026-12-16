"""Run a fresh local issue 39 benchmark with the rehearsed engine and private ComfyUI."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from deploy.proof import render_job as job
from tools.check_proof import DRAFT
from tools.verify_proof_video import decode


def stage(proof, models):
    for name, digest in job.INPUTS.items():
        ref = DRAFT if name == job.BOARD else job.ENGINE
        source = "deploy/proof/" + name if name == "launch_comfy.py" else name
        raw = subprocess.check_output(["git", "show", ref + ":" + source], cwd=ROOT)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(name)
        (proof / name).parent.mkdir(parents=True, exist_ok=True)
        job.write_new(proof, name, raw)
    inventory = json.loads((ROOT / ".engineering/model-sources.json").read_bytes())
    if hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest() != job.RECEIPT:
        raise ValueError("Model list changed")
    for item in inventory["files"]:
        path = models / item["folder"] / item["filename"]
        if not path.exists() and item["folder"] == "text_encoders":
            path = models / "clip" / item["filename"]
        print("Verifying", path.name, flush=True)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != item["sha256"]:
                raise ValueError(path.name)


def run(portable, directory):
    directory.mkdir()
    proof = directory / "engine"
    comfy = portable / "ComfyUI"
    stage(proof, comfy / "models")
    with socket.socket() as s:
        s.bind((job.HOST, 0))
        port = s.getsockname()[1]
    cmd = [portable / "python_embeded/python.exe", "-s", "-B", "main.py",
           "--listen", job.HOST, "--port", str(port), "--disable-auto-launch",
           "--disable-all-custom-nodes", "--offline"]
    for name in ("input", "output", "temp", "user"):
        folder = directory / name
        folder.mkdir()
        cmd.extend(["--" + name + "-directory", str(folder)])
    opener = build_opener(ProxyHandler({}))
    base = f"http://{job.HOST}:{port}"
    started = time.monotonic()
    with (directory / "server.log").open("xb") as log:
        server = subprocess.Popen(cmd, cwd=comfy, stdout=log, stderr=subprocess.STDOUT)
        try:
            while time.monotonic() - started < job.STARTUP:
                if server.poll() is not None:
                    raise RuntimeError("Check server.log")
                try:
                    with opener.open(base + "/object_info", timeout=5) as response:
                        job.check_nodes(json.loads((proof / "flux-fp16-image-to-image.json").read_bytes()),
                                        json.load(response))
                    break
                except (URLError, TimeoutError):
                    time.sleep(1)
            else:
                raise TimeoutError("ComfyUI startup")
            with opener.open(base + "/system_stats", timeout=5) as response:
                device = json.load(response)["devices"][0]
            if device["type"] != "cuda":
                raise RuntimeError("CUDA required")
            startup = time.monotonic() - started
            print(device["name"], startup, flush=True)
            stats = job.timed_render(proof, directory / "result", port, local=True)
            stats.update(comfy=round(startup, 6), total=round(time.monotonic()-started, 6),
                         device=device["name"], engine=job.ENGINE)
            decode(directory / "result/preview.mp4", benchmark=True)
            job.write_new(directory, "local.json", json.dumps(stats, indent=2).encode())
            print(stats)
        finally:
            if server.poll() is None:
                server.terminate()
                server.wait(timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    run(args.portable.resolve(), args.directory.resolve())
