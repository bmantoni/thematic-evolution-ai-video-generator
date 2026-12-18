"""Run the fixed baseline separately from editable modules."""
import unittest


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
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful() or result.testsRun < 5 or result.skipped:
        raise ValueError("Incomplete regression checks")
    print("regression-ok")


regression()
