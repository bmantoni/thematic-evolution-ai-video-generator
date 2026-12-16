import errno
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from tools import private_render as client
from tools.verify_proof_video import decode

job = client.job
HEAD = "a" * 40
RUN = "51234"
MANIFEST = json.loads((client.ROOT / ".engineering/model-sources.json").read_text())
RECEIPT = json.dumps(MANIFEST, sort_keys=True).encode()


class PrivateRender(unittest.TestCase):
    def setUp(self):
        self.sdk = MagicMock()
        self.models = MagicMock()
        self.models.read_file.return_value = [RECEIPT]
        self.outputs = MagicMock()
        self.outputs.read_file.return_value = [job.evidence(RUN, HEAD)]
        self.sdk.Volume.from_name.side_effect = [self.models, self.outputs]
        self.box = self.sdk.Sandbox.create.return_value
        self.box.returncode = 0

    def test_plan_offline(self):
        with patch.dict(sys.modules, modal=None), patch.object(sys, "argv", ["script", "plan"]), patch("builtins.print"):
            client.main({})
        plan = client.plan()
        self.assertTrue(plan["gpu_dispatch_enabled"])
        self.assertEqual(plan["gpu_proof"]["gpu"], "L40S")
        self.assertEqual(plan["gpu_proof"]["timeout"], 900)
        self.assertEqual(plan["rehearsal"]["timeout"], 360)
        self.assertEqual(plan["server"], "127.0.0.1:8188")
        with patch.object(sys, "argv", ["script", "unknown"]), self.assertRaises(ValueError):
            client.main({})

    def test_owner_gate(self):
        env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=HEAD, MODAL_ENVIRONMENT="visualizer-dev",
                   MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret", GITHUB_RUN_ID=RUN)
        inputs = dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_rehearsal="true")
        client.authorize(env, inputs, HEAD)
        for fields in (env, inputs):
            for key in fields:
                with patch.dict(fields, {key: ""}), self.assertRaises(ValueError):
                    client.authorize(env, inputs, HEAD)
        with self.assertRaises(ValueError):
            client.authorize(env, dict(inputs, gpu="L40S"), HEAD)
        for invalid in ("../job", "0", "1/2", "1\n"):
            with self.assertRaises(ValueError):
                job.job_id(invalid)

    def test_only_private_cpu_job(self):
        client.run(self.sdk, RUN, HEAD)
        self.sdk.Image.from_id.assert_called_once_with("im-EouecHAZtLWCcWvbNoapQX")
        self.assertNotEqual(job.OUTPUTS, job.MODELS)
        self.models.with_mount_options.assert_called_once_with(read_only=True)
        self.sdk.Sandbox.create.assert_called_once()
        launch = self.sdk.Sandbox.create.call_args
        args = launch.kwargs
        self.assertEqual(set(args), {"app", "image", "name", "volumes", "block_network",
                                     "gpu", "cpu", "memory", "timeout"})
        self.assertIsNone(args["gpu"])
        self.assertTrue(args["block_network"])
        self.assertEqual(args["volumes"], {"/work/models": self.models.with_mount_options.return_value,
                                           "/results": self.outputs})
        self.assertEqual(launch.args[-2:], (RUN, HEAD))
        self.sdk.Secret.from_name.assert_not_called()
        self.outputs.read_file.assert_called_once_with("issue-39-51234/rehearsal.json")

    def test_bad_receipt_never_starts_worker(self):
        self.models.read_file.return_value = [RECEIPT, b"extra"]
        with self.assertRaises(ValueError):
            client.run(self.sdk, RUN, HEAD)
        self.sdk.Sandbox.create.assert_not_called()
        self.assertEqual(self.sdk.Volume.from_name.call_count, 1)

    def test_stop_without_retry(self):
        self.box.returncode = None
        self.box.wait.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            client.run(self.sdk, RUN, HEAD)
        self.box.terminate.assert_called_once_with(wait=True)
        self.sdk.Sandbox.create.assert_called_once()
        self.outputs.read_file.assert_not_called()

    def test_receipt_must_match_this_run(self):
        self.outputs.read_file.return_value = [job.evidence("123", HEAD)]
        with self.assertRaises(ValueError):
            client.run(self.sdk, RUN, HEAD)

    def test_gpu_requires_its_own_approval(self):
        env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=HEAD, MODAL_ENVIRONMENT="visualizer-dev",
                   MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret", GITHUB_RUN_ID=RUN)
        gpu = dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_gpu="true")
        client.authorize(env, gpu, HEAD, gpu=True)
        with self.assertRaises(ValueError):
            client.authorize(env, gpu, HEAD)
        for fields in (env, gpu):
            for key in fields:
                with patch.dict(fields, {key: ""}), self.assertRaises(ValueError):
                    client.authorize(env, gpu, HEAD, gpu=True)
        with self.assertRaises(ValueError):
            client.authorize(env, dict(reviewed_sha=HEAD, bounds_confirmed="true",
                                       approve_rehearsal="true"), HEAD, gpu=True)
        workflow = (client.ROOT / ".github/workflows/render-proof.yml").read_text()
        for guard in ("github.run_attempt == 1", "inputs.approve_gpu && inputs.bounds_confirmed",
                      "github.sha == inputs.reviewed_sha", "group: engineering-issue-39",
                      "environment: modal-dev", "tools/private_render.py render",
                      "tools/verify_proof_video.py"):
            self.assertIn(guard, workflow)
        self.assertEqual(workflow.count("default: false"), 2)

    def test_one_gpu_and_bound_results(self):
        video = b"video"
        with patch.dict(job.INPUTS, {job.BOARD: hashlib.sha256(b"board").hexdigest()}):
            self.outputs.read_file.side_effect = [[b"board"], [video], [job.manifest(RUN, HEAD, video)]]
            self.assertEqual(client.run(self.sdk, RUN, HEAD, gpu=True), video)
            for wrong in (job.manifest("123", HEAD, video), job.manifest(RUN, HEAD, b"changed")):
                self.outputs.read_file.side_effect = [[b"board"], [video], [wrong]]
                with self.assertRaises(ValueError):
                    client.retrieve(self.outputs, RUN, HEAD)
            self.outputs.read_file.side_effect = [[b"board"], [b"vi", b"deo"]]
            with patch.object(job, "MAX_VIDEO", 4), self.assertRaises(ValueError):
                client.retrieve(self.outputs, RUN, HEAD)
        self.sdk.Sandbox.create.assert_called_once()
        call = self.sdk.Sandbox.create.call_args
        self.assertEqual(call.args[-3:], ("render", RUN, HEAD))
        self.assertTrue(call.kwargs["block_network"])
        self.assertEqual((call.kwargs["gpu"], call.kwargs["timeout"]), ("L40S", 900))
        self.models.with_mount_options.assert_called_once_with(read_only=True)
        self.sdk.Image.from_id.assert_called_once_with("im-EouecHAZtLWCcWvbNoapQX")

    def test_require_cuda_before_render_and_stop_on_failure(self):
        for primary in ("cpu", "cuda"):
            with (patch.object(job.subprocess, "Popen") as launch,
                  patch.object(job, "build_opener") as opener,
                  patch.object(job, "render_preview", side_effect=job.Failure(49)) as render,
                  self.assertRaises(job.Failure) as caught):
                launch.return_value.poll.return_value = None
                read = opener.return_value.open.return_value.__enter__.return_value.read
                read.side_effect = [b"{}", json.dumps({"devices": [{"type": primary}]})]
                job.check_server({}, gpu=True)
            self.assertNotIn("--cpu", launch.call_args.args[0])
            self.assertEqual(caught.exception.args, (49 if primary == "cuda" else 48,))
            self.assertEqual(render.call_count, int(primary == "cuda"))
            launch.return_value.terminate.assert_called_once()

    def test_renderer_timeout_no_retry(self):
        with (patch.object(job.subprocess, "run", side_effect=subprocess.TimeoutExpired("engine", 600)) as call,
              self.assertRaises(job.Failure) as caught):
            job.render_preview()
        self.assertEqual(caught.exception.args, (49,))
        call.assert_called_once()
        self.assertEqual(call.call_args.kwargs["timeout"], 600)
        self.assertEqual(call.call_args.kwargs["cwd"], job.PROOF)
        self.assertIn(job.BOARD, call.call_args.args[0])

    def test_decode_rejects_short_stream_and_wrong_dimensions(self):
        stream = dict(codec_name="h264", width=1024, height=576, avg_frame_rate="24/1",
                      nb_frames="24", duration="1")
        for width, pixels in [(1024, bytes(69)), (512, bytes(72))]:
            data = json.dumps({"streams": [dict(stream, width=width)]})
            with patch.object(subprocess, "check_output", side_effect=[data, pixels]), self.assertRaises(ValueError):
                decode("preview.mp4")

    def test_exact_frame_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "preview.mp4").write_bytes(b"mp4")
            for i in range(5):
                (root / f"frame_{i:06}.png").write_bytes(b"frame")
                if i == 3:
                    self.assertEqual(job.collect_preview(root), b"mp4")
                else:
                    with self.assertRaises(job.Failure):
                        job.collect_preview(root)

    def test_separate_benchmark_gate(self):
        env = dict(GITHUB_REPOSITORY="bmantoni/thematic-evolution-ai-video-generator",
                   GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_SHA=HEAD, MODAL_ENVIRONMENT="visualizer-dev",
                   MODAL_TOKEN_ID="id", MODAL_TOKEN_SECRET="secret", GITHUB_RUN_ID=RUN)
        inputs = dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_benchmark="true")
        client.authorize(env, inputs, HEAD, gpu=True, benchmark=True)
        with self.assertRaises(ValueError):
            client.authorize(env, inputs, HEAD, gpu=True)
        with self.assertRaises(ValueError):
            client.authorize(env, dict(reviewed_sha=HEAD, bounds_confirmed="true", approve_gpu="true"),
                             HEAD, gpu=True, benchmark=True)
        with self.assertRaises(ValueError):
            client.authorize(dict(env, GITHUB_RUN_ATTEMPT="2"), inputs, HEAD, gpu=True, benchmark=True)
        text = (client.ROOT / ".github/workflows/benchmark-proof.yml").read_text()
        for token in ("inputs.approve_benchmark && inputs.bounds_confirmed", "github.run_attempt == 1",
                      "github.sha == inputs.reviewed_sha", "tools/private_render.py benchmark",
                      "tools/verify_proof_video.py benchmark", "group: engineering-issue-39"):
            self.assertIn(token, text)

    def test_benchmark_round_trip(self):
        board, video = b"board", b"video"
        digest = hashlib.sha256(board).hexdigest()
        timings = dict(entry_epoch=100, comfy=5, frames=[1]*20, renderer=22,
                       encoding=1, storage=1, storyboard_sha256=digest,
                       video_sha256=hashlib.sha256(video).hexdigest())
        with patch.object(job, "BENCHMARK_SHA", digest), patch("builtins.print") as report:
            self.outputs.read_file.side_effect = [[board], [video],
                [job.manifest(RUN, HEAD, video, benchmark=True)], [json.dumps(timings).encode()]]
            client.run(self.sdk, RUN, HEAD, gpu=True, benchmark=True)
            self.assertIn("BENCHMARK_SECONDS", report.call_args.args[0])
            self.sdk.Sandbox.create.assert_called_once()
            call = self.sdk.Sandbox.create.call_args
            self.assertEqual(call.args[-3:], ("benchmark", RUN, HEAD))
            self.assertEqual((call.kwargs["gpu"], call.kwargs["timeout"]), ("L40S", 900))
            for bad in (dict(frames=[1]*19), dict(frames=[-1]*20), dict(renderer=10),
                        dict(video_sha256="wrong"), dict(storyboard_sha256="wrong")):
                self.outputs.read_file.side_effect = [[json.dumps(dict(timings, **bad)).encode()]]
                with self.assertRaises(ValueError):
                    client.read_timing(self.outputs, RUN, video, 99)
        with self.assertRaises(job.Failure):
            job.benchmark_board(b"arbitrary")

    def test_benchmark_decode_needs_120_frames(self):
        data = json.dumps(dict(streams=[dict(codec_name="h264", width=1024, height=576,
                               avg_frame_rate="24/1", nb_frames="120", duration="5")]))
        with patch.object(subprocess, "check_output", side_effect=[data, bytes(360)]):
            decode("video", benchmark=True)
        with patch.object(subprocess, "check_output", side_effect=[data, bytes(72)]), self.assertRaises(ValueError):
            decode("video", benchmark=True)

    def test_dispatch(self):
        text = (client.ROOT / ".github/workflows/rehearse-render.yml").read_text()
        for guard in ("on:\n  workflow_dispatch:", "github.run_attempt == 1", "contents: read",
                      "inputs.approve_rehearsal && inputs.bounds_confirmed",
                      "github.sha == inputs.reviewed_sha", "group: engineering-issue-39",
                      "environment: modal-dev", "tools/private_render.py rehearse"):
            self.assertIn(guard, text)
        self.assertEqual(text.count("default: false"), 2)
        self.assertEqual(text.count("secrets."), 2)
        self.assertNotIn("HF_TOKEN", text)


