"""Issue 39 sandbox boundary. CPU discovery, fixed GPU proof or matched benchmark."""
from contextlib import contextmanager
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
REDUX_ROOT = Path("/work/redux")
REDUX_SOURCE = ".engineering/redux-model-sources.json"
REDUX = dict(models="visualizer-redux-c45861b95a200afa",
             inventory="c45861b95a200afafbaf3201c802e86c11e7e3ffbead4ee1be1288921fe0c600")
OUTPUT_ROOT = Path("/results")
PROOF = Path("/opt/proof")
RECEIPT = "32cdd32121cbf2ad6044dcaa935a108cda2d42eacb1a081f65aada520be608fe"
ENGINE = "feedc8f310f452ec630162f621d18e3c725b5730"
BOARD = "samples/storyboard_modal_proof.json"
REDUX_BOARD = "samples/storyboard_redux_proof.json"
REDUX_DIGEST = "ee5db6a48a1ffef396498f3a4c962ce9e19bdbd21939e3bc72b64cd1901eab74"
BENCHMARK_SHA = "6b6abb8af3a65f290ce4793d19e8c755145ef056eaabb1add565836cec1490b8"
MAX_VIDEO = 24 * 1024 * 1024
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
          46: "Output reservation or sync failed", 47: "Sandbox setup failed",
          48: "CUDA primary device not confirmed", 49: "Render exceeded ten minutes",
          50: "Recursive renderer failed", 51: "Missing frames or invalid preview size",
          52: "Checkpoint missing, changed or incompatible",
          53: "Redux graph or packaged inventory mismatch",
          54: "Redux receipt or model files differ", 55: "Creative proof evidence mismatch"}


class Failure(Exception):
    pass


def job_id(run):
    if not re.fullmatch("[1-9][0-9]{0,19}", run):
        raise ValueError("Invalid Actions run ID")
    return "issue-39-" + run


SELECTION = None


def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


@contextmanager
def selected(config):
    """Scope the pins to one invocation in the runner or its single worker."""
    global ENGINE, IMAGE, INPUTS, SELECTION
    if config is None:
        yield
        return
    release, pin = config["release"], config["pin"]
    creative = pin["storyboard"] == REDUX_DIGEST
    if creative and ("redux" not in release or config["resume"] is not None or "pause" in config):
        raise ValueError("Redux proof requires a fresh compatible release")
    board = REDUX_BOARD if creative else BOARD
    if (pin["release"] != identity(release) or pin["inventory"] != RECEIPT
            or release["inventory"] != RECEIPT or release["models"] != MODELS
            or (not creative and pin["storyboard"] != INPUTS[BOARD]) or release["files"][board] != pin["storyboard"]):
        raise ValueError("Invalid render pins")
    if "redux" in release:
        if (release["redux"] != REDUX or pin.get("redux_inventory") != REDUX["inventory"]
                or REDUX_SOURCE not in release["files"]):
            raise ValueError("Invalid Redux pins")
    elif "redux_inventory" in pin or REDUX_SOURCE in release["files"]:
        raise ValueError("Missing Redux release")
    job_id(pin["root"])
    if "pause" in config and (config["pause"] is not True or config["resume"] is not None):
        raise ValueError("Only a fresh render can pause")
    if config["resume"] is not None:
        job_id(config["resume"])
    previous = ENGINE, IMAGE, INPUTS, SELECTION
    try:
        ENGINE, IMAGE, SELECTION = release["engine"], release["image"], config
        INPUTS = {k: v for k, v in release["files"].items() if k != "Dockerfile"}
        yield
    finally:
        ENGINE, IMAGE, INPUTS, SELECTION = previous


def storyboard():
    if SELECTION and SELECTION["pin"]["storyboard"] == REDUX_DIGEST:
        return REDUX_BOARD
    return BOARD


def checkpoint_names(count):
    # Only the fixed four-frame proof's data files can cross the sandbox boundary.
    if not 0 <= count <= 4:
        raise ValueError("Invalid checkpoint length")
    names = ["checkpoint.json", "workflow.json", "plan.json", "starter.png", "run_config.json"]
    for index in range(count):
        names.extend([f"frame_{index:06d}.png", f".checkpoint/{index:06d}.json"])
    return names


