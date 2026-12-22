"""Review the private render plan offline or authorize a rehearsal or GPU proof."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from deploy.proof import render_job as job


def _private_checkpoint(storage, source, inventory_sha256, inputs, pin):
    """Read a trusted output inventory and verify a private frame prefix.

    The source job contains a version 2 Checkpoint initialized with the full
    private pin as compatibility and the validated starter identity as inputs.
    The inventory digest comes from independent job metadata.
    """
    import io
    import tempfile
    from checkpoint_store import Checkpoint
    from storyboard_resolution import fit_starter, parse_resolution
    from tools import engine_registry, private_inputs

    prefix = f'jobs/{source}/'
    store = storage.outputs
    if store is storage.inputs or type(inventory_sha256) is not str:
        raise ValueError('Invalid checkpoint source')
    with store._lock:
        _, files = private_inputs._job_files(store, prefix, source, inventory_sha256)

    count = sum(name.startswith('frame_') for name in files)
    if not 0 < count <= inputs.plan.generated_frames:
        raise ValueError('Invalid checkpoint length')
    expected = {'checkpoint.json', 'starter.png'}
    for index in range(count):
        expected.add(f'frame_{index:06d}.png')
        expected.add(f'.checkpoint/{index:06d}.json')
    if set(files) != expected:
        raise ValueError('Invalid checkpoint contents')

    resolution = parse_resolution(json.loads(inputs.storyboard_bytes.decode('utf-8-sig')))
    identity = dict(source_sha256=hashlib.sha256(inputs.starter_bytes).hexdigest(),
                    local=True, resolution=list(resolution) if resolution is not None else None,
                    effective_size=[inputs.plan.width, inputs.plan.height])
    manifest = json.loads(files['checkpoint.json'], object_pairs_hook=private_inputs._unique_fields)
    if (engine_registry.encode(manifest.get('compatibility')) != engine_registry.encode(pin)
            or engine_registry.encode(manifest.get('inputs')) != engine_registry.encode(identity)
            or engine_registry.encode(manifest.get('size')) != engine_registry.encode(identity['effective_size'])
            or type(manifest.get('version')) is not int or manifest['version'] != 2):
        raise ValueError('Checkpoint binding mismatch')

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        checkpoint = Checkpoint(root)
        checkpoint.directory.mkdir()
        # Only materialize names generated above, never arbitrary store keys.
        for name in expected:
            if name.startswith('.checkpoint/'):
                json.loads(files[name], object_pairs_hook=private_inputs._unique_fields)
            with (root / name).open('xb') as stream:
                stream.write(files[name])
        starter, _ = checkpoint.load(pin)
        original = fit_starter(io.BytesIO(inputs.starter_bytes), resolution)
        if starter.tobytes() != original.tobytes() or checkpoint.validate(count) != count:
            raise ValueError('Invalid checkpoint prefix')
    return dict(files=files, completed_frames=count, inventory_sha256=inventory_sha256)


class PrivateLimitExceeded(TimeoutError):
    """The simulated job cannot perform another requested unit of work."""


class _Allowance:
    """Authoritative offline ledger shared by all attempts at one root."""

    def __init__(self, pin, budget):
        from tools import engine_registry
        self.binding = engine_registry.encode(pin)
        self.budget = budget
        self.used = dict(startup=0, render=0, checkpoint=0)
        self.performance = None
        self.latest = None
        self.active = False
        self.closed = False

    @property
    def remaining(self):
        return self.budget.sandbox_seconds - sum(self.used.values())

    def timeout(self, phase):
        available = getattr(self.budget, phase + '_seconds') - self.used[phase]
        try:
            return job.phase_timeout(phase, available, sandbox=self.remaining,
                                     reserve=self.budget.checkpoint_seconds)
        except TimeoutError:
            raise PrivateLimitExceeded('Private render allowance exhausted') from None

    def snapshot(self):
        elapsed = sum(self.used.values())
        return dict(used_seconds=dict(self.used), total_seconds=elapsed,
                    cost_micros=elapsed * self.budget.rate_micros_per_second,
                    remaining_seconds=self.remaining)


def _performance(previous, measurements, restored, planned, startup, render, budget):
    """Build numeric-only offline reports. None means unavailable, never zero."""
    import math

    def number(name, default=None, *, integer=True):
        value = measurements.get(name, default)
        if value is None:
            return None
        if type(value) is not int and (integer or type(value) is not float or not math.isfinite(value)):
            raise ValueError('Invalid worker measurement')
        if not 0 <= value <= 2**63 - 1:
            raise ValueError('Invalid worker measurement')
        return value

    completed = number('completed_frames')
    if completed is not None and not restored <= completed <= planned:
        raise ValueError('Invalid completed frame count')
    frames = None if completed is None else completed - restored
    generation = number('generation_seconds', render, integer=False)
    if generation is None or generation > render:
        raise ValueError('Invalid generation time')
    peak = number('peak_gpu_memory_bytes')
    billed = number('billed_cost_micros')
    elapsed = startup + render + budget.checkpoint_seconds

    def report(startup, generation, elapsed, frames, peak, billed):
        return dict(
            source='simulated', startup_seconds=startup, generation_seconds=generation,
            total_seconds=elapsed, generated_frames=frames,
            seconds_per_generated_frame=generation / frames if frames else None,
            peak_gpu_memory_bytes=peak, billed_cost_micros=billed,
            estimated_cost_micros=elapsed * budget.rate_micros_per_second)

    attempt = report(startup, generation, elapsed, frames, peak, billed)
    if previous is None:
        return attempt, attempt.copy()

    def combine(key, operation=sum):
        values = (previous[key], attempt[key])
        return None if None in values else operation(values)

    cumulative = report(combine('startup_seconds'), combine('generation_seconds'),
                        combine('total_seconds'), combine('generated_frames'),
                        combine('peak_gpu_memory_bytes', max), combine('billed_cost_micros'))
    return attempt, cumulative


def _bounded_worker(storage, updated, run_id, inputs, config, worker, finished_video=None,
                    *, dispatch=False):
    """Drive a trusted simulated worker one predeclared interval at a time.

    Yield ('startup', seconds) followed by one or more ('render', seconds)
    intervals. Code after a yield runs only when the interval fits. Return a
    dict with completed_frames (including the restored prefix), optionally
    generation_seconds within render time, peak_gpu_memory_bytes and
    billed_cost_micros for this attempt. Legacy workers without measurements
    have unknown frame counts. Only the literal legacy status 'accepted' or
    the sanitized report is returned. Each attempt charges a fixed checkpoint
    interval, including failed attempts. No automatic retry.

    Dispatch workers write the final video to config['finished_video'] or
    return a measurement dictionary with status='interrupted' for a checkpoint.
    A verified final video closes the allowance permanently.
    """
    from render_settings import RenderBudget
    from tools import engine_registry

    pin = config['pin']
    root = pin['root']
    budget = RenderBudget(**pin['private']['budget'])
    store = storage.outputs
    if dispatch:
        finished_video = Path(inputs.output) / run_id / 'finished.mp4'
        if finished_video.exists() or finished_video.is_symlink():
            raise ValueError('Private video destination already exists')
        config['finished_video'] = finished_video
    with store._lock:
        ledgers = vars(store).setdefault('_private_allowances', {})
        ledger = ledgers.get(root)
        if config['resume'] is None:
            if ledger is not None:
                raise ValueError('Private job already started')
            ledger = _Allowance(pin, budget)
            ledgers[root] = ledger
        if (ledger is None or ledger.binding != engine_registry.encode(pin)
                or ledger.latest != config['resume'] or ledger.active or ledger.closed):
            raise ValueError('Invalid private continuation')
        startup = ledger.timeout('startup')
        render = ledger.timeout('render')
        ledger.active = True
        ledger.latest = run_id
        config['resources'] = resources(rehearsal=False, sandbox_seconds=ledger.remaining)
        config['startup_timeout'] = startup
        config['render_timeout'] = render
        config['allowance'] = ledger.snapshot()

    restored = config.get('checkpoint', {}).get('completed_frames', 0)
    planned = inputs.plan.generated_frames
    before = ledger.used.copy()
    completed = False
    verified = False
    iterator = None
    try:
        iterator = iter(worker(inputs, config))
        prior = None
        while True:
            try:
                interval = next(iterator)
            except StopIteration as done:
                if prior != 'render':
                    raise ValueError('Incomplete simulated worker protocol')
                raw = done.value
                measurements = raw if type(raw) is dict else {}
                attempt, cumulative = _performance(
                    ledger.performance, measurements, restored, planned,
                    ledger.used['startup'] - before['startup'],
                    ledger.used['render'] - before['render'], budget)
                report = dict(attempt=attempt, cumulative=cumulative.copy())
                result = 'accepted' if type(raw) is str and raw == 'accepted' else report
                if dispatch and measurements.get('status') == 'interrupted':
                    if finished_video.exists() or finished_video.is_symlink():
                        raise ValueError('Ambiguous private completion')
                    result = dict(status='interrupted', **report)
                elif finished_video is not None:
                    from tools.verify_proof_video import verify_video
                    if dispatch:
                        if (measurements.get('status', 'completed') != 'completed'
                                or measurements.get('completed_frames', planned) != planned
                                or finished_video.is_symlink()):
                            raise ValueError('Invalid private completion')
                    evidence = verify_video(finished_video, inputs.plan)
                    if dispatch:
                        if (type(evidence) is not dict or evidence.get('verified') is not True
                                or type(evidence.get('decoded_frames')) is not int
                                or evidence['decoded_frames'] != inputs.plan.output_frames):
                            raise ValueError('Invalid private video evidence')
                        evidence = dict(verified=True, decoded_frames=inputs.plan.output_frames)
                    report['video'] = evidence
                    verified = True
                    result = dict(status='completed', **report) if dispatch else report
                completed = True
                break
            if type(interval) is not tuple or len(interval) != 2:
                raise ValueError('Invalid simulated worker interval')
            phase, seconds = interval
            if (type(phase) is not str or phase not in ('startup', 'render')
                    or type(seconds) is not int or seconds <= 0
                    or (prior is None and phase != 'startup')
                    or (prior == 'render' and phase != 'render')):
                raise ValueError('Invalid simulated worker interval')
            timeout = ledger.timeout(phase)
            ledger.used[phase] += min(seconds, timeout)
            if seconds > timeout:
                raise PrivateLimitExceeded('Private render allowance exhausted')
            prior = phase
            if phase == 'startup':
                config['render_timeout'] = ledger.timeout('render')
    finally:
        try:
            if iterator is not None and hasattr(iterator, 'close'):
                iterator.close()
        finally:
            with store._lock:
                ledger.used['checkpoint'] += budget.checkpoint_seconds
                ledger.active = False
                ledger.closed = not completed or verified
                if completed:
                    ledger.performance = cumulative
                usage = ledger.snapshot()
    updated['private_usage'] = {**updated.get('private_usage', {}), root: usage}
    updated['private_performance'] = {**updated.get('private_performance', {}), root: report}
    return updated, result


def run_private(storage, digest, state, run_id, selector, output, worker, *, limits=None,
                expected_root=None, checkpoint_sha256=None, budget=None, finished_video=None,
                preflight_only=False, expected_pin=None, dispatch=False):
    """Validate a new or resumed stored job on Linux CPU before worker startup.

    For resume:<run>, supply the original root and trusted source job inventory
    SHA-256 independently of storage. The worker receives (RenderInputs, config)
    and consumes the in-memory payloads, including config['checkpoint'] on resume.
    Supply a trusted RenderBudget for the interval-based offline simulation.
    Continuations inherit it automatically. The updated registry is private.
    For bounded work only the second return value is public. The latest report
    is also stored under private_performance[root]. Without a budget the
    original CPU handoff is unchanged. For a finished bounded render, supply
    the expected local finished_video path independently of worker results.
    Verification runs before success is recorded, using the bound input plan.
    Omit it for checkpoint-only simulations. Only reports containing a verified
    video entry establish video completion. A preflight-only call returns the
    private pin without starting a worker or consuming an allowance. Pass that
    pin back as expected_pin to reject changes before execution. Dispatch
    requires an explicit budget and derives its own per-run video destination.
    Only an explicit interrupted report permits checkpoint-only dispatch.
    """
    from render_settings import DEFAULT_LIMITS, RenderBudget, RenderLimits
    from tools import engine_registry, private_inputs

    try:
        if dispatch and (type(budget) is not RenderBudget or finished_video is not None):
            raise ValueError('Invalid bounded dispatch')
        if not sys.platform.startswith('linux') or not isinstance(selector, str):
            raise ValueError('Expected a Linux private job')
        action, separator, source = selector.partition(':')
        if separator:
            if action != 'resume' or expected_root is None or checkpoint_sha256 is None:
                raise ValueError('Missing private resume metadata')
            job.job_id(source)
            job.job_id(expected_root)
            if limits is None:
                limits = RenderLimits(**state['pins'][expected_root]['private']['limits'])
        elif expected_root is not None or checkpoint_sha256 is not None:
            raise ValueError('Unexpected continuation metadata')
        if limits is None:
            limits = DEFAULT_LIMITS
        if type(limits) is not RenderLimits:
            raise ValueError('Invalid limits')
        with private_inputs.staged_snapshot(storage, digest, limits) as (root, inventory):
            updated, config, inputs = engine_registry.bind_private(
                state, run_id, selector, root, output, limits=limits, expected_root=expected_root,
                budget=budget)
            if inventory != {'manifest.json': inputs.manifest_sha256, **inputs.hashes}:
                raise ValueError('Stored inventory changed')
        if expected_pin is not None and engine_registry.encode(config['pin']) != engine_registry.encode(expected_pin):
            raise ValueError('Private dispatch binding changed')
        if separator:
            config['checkpoint'] = _private_checkpoint(
                storage, config['resume'], checkpoint_sha256, inputs, config['pin'])
        if dispatch and 'budget' not in config['pin']['private']:
            raise ValueError('Missing pinned allowance')
        if preflight_only:
            return config['pin']
    except Exception:
        raise ValueError('Private render preflight failed') from None

    # The temporary input directory is gone before the simulated GPU boundary.
    if 'budget' in config['pin']['private']:
        try:
            return _bounded_worker(storage, updated, run_id, inputs, config, worker,
                                   finished_video=finished_video, dispatch=dispatch)
        except PrivateLimitExceeded:
            failure = PrivateLimitExceeded('Private render allowance exhausted')
        except ValueError:
            failure = ValueError('Invalid private render attempt')
        except Exception:
            failure = RuntimeError('Private render worker failed')
        # Raise outside the handler so worker exceptions cannot escape via context.
        raise failure
    if finished_video is not None:
        raise ValueError('Finished video verification requires a bounded render')
    with storage.outputs._lock:
        if config['pin']['root'] in getattr(storage.outputs, '_private_allowances', {}):
            raise ValueError('Missing private job allowance')
    return updated, worker(inputs, config)


def resources(*, rehearsal, sandbox_seconds=None):
    if rehearsal:
        return dict(gpu=None, cpu=(1, 2), memory=(4096, 8192), timeout=job.STARTUP + 60)
    return dict(gpu="L40S", cpu=(2, 4), memory=(16384, 32768),
                timeout=job.STARTUP + job.RENDER if sandbox_seconds is None else sandbox_seconds)


def plan():
    return dict(image=job.IMAGE, environment=job.ENVIRONMENT,
                models=dict(name=job.MODELS, path=job.MODEL_ROOT.as_posix(), read_only=True),
                outputs=dict(name=job.OUTPUTS, path="/results/issue-39-<run-id>"),
                server=f"{job.HOST}:{job.PORT}", startup_seconds=job.STARTUP,
                render_seconds=job.RENDER, rehearsal=resources(rehearsal=True),
                gpu_proof=resources(rehearsal=False), gpu_dispatch_enabled=True, engine=job.ENGINE,
                workers=1, retries=0, block_network=True)


def authorize(env, inputs, head, *, gpu=False, benchmark=False):
    approval = "approve_gpu" if gpu else "approve_rehearsal"
    if benchmark and not gpu:
        raise ValueError("Benchmark requires GPU mode")
    if benchmark:
        approval = "approve_benchmark"
    expected = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                    GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                    GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                    GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=head, MODAL_ENVIRONMENT=job.ENVIRONMENT)
    if (any(env.get(k) != v for k, v in expected.items())
            or inputs != {"reviewed_sha": head, approval: "true", "bounds_confirmed": "true"}
            or not all(env.get(k, "").strip() for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"))):
        raise ValueError("Unapproved dispatch")
    job.evidence(env["GITHUB_RUN_ID"], head)


def read_bounded(volume, path, limit):
    data = bytearray()
    for chunk in volume.read_file(path):
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError("Oversized output")
    return bytes(data)


def verify_remote(volume, path, expected):
    if read_bounded(volume, path, len(expected)) != expected:
        raise ValueError("Receipt mismatch")


def read_timing(outputs, run_id, video, requested):
    raw = read_bounded(outputs, job.job_id(run_id) + "/timing.json", 4096)
    data = json.loads(raw)
    if (set(data) != {"frames", "renderer", "comfy", "entry_epoch", "encoding", "storage",
                      "video_sha256", "storyboard_sha256"}
            or data["video_sha256"] != hashlib.sha256(video).hexdigest()
            or data["storyboard_sha256"] != job.BENCHMARK_SHA
            or not isinstance(data["frames"], list) or len(data["frames"]) != 20):
        raise ValueError("Unexpected benchmark result")
    data["sandbox_start_estimate"] = round(data.pop("entry_epoch") - requested, 6)
    seconds = data["frames"] + [data[k] for k in ("renderer", "comfy", "storage", "encoding")]
    if (not all(type(s) in (int, float) and 0 < s <= 900 for s in seconds)
            or sum(data["frames"]) + data["encoding"] > data["renderer"] + 0.001):
        raise ValueError("Invalid benchmark duration")
    # Runner and sandbox wall clocks can differ. Never corrupt the monotonic measurements.
    if not 0 <= data["sandbox_start_estimate"] <= 1200:
        data["sandbox_start_estimate"] = None
    return data


def retrieve(outputs, run_id, head, *, benchmark=False):
    prefix = job.job_id(run_id) + "/"
    board = read_bounded(outputs, prefix + "storyboard.json", 4096)
    if hashlib.sha256(board).hexdigest() != (job.BENCHMARK_SHA if benchmark else job.INPUTS[job.storyboard()]):
        raise ValueError("Unexpected storyboard")
    video = read_bounded(outputs, prefix + "preview.mp4", job.MAX_VIDEO)
    if not video:
        raise ValueError("Empty preview")
    verify_remote(outputs, prefix + "manifest.json", job.manifest(run_id, head, video, benchmark=benchmark))
    return video


def verify_checkpoint(outputs, run, pin, count=None):
    prefix = job.job_id(run) + "/checkpoint/"
    saved = json.loads(read_bounded(outputs, prefix + "binding.json", 4096))
    if saved["pin"] != pin:
        raise ValueError("Checkpoint pins changed")
    if count is None:
        count = sum(name.startswith("frame_") for name in saved["files"])
    names = job.checkpoint_names(count)
    if set(saved["files"]) != set(names):
        raise ValueError("Unexpected checkpoint contents")
    remaining = job.MAX_VIDEO
    frames = []
    for name in names:
        data = read_bounded(outputs, prefix + name, remaining)
        remaining -= len(data)
        digest = hashlib.sha256(data).hexdigest()
        if not data or digest != saved["files"][name]:
            raise ValueError("Checkpoint digest mismatch")
        if name.startswith("frame_"):
            frames.append(digest)
        if name.startswith(".checkpoint/") and json.loads(data)["sha256"] != frames[-1]:
            raise ValueError("Frame disagrees with checkpoint")
    return frames


def verified_mount(modal, name, source, digest):
    if name == job.OUTPUTS:
        raise ValueError("Output must be separate")
    pinned = json.dumps(json.loads((ROOT / source).read_bytes()), sort_keys=True).encode()
    if hashlib.sha256(pinned).hexdigest() != digest:
        raise ValueError("Inventory changed")
    volume = modal.Volume.from_name(name, environment_name=job.ENVIRONMENT,
                                    version=2, create_if_missing=False)
    verify_remote(volume, "verified.json", pinned)
    return volume.with_mount_options(read_only=True)


def run(modal, run_id, head, *, gpu=False, benchmark=False):
    if benchmark and not gpu:
        raise ValueError("Benchmark needs GPU approval")
    started = time.monotonic()
    expected = job.evidence(run_id, head)
    if job.OUTPUTS == job.MODELS:
        raise ValueError("Output must be separate")
    image = modal.Image.from_id(job.IMAGE)
    mounts = {job.MODEL_ROOT.as_posix(): verified_mount(
        modal, job.MODELS, "deploy/models/model-sources.json", job.RECEIPT)}
    if job.has_redux():
        mounts[job.REDUX_ROOT.as_posix()] = verified_mount(
            modal, job.REDUX["models"], "deploy/models/redux-model-sources.json", job.REDUX["inventory"])
    outputs = modal.Volume.from_name(job.OUTPUTS, environment_name=job.ENVIRONMENT,
                                     version=2, create_if_missing=not gpu)
    mounts[job.OUTPUT_ROOT.as_posix()] = outputs
    mode = "render" if gpu else "rehearse"
    app_name = "visualizer-proof-gpu" if gpu else "visualizer-proof-rehearsal"
    if benchmark:
        mode, app_name = "benchmark", "visualizer-proof-benchmark"
    extra = [json.dumps(job.SELECTION)] if job.SELECTION else []
    prior = []
    if job.SELECTION and job.SELECTION["resume"]:
        prior = verify_checkpoint(outputs, job.SELECTION["resume"], job.SELECTION["pin"])
    with modal.App(app_name).run(environment_name=job.ENVIRONMENT) as app:
        requested = time.time()
        box = modal.Sandbox.create(
            "python", "-I", "-c", Path(job.__file__).read_text(encoding="utf8"), mode, run_id, head, *extra,
            app=app, name="visualizer-proof-39", image=image, volumes=mounts,
            block_network=True, **resources(rehearsal=not gpu))
        try:
            box.wait()
            if box.returncode != 0:
                raise job.Failure(box.returncode)
        finally:
            if box.returncode is None:
                box.terminate(wait=True)
    if gpu:
        retrieving = time.monotonic()
        if job.SELECTION:
            pin = job.SELECTION["pin"]
            frames = verify_checkpoint(outputs, run_id, pin, 2 if job.pausing() else 4)
            if frames[:len(prior)] != prior:
                raise ValueError("Resumed frames changed")
            proof = dict(pin=pin, image=job.IMAGE, engine=job.ENGINE, resume=job.SELECTION["resume"],
                         preserved=len(prior), frames=frames)
            if job.pausing():
                print("PAUSED " + json.dumps(proof, sort_keys=True), flush=True)
                return None
        video = retrieve(outputs, run_id, head, benchmark=benchmark)
        if job.SELECTION:
            if job.storyboard() == job.REDUX_BOARD:
                report = read_bounded(outputs, job.job_id(run_id) + "/redux.json", 4096)
                data = job.verify_redux(json.loads(report), job.INPUTS)
                if data.pop("frames") != frames:
                    raise job.Failure(55)
                proof["redux"] = data
            proof.update(video_sha256=hashlib.sha256(video).hexdigest())
            print("RENDERED " + json.dumps(proof, sort_keys=True), flush=True)
        if benchmark:
            data = read_timing(outputs, run_id, video, requested)
            data.update(retrieval=round(time.monotonic()-retrieving, 6),
                        client_total=round(time.monotonic()-started, 6))
            print("BENCHMARK_SECONDS " + json.dumps(data, sort_keys=True), flush=True)
        return video
    verify_remote(outputs, job.job_id(run_id) + "/rehearsal.json", expected)


def main(env):
    if sys.argv[1:] == ["plan"]:
        print(json.dumps(plan(), indent=2))
        return
    if sys.argv[1:] not in (["rehearse"], ["render"], ["benchmark"]):
        raise ValueError("Choose plan, rehearse, render or benchmark")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                   env={"PATH": env["PATH"]}).strip()
    inputs = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text())["inputs"]
    benchmark = sys.argv[1] == "benchmark"
    gpu = benchmark or sys.argv[1] == "render"
    authorize(env, inputs, head, gpu=gpu, benchmark=benchmark)
    import modal
    run_id = env["GITHUB_RUN_ID"]
    video = run(modal, run_id, head, gpu=gpu, benchmark=benchmark)
    if gpu:
        job.write_new(Path(env["RUNNER_TEMP"]), "preview.mp4", video)
        print("Verified private storyboard, manifest and MP4 digest. Decode pending.")
        return
    with Path(env["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as out:
        out.write(f"### Private CPU rehearsal passed\n\nWorkflow `{head}` using image `{job.IMAGE}`\n\n"
                  f"Verified `{job.OUTPUTS}/{job.job_id(run_id)}/rehearsal.json`. "
                  "ComfyUI listed the pinned graph nodes and models. No GPU or inference requested.\n")


if __name__ == "__main__":
    try:
        main(os.environ)
    except job.Failure as error:
        sys.exit(job.ERRORS.get(error.args[0], "Sandbox stopped unexpectedly"))
    except Exception as error:
        sys.exit(f"Private job failed ({type(error).__name__}). Inspect Modal before a new approval.")
