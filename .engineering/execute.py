"""AE local adapter. Only the committed public regression fixture is eligible."""
import json
import os
from pathlib import Path
import sys
import sysconfig

tools = Path(sysconfig.get_path("purelib")) / "ffmpeg" / "binaries"
if tools.is_dir():
    os.environ["PATH"] = str(tools) + os.pathsep + os.environ["PATH"]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.check_proof import check_proof


def check_order(work):
    spec = json.loads((ROOT / ".engineering/operations.json").read_bytes())["check-recursive-preview"]
    order = work["order"]
    if (order["operation"] != "check-recursive-preview" or order["gate"] != "local"
            or order["inputs"] != {} or order["limits"] != spec["limits"]
            or order["checks"] != spec["checks"] or order["limits"]["max_cost_cents"] != 0
            or order["revision"] != os.environ["GITHUB_SHA"] or str(work["run"]) != os.environ["GITHUB_RUN_ID"]):
        raise ValueError("Expected the reviewed local preview order")


if __name__ == "__main__":
    work = json.loads(os.environ["WORK"])
    check_order(work)
    result = check_proof((ROOT / "samples/storyboard_modal_proof.json").read_bytes())
    report = dict(revision=work["order"]["revision"], approval=work["approval"],
                  run=work["run"], result=result)
    if "candidate_sha" in work["order"]:
        report["candidate_sha"] = work["order"]["candidate_sha"]
    with Path(os.environ["AE_RESULT"]).open("x", encoding="utf8") as stream:
        json.dump(report, stream, sort_keys=True)
