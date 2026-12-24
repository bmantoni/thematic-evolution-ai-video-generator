import hashlib
from pathlib import Path
import re
import runpy
import tempfile
import unittest
from unittest.mock import patch

from deploy.proof import install_comfy
from tools import stage_proof_image as image


PROOF = image.ROOT / "deploy/proof"


class ProofImage(unittest.TestCase):
    def test_build_installs_and_exercises_cpu_matcher(self):
        lock = (PROOF / "requirements.lock").read_text()
        recipe = (PROOF / "Dockerfile").read_text()
        self.assertIn("onnxruntime==1.32.0", lock)
        self.assertNotIn("onnxruntime-gpu", lock)
        self.assertIn("python -m tools.scene_readiness install --image", recipe)
        self.assertIn("c.image(Path('samples/seed1.png')).shape == c.text('landscape').shape", recipe)

    def test_deny_corrupt_archive_before_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "source"
            with self.assertRaisesRegex(ValueError, "Unexpected ComfyUI"):
                install_comfy.install(b"invalid", dest, PROOF)
            self.assertFalse(dest.exists())

    def test_stage_only_pinned_data_and_reviewed_files(self):
        def read(command, ref):
            if command == "rev-parse":
                return b"a" * 40
            if ref.endswith(".json") and "storyboard_modal" in ref:
                self.assertEqual(ref, "a" * 40 + ":" + image.source_path(image.STORYBOARD))
                return b"board"
            self.assertTrue(ref.startswith("a" * 40 + ":"))
            raw = (image.ROOT / ref.split(":")[1]).read_bytes()
            return raw.replace(b"\r\n", b"\n") if ref.endswith(".json") else raw

        with tempfile.TemporaryDirectory() as tmp, patch.object(image, "git", read):
            dest = Path(tmp) / "build"
            with self.assertRaisesRegex(ValueError, "Unexpected proof input"):
                image.stage(dest)
            self.assertFalse(dest.exists())
            with patch.object(image, "BOARD", hashlib.sha256(b"board").hexdigest()):
                image.stage(dest)
                expected = {"redux_reference.py", "precision_feedback.py", "Dockerfile", "install_comfy.py", "launch_comfy.py", "requirements.in",
                            "requirements.lock", "chain_flux.py", "checkpoint_store.py",
                            "storyboard_timing.py", "storyboard_resolution.py", "flux-fp16-image-to-image.json",
                            "render_inputs.py", "render_settings.py", "render_validation.py",
                            "interpolate_frames.py", "modulate_video.py",
                            "tools/scene_lifecycle.py", "tools/scene_readiness.py",
                            "tools/adaptive_holds.py", "tools/scene_selection.py",
                            "samples/seed1.png", "samples/storyboard_modal_proof.json", *image.REDUX_ASSETS}
                self.assertEqual({p.relative_to(dest).as_posix() for p in dest.rglob("*")
                                  if p.is_file()}, expected)
                with self.assertRaises(FileExistsError):
                    image.stage(dest)

    def test_staged_scene_example_needs_no_checkout_or_report_modules(self):
        import os
        import subprocess
        import sys

        def read(command, ref):
            if command == "rev-parse":
                return b"a" * 40
            path = image.ROOT / ref.split(":", 1)[1]
            data = path.read_bytes()
            return data.replace(b"\\r\\n", b"\\n") if path.suffix == ".json" else data

        with tempfile.TemporaryDirectory() as tmp, patch.object(image, "git", read):
            root = Path(tmp) / "context"
            image.stage(root)
            modules = {p.relative_to(root).as_posix() for p in (root / "tools").rglob("*") if p.is_file()}
            self.assertEqual(modules, set(image.SCENE_MODULES))
            board = image.ROOT / "samples/storyboard_wolf.json"
            program = ("import chain_flux, tools.scene_readiness as check; "
                       "check.mode = lambda: check.TIMING; chain_flux.main()")
            result = subprocess.run(
                [sys.executable, "-B", "-c", program, "--storyboard", str(board),
                 "--dry-run", "--skip-interpolation"], cwd=root, capture_output=True,
                text=True, env={**os.environ, "PYTHONPATH": ""})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("timing-v1", result.stdout)
            self.assertIn("63 15.75 ", result.stdout)

    def test_renderer_imports_are_staged_and_copied(self):
        import ast
        copied = {name for line in (PROOF / "Dockerfile").read_text().splitlines()
                  if line.startswith("COPY ") for name in line.split()[1:-1]}
        required = {"chain_flux.py", "storyboard_resolution.py", "render_inputs.py",
                    "render_settings.py", "render_validation.py", "interpolate_frames.py",
                    "modulate_video.py"}
        seen = set()
        while required - seen:
            name = (required - seen).pop()
            self.assertIn(name, image.RENDERER)
            self.assertIn(name, copied)
            seen.add(name)
            for node in ast.walk(ast.parse((image.ROOT / name).read_bytes())):
                modules = ([node.module] if isinstance(node, ast.ImportFrom) else
                           [a.name for a in node.names] if isinstance(node, ast.Import) else [])
                for module in modules:
                    path = module.replace(".", "/") + ".py"
                    if (image.ROOT / path).is_file():
                        required.add(path)

    def test_private_modules_are_required_before_creating_context(self):
        import subprocess

        def read(command, ref):
            if command == "rev-parse":
                self.assertEqual(ref, "HEAD")
                return b"a" * 40
            self.assertEqual(command, "show")
            self.assertTrue(ref.startswith("a" * 40 + ":"))
            if ref.split(":", 1)[1] == missing:
                if empty:
                    return b""
                raise subprocess.CalledProcessError(128, ["git", command, ref])
            return b"synthetic"

        with tempfile.TemporaryDirectory() as tmp, patch.object(image, "git", read):
            dest = Path(tmp) / "context"
            for missing in (*image.PRIVATE_MODULES, *image.SCENE_MODULES):
                for empty in (True, False):
                    error = ValueError if empty else subprocess.CalledProcessError
                    with self.subTest(module=missing, empty=empty), self.assertRaises(error):
                        image.stage(dest)
                    self.assertFalse(dest.exists())

    def test_docker_copies_exact_context_payload(self):
        files = {*image.DEFINITION, *image.RENDERER, image.STORYBOARD} - {"Dockerfile"}
        copied = []
        for line in (PROOF / "Dockerfile").read_text().splitlines():
            if not line.startswith("COPY "):
                continue
            *sources, destination = line.split()[1:]
            for source in sources:
                if source.endswith("/"):
                    self.assertIn(source, ("samples/", "references/"))
                    self.assertEqual(destination, source)
                    copied.extend(name for name in files if name.startswith(source))
                else:
                    self.assertEqual(destination, str(Path(source).parent) + "/")
                    copied.append(source)
        self.assertCountEqual(copied, files)

    def test_dependency_and_build_boundaries(self):
        docker = (PROOF / "Dockerfile").read_text()
        self.assertRegex(docker, r"(?m)^FROM python:3\.12\.16-slim-bookworm@sha256:[a-f0-9]{64}$")
        self.assertIn("--require-hashes", docker)
        self.assertNotRegex(docker, r"(?im)^(ENTRYPOINT|CMD|EXPOSE|ADD|ARG)\b|python (launch_comfy|main)\.py")
        self.assertIn("--dry-run", docker)
        lock = (PROOF / "requirements.lock").read_text().replace("\\\n", " ")
        for line in lock.splitlines():
            self.assertRegex(line, r"^[a-z0-9.-]+==[0-9.]+( +--hash=sha256:[0-9a-f]{64})+$")
        pins = dict(re.findall(r"(?m)^([a-z0-9.-]+)==([^ ]+)", lock))
        for name, version in {"torch": "2.14.1", "torchvision": "0.29.1",
                              "nvidia-cuda-runtime": "13.0.96", "imageio-ffmpeg": "0.6.0",
                              "pillow": "11.3.0"}.items():
            self.assertEqual(pins[name], version)
        self.assertIn(install_comfy.REVISION, (PROOF / "requirements.in").read_text())

    def test_explicit_private_launch(self):
        with patch("os.chdir") as chdir, patch("os.execv") as execute:
            runpy.run_path(str(PROOF / "launch_comfy.py"), run_name="__main__")
            chdir.assert_called_once_with("/opt/ComfyUI")
            execute.assert_called_once()
            args = execute.call_args.args[1]
            self.assertEqual(args[args.index("--listen") + 1], "127.0.0.1")
            self.assertEqual(args[args.index("--port") + 1], "8188")
            for flag in ("--offline", "--disable-auto-launch", "--disable-all-custom-nodes"):
                self.assertIn(flag, args)