def checkpoint_copy(source, destination, pin, *, restore):
    required = checkpoint_names(0)
    names = checkpoint_names(4)
    if source.is_symlink() or (source / ".checkpoint").is_symlink():
        raise Failure(52)
    hashes = {}
    size = 0
    destination.mkdir()
    (destination / ".checkpoint").mkdir()
    for name in names:
        path = source / name
        if path.is_symlink():
            raise Failure(52)
        if not path.exists() and name not in required:
            continue
        size += path.stat().st_size
        if not path.is_file() or size > MAX_VIDEO:
            raise Failure(52)
        data = path.read_bytes()
        hashes[name] = hashlib.sha256(data).hexdigest()
        write_new(destination, name, data)
    record = json.dumps(dict(pin=pin, files=hashes), sort_keys=True).encode()
    if restore:
        saved = source / "binding.json"
        if (saved.is_symlink() or not saved.is_file() or saved.stat().st_size != len(record)
                or saved.read_bytes() != record):
            raise Failure(52)
    else:
        write_new(destination, "binding.json", record)


def check_inputs(proof, models):
    for name, digest in INPUTS.items():
        candidate = proof / name
        if not candidate.is_file() or hashlib.sha256(candidate.read_bytes()).hexdigest() != digest:
            raise Failure(40)
    check_inventory(models, RECEIPT)
    if has_redux():
        check_inventory(REDUX_ROOT, REDUX["inventory"], mismatch=54)


def check_inventory(models, expected, mismatch=41):
    if not models.is_dir():
        raise Failure(mismatch)
    root = models.resolve(strict=True)
    receipt = root / "verified.json"
    if receipt.is_symlink() or not receipt.is_file() or receipt.stat().st_size > 4096:
        raise Failure(mismatch)
    data = receipt.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise Failure(mismatch)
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
            raise Failure(mismatch)


def has_redux():
    return SELECTION is not None and "redux" in SELECTION["release"]


def redux_paths(root):
    # Only add the two loader folders. Never replace the existing model search root.
    return {"redux": {"base_path": root.as_posix(), "is_default": True,
                      "clip_vision": "clip_vision", "style_models": "style_models"}}


def discovery_graph(proof):
    graph = json.loads((proof / "flux-fp16-image-to-image.json").read_bytes())
    if not has_redux():
        return graph
    # Use the exact image's branch builder. This graph is inspected, never submitted.
    program = """
import json, sys
import precision_feedback
from redux_reference import add_branch
graph = json.load(sys.stdin)
add_branch(graph, "discovery.png", 1.5)
print(json.dumps(graph))
"""
    try:
        data = subprocess.check_output([sys.executable, "-B", "-c", program], cwd=proof,
                                       input=json.dumps(graph).encode(), timeout=30,
                                       stderr=subprocess.DEVNULL)
        graph = json.loads(data)
        inventory = json.loads((proof / REDUX_SOURCE).read_bytes())
        loaders = {"clip_vision": ("CLIPVisionLoader", "clip_name"),
                   "style_models": ("StyleModelLoader", "style_model_name")}
        nodes = {n["class_type"]: n["inputs"] for n in graph.values()}
        if identity(inventory) != REDUX["inventory"]:
            raise Failure(53)
        for item in inventory["files"]:
            kind, field = loaders[item["folder"]]
            if nodes[kind][field] != item["filename"]:
                raise Failure(53)
        if not {"CLIPVisionEncode", "StyleModelApply"} <= nodes.keys():
            raise Failure(53)
    except (KeyError, ValueError, subprocess.SubprocessError) as error:
        raise Failure(53) from error
    return graph


