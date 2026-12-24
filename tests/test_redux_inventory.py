import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import chain_flux
import redux_reference
from tests.engine_fixtures import redux_workspace
from tools import engine_registry, provision_models as client, stage_proof_image as stage
from tools.verify_proof_video import decode

ROOT = client.ROOT
REDUX = json.loads((ROOT / "deploy/models/redux-model-sources.json").read_bytes())
BASE = json.loads((ROOT / "deploy/models/model-sources.json").read_bytes())
BOARD = "samples/storyboard_redux_proof.json"


class ReduxInventory(unittest.TestCase):
    def test_published_inventory_maps_to_deployment_source(self):
        name = ".engineering/redux-model-sources.json"
        self.assertEqual(stage.source_path(name), "deploy/models/redux-model-sources.json")
        self.assertIn(name, stage.RENDERER)

    def test_pins_match_runtime_and_are_disjoint(self):
        items = client.worker.validate(REDUX, redux=True)
        raw = (ROOT / "deploy/models/redux-model-sources.json").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(raw).hexdigest(), stage.REDUX_ASSETS[".engineering/redux-model-sources.json"])
        self.assertEqual(sum(x["bytes"] for x in items), 985568872)
        self.assertEqual({x["folder"]: x["filename"] for x in items}, {
            "clip_vision": redux_reference.VISION_MODEL, "style_models": redux_reference.STYLE_MODEL})
        self.assertTrue({x["filename"] for x in items}.isdisjoint(x["filename"] for x in BASE["files"]))
        self.assertEqual(engine_registry.digest(BASE), client.worker.MANIFEST)
        for manifest, redux in [(REDUX, False), (BASE, True), (dict(REDUX, files=items[:1]), True)]:
            sdk = MagicMock()
            with self.assertRaises(client.worker.Rejected):
                client.transfer(sdk, manifest, redux=redux)
            self.assertFalse(sdk.mock_calls)

    def test_combined_dispatch(self):
        sha = "a" * 40
        with tempfile.TemporaryDirectory() as tmp:
            event, summary = Path(tmp) / "event", Path(tmp) / "summary"
            env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                       GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                       GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                       GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=sha, MODAL_ENVIRONMENT="visualizer-dev",
                       MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret", PATH="",
                       GITHUB_EVENT_PATH=str(event), GITHUB_STEP_SUMMARY=str(summary))
            inputs = dict(reviewed_sha=sha, bounds_confirmed="true")
            sdk = MagicMock()
            with (patch.object(sys, "argv", ["provision_models.py"]),
                  patch.dict(sys.modules, modal=sdk),
                  patch.object(client.subprocess, "check_output", return_value=sha),
                  patch.object(client, "transfer") as transfer):
                for old in (dict(approve_transfer="true"), dict(approve_redux="true", access_confirmed="true")):
                    with self.assertRaises(ValueError):
                        client.authorize(env, dict(inputs, **old), sha)
                inputs.update(approve_transfer="true", access_confirmed="true")
                event.write_text(json.dumps(dict(inputs=inputs)))
                with patch.object(client.worker, "validate", side_effect=[None, ValueError]), self.assertRaises(ValueError):
                    client.main(env)
                transfer.assert_not_called()
                transfer.side_effect = client.WorkerFailure()
                with self.assertRaises(client.WorkerFailure):
                    client.main(env)
                transfer.assert_called_once_with(sdk, BASE, redux=False)
                transfer.reset_mock()
                transfer.side_effect = [client.worker.MANIFEST, client.worker.REDUX_MANIFEST]
                client.main(env)
                self.assertEqual([c.args for c in transfer.call_args_list], [(sdk, BASE), (sdk, REDUX)])
                self.assertEqual([c.kwargs["redux"] for c in transfer.call_args_list], [False, True])
                for item in (client.VOLUME, client.REDUX_VOLUME, client.worker.MANIFEST, client.worker.REDUX_MANIFEST):
                    self.assertIn(item, summary.read_text())

    def test_only_one_separate_cpu_volume(self):
        sdk = MagicMock()
        sdk.Sandbox.create.return_value.returncode = 0
        volume = sdk.Volume.from_name.return_value
        volume.read_file.return_value = [engine_registry.encode(REDUX)]
        self.assertEqual(client.transfer(sdk, REDUX, redux=True), client.worker.REDUX_MANIFEST)
        sdk.Volume.from_name.assert_called_once_with(client.REDUX_VOLUME, environment_name="visualizer-dev",
                                                      version=2, create_if_missing=True)
        self.assertNotEqual(client.VOLUME, client.REDUX_VOLUME)
        sdk.Sandbox.create.assert_called_once()
        call = sdk.Sandbox.create.call_args
        self.assertEqual(call.args[-3], "redux")
        self.assertEqual(json.loads(call.args[-2]), REDUX)
        self.assertEqual(call.kwargs["volumes"], {"/mnt/proof-models": volume})
        self.assertIsNone(call.kwargs["gpu"])
        self.assertEqual(call.kwargs["timeout"], 600)

    def test_small_transfer_then_reuse(self):
        sample = json.loads(json.dumps(REDUX))
        for item in sample["files"]:
            item.update(bytes=4, sha256=hashlib.sha256(b"data").hexdigest())

        def fetch(item, token):
            stream = io.BytesIO(b"data")
            stream.status = 200
            return stream

        download = MagicMock(side_effect=fetch)
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                client.worker, "REDUX_MANIFEST", engine_registry.digest(sample)):
            for _ in range(2):
                client.worker.provision(Path(tmp), sample, "token", download, MagicMock(), redux=True)
            self.assertEqual(download.call_count, 2)
            self.assertEqual((Path(tmp) / "verified.json").read_bytes(), engine_registry.encode(sample))

    def test_previous_release_shape_still_valid(self):
        files = {name: "a" * 64 for name in engine_registry.PRE_REDUX_FILES}
        files.update(engine_registry.BASELINE["files"])
        release = dict(engine_registry.BASELINE, files=files, context=engine_registry.digest(files))
        engine_registry.validate(release)
        files[BOARD] = stage.REDUX_ASSETS[BOARD]
        with self.assertRaises(ValueError):
            engine_registry.validate(dict(release, context=engine_registry.digest(files)))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg")
    def test_staged_reference_transitions(self):
        graphs, uploads = [], []
        seed = (ROOT / stage.source_path("samples/miles_from_mars/ceramic_panels.png")).read_bytes()

        def fake(request, timeout):
            self.assertEqual(request.host, "127.0.0.1:8188")
            path = request.selector
            if path == "/upload/image":
                uploads.append(request.data)
                result = {"name": f"input-{len(uploads)}.png"}
            elif path == "/prompt":
                graphs.append(json.loads(request.data)["prompt"])
                result = {"prompt_id": str(len(graphs))}
            elif path.startswith("/history/"):
                result = {str(len(graphs)): {"outputs": {"9": {"images": [{"filename": "frame.png"}]}}}}
            else:
                self.assertTrue(path.startswith("/view?"))
                return io.BytesIO(seed)
            return io.BytesIO(json.dumps(result).encode())

        with tempfile.TemporaryDirectory() as tmp, redux_workspace(tmp):
            out = Path(tmp) / "proof"
            args = ["chain_flux.py", "--storyboard", BOARD, "--output", str(out)]
            with patch("urllib.request.urlopen", fake), patch.object(sys, "argv", args):
                chain_flux.main()
            plan = json.loads((out / "plan.json").read_bytes())
            self.assertEqual([f["luminance_coherence"] for f in plan], [0.15] * 4)
            self.assertEqual([f.get("redux_reference", {}).get("sha256") for f in plan],
                             [None, stage.REDUX_ASSETS["references/fractal_colors_1.jpg"],
                              stage.REDUX_ASSETS["references/iridescent_bubbles.jpg"], None])
            self.assertEqual(len(uploads), 6)
            self.assertEqual([g.get("23005", {}).get("inputs", {}).get("strength") for g in graphs],
                             [None, 1.5, 1.4, None])
            decode(out / "preview.mp4")
