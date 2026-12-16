"""Create a new, allowlisted Docker context from committed files only."""
import argparse
import hashlib
from pathlib import Path
import subprocess

if __package__:
    from .check_proof import BOARD, DRAFT, STARTER
else:
    from check_proof import BOARD, DRAFT, STARTER

ROOT = Path(__file__).resolve().parents[1]
DEFINITION = ("Dockerfile", "requirements.in", "requirements.lock",
              "install_comfy.py", "launch_comfy.py")
RENDERER = ("precision_feedback.py", "redux_reference.py",
            "chain_flux.py", "checkpoint_store.py", "storyboard_timing.py",
            "flux-fp16-image-to-image.json", "samples/seed1.png")
STORYBOARD = "samples/storyboard_modal_proof.json"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def stage(destination, *, storyboard=None):
    head = git("rev-parse", "HEAD").decode().strip()
    files = {name: git("show", f"{head}:deploy/proof/{name}") for name in DEFINITION}
    files.update({name: git("show", f"{head}:{name}") for name in RENDERER})
    files[STORYBOARD] = (git("show", f"{DRAFT}:{STORYBOARD}") if storyboard is None
                         else storyboard.read_bytes())
    for name, digest in [(STORYBOARD, BOARD), ("samples/seed1.png", STARTER)]:
        if hashlib.sha256(files[name]).hexdigest() != digest:
            raise ValueError(f"Unexpected proof input: {name}")
    destination.mkdir()
    for name, data in files.items():
        target = destination / name
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    return head


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New directory outside the checkout")
    print(stage(parser.parse_args().destination))