def check_nodes(graph, info):
    for node in graph.values():
        kind = node["class_type"]
        if kind not in info:
            raise Failure(45)
        if kind in ("CLIPVisionLoader", "CLIPVisionEncode", "StyleModelLoader", "StyleModelApply"):
            schema = info[kind].get("input", {})
            required = set(schema.get("required", {}))
            allowed = required | set(schema.get("optional", {}))
            if not required <= node["inputs"].keys() <= allowed:
                raise Failure(45)
        for key in ("unet_name", "vae_name", "clip_name1", "clip_name2", "clip_name", "style_model_name"):
            if key in node["inputs"]:
                try:
                    spec = info[kind]["input"]["required"][key]
                    options = spec[1]["options"] if spec[0] == "COMBO" else spec[0]
                except (KeyError, IndexError, TypeError) as error:
                    raise Failure(45) from error
                if not isinstance(options, list) or node["inputs"][key] not in options:
                    raise Failure(45)


def benchmark_board(original):
    if hashlib.sha256(original).hexdigest() != INPUTS[BOARD]:
        raise Failure(40)
    data = json.loads(original)
    data["duration"] = 5
    board = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(board).hexdigest() != BENCHMARK_SHA:
        raise Failure(40)
    return board


# Executed by the same Python interpreter as the renderer, from the pinned image directory.
# Observe checkpoint boundaries without changing the engine, sampler or polling interval.
TIMED_ENGINE = """
import json, sys, time
import chain_flux as engine

clock = time.perf_counter
marks = []
initialize = engine.Checkpoint.initialize
write = engine.Checkpoint.write_frame
publish = engine.publish

def begin(self, *args):
    initialize(self, *args)
    marks.append(clock())

def frame(self, index, image):
    write(self, index, image)
    marks.append(clock())
    print('Checkpoint', index + 1, round(marks[-1] - marks[-2], 3), flush=True)

def finish(src, dst):
    publish(src, dst)
    if dst.name == 'preview.mp4':
        end = clock()
        with (dst.parent / 'timing.json').open('x') as f:
            json.dump(dict(frames=[round(b-a, 6) for a,b in zip(marks, marks[1:])],
                           encoding=round(end-marks[-1], 6)), f)

engine.Checkpoint.initialize = begin
engine.Checkpoint.write_frame = frame
engine.publish = finish
engine.main()
"""


