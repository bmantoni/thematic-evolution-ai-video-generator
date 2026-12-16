"""Issue 39 sandbox boundary. This revision can only rehearse on CPU."""
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ENVIRONMENT = "visualizer-dev"
IMAGE = "im-EouecHAZtLWCcWvbNoapQX"
MODELS = "visualizer-proof-models-39"
OUTPUTS = "visualizer-proof-outputs-39"
MODEL_ROOT = Path("/work/models")
OUTPUT_ROOT = Path("/results")
PROOF = Path("/opt/proof")
RECEIPT = "32cdd32121cbf2ad6044dcaa935a108cda2d42eacb1a081f65aada520be608fe"
STARTUP = 300
RENDER = 600
HOST = "127.0.0.1"
PORT = 8188

# Bytes inside the approved image built from feedc8f, including the draft storyboard.
INPUTS = {
    "launch_comfy.py": "1a6dbc9cd098e3092ecb26ad09911a85fe64c9a4b5eb39da21fa2b8a65408452",
    "chain_flux.py": "f53bb71328edddc5ec23b8dbf221dcd53e410807b9c8e3bc3e33207021d5ac56",
    "flux-fp16-image-to-image.json": "a3bc4a54d7074ede5e8639d5f9c77ee89f005cfcf02beca298e448f157924847",
    "checkpoint_store.py": "2e6053ff3a3a54f964db510ff99b2f994194eb4a3f81635f608625900906fedc",
    "storyboard_timing.py": "4b7e6d694c51b74a913837f1ddc318480b7675ab4d02858f7ee33321cb898caa",
    "samples/seed1.png": "8f4863ab74ce7169e433311592c3b3e4f31f8c774c453d6f0ec570d6526a9263",
    "samples/storyboard_modal_proof.json": "b6b32016d697d637ce335963d8bf67b40232765b836811bb138065963127fa71",
}

ERRORS = {40: "Image input mismatch", 41: "Model receipt or files differ",
          42: "Read-only mount not confirmed", 43: "ComfyUI exited before readiness",
          44: "ComfyUI readiness timeout", 45: "Missing graph nodes or model choices",
          46: "Output reservation or sync failed", 47: "Sandbox setup failed"}


class Failure(Exception):
    pass


def job_id(run):
    if not re.fullmatch("[1-9][0-9]{0,19}", run):
        raise ValueError("Invalid Actions run ID")
    return "issue-39-" + run


def check_inputs(proof, models):
    for name, digest in INPUTS.items():
        candidate = proof / name
        if not candidate.is_file() or hashlib.sha256(candidate.read_bytes()).hexdigest() != digest:
            raise Failure(40)
    if not models.is_dir():
        raise Failure(41)
    root = models.resolve(strict=True)
    receipt = root / "verified.json"
    if receipt.is_symlink() or not receipt.is_file() or receipt.stat().st_size > 4096:
        raise Failure(41)
    data = receipt.read_bytes()
    if hashlib.sha256(data).hexdigest() != RECEIPT:
        raise Failure(41)
    # No create, truncate or write. Require the mount to reject write access.
    try:
        fd = os.open(receipt, os.O_WRONLY | os.O_NOFOLLOW)
    except OSError as error:
        if error.errno not in (errno.EROFS, errno.EACCES, errno.EPERM):
            raise Failure(42) from error
    else:
        os.close(fd)
        raise Failure(42)
    for item in json.loads(data)["files"]:
        path = root / item["folder"] / item["filename"]
        if (path.parent.is_symlink() or path.is_symlink() or not path.is_file()
                or path.stat().st_size != item["bytes"]):
            raise Failure(41)


def check_nodes(graph, info):
    for node in graph.values():
        kind = node["class_type"]
        if kind not in info:
            raise Failure(45)
        for key in ("unet_name", "vae_name", "clip_name1", "clip_name2"):
            if key in node["inputs"]:
                try:
                    spec = info[kind]["input"]["required"][key]
                    options = spec[1]["options"] if spec[0] == "COMBO" else spec[0]
                except (KeyError, IndexError, TypeError) as error:
                    raise Failure(45) from error
                if not isinstance(options, list) or node["inputs"][key] not in options:
                    raise Failure(45)


def check_server(graph):
    deadline = time.monotonic() + STARTUP
    opener = build_opener(ProxyHandler({}))
    command = [sys.executable, "main.py", "--cpu", "--listen", HOST, "--port", str(PORT),
               "--base-directory", "/work", "--disable-auto-launch", "--disable-all-custom-nodes",
               "--offline"]
    server = subprocess.Popen(command, cwd="/opt/ComfyUI", stdout=subprocess.DEVNULL,
                              stderr=subprocess.STDOUT)
    try:
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise Failure(43)
            try:
                with opener.open(f"http://{HOST}:{PORT}/object_info", timeout=5) as response:
                    info = json.load(response)
            except (URLError, TimeoutError):
                time.sleep(1)
                continue
            if time.monotonic() >= deadline:
                raise Failure(44)
            check_nodes(graph, info)
            return
        raise Failure(44)
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def evidence(run, revision):
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Invalid revision")
    return json.dumps(dict(job=job_id(run), revision=revision, image=IMAGE,
                           receipt=RECEIPT, mode="cpu-rehearsal", endpoint="loopback",
                           discovery="passed"), sort_keys=True).encode()


def rehearse(run, revision):
    record = evidence(run, revision)
    check_inputs(PROOF, MODEL_ROOT)
    directory = OUTPUT_ROOT / job_id(run)
    try:
        directory.mkdir(exist_ok=False)
    except OSError as error:
        raise Failure(46) from error
    graph = json.loads((PROOF / "flux-fp16-image-to-image.json").read_text())
    check_server(graph)
    try:
        with (directory / "rehearsal.json").open("xb") as stream:
            stream.write(record)
        subprocess.run(["sync", str(OUTPUT_ROOT)], check=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        raise Failure(46) from error


if __name__ == "__main__":
    try:
        rehearse(*sys.argv[1:])
    except Failure as error:
        sys.exit(error.args[0])
    except Exception:
        sys.exit(47)