class Rehearsal(unittest.TestCase):
    def test_readonly_inputs_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "verified.json").write_bytes(RECEIPT)
            for item in MANIFEST["files"]:
                folder = root / item["folder"]
                folder.mkdir(exist_ok=True)
                (folder / item["filename"]).write_bytes(b"x")
            small = {"files": [dict(item, bytes=1) for item in MANIFEST["files"]]}
            data = json.dumps(small).encode()
            (root / "verified.json").write_bytes(data)
            (root / "source").write_bytes(b"ok")
            with (patch.object(job, "INPUTS", {"source": hashlib.sha256(b"ok").hexdigest()}),
                  patch.object(job, "RECEIPT", hashlib.sha256(data).hexdigest()),
                  patch.object(job.os, "O_NOFOLLOW", 0, create=True)):
                with self.assertRaises(job.Failure) as writable:
                    job.check_inputs(root, root)
                self.assertEqual(writable.exception.args, (42,))
                with patch.object(job.os, "open", side_effect=OSError(errno.EROFS, "read only")):
                    job.check_inputs(root, root)
                    (root / "vae/ae.safetensors").write_bytes(b"xx")
                    with self.assertRaises(job.Failure):
                        job.check_inputs(root, root)
                    (root / "source").write_bytes(b"changed")
                    with self.assertRaises(job.Failure) as mismatch:
                        job.check_inputs(root, root)
                    self.assertEqual(mismatch.exception.args, (40,))

    def test_node_and_model_discovery(self):
        graph = json.loads((client.ROOT / "flux-fp16-image-to-image.json").read_text())
        info = {n["class_type"]: {"input": {"required": {
            k: [[v], {}] for k, v in n["inputs"].items()}}} for n in graph.values()}
        job.check_nodes(graph, info)
        info["VAELoader"]["input"]["required"]["vae_name"] = ["COMBO", {"options": ["ae.safetensors"]}]
        job.check_nodes(graph, info)
        info["VAELoader"]["input"]["required"]["vae_name"] = [[], {}]
        with self.assertRaises(job.Failure):
            job.check_nodes(graph, info)

    def test_loopback_only_and_cleanup(self):
        with (patch.object(job.subprocess, "Popen") as launch,
              patch.object(job, "build_opener") as opener):
            launch.return_value.poll.return_value = None
            opener.return_value.open.return_value.__enter__.return_value.read.return_value = b"{}"
            job.check_server({})
            args = launch.call_args.args[0]
            self.assertIn("--cpu", args)
            self.assertIn("--offline", args)
            self.assertIn("--disable-all-custom-nodes", args)
            self.assertEqual(args[args.index("--listen")+1], "127.0.0.1")
            opener.return_value.open.assert_called_once_with("http://127.0.0.1:8188/object_info", timeout=5)
            launch.return_value.terminate.assert_called_once()

    def test_deadline_cleans_up_and_does_not_retry(self):
        with (patch.object(job.subprocess, "Popen") as launch,
              patch.object(job.time, "monotonic", side_effect=[1, 302]),
              self.assertRaises(job.Failure) as caught):
            launch.return_value.poll.return_value = None
            job.check_server({})
        self.assertEqual(caught.exception.args, (44,))
        launch.assert_called_once()
        launch.return_value.terminate.assert_called_once()

    def test_unique_output_directory(self):
        with (tempfile.TemporaryDirectory() as tmp, patch.object(job, "OUTPUT_ROOT", Path(tmp)),
              patch.object(job, "PROOF", client.ROOT), patch.object(job, "check_inputs"),
              patch.object(job, "check_server") as check, patch.object(job.subprocess, "run") as sync):
            job.execute("rehearse", RUN, HEAD)
            self.assertEqual((Path(tmp) / job.job_id(RUN) / "rehearsal.json").read_bytes(),
                             job.evidence(RUN, HEAD))
            with self.assertRaises(job.Failure):
                job.execute("rehearse", RUN, HEAD)
            check.assert_called_once()
            sync.assert_called_once()
