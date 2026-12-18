"""Run every editable test module, including files added on the draft."""
import contextlib
import os
from pathlib import Path
import re
import shutil
import sys
import sysconfig
import tempfile
import unittest

os.environ["OPENBLAS_NUM_THREADS"] = "1"
# Use the executables from the pinned Linux wheel directly, without a downloader.
tools = Path(sysconfig.get_path("purelib")) / "ffmpeg" / "binaries"
if tools.is_dir():
    os.environ["PATH"] = str(tools) + os.pathsep + os.environ["PATH"]
for tool in ("ffmpeg", "ffprobe"):
    if not shutil.which(tool):
        print("AE_TEST missing", tool)
        raise SystemExit(1)


class Diagnostics(unittest.TextTestResult):
    remaining = 5

    def report(self, category, case):
        if not self.remaining:
            return
        case = getattr(case, "test_case", case)
        name = case.id()
        if not re.fullmatch(r"[A-Za-z_][a-zA-Z_0-9.]{0,170}", name):
            name = "unidentified_test"
        print("AE_TEST", category, name, file=sys.__stdout__, flush=True)
        self.remaining -= 1

    def addFailure(self, test, err):
        self.report("failure", test)
        super().addFailure(test, err)

    def addError(self, test, err):
        self.report("import" if issubclass(err[0], ImportError) else "error", test)
        super().addError(test, err)

    def addSubTest(self, test, subtest, err):
        if err:
            self.report("failure" if issubclass(err[0], AssertionError) else "error", test)
        super().addSubTest(test, subtest, err)

    def addSkip(self, test, reason):
        self.report("skip", test)
        super().addSkip(test, reason)

    def addUnexpectedSuccess(self, test):
        self.report("unexpected_success", test)
        super().addUnexpectedSuccess(test)


with contextlib.redirect_stdout(sys.stderr):
    suite = unittest.TestSuite()
    for path in sorted(Path("tests").glob("test_*.py")):
        if path.as_posix() not in EDITABLE and not path.name.startswith("test_offline_"):
            continue
        module = unittest.defaultTestLoader.loadTestsFromName("tests." + path.stem)
        if not module.countTestCases():
            print("AE_TEST empty tests." + path.stem, file=sys.__stdout__)
            raise SystemExit(1)
        suite.addTests(module)
    with tempfile.TemporaryDirectory() as scratch, contextlib.chdir(scratch):
        result = unittest.TextTestRunner(resultclass=Diagnostics).run(suite)
    if not result.wasSuccessful() or not result.testsRun or result.skipped:
        raise SystemExit(1)
print("editable-tests-ok")