def timed_render(proof, output, port, *, local=False):
    board = output.parent / "benchmark.json"
    write_new(board.parent, board.name, benchmark_board((proof / BOARD).read_bytes()))
    started = time.monotonic()
    try:
        subprocess.run([sys.executable, "-B", "-c", TIMED_ENGINE, "--storyboard", str(board),
                        "--output", str(output), "--server", f"http://{HOST}:{port}"],
                       cwd=proof, timeout=1200 if local else RENDER, check=True,
                       stdout=None if local else subprocess.DEVNULL, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired as error:
        raise Failure(49) from error
    except subprocess.CalledProcessError as error:
        raise Failure(50) from error
    elapsed = time.monotonic() - started
    stats = json.loads((output / "timing.json").read_bytes())
    if len(stats["frames"]) != 20:
        raise Failure(51)
    stats["renderer"] = round(elapsed, 6)
    stats["storyboard_sha256"] = hashlib.sha256(board.read_bytes()).hexdigest()
    return stats


# Run the packaged engine unchanged and stop only after its second durable write.
PAUSE_ENGINE = """
import chain_flux as engine
write = engine.Checkpoint.write_frame

def frame(self, index, image):
    write(self, index, image)
    if index == 1:
        raise SystemExit(0)

engine.Checkpoint.write_frame = frame
engine.main()
raise RuntimeError("Pause point missed")
"""


# Observe the pinned engine's submitted graphs and precision pass in its child process.
REDUX_ENGINE = r"""
import hashlib, io, json, sys, urllib.request
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
import chain_flux
import precision_feedback

send = urllib.request.urlopen
stabilize = precision_feedback.stabilize
uploads, prompts, measurements = {}, [], []
output = Path(sys.argv[sys.argv.index("--output") + 1])

def pixels(image):
    return hashlib.sha256(image.convert("RGB").tobytes()).digest()

references = {}
for name in ("fractal_colors_1.jpg", "iridescent_bubbles.jpg"):
    source = Path("references") / name
    with Image.open(source) as image:
        references[pixels(image)] = hashlib.sha256(source.read_bytes()).hexdigest()

def observe(request, **kwargs):
    if request.selector == "/upload/image":
        with send(request, **kwargs) as response:
            raw = response.read()
        result = json.loads(raw)
        filename = "/".join(filter(None, [result.get("subfolder"), result["name"]]))
        with Image.open(io.BytesIO(request.data.split(b"\r\n\r\n", 1)[1])) as uploaded:
            uploads[filename] = references.get(pixels(uploaded))
        return io.BytesIO(raw)
    if request.selector == "/prompt":
        graph = json.loads(request.data)["prompt"]
        sampler = graph["56:52"]["inputs"]
        active = sampler["positive"] == ["23005", 0]
        if len(prompts) >= 4 or sampler["seed"] != 12345:
            raise ValueError("Unexpected sampler")
        if active:
            style = graph["23005"]["inputs"]
            vision = graph["23003"]["inputs"]
            if (graph["23005"]["class_type"] != "StyleModelApply"
                    or style["clip_vision_output"] != ["23003", 0]
                    or vision["image"] != ["23001", 0] or style["strength_type"] != "multiply"):
                raise ValueError("Broken reference path")
            reference = uploads[graph["23001"]["inputs"]["image"]]
            if not reference:
                raise ValueError("Unknown reference")
            prompts.append([reference, style["strength"]])
        else:
            if sampler["positive"] != ["56:51", 0] or "23005" in graph:
                raise ValueError("Unexpected conditioning")
            prompts.append(None)
    return send(request, **kwargs)

def cdf(image):
    gray = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2GRAY)
    return np.bincount(gray.ravel(), minlength=256).cumsum() / gray.size

def measure(generated, transformed, reference, blend, coherence, luminance):
    args = generated, transformed, reference, blend, coherence
    corrected = stabilize(*args, luminance)
    control = stabilize(*args, 0)
    target = cdf(reference)
    before, after = (round(float(np.abs(cdf(im) - target).sum()), 6) for im in (control, corrected))
    changed = int(np.any(np.asarray(corrected) != np.asarray(control), axis=2).sum())
    measurements.append(dict(strength=luminance, before=before, after=after, changed=changed))
    return corrected

urllib.request.urlopen = observe
precision_feedback.stabilize = measure
chain_flux.main()
frames = [hashlib.sha256((output / f"frame_{i:06d}.png").read_bytes()).hexdigest() for i in range(4)]
with (output / "redux.json").open("x") as stream:
    json.dump(dict(prompts=prompts, luminance=measurements, frames=frames), stream)
"""


def verify_redux(data, files):
    expected = [None, [files["references/fractal_colors_1.jpg"], 1.5],
                [files["references/iridescent_bubbles.jpg"], 1.4], None]
    if (set(data) != {"prompts", "luminance", "frames"} or data["prompts"] != expected
            or len(data["luminance"]) != 4 or len(data["frames"]) != 4
            or any(not re.fullmatch("[0-9a-f]{64}", h) for h in data["frames"])):
        raise Failure(55)
    for row in data["luminance"]:
        if (set(row) != {"strength", "before", "after", "changed"}
                or row["strength"] != 0.15 or type(row["changed"]) is not int
                or not 0 <= row["changed"] <= 1024 * 576
                or any(type(row[k]) not in (float, int) or not 0 <= row[k] <= 255 for k in ("before", "after"))):
            raise Failure(55)
    if not any(row["changed"] for row in data["luminance"]):
        raise Failure(55)
    return data


def pausing():
    return bool(SELECTION and SELECTION.get("pause"))


def phase_timeout(phase, remaining=None, *, sandbox=None, reserve=0):
    """Bound a phase by its allowance and the remaining sandbox lifetime."""
    defaults = {'startup': STARTUP, 'render': RENDER}
    seconds = defaults[phase] if remaining is None else remaining
    if sandbox is not None:
        seconds = min(seconds, sandbox - reserve)
    if seconds <= 0:
        raise TimeoutError('Render allowance exhausted')
    return seconds


def render_preview(directory=None, *, render_seconds=None, sandbox_deadline=None, reserve=0):
    # The renderer needs local hard links. Copy only sealed checkpoints to the Volume.
    output = Path("/work/proof")
    resume = SELECTION and SELECTION["resume"]
    if resume:
        source = OUTPUT_ROOT / job_id(resume)
        if source.is_symlink():
            raise Failure(52)
        checkpoint_copy(source / "checkpoint", output, SELECTION["pin"], restore=True)
    try:
        command = ["-c", PAUSE_ENGINE] if pausing() else ["chain_flux.py"]
        if storyboard() == REDUX_BOARD:
            command = ["-c", REDUX_ENGINE]
        subprocess.run([sys.executable, *command, "--storyboard", storyboard(),
                        "--output", str(output), "--server", f"http://{HOST}:{PORT}",
                        *(["--resume"] if resume else [])],
                       cwd=PROOF, timeout=phase_timeout(
                           'render', render_seconds,
                           sandbox=None if sandbox_deadline is None else sandbox_deadline - time.monotonic(),
                           reserve=reserve), check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired as error:
        raise Failure(49) from error
    except subprocess.CalledProcessError as error:
        raise Failure(50) from error
    finally:
        if SELECTION and (output / "checkpoint.json").is_file():
            checkpoint_copy(output, directory / "checkpoint", SELECTION["pin"], restore=False)
            sync_timeout = 30 if sandbox_deadline is None else phase_timeout(
                'render', 30, sandbox=sandbox_deadline - time.monotonic())
            subprocess.run(["sync", str(OUTPUT_ROOT)], check=True, timeout=sync_timeout)
    if storyboard() == REDUX_BOARD:
        report = output / "redux.json"
        if report.is_symlink() or not report.is_file() or report.stat().st_size > 4096:
            raise Failure(55)
        data = verify_redux(json.loads(report.read_bytes()), INPUTS)
        write_new(directory, "redux.json", json.dumps(data, sort_keys=True).encode())
    return None if pausing() else collect_preview(output)


def collect_preview(output, count=4):
    frames = sorted(output.glob("frame_*.png"))
    preview = output / "preview.mp4"
    if ([p.name for p in frames] != [f"frame_{i:06}.png" for i in range(count)]
            or any(not p.is_file() or not p.stat().st_size for p in frames)
            or not preview.is_file() or not 0 < preview.stat().st_size <= MAX_VIDEO):
        raise Failure(51)
    return preview.read_bytes()


def manifest(run, revision, video, *, benchmark=False):
    record = json.loads(evidence(run, revision))
    record.update(mode="gpu-proof", engine=ENGINE, inputs=INPUTS, generated=4,
                  device="cuda", seed=12345, video_bytes=len(video),
                  video_sha256=hashlib.sha256(video).hexdigest())
    if storyboard() == REDUX_BOARD:
        record.update(mode="gpu-redux", storyboard_sha256=REDUX_DIGEST)
    if benchmark:
        record.update(mode="benchmark", generated=20, storyboard_sha256=BENCHMARK_SHA)
    return json.dumps(record, sort_keys=True).encode()


def write_new(directory, name, data):
    with (directory / name).open("xb") as stream:
        stream.write(data)


def check_server(graph, *, gpu=False, timing=None, directory=None, startup_seconds=None,
                 render_seconds=None, sandbox_deadline=None, reserve=0, on_ready=None):
    started = time.monotonic()
    deadline = started + phase_timeout(
        'startup', startup_seconds,
        sandbox=None if sandbox_deadline is None else sandbox_deadline - started, reserve=reserve)
    bounded = sandbox_deadline is not None or startup_seconds is not None

    def readiness_timeout(seconds):
        if not bounded:
            return seconds
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Failure(44)
        return min(seconds, remaining)
    opener = build_opener(ProxyHandler({}))
    command = [sys.executable, "main.py", *([] if gpu else ["--cpu"]), "--listen", HOST, "--port", str(PORT),
               "--base-directory", "/work", "--disable-auto-launch", "--disable-all-custom-nodes",
               "--offline"]
    if has_redux():
        config = Path("/work/redux-paths.yaml")
        write_new(config.parent, config.name, json.dumps(redux_paths(REDUX_ROOT)).encode())
        command.extend(["--extra-model-paths-config", str(config)])
    server = subprocess.Popen(command, cwd="/opt/ComfyUI", stdout=subprocess.DEVNULL,
                              stderr=subprocess.STDOUT)
    try:
        while time.monotonic() < deadline:
            if server.poll() is not None:
                raise Failure(43)
            try:
                with opener.open(f"http://{HOST}:{PORT}/object_info", timeout=readiness_timeout(5)) as response:
                    info = json.load(response)
            except (URLError, TimeoutError):
                time.sleep(readiness_timeout(1))
                continue
            if time.monotonic() >= deadline:
                raise Failure(44)
            check_nodes(graph, info)
            if gpu:
                with opener.open(f"http://{HOST}:{PORT}/system_stats", timeout=readiness_timeout(5)) as response:
                    devices = json.load(response)["devices"]
                if not devices or devices[0]["type"] != "cuda":
                    raise Failure(48)
                if time.monotonic() >= deadline:
                    raise Failure(44)
                if on_ready is not None:
                    return on_ready()
                if timing is not None:
                    timing["comfy"] = round(time.monotonic() - started, 6)
                    output = Path("/work/proof")
                    timing.update(timed_render(PROOF, output, PORT))
                    return collect_preview(output, 20)
                if render_seconds is None and sandbox_deadline is None:
                    return render_preview(directory)
                return render_preview(directory, render_seconds=render_seconds,
                                      sandbox_deadline=sandbox_deadline, reserve=reserve)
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
    record = dict(job=job_id(run), revision=revision, image=IMAGE, receipt=RECEIPT,
                  mode="cpu-rehearsal", endpoint="loopback", discovery="passed")
    if SELECTION:
        record.update(pin=SELECTION["pin"], resume=SELECTION["resume"])
    if has_redux():
        record["redux"] = dict(inventory=REDUX["inventory"], discovery="passed", read_only=True)
    return json.dumps(record, sort_keys=True).encode()


def execute(mode, run, revision):
    benchmark = mode == "benchmark"
    timing = {"entry_epoch": time.time()} if benchmark else None
    if mode not in ("rehearse", "render", "benchmark"):
        raise ValueError("Unknown mode")
    record = evidence(run, revision)
    check_inputs(PROOF, MODEL_ROOT)
    directory = OUTPUT_ROOT / job_id(run)
    try:
        directory.mkdir(exist_ok=False)
    except OSError as error:
        raise Failure(46) from error
    graph = discovery_graph(PROOF)
    video = check_server(graph, gpu=mode != "rehearse", timing=timing, directory=directory)
    storage_start = time.monotonic()
    try:
        if mode == "render" and pausing():
            if video is not None:
                raise Failure(51)
            return  # render_preview already synced the sealed checkpoint.
        if mode != "rehearse":
            write_new(directory, "preview.mp4", video)
            board = (PROOF / storyboard()).read_bytes()
            write_new(directory, "storyboard.json", benchmark_board(board) if benchmark else board)
            write_new(directory, "manifest.json", manifest(run, revision, video, benchmark=benchmark))
        else:
            write_new(directory, "rehearsal.json", record)
        subprocess.run(["sync", str(OUTPUT_ROOT)], check=True, timeout=30)
        if benchmark:
            timing["storage"] = round(time.monotonic() - storage_start, 6)
            timing["video_sha256"] = hashlib.sha256(video).hexdigest()
            write_new(directory, "timing.json", json.dumps(timing).encode())
            subprocess.run(["sync", str(OUTPUT_ROOT)], check=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        raise Failure(46) from error


if __name__ == "__main__":
    try:
        if len(sys.argv) not in (4, 5):
            raise ValueError("Incorrect worker arguments")
        with selected(json.loads(sys.argv[4]) if len(sys.argv) == 5 else None):
            execute(*sys.argv[1:4])
    except Failure as error:
        sys.exit(error.args[0])
    except Exception:
        sys.exit(47)
