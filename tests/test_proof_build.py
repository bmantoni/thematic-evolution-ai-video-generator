import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from tools import build_proof as proof


class BuildProof(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.root = self.temp / "proof-context"
        self.sha = "a" * 40
        self.inputs = dict(reviewed_sha=self.sha, approve_build="true", bounds_confirmed="true")
        self.env = dict(GITHUB_SHA=self.sha, GITHUB_ACTOR="bmantoni",
                        GITHUB_TRIGGERING_ACTOR="bmantoni", GITHUB_RUN_ATTEMPT="1",
                        GITHUB_REPOSITORY=proof.REPOSITORY, GITHUB_REF="refs/heads/main",
                        GITHUB_EVENT_NAME="workflow_dispatch", RUNNER_TEMP=str(self.temp),
                        GITHUB_EVENT_PATH=str(self.temp / "event"),
                        GITHUB_STEP_SUMMARY=str(self.temp / "summary"))
        (self.temp / "event").write_text(json.dumps({"inputs": self.inputs}))
        self.sdk = MagicMock()
        fake = patch.dict(sys.modules, modal=self.sdk)
        fake.start()
        self.addCleanup(fake.stop)

    def prepare(self):
        def stage(root, *, storyboard):
            self.assertEqual(storyboard, self.temp / "storyboard.json")
            for name in (*proof.staging.DEFINITION, *proof.staging.RENDERER, proof.staging.STORYBOARD):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("test")
            return self.sha

        with patch.object(proof.staging, "stage", stage), patch("sys.stdout", new_callable=io.StringIO) as out:
            proof.main("prepare", self.env)
        self.assertFalse(self.sdk.mock_calls)
        self.env.update(CONTEXT_SHA256=out.getvalue().strip().split("=")[1],
                        MODAL_ENVIRONMENT="visualizer-dev", MODAL_TOKEN_ID="test-id",
                        MODAL_TOKEN_SECRET="test-secret")

    def test_reject_unsafe_dispatches(self):
        for key, value in dict(GITHUB_ACTOR="other", GITHUB_TRIGGERING_ACTOR="other",
                               GITHUB_EVENT_NAME="pull_request", GITHUB_RUN_ATTEMPT="2",
                               GITHUB_REF="refs/heads/other", GITHUB_REPOSITORY="fork",
                               GITHUB_SHA="b" * 40).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                proof.authorize({**self.env, key: value}, self.inputs)
        for key in self.inputs:
            for value in ("false", "", True):
                with self.assertRaises(ValueError):
                    proof.authorize(self.env, {**self.inputs, key: value})
        with patch.object(proof.staging, "stage", return_value="c" * 40), self.assertRaises(ValueError):
            proof.main("prepare", self.env)

    def test_fail_closed_before_modal(self):
        self.prepare()
        for key in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET", "MODAL_ENVIRONMENT", "CONTEXT_SHA256"):
            with self.assertRaises(ValueError):
                proof.main("build", {**self.env, key: ""})
        unexpected = self.root / ".env"
        unexpected.write_text("excluded")
        with self.assertRaises(ValueError):
            proof.main("build", self.env)
        unexpected.unlink()
        path = self.root / "Dockerfile"
        path.write_text("changed")
        with self.assertRaises(ValueError):
            proof.main("build", self.env)
        path.unlink()
        with self.assertRaises(ValueError):
            proof.main("build", self.env)
        self.assertFalse(self.sdk.mock_calls)

    def test_explicit_cpu_build_only(self):
        self.prepare()
        image = self.sdk.Image.from_dockerfile.return_value
        image.build.return_value.object_id = "im-abc123"
        proof.main("build", self.env)
        self.sdk.Image.from_dockerfile.assert_called_once_with(
            self.root / "Dockerfile", context_dir=self.root, gpu=None, platform="linux/amd64")
        run = self.sdk.App.return_value.run
        run.assert_called_once_with(environment_name="visualizer-dev")
        image.build.assert_called_once_with(run.return_value.__enter__.return_value)
        image.publish.assert_not_called()
        summary = (self.temp / "summary").read_text()
        for value in ("im-abc123", self.sha, self.env["CONTEXT_SHA256"]):
            self.assertIn(value, summary)
        self.assertNotIn("test-secret", summary)

    def test_no_retry_or_success_record_on_failure(self):
        self.prepare()
        build = self.sdk.Image.from_dockerfile.return_value.build
        build.side_effect = RuntimeError("interrupted")
        with self.assertRaises(RuntimeError):
            proof.main("build", self.env)
        build.assert_called_once()
        self.assertFalse((self.temp / "summary").exists())

    def test_workflow_boundaries(self):
        root = proof.staging.ROOT
        workflow = (root / ".github/workflows/build-proof.yml").read_text()
        self.assertIn("on:\n  workflow_dispatch:", workflow)
        self.assertEqual(workflow.count("default: false"), 2)
        for clause in ("github.run_attempt == 1", "inputs.approve_build && inputs.bounds_confirmed",
                       "github.sha == inputs.reviewed_sha", "timeout-minutes: 20",
                       "environment: modal-dev", "contents: read", "persist-credentials: false",
                       "group: engineering-issue-39", proof.staging.DRAFT):
            self.assertIn(clause, workflow)
        setup, final = workflow.split("- name: Build the CPU image only")
        self.assertNotIn("secrets.", setup)
        self.assertEqual(final.count("secrets."), 2)
        self.assertNotIn("HF_TOKEN", workflow)
        self.assertIn("modal==1.7.0", (root / "deploy/proof/builder.lock").read_text())
        commands = (root / "deploy/proof/Dockerfile").read_text().splitlines()
        for line in commands:
            if line.lstrip().startswith(("RUN ", "&& ")):
                self.assertIn("timeout -k 5s", line)
