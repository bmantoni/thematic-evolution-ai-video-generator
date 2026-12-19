"""Reproduce the pinned fixture on a fresh runner and verify the report independently."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.check_proof import BOARD, STARTER
from tools.verify_recursive_preview import verify


def validate(work, raw):
    order = work["order"]
    if (order["operation"] != "check-recursive-preview" or order["gate"] != "local"
            or order["inputs"] != {} or order["revision"] != os.environ["GITHUB_SHA"]
            or str(work["run"]) != os.environ["GITHUB_RUN_ID"] or len(raw) > 4096):
        raise ValueError("Wrong preview context")
    board = (ROOT / "samples/storyboard_modal_proof.json").read_bytes()
    starter = (ROOT / "samples/seed1.png").read_bytes()
    if hashlib.sha256(board).hexdigest() != BOARD or hashlib.sha256(starter).hexdigest() != STARTER:
        raise ValueError("Changed baseline inputs")
    expected = dict(fixture=True, recursive_inputs=4, fixed_seed=True, frames=24, fps=24,
                    width=1024, height=576, seconds=1, codec="h264", repeats=6)
    report = dict(revision=order["revision"], approval=work["approval"], run=work["run"],
                  result=dict(expected, storyboard_sha256=BOARD, starter_sha256=STARTER))
    if "candidate_sha" in order:
        report["candidate_sha"] = order["candidate_sha"]
    if raw != json.dumps(report, sort_keys=True).encode() or verify(json.loads(board)) != expected:
        raise ValueError("Preview verification failed")
    return dict(approval=work["approval"], run=work["run"], sha256=hashlib.sha256(raw).hexdigest(),
                checks={"inputs": True, "recursion": True, "decoded-preview": True})


if __name__ == "__main__":
    with Path(os.environ["AE_RESULT"]).open("rb") as stream:
        evidence = validate(json.loads(os.environ["WORK"]), stream.read(4097))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as stream:
        print("evidence=" + json.dumps(evidence, separators=(",", ":")), file=stream)
