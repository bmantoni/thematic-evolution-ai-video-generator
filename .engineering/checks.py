"""Read-only, dependency-free checks for the standard AE verification container."""
import hashlib
import json
from pathlib import Path
import unittest


def sources():
    for folder in (Path("."), Path("tests"), Path("tools"), Path("deploy/proof")):
        for path in folder.glob("*.py"):
            compile(path.read_bytes(), str(path), "exec")
    for path in [*Path(".").glob("*.json"), *Path("samples").glob("*.json")]:
        json.loads(path.read_bytes())
    print("sources-ok")


def timing():
    from storyboard_timing import generation_due, output_frame, split_storyboard
    path = Path("samples/storyboard_modal_proof.json")
    if hashlib.sha256(path.read_bytes()).hexdigest() != "b6b32016d697d637ce335963d8bf67b40232765b836811bb138065963127fa71":
        raise ValueError("Reviewed baseline changed")
    for board in (json.loads(path.read_bytes()), {"duration": 1, "timeline": [{"seconds": 0}]}):
        duration, timeline, _ = split_storyboard(board)
        if duration != 1 or timeline[0]["seconds"] != 0 or output_frame(duration, 24) != 24:
            raise ValueError("Legacy or unified timing changed")
    if generation_due(0.25, 0, 4) or not generation_due(0.25, 1, 4):
        raise ValueError("Unexpected generation boundary")
    print("timing-ok")


def regression():
    loader = unittest.TestLoader()
    releases = "tests.test_engine_releases.Releases."
    suite = loader.loadTestsFromNames([
        "tests.test_model_sources.ModelSources.test_pinned_inventory_covers_graph",
        "tests.test_proof_runner.ProofRunner.test_committed_baseline_matches_reviewed_input",
        releases + "test_switch_rollback_and_handoffs",
        releases + "test_reject_mixed_or_missing_inputs",
        releases + "test_owner_approval_and_attempt",
    ])
    suite.addTests(loader.discover("tests", pattern="test_offline_*.py", top_level_dir="."))
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful() or result.testsRun < 5 or result.skipped:
        raise ValueError("Incomplete regression checks")
    print("regression-ok")
