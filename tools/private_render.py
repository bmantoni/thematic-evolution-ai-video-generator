"""Review the private render plan offline or authorize its CPU rehearsal."""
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
    # The GPU profile is for offline review only. No dispatch accepts this choice.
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
                proposed_gpu=resources(rehearsal=False), gpu_dispatch_enabled=False,
                workers=1, retries=0, block_network=True)


def authorize(env, inputs, head):
    expected = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                    GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                    GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                    GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=head, MODAL_ENVIRONMENT=job.ENVIRONMENT)
    if (any(env.get(k) != v for k, v in expected.items())
            or inputs != dict(reviewed_sha=head, approve_rehearsal="true", bounds_confirmed="true")
            or not all(env.get(k, "").strip() for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"))):
        raise ValueError("Unapproved rehearsal")
    job.evidence(env["GITHUB_RUN_ID"], head)


def verify_remote(volume, path, expected):
    data = bytearray()
    for chunk in volume.read_file(path):
        data.extend(chunk)
        if len(data) > len(expected):
            raise ValueError("Oversized receipt")
    if data != expected:
        raise ValueError("Receipt mismatch")


def run(modal, run_id, head):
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
                                     version=2, create_if_missing=True)
    mounts = {job.MODEL_ROOT.as_posix(): models.with_mount_options(read_only=True),
              job.OUTPUT_ROOT.as_posix(): outputs}
    with modal.App("visualizer-proof-rehearsal").run(environment_name=job.ENVIRONMENT) as app:
        box = modal.Sandbox.create(
            "python", "-I", "-c", Path(job.__file__).read_text(encoding="utf8"), run_id, head,
            app=app, name="visualizer-proof-39", image=image, volumes=mounts,
            block_network=True, **resources(rehearsal=True))
        try:
            box.wait()
            if box.returncode != 0:
                raise job.Failure(box.returncode)
        finally:
            if box.returncode is None:
                box.terminate(wait=True)
    verify_remote(outputs, job.job_id(run_id) + "/rehearsal.json", expected)


def main(env):
    if sys.argv[1:] == ["plan"]:
        print(json.dumps(plan(), indent=2))
        return
    if sys.argv[1:] != ["rehearse"]:
        raise ValueError("Choose plan or rehearse")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                   env={"PATH": env["PATH"]}).strip()
    inputs = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text())["inputs"]
    authorize(env, inputs, head)
    import modal
    run_id = env["GITHUB_RUN_ID"]
    run(modal, run_id, head)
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
        sys.exit(f"Rehearsal failed ({type(error).__name__}). Inspect Modal before a new approval.")
