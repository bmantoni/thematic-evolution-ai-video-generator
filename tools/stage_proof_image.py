"""Create a new, allowlisted Docker context from committed files only."""
import argparse
import hashlib
from pathlib import Path
import subprocess

if __package__:
    from .check_proof import BOARD, FIXTURE, STARTER
else:
    from check_proof import BOARD, FIXTURE, STARTER

ROOT = Path(__file__).resolve().parents[1]
DEFINITION = ("Dockerfile", "requirements.in", "requirements.lock",
              "install_comfy.py", "launch_comfy.py")
REDUX_IMAGE_PATH = ".engineering/redux-model-sources.json"
REDUX_ASSETS = {
    REDUX_IMAGE_PATH: "52e2b8147021e4105e6c811cdf90839a517e0a19898c46ecfe77e7ef82df6087",
    "samples/storyboard_redux_proof.json": "ee5db6a48a1ffef396498f3a4c962ce9e19bdbd21939e3bc72b64cd1901eab74",
    "samples/miles_from_mars/ceramic_panels.png": "ba6e68d09a0c6b3e56e3922da432d1d2644e4eaf8d1a69e5fcae2b60eade8083",
    "references/fractal_colors_1.jpg": "c150f63e84209813459d2fc35a3bcfb7a081ecc2bd6bb5a8b33549666e74302d",
    "references/iridescent_bubbles.jpg": "c29ae0f4ca05cd53865a5cc1fcb7d29874092a20f8f8541336643a191e8ad716",
}
# Preserve the file set of immutable releases created before private jobs.
LEGACY_RENDERER = ("precision_feedback.py", "redux_reference.py",
            "chain_flux.py", "checkpoint_store.py", "storyboard_timing.py", "storyboard_resolution.py",
            "flux-fp16-image-to-image.json", "samples/seed1.png", *REDUX_ASSETS)
PRIVATE_MODULES = ("render_inputs.py", "render_settings.py", "render_validation.py",
                   "interpolate_frames.py", "modulate_video.py")
# These modules are shared with local renders. Reports and captured frames stay local.
SCENE_MODULES = ("tools/scene_lifecycle.py", "tools/scene_readiness.py",
                 "tools/adaptive_holds.py", "tools/scene_selection.py")
RENDERER = LEGACY_RENDERER + PRIVATE_MODULES + SCENE_MODULES
STORYBOARD = "samples/storyboard_modal_proof.json"


def source_path(name):
    """Map immutable engine inventory names to files in the checkout."""
    if name in DEFINITION:
        return f"deploy/proof/{name}"
    if name == REDUX_IMAGE_PATH:
        return "deploy/models/redux-model-sources.json"
    # Existing releases and the Dockerfile use the original in-image paths.
    return {
        STORYBOARD: FIXTURE,
        "samples/storyboard_redux_proof.json": "deploy/proof/fixtures/storyboard_redux_proof.json",
        "samples/seed1.png": "samples/starters/seed1.png",
        "samples/miles_from_mars/ceramic_panels.png": "samples/starters/ceramic_panels.png",
    }.get(name, name)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def stage(destination):
    head = git("rev-parse", "HEAD").decode().strip()
    if len(head) != 40 or any(c not in "0123456789abcdef" for c in head):
        raise ValueError("Unexpected checkout revision")
    files = {name: git("show", f"{head}:{source_path(name)}")
             for name in (*DEFINITION, *RENDERER, STORYBOARD)}
    if any(not data for data in files.values()):
        raise ValueError("Empty proof input")
    for name, digest in [(STORYBOARD, BOARD), ("samples/seed1.png", STARTER), *REDUX_ASSETS.items()]:
        if hashlib.sha256(files[name]).hexdigest() != digest:
            raise ValueError(f"Unexpected proof input: {name}")
    destination.mkdir()
    for name, data in files.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    return head


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New directory outside the checkout")
    print(stage(parser.parse_args().destination))
