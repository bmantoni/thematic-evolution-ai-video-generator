import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch
from urllib.request import Request

from tools import provision_models as client

worker = client.worker
INVENTORY = json.loads((client.ROOT / ".engineering/model-sources.json").read_text())


class VolumeProof(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = json.loads(json.dumps(INVENTORY))
        for item in self.manifest["files"]:
            data = item["filename"].encode()
            item.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        digest = hashlib.sha256(json.dumps(self.manifest, sort_keys=True).encode()).hexdigest()
        pin = patch.object(worker, "MANIFEST", digest)
        pin.start()
        self.addCleanup(pin.stop)
        self.commit = Mock()

    @staticmethod
    def response(data):
        stream = io.BytesIO(data)
        stream.status = 200
        return stream

    def get(self, item, token):
        return self.response(item["filename"].encode())

    def run_worker(self, fetch):
        worker.provision(self.root, self.manifest, "test", fetch, self.commit)

    def test_fresh_then_verified_reuse(self):
        fetch = Mock(side_effect=self.get)
        self.run_worker(fetch)
        self.assertEqual(fetch.call_count, 4)
        self.assertEqual(self.commit.call_count, 2)
        self.assertEqual(json.loads((self.root / worker.RECEIPT).read_text()), self.manifest)
        self.run_worker(fetch)
        self.assertEqual(fetch.call_count, 4)
        next(self.root.rglob("*.safetensors")).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            self.run_worker(fetch)
        self.assertEqual(fetch.call_count, 4)

    def test_empty_expected_folder_and_pasted_token(self):
        (self.root / "diffusion_models").mkdir()
        fetch = Mock(side_effect=self.get)
        worker.provision(self.root, self.manifest, " test\r\n", fetch, self.commit)
        self.assertEqual(fetch.call_count, 4)
        self.assertTrue(all(call.args[1] == "test" for call in fetch.call_args_list))

    def test_empty_unrelated_folder_is_not_reused(self):
        (self.root / "other").mkdir()
        fetch = Mock()
        with self.assertRaises(worker.Rejected) as raised:
            self.run_worker(fetch)
        self.assertEqual(raised.exception.code, 23)
        fetch.assert_not_called()

    def test_worker_reports_only_safe_categories(self):
        payload = json.dumps(self.manifest)
        challenge = hashlib.sha256(bytes(32)).hexdigest()
        (self.root / ("mount-" + challenge)).write_bytes(bytes(32))

        def execute(root, content, token):
            return worker.execute(root, content, token, challenge)

        self.assertEqual(execute(self.root, payload, "bad\nvalue"), 21)
        self.assertEqual(execute(self.root / "missing", payload, "fake"), 22)
        self.assertEqual(execute(self.root, "{}", "fake"), 20)
        self.assertEqual(execute(self.root, "{", "fake"), 37)
        private = "signed-url-must-not-appear"
        for error, code in [(worker.HTTPError(private, 403, private, {}, None), 31),
                            (worker.HTTPError(private, 429, private, {}, None), 32),
                            (worker.URLError(private), 33), (ValueError(private), 36),
                            (worker.Rejected(28), 28)]:
            with patch.object(worker, "provision", side_effect=error):
                result = execute(self.root, payload, "fake")
            self.assertEqual(result, code)
            self.assertNotIn(private, worker.FAILURES[result])

    def test_mount_requires_exact_probe_before_fetch(self):
        challenge = hashlib.sha256(bytes(32)).hexdigest()
        probe = self.root / ("mount-" + challenge)
        payload = json.dumps(self.manifest)
        with patch.object(worker, "provision") as provision:
            self.assertEqual(worker.execute(self.root, payload, "test", challenge), 39)
            probe.write_bytes(b"x" * 32)
            self.assertEqual(worker.execute(self.root, payload, "test", challenge), 39)
            provision.assert_not_called()
        probe.write_bytes(bytes(32))
        root, checked = worker.mounted_root(self.root, challenge)
        self.run_with_probe(root, checked)
        self.assertTrue((root / worker.RECEIPT).is_file())

    def run_with_probe(self, root, probe):
        worker.provision(root, self.manifest, "test", self.get, self.commit, probe=probe)

    def test_indirect_mount_root(self):
        challenge = hashlib.sha256(bytes(32)).hexdigest()
        (self.root / ("mount-" + challenge)).write_bytes(bytes(32))
        alias = Mock()
        alias.is_dir.return_value = True
        alias.resolve.return_value = self.root
        root, probe = worker.mounted_root(alias, challenge)
        alias.resolve.assert_called_once_with(strict=True)
        self.run_with_probe(root, probe)

    def test_reject_invalid_streams(self):
        item = self.manifest["files"][0]
        for data in (b"", b"x" * item["bytes"], b"x" * (item["bytes"] + 1)):
            with self.assertRaises(ValueError):
                worker.verify(io.BytesIO(data), item)

    def test_partial_volume_blocks_second_transfer(self):
        fetch = Mock(return_value=self.response(b"truncated"))
        with self.assertRaises(ValueError):
            self.run_worker(fetch)
        self.assertFalse((self.root / worker.RECEIPT).exists())
        with self.assertRaises(ValueError):
            self.run_worker(fetch)
        fetch.assert_called_once()
        self.commit.assert_not_called()

    def test_storage_corruption_before_receipt(self):
        self.commit.side_effect = lambda root: next(root.rglob("*.safetensors")).write_bytes(b"bad")
        with self.assertRaises(ValueError):
            self.run_worker(self.get)
        self.assertFalse((self.root / worker.RECEIPT).exists())

    def test_reject_changed_source_and_occupied_volume(self):
        fetch = Mock()
        existing = self.root / "other"
        existing.write_text("preserve")
        with self.assertRaises(ValueError):
            self.run_worker(fetch)
        self.assertEqual(existing.read_text(), "preserve")
        self.manifest["files"][0]["filename"] = "../outside"
        with self.assertRaises(ValueError):
            worker.validate(self.manifest)
        fetch.assert_not_called()

    def test_no_token_on_redirect(self):
        with patch.object(worker, "build_opener") as opener:
            worker.fetch(self.manifest["files"][0], "fake")
            req = opener.return_value.open.call_args.args[0]
        self.assertIsInstance(req, Request)
        self.assertTrue(req.full_url.startswith("https://huggingface.co/black-forest-labs/"))
        self.assertEqual(req.get_header("Authorization"), "Bearer fake")
        redirect = worker.PrivateRedirect().redirect_request
        new = redirect(req, None, 302, "", {}, "https://cas-bridge.xethub.hf.co/signed")
        self.assertFalse(new.has_header("Authorization"))
        for bad in ("http://huggingface.co/file", "https://hf.co.example.org/file"):
            with self.assertRaises(ValueError):
                redirect(req, None, 302, "", {}, bad)


class TransferWorkflow(unittest.TestCase):
    def test_authorize(self):
        sha = "a" * 40
        env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=sha, MODAL_ENVIRONMENT="visualizer-dev",
                   MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret")
        inputs = dict(reviewed_sha=sha, bounds_confirmed="true", approve_transfer="true", access_confirmed="true")
        client.authorize(env, inputs, sha)
        for fields in (env, inputs):
            for key in fields:
                with patch.dict(fields, {key: ""}), self.assertRaises(ValueError):
                    client.authorize(env, inputs, sha)
        with self.assertRaises(ValueError):
            client.authorize(env, inputs, "b" * 40)

    def test_sandbox_and_persisted_receipt(self):
        sdk = MagicMock()
        sandbox = sdk.Sandbox.create.return_value
        sandbox.returncode = 0
        volume = sdk.Volume.from_name.return_value
        volume.read_file.return_value = [json.dumps(INVENTORY, sort_keys=True).encode()]
        self.assertEqual(client.transfer(sdk, INVENTORY), worker.MANIFEST)
        sdk.Sandbox.create.assert_called_once()
        sdk.Image.from_id.assert_called_once_with(client.IMAGE)
        sdk.Secret.from_name.assert_called_once_with("huggingface", environment_name="visualizer-dev",
                                                     required_keys=["HF_TOKEN"])
        args = sdk.Sandbox.create.call_args.kwargs
        self.assertEqual(args["timeout"], 1800)
        self.assertIsNone(args["gpu"])
        self.assertEqual(args["volumes"], {"/mnt/proof-models": volume})
        challenge = sdk.Sandbox.create.call_args.args[-1]
        batch = volume.batch_upload.return_value.__enter__.return_value
        data, path = batch.put_file.call_args.args
        self.assertEqual(hashlib.sha256(data.getvalue()).hexdigest(), challenge)
        self.assertEqual(path, "/mount-" + challenge)
        volume.remove_file.assert_called_once_with(path)
        self.assertEqual(args["secrets"], [sdk.Secret.from_name.return_value])
        volume.read_file.assert_called_once_with("verified.json")
        sandbox.terminate.assert_not_called()
        volume.read_file.return_value = [b"wrong"]
        with self.assertRaises(ValueError):
            client.transfer(sdk, INVENTORY)

    def test_probe_cleanup_respects_upload_ownership(self):
        volume = MagicMock()
        volume.batch_upload.return_value.__enter__.side_effect = FileExistsError
        with self.assertRaises(FileExistsError), client.volume_check(volume):
            self.fail("Must not start a sandbox")
        volume.remove_file.assert_not_called()
        volume = MagicMock()
        with self.assertRaises(TimeoutError), client.volume_check(volume) as challenge:
            raise TimeoutError
        volume.batch_upload.assert_called_once_with(force=False)
        volume.remove_file.assert_called_once_with("/mount-" + challenge)

    def test_sandbox_exit_code_is_sanitized_without_retry(self):
        for code, reason in [(24, "Unexpected download destination"),
                             (31, "authorization denied"), (137, "stopped unexpectedly")]:
            sdk = MagicMock()
            sandbox = sdk.Sandbox.create.return_value
            sandbox.returncode = code
            with self.assertRaisesRegex(client.WorkerFailure, reason):
                client.transfer(sdk, INVENTORY)
            sdk.Sandbox.create.assert_called_once()
            sandbox.stderr.read.assert_not_called()
            sdk.Volume.from_name.return_value.read_file.assert_not_called()

    def test_interruption_stops_one_sandbox(self):
        sdk = MagicMock()
        sandbox = sdk.Sandbox.create.return_value
        sandbox.returncode = None
        sandbox.wait.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            client.transfer(sdk, INVENTORY)
        sandbox.terminate.assert_called_once_with(wait=True)
        sdk.Sandbox.create.assert_called_once()
        sdk.Volume.from_name.return_value.read_file.assert_not_called()

    def test_workflow(self):
        workflow = (client.ROOT / ".github/workflows/provision-models.yml").read_text()
        for check in ("on:\n  workflow_dispatch:", "github.run_attempt == 1", "contents: read",
                      "persist-credentials: false", "group: engineering-issue-39",
                      "inputs.approve_transfer && inputs.access_confirmed && inputs.bounds_confirmed", "environment: modal-dev",
                      "github.sha == inputs.reviewed_sha", "timeout-minutes: 55"):
            self.assertIn(check, workflow)
        self.assertNotIn("HF_TOKEN", workflow)
        self.assertEqual(workflow.count("default: false"), 3)
        self.assertEqual(workflow.count("secrets."), 2)
