"""Verify the exact issue 39 inputs and exercise the offline renderer."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

DRAFT = "0795e0a31520e5b4615867ee2566aa26f4e391c2"
BOARD = "b6b32016d697d637ce335963d8bf67b40232765b836811bb138065963127fa71"
STARTER = "8f4863ab74ce7169e433311592c3b3e4f31f8c774c453d6f0ec570d6526a9263"
IMAGE = Path(__file__).resolve().parents[1] / "samples" / "seed1.png"


def check_proof(raw, image=IMAGE):
    if hashlib.sha256(raw).hexdigest() != BOARD:
        raise ValueError("Storyboard differs from the reviewed draft")
    if hashlib.sha256(image.read_bytes()).hexdigest() != STARTER:
        raise ValueError("Starter differs from the reviewed image")
    if __package__:
        from .verify_recursive_preview import verify
    else:
        from verify_recursive_preview import verify
    result = verify(json.loads(raw))
    return dict(result, storyboard_sha256=BOARD, starter_sha256=STARTER)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdin", action="store_true", help="Read raw JSON instead of the pinned Git blob")
    args = parser.parse_args()
    raw = sys.stdin.buffer.read(65537) if args.stdin else subprocess.check_output(
        ["git", "show", DRAFT + ":samples/storyboard_modal_proof.json"], cwd=IMAGE.parents[1])
    print(json.dumps(check_proof(raw), sort_keys=True))
