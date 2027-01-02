"""Run a pinned model transfer only after a fresh owner dispatch."""
from contextlib import contextmanager
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from deploy.proof import download_models as worker

ENVIRONMENT = "visualizer-dev"
VOLUME = "visualizer-proof-models-39"
REDUX_VOLUME = "visualizer-redux-" + worker.REDUX_MANIFEST[:16]
IMAGE = "im-EouecHAZtLWCcWvbNoapQX"


def authorize(env, inputs, head):
    approval = dict(approve_transfer="true", access_confirmed="true")
    expected = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                    GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                    GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                    GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=head, MODAL_ENVIRONMENT=ENVIRONMENT)
    if (not re.fullmatch("[a-f0-9]{40}", head)
            or any(env.get(k) != v for k, v in expected.items())
            or not all(env.get(k, "").strip() for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"))
            or inputs != dict(reviewed_sha=head, bounds_confirmed="true", **approval)):
        raise ValueError("Missing reviewed transfer approval")


class WorkerFailure(RuntimeError):
    pass


@contextmanager
def volume_check(volume):
    data = secrets.token_bytes(32)
    challenge = hashlib.sha256(data).hexdigest()
    path = "/mount-" + challenge
    with volume.batch_upload(force=False) as batch:
        batch.put_file(io.BytesIO(data), path)
    try:
        yield challenge
    finally:
        # Only this run's newly created probe is ours to remove.
        volume.remove_file(path)


def transfer(modal, manifest, *, redux=False):
    worker.validate(manifest, redux=redux)
    name = REDUX_VOLUME if redux else VOLUME
    if redux and name == VOLUME:
        raise ValueError("Redux needs a separate Volume")
    payload = json.dumps(manifest, sort_keys=True)
    image = modal.Image.from_id(IMAGE)
    secret = modal.Secret.from_name("huggingface", environment_name=ENVIRONMENT, required_keys=["HF_TOKEN"])
    volume = modal.Volume.from_name(name, environment_name=ENVIRONMENT, version=2, create_if_missing=redux)
    app_name = "visualizer-redux-models" if redux else "visualizer-proof-models"
    with (volume_check(volume) as challenge,
          modal.App(app_name).run(environment_name=ENVIRONMENT) as app):
        sandbox = modal.Sandbox.create(
            "python", "-I", "-c", Path(worker.__file__).read_text(encoding="utf8"),
            "redux" if redux else "base", payload, challenge,
            app=app, image=image, volumes={"/mnt/proof-models": volume}, secrets=[secret],
            gpu=None, cpu=(1, 2), memory=(1024, 2048), timeout=600 if redux else 1800,
        )
        try:
            sandbox.wait()
            if sandbox.returncode != 0:
                raise WorkerFailure(worker.FAILURES.get(sandbox.returncode, "Sandbox stopped unexpectedly"))
        finally:
            if sandbox.returncode is None:
                sandbox.terminate(wait=True)
        receipt = bytearray()
        for chunk in volume.read_file(worker.RECEIPT):
            receipt.extend(chunk)
            if len(receipt) > len(payload):
                raise ValueError("Oversized receipt")
        if receipt != payload.encode():
            raise ValueError("Incorrect persisted receipt")
        return hashlib.sha256(receipt).hexdigest()


def main(env):
    if sys.argv[1:]:
        raise ValueError("Unexpected arguments")
    inputs = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text())["inputs"]
    if inputs.get('engine') == 'legacy':
        inputs.pop('engine')
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                   env={"PATH": env["PATH"]}).strip()
    authorize(env, inputs, head)
    inventories = []
    for redux, source in ((False, "model-sources.json"), (True, "redux-model-sources.json")):
        manifest = json.loads((ROOT / "deploy/models" / source).read_bytes())
        worker.validate(manifest, redux=redux)
        inventories.append((redux, manifest))

    # Validate both before any remote work. Persist the first receipt even if the second step fails.
    import modal
    for redux, manifest in inventories:
        digest = transfer(modal, manifest, redux=redux)
        write_summary(env, head, manifest, digest, REDUX_VOLUME if redux else VOLUME)


def write_summary(env, head, manifest, digest, volume):
    with Path(env["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as out:
        out.write(f"### Verified models in {ENVIRONMENT}\n\nVolume `{volume}` at `{head}`\n\n"
                  f"Receipt SHA-256 `{digest}`\n\n")
        for item in manifest["files"]:
            out.write(f"- {item['filename']} ({item['bytes']} bytes) `{item['sha256']}`\n")


if __name__ == "__main__":
    try:
        main(os.environ)
    except WorkerFailure as error:
        sys.exit(f"Model step failed ({error}). No automatic retry.")
    except Exception as error:
        sys.exit(f"Model step failed ({type(error).__name__}). Check Modal before any new authorization.")
