"""Exercise project policy and the credential-free AE operation without dispatching."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".engineering"


class Adoption(unittest.TestCase):
    def test_reviewed_callers(self):
        record = json.loads((CONFIG / "ae.json").read_bytes())
        self.assertEqual(set(record["workflows"]), {".github/workflows/engineering.yml",
                                                   ".github/workflows/plan-review.yml"})
        for name, sha in record["workflows"].items():
            data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(data).hexdigest(), sha)

    def test_verification_policy(self):
        policy = json.loads((CONFIG / "verification.json").read_bytes())
        controlled = {path for path in policy["editable"] if path.startswith((".", "deploy/", "tools/"))}
        self.assertEqual(controlled, {
            "deploy/proof/Dockerfile", "deploy/proof/README.md", "deploy/proof/releases.md",
            "deploy/proof/render_job.py", "tools/engine_registry.py", "tools/engine_release.py",
            "tools/private_inputs.py", "tools/private_render.py", "tools/stage_proof_image.py",
            "tools/verify_proof_video.py",
        })
        self.assertTrue({"tests/test_engine_releases.py", "tests/test_private_inputs.py",
                         "tests/test_private_render.py", "tests/test_proof_image.py"} <= set(policy["editable"]))
        self.assertNotIn("AGENTS.md", policy["editable"])
        for check in policy["checks"]:
            with self.subTest(check=check["name"]):
                if check.get("script") == "editable_tests.py" and sys.platform != "linux":
                    self.skipTest("The no-skips suite requires Linux directory access")
                code = "import sys\nsys.path.insert(0, '.')\n" + f"EDITABLE={policy['editable']!r}\n"
                code += check.get("python") or (CONFIG / check["script"]).read_text()
                # Keep fake renderer output under a disposable, short Windows path.
                with tempfile.TemporaryDirectory(dir=ROOT.parent if os.name == "nt" else None) as scratch:
                    result = subprocess.run([sys.executable, "-I", "-B", "-c", code],
                                            env=dict(os.environ, TMP=scratch, TEMP=scratch, TMPDIR=scratch),
                                            cwd=ROOT, capture_output=True, text=True, timeout=240 if check.get("profile") else 60)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, check["stdout"])

    def test_release_checks_require_coverage(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            tests = root / "tests"
            tests.mkdir()
            (tests / "__init__.py").touch()
            release = tests / "test_engine_releases.py"
            script = (CONFIG / "editable_tests.py").read_text()
            code = ("import sys, shutil\nsys.path.insert(0, '.')\n"
                    "shutil.which=lambda name: None if name == 'git' else name\n"
                    "EDITABLE=['tests/test_engine_releases.py','tests/test_private_inputs.py']\n" + script)

            def run(expected, status=1):
                result = subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=root,
                                        capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)

            run("AE_TEST missing tests.test_engine_releases")
            release.write_text("import unittest\nclass Releases(unittest.TestCase):\n"
                               "    def test_workflow_permissions(self): pass\n")
            run("AE_TEST incomplete tests.test_engine_releases")
            with release.open("a") as stream:
                stream.write("    def test_real_git_concurrent_publish_and_stale_candidate(self): self.fail()\n"
                             "    def test_interrupted_generation_resumes_with_old_binding_after_promotion(self): pass\n"
                             "    def test_redux_observes_actual_uploads_prompts_and_corrected_frames(self): pass\n")
            run("editable-tests-ok", 0)
            (root / "tools").mkdir()
            (root / "tools/private_inputs.py").touch()
            run("AE_TEST missing tests.test_private_inputs")
            (tests / "test_private_inputs.py").touch()
            run("AE_TEST empty tests.test_private_inputs")
            with release.open("a") as stream:
                stream.write("    def test_new_case(self): self.fail()\n")
            (tests / "test_private_inputs.py").write_text(
                "import unittest\nclass Inputs(unittest.TestCase):\n    def test_ok(self): pass\n")
            run("AE_TEST failure tests.test_engine_releases.Releases.test_new_case AssertionError L7")

    def test_no_skips_even_when_all_other_tests_pass(self):
        with tempfile.TemporaryDirectory() as scratch:
            tests = Path(scratch) / "tests"
            tests.mkdir()
            (tests / "__init__.py").touch()
            (tests / "test_offline_example.py").write_text(
                "import unittest\nclass Demo(unittest.TestCase):\n"
                "    def test_ok(self): pass\n"
                "    def test_skipped(self): self.skipTest('platform')\n")
            code = "import sys, shutil\nsys.path.insert(0, '.')\nshutil.which=lambda name:name\n"
            code += "EDITABLE=[]\n" + (CONFIG / "editable_tests.py").read_text()
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=scratch,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout.strip(), "AE_TEST skip tests.test_offline_example.Demo.test_skipped")

    def test_offline_image_imports(self):
        policy = json.loads((CONFIG / "policy.json").read_bytes())
        allowed = (CONFIG / "Dockerfile.dockerignore").read_text().splitlines()
        self.assertEqual(allowed[0], "*")
        with tempfile.TemporaryDirectory() as scratch:
            copied = set()
            for line in (CONFIG / "Dockerfile").read_text().splitlines():
                if line.startswith("COPY "):
                    _, *sources, destination = line.split()
                    target = Path(scratch) / destination
                    target.mkdir(exist_ok=True)
                    for source in sources:
                        shutil.copyfile(ROOT / source, target / Path(source).name)
                        copied.add(source)
            self.assertEqual(set(allowed[1:]), {"!" + name for name in copied})
            self.assertFalse(copied - set(policy["inputs"]) - set(policy["metadata"]))
            code = ("import sys; sys.path.insert(0, '.'); import storyboard_resolution; "
                    "from tools.verify_recursive_preview import verify")
            subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=scratch, check=True, timeout=15)

    def test_diagnostics_hide_failure_text_and_subtest_data(self):
        with tempfile.TemporaryDirectory() as scratch:
            tests = Path(scratch) / "tests"
            tests.mkdir()
            (tests / "__init__.py").touch()
            (tests / "test_example.py").write_text(
                "import unittest\nclass Demo(unittest.TestCase):\n"
                "    def test_bad(self):\n        with self.subTest(value='private'):\n"
                "            self.fail('sensitive')\n"
                "    def test_denied(self):\n        raise PermissionError('/private/path')\n"
                "    def test_skipped(self):\n        self.skipTest('sensitive')\n")
            code = "import sys, shutil\nsys.path.insert(0, '.')\nshutil.which=lambda name:name\n"
            code += "EDITABLE=['tests/test_example.py']\n" + (CONFIG / "editable_tests.py").read_text()
            result = subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=scratch,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout.splitlines(), [
                "AE_TEST failure tests.test_example.Demo.test_bad AssertionError L5",
                "AE_TEST error tests.test_example.Demo.test_denied PermissionError L7",
                "AE_TEST skip tests.test_example.Demo.test_skipped"])

    def test_premerge_uses_only_the_offline_adapter(self):
        workflow = (ROOT / ".github/workflows/project-operation.yml").read_text()
        self.assertEqual(json.loads((CONFIG / "candidate-operations.json").read_text()),
                         ["check-recursive-preview"])
        self.assertIn("python -B -m autonomous.candidate", workflow)
        self.assertEqual(workflow.count("order.candidate_sha == ''"), 3)
        self.assertEqual(workflow.count("order.candidate_sha != ''"), 2)
        self.assertNotIn("working-directory: candidate-source", workflow)
        self.assertNotIn("candidate-source", workflow.split("  verify:")[-1])

    def test_operation_is_local(self):
        workflow = (ROOT / ".github/workflows/project-operation.yml").read_text()
        for value in ("secrets.", "PROVIDER_TOKEN", "environment:", "modal-token", "AUTONOMY_BUDGET"):
            self.assertNotIn(value, workflow)
        revision = json.loads((CONFIG / "ae.json").read_bytes())["revision"]
        self.assertEqual(workflow.count("repository: bmantoni/autonomous-engineering"),
                         workflow.count("ref: " + revision))
        self.assertIn("OPERATION_MODE: local", workflow)
        self.assertIn("operations confirm", workflow)
        self.assertIn("ARTIFACT_SHA256", workflow)
        self.assertIn("github.actor == github.repository_owner", workflow)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
    def test_preview_operation(self):
        catalog = json.loads((CONFIG / "operations.json").read_bytes())
        name = "check-recursive-preview"
        self.assertEqual(list(catalog), [name])
        spec = catalog[name]
        self.assertEqual(spec["approval"], "local")
        self.assertEqual(spec["limits"]["max_cost_cents"], 0)
        order = dict(gate=spec["approval"], operation=name, revision="a"*40,
                     checks=spec["checks"], limits=spec["limits"], inputs={})
        work = dict(order=order, approval="b"*64, run=123)
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "result.bin"
            output = Path(tmp) / "output"
            def run(script):
                env = {k:v for k,v in os.environ.items() if k.upper() in ("PATH", "TEMP", "TMP", "SYSTEMROOT")}
                env.update(WORK=json.dumps(work), GITHUB_SHA=order["revision"], GITHUB_RUN_ID="123",
                           AE_RESULT=str(artifact), GITHUB_OUTPUT=str(output))
                return subprocess.run([sys.executable, "-I", "-B", CONFIG / script], cwd=ROOT,
                                      capture_output=True, env=env, timeout=120)
            order["inputs"] = {"path":"private"}
            self.assertNotEqual(run("execute.py").returncode, 0)
            self.assertFalse(artifact.exists())
            order["inputs"] = {}
            for script in ("execute.py", "verify.py"):
                result = run(script)
                self.assertEqual(result.returncode, 0, result.stderr)
            receipt = json.loads(output.read_text().removeprefix("evidence="))
            self.assertEqual(receipt["sha256"], hashlib.sha256(artifact.read_bytes()).hexdigest())
            self.assertEqual(receipt["checks"], dict.fromkeys(spec["checks"], True))
            self.assertEqual(receipt["approval"], work["approval"])
            self.assertEqual(receipt["run"], work["run"])
            original = artifact.read_bytes()
            order["candidate_sha"] = "c"*40
            self.assertNotEqual(run("verify.py").returncode, 0)
            artifact = Path(tmp) / "candidate.bin"
            for script in ("execute.py", "verify.py"):
                result = run(script)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(artifact.read_bytes())["candidate_sha"], order["candidate_sha"])
            self.assertNotEqual(original, artifact.read_bytes())
            order["candidate_sha"] = "d"*40
            self.assertNotEqual(run("verify.py").returncode, 0)
            artifact.write_bytes(b"{}")
            self.assertNotEqual(run("verify.py").returncode, 0)
