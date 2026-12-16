"""Review the private render plan offline or authorize a rehearsal or GPU proof."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from deploy.proof import render_job as job


def resources(*, rehearsal):
    if rehearsal:
        return dict(gpu=None, cpu=(1, 2), memory=(4096, 8192), timeout=job.STARTUP + 60)
    return dict(gpu="L40S", cpu=(2, 4), memory=(16384, 32768),
                timeout=job.STARTUP + job.RENDER)


def plan():
    return dict(image=job.IMAGE, environment=job.ENVIRONMENT,
                models=dict(name=job.MODELS, path=job.MODEL_ROOT.as_posix(), read_only=True),
                outputs=dict(name=job.OUTPUTS, path="/results/issue-39-<run-id>"),
                server=f"{job.HOST}:{job.PORT}", startup_seconds=job.STARTUP,
                render_seconds=job.RENDER, rehearsal=resources(rehearsal=True),
                gpu_proof=resources(rehearsal=False), gpu_dispatch_enabled=True, engine=job.ENGINE,
                workers=1, retries=0, block_network=True)


def authorize(env, inputs, head, *, gpu=False):
    approval = "approve_gpu" if gpu else "approve_rehearsal"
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


def retrieve(outputs, run_id, head):
    prefix = job.job_id(run_id) + "/"
    board = read_bounded(outputs, prefix + "storyboard.json", 4096)
    if hashlib.sha256(board).hexdigest() != job.INPUTS[job.BOARD]:
        raise ValueError("Unexpected storyboard")
    video = read_bounded(outputs, prefix + "preview.mp4", job.MAX_VIDEO)
    if not video:
        raise ValueError("Empty preview")
    verify_remote(outputs, prefix + "manifest.json", job.manifest(run_id, head, video))
    return video


def run(modal, run_id, head, *, gpu=False):
    expected = job.evidence(run_id, head)
    if job.OUTPUTS == job.MODELS:
        raise ValueError("Output must be separate")
    image = modal.Image.from_id(job.IMAGE)
    models = modal.Volume.from_name(job.MODELS, environment_name=job.ENVIRONMENT,
                                    version=2, create_if_missing=False)
    manifest = json.loads((ROOT / ".engineering/model-sources.json").read_text())
    pinned = json.dumps(manifest, sort_keys=True).encode()
    if hashlib.sha256(pinned).hexdigest() != job.RECEIPT:
        raise ValueError("Inventory changed")
    verify_remote(models, "verified.json", pinned)
    outputs = modal.Volume.from_name(job.OUTPUTS, environment_name=job.ENVIRONMENT,
                                     version=2, create_if_missing=not gpu)
    mounts = {job.MODEL_ROOT.as_posix(): models.with_mount_options(read_only=True),
              job.OUTPUT_ROOT.as_posix(): outputs}
    mode = "render" if gpu else "rehearse"
    app_name = "visualizer-proof-gpu" if gpu else "visualizer-proof-rehearsal"
    with modal.App(app_name).run(environment_name=job.ENVIRONMENT) as app:
        box = modal.Sandbox.create(
            "python", "-I", "-c", Path(job.__file__).read_text(encoding="utf8"), mode, run_id, head,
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
        return retrieve(outputs, run_id, head)
    verify_remote(outputs, job.job_id(run_id) + "/rehearsal.json", expected)


def main(env):
    if sys.argv[1:] == ["plan"]:
        print(json.dumps(plan(), indent=2))
        return
    if sys.argv[1:] not in (["rehearse"], ["render"]):
        raise ValueError("Choose plan, rehearse or render")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                   env={"PATH": env["PATH"]}).strip()
    inputs = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text())["inputs"]
    gpu = sys.argv[1] == "render"
    authorize(env, inputs, head, gpu=gpu)
    import modal
    run_id = env["GITHUB_RUN_ID"]
    video = run(modal, run_id, head, gpu=gpu)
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
