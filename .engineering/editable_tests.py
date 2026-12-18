"""Run every present editable unittest module, including files added on the draft."""
import contextlib
import os
from pathlib import Path
import sys
import unittest
import tempfile

os.environ["OPENBLAS_NUM_THREADS"] = "1"
# Only these existing integration tests need the separate video toolchain.
video = {
    "tests.test_recursive_preview.RecursivePreview.test_offline_video",
    "tests.test_storyboard_timing.PipelineTests.test_modulation_only_reuses_input_and_rejects_tagged_output",
}
with contextlib.redirect_stdout(sys.stderr):
    suite = unittest.TestSuite()
    for path in sorted(Path("tests").glob("test_*.py")):
        if path.as_posix() not in EDITABLE:
            continue
        module = unittest.defaultTestLoader.loadTestsFromName("tests." + path.stem)
        if not module.countTestCases():
            raise ValueError("Empty test module")
        suite.addTests(module)
    with tempfile.TemporaryDirectory() as scratch, contextlib.chdir(scratch):
        result = unittest.TextTestRunner().run(suite)
    if (not result.wasSuccessful() or result.testsRun <= len(result.skipped)
            or any(case.id() not in video for case, _ in result.skipped)):
        raise ValueError("Editable suite failed or unexpectedly skipped tests")
print("editable-tests-ok")
