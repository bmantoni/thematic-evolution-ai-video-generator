import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import MagicMock, patch

from tests.engine_fixtures import redux_workspace
from tools import cloud_render, engine_registry as reg, engine_release as cli

job = cli.job
HEAD = "a" * 40
OLD = reg.validate(reg.BASELINE)


def candidate():
    files = dict(reg.BASELINE["files"])
    for name in reg.FILES - set(files):
        files[name] = "1" * 64
    files.update(reg.staging.REDUX_ASSETS)
    return dict(reg.BASELINE, redux=job.REDUX, engine=HEAD, image="im-candidate", files=files, context=reg.digest(files))


def private_v2():
    """Original v1.3.0 contract, without any scene modules."""
    release = candidate()
    files = dict(release['files'])
    for name in reg.staging.PRIVATE_MODULES:
        files[name] = hashlib.sha256(name.encode()).hexdigest()
    return dict(release, version=2, capabilities=['private_jobs'], files=files,
                context=reg.digest(files), image='im-original-private')


def private_candidate():
    files = dict(private_v2()["files"])
    for name in reg.staging.SCENE_MODULES:
        files[name] = hashlib.sha256(name.encode()).hexdigest()
    return cli.candidate_manifest(HEAD, "im-private", files, reg.digest(files))


def private_bundle(parent, *, prompt="unpublished violet spiral", color="purple"):
    import io
    from PIL import Image

    directory = parent / "unpublished-creative"
    directory.mkdir()
    starter = "secret-starter.png"
    reference = "secret-reference.png"
    board_name = "secret-storyboard.json"
    board = dict(duration=1, start_image=starter,
                 timeline=[dict(seconds=0, prompt=prompt,
                                reference_image=reference)])
    buffer = io.BytesIO()
    Image.new("RGB", (64, 32), color).save(buffer, "PNG")
    # Identical assets must still contribute two payload entries.
    payloads = {starter: buffer.getvalue(), reference: buffer.getvalue(),
                board_name: json.dumps(board).encode()}
    for name, data in payloads.items():
        (directory / name).write_bytes(data)
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in payloads.items()}
    manifest = dict(version=1, storyboard=board_name, starter=starter,
                    references=[reference], sha256=hashes)
    (directory / "manifest.json").write_bytes(reg.encode(manifest))
    return directory, parent / "unpublished-output"


requires_bundle_io = unittest.skipUnless(
    all(hasattr(os, flag) for flag in ("O_NOFOLLOW", "O_DIRECTORY", "O_NONBLOCK")),
    "Private bundle validation requires Linux-style directory access",
)


class Releases(unittest.TestCase):
    def test_private_continuations_require_independent_root_before_bundle_io(self):
        state = reg.promote(reg.initial(), private_candidate())
        pin = {"root": "302", "private": {}, "release": state["default"]}
        state["pins"].update({"302": pin, "303": pin.copy()})
        with patch("render_inputs.validate_bundle") as validate:
            for selector in ("resume:303", "retry:303"):
                args = (state, "305", selector, Path("in"), Path("out"))
                with self.subTest(selector=selector):
                    with self.assertRaisesRegex(ValueError, "requires an expected root"):
                        reg.bind_private(*args)
                    with self.assertRaisesRegex(ValueError, "Unexpected private root"):
                        reg.bind_private(*args, expected_root="301")
            validate.assert_not_called()
        self.assertNotIn("305", state["pins"])

    def test_unsupported_bundle_access_fails_closed(self):
        import render_inputs

        state = reg.promote(reg.initial(), private_candidate())
        with patch.object(render_inputs, "os", spec=[]), self.assertRaisesRegex(ValueError, "no-follow"):
            reg.bind_private(state, "101", "default", Path("in"), Path("out"))
        self.assertEqual(state["pins"], {})

    @requires_bundle_io
    def test_private_root_canonical_public_pin_and_snapshot(self):
        from dataclasses import asdict, replace
        from render_inputs import validate_bundle
        from render_settings import DEFAULT_LIMITS

        release = private_candidate()
        state = reg.promote(reg.initial(), release)
        limits = replace(DEFAULT_LIMITS, max_generated_frames=100, max_steps=49)
        with tempfile.TemporaryDirectory() as temporary:
            directory, output = private_bundle(Path(temporary).resolve())
            verified = validate_bundle(directory, output, limits=limits)
            updated, config, inputs = reg.bind_private(
                state, "101", "default", directory, output, limits=limits)
            self.assertEqual(inputs, verified)
            self.assertFalse(output.exists())
            self.assertEqual(state["pins"], {})
            expected = dict(root="101", release=reg.digest(release),
                            inventory=release["inventory"],
                            redux_inventory=release["redux"]["inventory"],
                            private=dict(version=1, manifest_sha256=verified.manifest_sha256,
                                         payload_sha256=sorted(verified.hashes.values()),
                                         plan=asdict(verified.plan), limits=asdict(limits)))
            self.assertEqual(reg.encode(updated["pins"]["101"]), reg.encode(expected))
            self.assertEqual(config, dict(release=release, pin=expected, resume=None))
            self.assertEqual(len(expected["private"]["payload_sha256"]), 3)
            public = reg.encode([updated, config])
            for value in (*verified.hashes, str(directory), str(output), directory.name,
                          output.name, "unpublished violet spiral"):
                self.assertNotIn(value.encode(), public)
            for data in (inputs.storyboard_bytes, inputs.starter_bytes,
                         *inputs.references.values()):
                self.assertNotIn(data, public)
            config["pin"]["private"]["plan"]["width"] = 0
            config["pin"]["private"]["limits"].clear()
            config["pin"]["private"]["payload_sha256"].clear()
            config["release"]["files"].clear()
            self.assertEqual(updated["pins"]["101"], expected)
            self.assertEqual(reg.validate(updated["releases"][expected["release"]]),
                             expected["release"])
            self.assertEqual(json.loads(reg.encode(updated)), updated)
            with self.assertRaisesRegex(ValueError, "already bound"):
                reg.bind_private(updated, "101", "default", directory, output)

    @requires_bundle_io
    def test_private_root_rejects_bad_payload_and_enforces_trusted_limits(self):
        from dataclasses import replace
        from render_settings import DEFAULT_LIMITS

        release = private_candidate()
        state = reg.register(reg.initial(), release)
        selector = reg.digest(release)
        with tempfile.TemporaryDirectory() as temporary:
            directory, output = private_bundle(Path(temporary).resolve())
            with self.assertRaisesRegex(ValueError, "private job capability"):
                reg.bind_private(state, "102", "default", directory, output)
            with self.assertRaisesRegex(ValueError, "RenderLimits"):
                reg.bind_private(state, "102", selector, directory, output, limits={})
            with self.assertRaises(ValueError):
                reg.bind_private(state, "102", selector, directory, output,
                                 limits=replace(DEFAULT_LIMITS, max_source_pixels=1))
            updated, _, _ = reg.bind_private(state, "102", selector, directory, output)
            from dataclasses import asdict
            self.assertEqual(updated["pins"]["102"]["private"]["limits"], asdict(DEFAULT_LIMITS))
            (directory / "secret-starter.png").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                reg.bind_private(state, "102", selector, directory, output)
            self.assertEqual(state["pins"], {})
            self.assertFalse(output.exists())

    @requires_bundle_io
    def test_private_bundles_continue_independently_after_default_change(self):
        from dataclasses import replace
        from render_settings import DEFAULT_LIMITS

        engine = private_candidate()
        replacement = dict(engine, image="im-next", engine="b" * 40)
        state = reg.promote(reg.initial(), engine)
        limits = replace(DEFAULT_LIMITS, max_steps=49)
        compute = MagicMock()
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            bundles = {}
            snapshots = {}
            for root, prompt, color in (("201", "violet spiral", "purple"),
                                        ("202", "amber lattice", "orange")):
                folder = parent / root
                folder.mkdir()
                bundles[root] = private_bundle(folder, prompt=prompt, color=color)
                state, config, inputs = reg.bind_private(
                    state, root, "default", *bundles[root], limits=limits)
                self.assertEqual(config["release"], engine)
                self.assertIsNone(config["resume"])
                snapshots[root] = inputs
                compute(config, inputs)
            first, second = (state["pins"][root] for root in bundles)
            self.assertEqual(first["release"], second["release"])
            self.assertNotEqual(first["private"]["manifest_sha256"],
                                second["private"]["manifest_sha256"])
            self.assertNotEqual(first["private"]["payload_sha256"],
                                second["private"]["payload_sha256"])
            state = reg.promote(state, replacement)
            self.assertEqual(reg.resolve_private(state, "default"), replacement)
            roots = reg.encode(state["pins"])
            # Round-trip through the same public representation as the registry.
            state = json.loads(reg.encode(state))
            for root, resumed, retried in (("201", "203", "205"), ("202", "204", "206")):
                for run, selector, resume in ((resumed, "resume:" + root, root),
                                              (retried, "retry:" + resumed, None)):
                    before = reg.encode(state)
                    updated, config, inputs = reg.bind_private(
                        state, run, selector, *bundles[root], limits=limits,
                        expected_root=root)
                    self.assertEqual(reg.encode(state), before)
                    self.assertEqual(updated["default"], reg.digest(replacement))
                    self.assertEqual(updated["pins"][run], state["pins"][root])
                    self.assertEqual(config, dict(release=engine, pin=state["pins"][root],
                                                  resume=resume))
                    self.assertEqual(inputs, snapshots[root])
                    compute(config, inputs)
                    config["pin"]["private"]["plan"].clear()
                    self.assertEqual(updated["pins"][run], state["pins"][root])
                    state = updated
            self.assertEqual(compute.call_count, 6)
            self.assertEqual(reg.encode({root: state["pins"][root] for root in bundles}), roots)
            public = reg.encode(state)
            for value in (str(parent), "violet spiral", "amber lattice", "secret-starter.png",
                          "secret-reference.png", "secret-storyboard.json"):
                self.assertNotIn(value.encode(), public)

    @requires_bundle_io
    def test_private_continuation_rejects_changes_before_compute(self):
        from dataclasses import replace
        from render_settings import DEFAULT_LIMITS

        engine = private_candidate()
        state = reg.promote(reg.initial(), engine)
        compute = MagicMock()
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            bundle = private_bundle(parent)
            other = parent / "other"
            other.mkdir()
            alternate = private_bundle(other, prompt="amber lattice", color="orange")
            state, _, _ = reg.bind_private(state, "301", "default", *bundle)
            state, _, _ = reg.bind_private(state, "302", "default", *alternate)
            state, _, _ = reg.bind_private(state, "303", "resume:301", *bundle, expected_root="301")
            state, _ = reg.bind(state, "304", OLD)
            state = reg.promote(state, reg.BASELINE)
            saved = reg.encode(state)

            def reject(registry, selector="resume:303", files=bundle, run="305", **kwargs):
                kwargs.setdefault("expected_root", "301")
                before = reg.encode(registry)
                with self.assertRaises(ValueError):
                    updated, config, inputs = reg.bind_private(
                        registry, run, selector, *files, **kwargs)
                    compute(config, inputs)
                compute.assert_not_called()
                self.assertEqual(reg.encode(registry), before)
                self.assertFalse(files[1].exists())

            for selector in ("default", OLD, "resume:304", "retry:999", "resume:0",
                             "pause:301", "redux:301", "resume:301:302"):
                with self.subTest(selector=selector):
                    reject(state, selector)
            reject(state, run="303")
            reject(state, files=alternate)
            reject(state, "retry:302", files=bundle, expected_root="302")
            reject(state, expected_root="302")
            reject(state, "resume:302", files=alternate, expected_root="301")
            reject(state, limits=replace(DEFAULT_LIMITS, max_steps=49))
            reject(state, limits={})

            # A valid preceding pin alone cannot authorize a missing or changed root.
            broken = json.loads(saved)
            del broken["pins"]["301"]
            reject(broken)
            broken = json.loads(saved)
            broken["pins"]["301"] = broken["pins"]["302"]
            reject(broken)
            broken = json.loads(saved)
            broken["pins"]["303"]["root"] = "302"
            reject(broken)
            broken = json.loads(saved)
            broken["pins"]["303"] = broken["pins"]["302"]
            for selector in ("resume:303", "retry:303"):
                with self.subTest(substitution=selector):
                    reject(broken, selector, files=alternate, expected_root="301")
                    with self.assertRaisesRegex(ValueError, "requires an expected root"):
                        reg.bind_private(broken, "305", selector, *alternate)
            broken = json.loads(saved)
            del broken["releases"][reg.digest(engine)]
            reject(broken)
            broken = json.loads(saved)
            broken["releases"][reg.digest(engine)]["image"] = "im-changed"
            reject(broken)

            # Change both stored copies to exercise reconstruction from verified inputs,
            # in addition to checking disagreement between individual history entries.
            private = state["pins"]["301"]["private"]
            changes = [(('release',), OLD), (('release',), 'default'),
                       (('inventory',), '0' * 64), (('redux_inventory',), '0' * 64),
                       (('private', 'version'), True),
                       (('private', 'manifest_sha256'), '0' * 64),
                       (('private', 'payload_sha256'), private['payload_sha256'][:-1])]
            for section in ("plan", "limits"):
                for field, value in private[section].items():
                    changed = value + 1 if type(value) in (int, float) else None
                    if changed == value:
                        changed = "changed"
                    changes.append((("private", section, field), changed))
            for path, value in changes:
                for affected in (("301",), ("303",), ("301", "303")):
                    with self.subTest(path=path, affected=affected):
                        broken = json.loads(saved)
                        for key in affected:
                            record = broken["pins"][key]
                            for field in path[:-1]:
                                record = record[field]
                            record[path[-1]] = value
                        reject(broken)
            self.assertEqual(reg.encode(state), saved)
            # A historical private engine remains usable with an unsupported default.
            updated, config, _ = reg.bind_private(state, "305", "resume:303", *bundle, expected_root="301")
            self.assertEqual(config["release"], engine)
            self.assertEqual(config["resume"], "303")
            self.assertEqual(updated["pins"]["305"], state["pins"]["301"])
            self.assertEqual(reg.encode(state), saved)

    def test_private_inventory_versions_do_not_mix(self):
        old, new = private_v2(), private_candidate()
        self.assertEqual(reg.validate_private_release(old), reg.digest(old))
        self.assertEqual(set(new['files']) - set(old['files']), set(reg.staging.SCENE_MODULES))
        with self.assertRaises(ValueError):
            reg.validate(dict(old, version=new['version']))
        with self.assertRaises(ValueError):
            reg.validate(dict(new, version=2))
        # A complete older release is still promotable, but cannot stand in for a new build.
        state = reg.register(reg.promote(reg.initial(), new), old)
        with (patch.object(reg, 'read', return_value=('tip', state)),
              patch.object(reg, 'publish') as publish):
            verified = dict(base='tip', release=old)
            with self.assertRaises(ValueError):
                cli.publish(verified, 'candidate', HEAD)
            publish.assert_not_called()
            self.assertEqual(cli.publish(verified, reg.digest(old), HEAD), reg.digest(old))
            self.assertEqual(publish.call_args.args[1]['default'], reg.digest(old))

    @requires_bundle_io
    def test_private_jobs_remain_pinned_across_inventory_upgrade_and_rollback(self):
        old, new = private_v2(), private_candidate()
        state = reg.promote(reg.initial(), old)
        with tempfile.TemporaryDirectory() as temporary:
            bundle = private_bundle(Path(temporary).resolve())
            state, _, _ = reg.bind_private(state, '801', 'default', *bundle)
            state = reg.register(state, new)
            self.assertEqual(reg.resolve_private(state, 'default'), old)
            self.assertEqual(reg.resolve_private(state, reg.digest(new)), new)
            state = reg.promote(state, new)
            state, _, _ = reg.bind_private(state, '802', 'default', *bundle)
            for run, previous, release, default in [
                    ('803', '801', old, new), ('804', '802', new, old)]:
                state = reg.promote(state, default)
                state, config, _ = reg.bind_private(
                    state, run, 'resume:' + previous, *bundle, expected_root=previous)
                self.assertEqual(config['release'], release)
                self.assertEqual(state['pins'][run], state['pins'][previous])
                self.assertEqual(reg.resolve_private(state, 'default'), default)

    def test_versioned_release_requires_exact_capability_and_files(self):
        release = private_candidate()
        self.assertEqual(release["version"], 3)
        self.assertEqual(release["capabilities"], ["private_jobs", "clip-b32-v1"])
        self.assertEqual(reg.validate_private_release(release), reg.digest(release))
        self.assertEqual(set(release["files"]) - reg.FILES,
                         {"render_inputs.py", "render_settings.py", "render_validation.py",
                          "interpolate_frames.py", "modulate_video.py", *reg.staging.SCENE_MODULES})
        for legacy in (reg.BASELINE, candidate()):
            self.assertEqual(reg.validate(legacy), reg.digest(legacy))
            with self.assertRaises(ValueError):
                reg.validate_private_release(legacy)
            with self.assertRaises(ValueError):
                reg.validate(dict(legacy, version=2, capabilities=["private_jobs"]))
        for version in (None, True, 1, 2, 3.0, "3", 4):
            with self.subTest(version=version), self.assertRaises(ValueError):
                reg.validate(dict(release, version=version))
        for capabilities in (None, [], True, "private_jobs", ["unknown"],
                             ["private_jobs", "private_jobs"], ["private_jobs", "unknown"]):
            with self.subTest(capabilities=capabilities), self.assertRaises(ValueError):
                reg.validate(dict(release, capabilities=capabilities))
        for omitted in (("version",), ("capabilities",), ("version", "capabilities"), ("redux",)):
            with self.subTest(omitted=omitted), self.assertRaises(ValueError):
                reg.validate({k: v for k, v in release.items() if k not in omitted})
        for name in release["files"]:
            files = dict(release["files"])
            del files[name]
            with self.subTest(missing=name), self.assertRaises(ValueError):
                reg.validate(dict(release, files=files, context=reg.digest(files)))
        for name, value in (("extra.py", "0" * 64), ("render_inputs.py", "z" * 64),
                            ("render_settings.py", None), ("render_validation.py", "1" * 63),
                            (job.BOARD, "0" * 64), (job.REDUX_BOARD, "0" * 64),
                            ("flux-fp16-image-to-image.json", "0" * 64)):
            files = {**release["files"], name: value}
            with self.subTest(name=name), self.assertRaises(ValueError):
                reg.validate(dict(release, files=files, context=reg.digest(files)))
        changed = {**release["files"], "render_inputs.py": "0" * 64}
        with self.assertRaises(ValueError):
            reg.validate(dict(release, files=changed))
        with self.assertRaises(ValueError):
            reg.validate(dict(release, context="0" * 64))

    def test_candidate_checks_staged_bytes_before_and_after_build(self):
        def read(command, ref):
            if command == "rev-parse":
                self.assertEqual(ref, "HEAD")
                return HEAD.encode()
            self.assertEqual(command, "show")
            revision, name = ref.split(":", 1)
            self.assertEqual(revision, HEAD)
            data = (cli.ROOT / name).read_bytes()
            return data.replace(b"\r\n", b"\n") if name.endswith(".json") else data

        with (tempfile.TemporaryDirectory() as tmp, patch.object(reg.staging, "git", read),
              patch.object(reg, "read", return_value=("tip", reg.initial())),
              patch.object(cli.build, "build", return_value="im-test") as build):
            temp = Path(tmp)
            prepared = cli.prepare(temp, HEAD, "candidate")
            root = temp / "proof-context"
            release = cli.candidate({}, temp, HEAD, prepared)
            build.assert_called_once_with(root, {"CONTEXT_SHA256": prepared["context"]})
            self.assertEqual(release["files"], cli.build.file_hashes(root))
            self.assertEqual(reg.validate_private_release(release), reg.digest(release))
            build.reset_mock()
            with self.assertRaises(ValueError):
                cli.candidate({}, temp, HEAD, dict(prepared, context="0" * 64))
            extra = root / "extra.py"
            extra.write_bytes(b"extra")
            with self.assertRaises(ValueError):
                cli.candidate({}, temp, HEAD, prepared)
            extra.unlink()
            module = root / "render_inputs.py"
            original = module.read_bytes()
            module.unlink()
            with self.assertRaises(ValueError):
                cli.candidate({}, temp, HEAD, prepared)
            module.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                cli.candidate({}, temp, HEAD, prepared)
            build.assert_not_called()
            module.write_bytes(original)

            def mutate(context, env):
                self.assertEqual(context, root)
                self.assertEqual(env["CONTEXT_SHA256"], prepared["context"])
                module.write_bytes(b"changed during build")
                return "im-test"

            build.side_effect = mutate
            with self.assertRaises(ValueError):
                cli.candidate({}, temp, HEAD, prepared)

    def test_new_candidate_cannot_publish_legacy_contract(self):
        with (patch.object(reg, "read", return_value=("tip", reg.initial())),
              patch.object(reg, "publish") as write):
            for target in cli.BUILD_TARGETS:
                with self.subTest(target=target), self.assertRaises(ValueError):
                    cli.publish(dict(base="tip", release=candidate()), target, HEAD)
            write.assert_not_called()
            release = private_candidate()
            key = cli.publish(dict(base="tip", release=release), "candidate", HEAD)
            self.assertEqual(key, reg.digest(release))
            self.assertEqual(write.call_args.args[1]["default"], OLD)

    def test_historical_identity_and_packaged_dispatch_matrix(self):
        baseline = json.loads((cli.ROOT / "deploy/proof/baseline.json").read_bytes())
        current = candidate()

        def identity(record):
            return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()

        def without(record, *removed):
            files = {k: v for k, v in record["files"].items() if k not in removed}
            return dict(record, files=files, context=identity(files))

        pre_resolution = without(current, "storyboard_resolution.py")
        pre_redux = without(pre_resolution, *reg.staging.REDUX_ASSETS)
        del pre_redux["redux"]
        for legacy in (pre_redux, pre_resolution, current):
            self.assertIn("precision_feedback.py", legacy["files"])
            with self.assertRaisesRegex(ValueError, "legacy engine inventory"):
                reg.validate(without(legacy, "precision_feedback.py"))

        versioned = private_candidate()
        for release in (baseline, pre_redux, pre_resolution, current, versioned):
            original = json.loads(json.dumps(release))
            key = identity(original)
            with self.subTest(image=release["image"], key=key):
                state = reg.promote(reg.initial(), release)
                self.assertEqual(state["default"], key)
                self.assertEqual(reg.resolve(state, key), original)
                for selector in (key, "default"):
                    if release is versioned:
                        self.assertEqual(reg.resolve_private(state, selector), original)
                    else:
                        with self.assertRaisesRegex(ValueError, "private job capability"):
                            reg.resolve_private(state, selector)
                expected = dict(root="71", release=key, storyboard=baseline["files"][job.BOARD],
                                inventory=baseline["inventory"])
                if "redux" in original:
                    expected["redux_inventory"] = original["redux"]["inventory"]
                state, fresh = reg.bind(state, "71", "default")
                self.assertEqual(fresh, dict(release=original, pin=expected, resume=None))
                state, paused = reg.bind(state, "72", "pause:" + key)
                self.assertEqual(paused["pin"], dict(expected, root="72"))
                with job.selected(paused):
                    self.assertTrue(job.pausing())
                    self.assertEqual(job.storyboard(), job.BOARD)
                with self.assertRaises(ValueError):
                    reg.bind(state, "73", "redux:default")
                if "redux" in original:
                    state, creative = reg.bind(state, "73", "redux:" + key)
                    self.assertEqual(creative["pin"], dict(expected, root="73", storyboard=job.REDUX_DIGEST))
                    with job.selected(creative):
                        self.assertEqual(job.storyboard(), job.REDUX_BOARD)
                    for verb in ("resume", "retry"):
                        with self.assertRaises(ValueError):
                            reg.bind(state, "74", verb + ":73")
                else:
                    with self.assertRaises(ValueError):
                        reg.bind(state, "73", "redux:" + key)
                state = reg.promote(state, baseline if release is versioned else versioned)
                state, resumed = reg.bind(state, "75", "resume:72")
                state, retried = reg.bind(state, "76", "retry:75")
                for config, source in ((resumed, "72"), (retried, None)):
                    self.assertEqual(config, dict(release=original, pin=dict(expected, root="72"),
                                                  resume=source))
                    with job.selected(config):
                        self.assertFalse(job.pausing())
                        self.assertEqual(job.IMAGE, original["image"])
                state = reg.promote(state, release)
                self.assertEqual(reg.resolve(state, "default"), original)
                self.assertEqual(state["pins"]["71"], expected)
                self.assertEqual(release, original)

    def test_private_resolution_checks_registered_identity(self):
        release = private_candidate()
        state = reg.promote(reg.initial(), release)
        state["releases"][state["default"]] = dict(release, image="im-replaced")
        with self.assertRaisesRegex(ValueError, "changed release"):
            reg.resolve_private(state, "default")

    def test_packaged_continuation_requires_existing_packaged_root(self):
        state, _ = reg.bind(reg.initial(), "81", "default")
        state, _ = reg.bind(state, "82", "resume:81")
        del state["pins"]["81"]
        for target in ("resume:81", "retry:82"):
            with self.assertRaises(ValueError):
                reg.bind(state, "83", target)
        state["pins"]["82"] = dict(root="82", release=OLD)
        with self.assertRaises(ValueError):
            reg.bind(state, "83", "resume:82")

    def test_packaged_render_rejects_unapproved_selectors_before_compute(self):
        state, fresh = reg.bind(reg.initial(), "91", "default")
        _, resumed = reg.bind(state, "92", "resume:91")
        for target, config in (("private:" + OLD, fresh), ("0" * 64, fresh),
                               ("resume:90", resumed), ("retry:91", resumed),
                               ("default", resumed), ("retry:90", fresh)):
            run = "91" if config is fresh else "92"
            env = dict(GITHUB_EVENT_PATH="event.json", RUNNER_TEMP=".", SELECTION=json.dumps(config))
            with self.subTest(target=target), patch.object(Path, "read_bytes", return_value=b'{"inputs":{}}'), \
                    patch.object(cli, "authorize", return_value=(HEAD, run, target)), \
                    patch.dict(sys.modules, modal=MagicMock()), patch.object(cli.client, "run") as compute:
                with self.assertRaises(ValueError):
                    cli.main("render", env)
                compute.assert_not_called()

    def test_releases_before_and_after_resolution_module_coexist(self):
        current = candidate()
        files = dict(current["files"])
        del files["storyboard_resolution.py"]
        old = dict(current, files=files, context=reg.digest(files), image="im-original")
        state = reg.register(reg.promote(reg.initial(), old), current)
        self.assertEqual(reg.resolve(state, "default"), old)
        self.assertEqual(reg.resolve(state, reg.digest(current)), current)
        self.assertEqual(reg.resolve(state, OLD), reg.BASELINE)
        for path in ("chain_flux.py", "redux_reference.py"):
            broken = {k:v for k,v in files.items() if k != path}
            with self.assertRaises(ValueError):
                reg.validate(dict(old, files=broken, context=reg.digest(broken)))

    def test_redux_requires_explicit_compatible_release_and_fresh_run(self):
        state = reg.register(reg.initial(), candidate())
        key = reg.validate(candidate())
        for target in ("redux:default", "redux:" + OLD, "redux:"):
            with self.assertRaises(ValueError):
                reg.bind(state, "51", target)
        updated, selection = reg.bind(state, "51", "redux:" + key)
        self.assertEqual(updated["default"], OLD)
        self.assertEqual(updated["pins"]["51"]["storyboard"], job.REDUX_DIGEST)
        with job.selected(selection):
            self.assertEqual(job.storyboard(), job.REDUX_BOARD)
        self.assertEqual(job.storyboard(), job.BOARD)
        for target in ("resume:51", "retry:51"):
            with self.assertRaises(ValueError):
                reg.bind(updated, "52", target)
        for extra in (dict(pause=True), dict(resume="51")):
            with self.assertRaises(ValueError), job.selected(dict(selection, **extra)):
                self.fail("Incompatible mode accepted")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg")
    def test_redux_observes_actual_uploads_prompts_and_corrected_frames(self):
        import io
        import urllib.request
        from PIL import Image
        import precision_feedback
        from tools.verify_proof_video import decode

        requests = []
        def send(request, timeout):
            path = request.selector
            requests.append(path)
            if path == "/upload/image":
                response = {"name": f"input-{len(requests)}.png"}
            elif path == "/prompt":
                response = {"prompt_id": "test"}
            elif path == "/history/test":
                response = {"test": {"outputs": {"9": {"images": [{"filename": "result.png"}]}}}}
            else:
                self.assertTrue(path.startswith("/view?filename=result.png"))
                data = io.BytesIO()
                Image.new("RGB", (1024, 576), (50, 90, 180)).save(data, "PNG")
                return io.BytesIO(data.getvalue())
            return io.BytesIO(json.dumps(response).encode())

        release = candidate()
        state = reg.register(reg.initial(), release)
        _, selection = reg.bind(state, "71", "redux:" + reg.digest(release))
        with tempfile.TemporaryDirectory() as tmp, redux_workspace(tmp), job.selected(selection):
            out = Path(tmp).resolve() / "proof"
            args = ["-c", "--storyboard", job.storyboard(), "--output", str(out)]
            with (patch.object(sys, "argv", args), patch.object(urllib.request, "urlopen", send),
                  patch.object(precision_feedback, "stabilize", precision_feedback.stabilize)):
                exec(job.REDUX_ENGINE, {})
            self.assertEqual(requests.count("/prompt"), 4)
            self.assertEqual(requests.count("/upload/image"), 6)
            video = job.collect_preview(out)
            decode(out / "preview.mp4")
            report = job.verify_redux(json.loads((out / "redux.json").read_bytes()), job.INPUTS)
            self.assertEqual(report["frames"], [hashlib.sha256(p.read_bytes()).hexdigest()
                                               for p in sorted(out.glob("frame_*.png"))])
            self.assertTrue(all(r["after"] < r["before"] for r in report["luminance"]))
            self.assertEqual(json.loads(job.manifest("71", HEAD, video))["mode"], "gpu-redux")
            volume = MagicMock()
            files = {"storyboard.json": Path(job.REDUX_BOARD).read_bytes(), "preview.mp4": video,
                     "manifest.json": job.manifest("71", HEAD, video)}
            volume.read_file.side_effect = lambda name: [files[name.split("/")[-1]]]
            self.assertEqual(cli.client.retrieve(volume, "71", HEAD), video)
            files["storyboard.json"] = b"wrong"
            with self.assertRaises(ValueError):
                cli.client.retrieve(volume, "71", HEAD)
            rows = report["luminance"]
            for change in (dict(prompts=list(reversed(report["prompts"]))), dict(luminance=rows[:3]),
                           dict(luminance=[dict(r, changed=0) for r in rows]),
                           dict(luminance=[dict(r, strength=0) for r in rows])):
                with self.assertRaises(job.Failure):
                    job.verify_redux(dict(report, **change), job.INPUTS)

    def test_switch_rollback_and_handoffs(self):
        state, first = reg.bind(reg.initial(), "11", "default")
        release = candidate()
        state = reg.promote(state, release)
        state, new = reg.bind(state, "12", "default")
        state, explicit = reg.bind(state, "13", OLD)
        state, resume = reg.bind(state, "14", "resume:11")
        state, retry = reg.bind(state, "15", "retry:14")
        self.assertEqual(resume["resume"], "11")
        self.assertIsNone(retry["resume"])
        self.assertEqual(first["pin"], resume["pin"])
        self.assertEqual(first["pin"], retry["pin"])
        self.assertEqual(first["release"], explicit["release"])
        self.assertEqual(new["release"], release)
        state = reg.promote(state, reg.BASELINE)
        self.assertEqual(reg.resolve(state, "default"), first["release"])
        self.assertEqual(reg.bind(state, "16", "retry:12")[1]["release"], release)
        with self.assertRaises(ValueError):
            reg.bind(state, "11", "default")

    def test_pause_is_explicit_and_does_not_propagate(self):
        for target in ("pause:default", "pause:", "pause:resume:1", "pause:" + "0"*64):
            with self.assertRaises(ValueError):
                reg.bind(reg.initial(), "1", target)
        state, first = reg.bind(reg.promote(reg.initial(), candidate()), "1", "pause:" + OLD)
        with job.selected(first):
            self.assertTrue(job.pausing())
            self.assertEqual(job.IMAGE, reg.BASELINE["image"])
        for verb in ("retry", "resume"):
            _, next_step = reg.bind(state, "2", verb + ":1")
            with job.selected(next_step):
                self.assertFalse(job.pausing())
                self.assertEqual(next_step["pin"], first["pin"])
        with self.assertRaises(ValueError), job.selected(dict(first, resume="1")):
            self.fail("Cannot pause a continuation")

    def test_reject_mixed_or_missing_inputs(self):
        state, binding = reg.bind(reg.initial(), "1", "default")
        with self.assertRaises(ValueError):
            reg.resolve(state, "0"*64)
        state["pins"]["1"]["storyboard"] = "0"*64
        with self.assertRaises(ValueError):
            reg.bind(state, "2", "resume:1")
        for change in (dict(context="0"*64), dict(inventory="0"*64), dict(models="other"),
                       dict(image="im-invalid/path"), dict(files=reg.BASELINE["files"],
                       context=reg.BASELINE["context"])):
            with self.assertRaises(ValueError):
                reg.validate(dict(candidate(), **change))
        with self.assertRaises(ValueError), job.selected(binding):
            self.fail("Invalid binding reached worker")

    def test_failed_rehearsal_cannot_emit_candidate(self):
        prepared = dict(base="empty", release=candidate())
        with (patch.object(cli.client, "run", side_effect=job.Failure(45)),
              patch.object(cli, "authorize", return_value=(HEAD, "1", "baseline")),
              patch.object(cli, "emit") as emit, patch.dict("sys.modules", modal=MagicMock()),
              patch.object(Path, "read_bytes", return_value=b'{"inputs": {}}'),
              self.assertRaises(job.Failure)):
            cli.main("rehearse", dict(GITHUB_EVENT_PATH="event", RUNNER_TEMP="tmp",
                                      PREPARED=json.dumps(prepared)))
        emit.assert_not_called()
        self.assertIsNone(job.SELECTION)
        self.assertEqual(job.IMAGE, reg.BASELINE["image"])

    def test_rehearsal_checks_exact_candidate(self):
        sdk, models, redux, outputs = MagicMock(), MagicMock(), MagicMock(), MagicMock()
        sdk.Volume.from_name.side_effect = [models, redux, outputs]
        redux.read_file.return_value = [reg.encode(json.loads((cli.ROOT / "deploy/models/redux-model-sources.json").read_bytes()))]
        sdk.Sandbox.create.return_value.returncode = 0
        models.read_file.return_value = [reg.encode(json.loads(
            (cli.ROOT / "deploy/models/model-sources.json").read_bytes()))]
        release = candidate()
        config = dict(release=release, pin=reg.binding(release, "2"), resume=None)
        with job.selected(config):
            outputs.read_file.return_value = [job.evidence("2", HEAD)]
        self.assertEqual(cli.rehearse(sdk, release, HEAD, "2"), release)
        sdk.Image.from_id.assert_called_once_with("im-candidate")
        call = sdk.Sandbox.create.call_args
        self.assertIsNone(call.kwargs["gpu"])
        self.assertEqual(call.kwargs["timeout"], 360)
        self.assertTrue(call.kwargs["block_network"])
        self.assertEqual(json.loads(call.args[-1]), config)
        self.assertEqual(call.args[-4:-1], ("rehearse", "2", HEAD))
        models.with_mount_options.assert_called_once_with(read_only=True)
        redux.with_mount_options.assert_called_once_with(read_only=True)
        self.assertEqual(call.kwargs["volumes"], {
            "/work/models": models.with_mount_options.return_value,
            "/work/redux": redux.with_mount_options.return_value, "/results": outputs})
        self.assertEqual(config["pin"]["redux_inventory"], job.REDUX["inventory"])
        self.assertIsNone(job.SELECTION)

    def test_baseline_keeps_one_inventory_and_original_identity(self):
        sdk, base, outputs = MagicMock(), MagicMock(), MagicMock()
        sdk.Volume.from_name.side_effect = [base, outputs]
        sdk.Sandbox.create.return_value.returncode = 0
        base.read_file.return_value = [reg.encode(json.loads(
            (cli.ROOT / "deploy/models/model-sources.json").read_bytes()))]
        state, config = reg.bind(reg.initial(), "123", "default")
        self.assertEqual(state["default"], "52786646175ad7cf19cb7754d67e8ebc51e5a7955cb7e537ae2372f52e087e23")
        with job.selected(config):
            self.assertFalse(job.has_redux())
            outputs.read_file.return_value = [job.evidence("123", HEAD)]
        cli.rehearse(sdk, reg.BASELINE, HEAD, "123")
        self.assertEqual(set(sdk.Sandbox.create.call_args.kwargs["volumes"]), {"/results", "/work/models"})

    def test_changed_redux_receipt_stops_before_compute(self):
        sdk, base, redux = MagicMock(), MagicMock(), MagicMock()
        sdk.Volume.from_name.side_effect = [base, redux]
        base.read_file.return_value = [reg.encode(json.loads(
            (cli.ROOT / "deploy/models/model-sources.json").read_bytes()))]
        redux.read_file.return_value = [b"changed"]
        with self.assertRaises(ValueError):
            cli.rehearse(sdk, candidate(), HEAD, "22")
        sdk.Sandbox.create.assert_not_called()
        self.assertFalse(sdk.Volume.from_name.call_args.kwargs["create_if_missing"])
        self.assertIsNone(job.SELECTION)

    def test_redux_mount_identity_and_binding(self):
        from tools import provision_models
        release = candidate()
        self.assertEqual(job.REDUX["models"], provision_models.REDUX_VOLUME)
        self.assertEqual(job.REDUX["inventory"], provision_models.worker.REDUX_MANIFEST)
        for change in (dict(inventory="b"*64), dict(models=job.MODELS)):
            with self.assertRaises(ValueError):
                reg.validate(dict(release, redux=dict(job.REDUX, **change)))
        with self.assertRaises(ValueError):
            reg.validate({k: v for k, v in release.items() if k != "redux"})
        state, config = reg.bind(reg.promote(reg.initial(), release), "21", "default")
        state = reg.promote(state, reg.BASELINE)
        self.assertEqual(reg.bind(state, "22", "resume:21")[1]["pin"], config["pin"])
        config["pin"]["redux_inventory"] = "0"*64
        with self.assertRaises(ValueError), job.selected(config):
            self.fail("Wrong inventory accepted")

    def test_redux_discovery_requires_actual_loader_options(self):
        release = candidate()
        config = dict(release=release, pin=reg.binding(release, "1"), resume=None)
        with tempfile.TemporaryDirectory() as tmp, job.selected(config):
            # Discovery runs from the unpacked engine, whose paths differ from the checkout.
            with zipfile.ZipFile(io.BytesIO(cloud_render.package())) as engine:
                engine.extractall(tmp)
            graph = job.discovery_graph(Path(tmp))
            receipt = json.loads(job.evidence("1", HEAD))
        self.assertEqual(receipt["redux"]["inventory"], job.REDUX["inventory"])
        self.assertEqual(len(graph), 15)
        info = {node["class_type"]: {"input": {"required": {
            key: [[value], {}] for key, value in node["inputs"].items()}}} for node in graph.values()}
        job.check_nodes(graph, info)
        for kind, key in (("CLIPVisionLoader", "clip_name"), ("StyleModelLoader", "style_model_name")):
            with patch.dict(info[kind]["input"]["required"], {key: [[], {}]}), self.assertRaises(job.Failure):
                job.check_nodes(graph, info)
        del info["StyleModelApply"]["input"]["required"]["strength"]
        with self.assertRaises(job.Failure):
            job.check_nodes(graph, info)

    def test_candidate_dispatch_requires_registered_default(self):
        with patch.object(reg, "read", side_effect=ValueError("missing")) as read, self.assertRaises(ValueError):
            cli.prepare(Path("unused"), HEAD, "candidate")
        read.assert_called_once_with(bootstrap=False)
        with patch.object(reg, "read", return_value=("empty", reg.initial())), patch.object(
                reg, "publish") as write, self.assertRaises(ValueError):
            cli.publish(dict(base="empty", release=private_candidate()), "candidate", HEAD)
        write.assert_not_called()
        text = (cli.ROOT / ".github/workflows/deploy-engine.yml").read_text()
        self.assertIn("default: candidate", text)
        self.assertEqual(text.count("if: inputs.target == 'build' || inputs.target == 'candidate'"), 1)

    def test_real_git_concurrent_publish_and_stale_candidate(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            reg.git("init", "-q", "--bare", "origin.git")
            reg.git("init", "-q", "local")
            with contextlib.chdir("local"):
                reg.git("remote", "add", "origin", "../origin.git")
                with self.assertRaises(ValueError):
                    reg.read()
                base, state = reg.read(bootstrap=True)
                reg.publish(base, state, "Initial")
                base, state = reg.read()
                other, _ = reg.bind(state, "7", "default")
                reg.publish(base, other, "Concurrent render")
                stale = dict(base=base, release=private_candidate())
                with self.assertRaises(ValueError):
                    cli.publish(stale, "build", HEAD)
                with self.assertRaises(subprocess.CalledProcessError):
                    reg.publish(base, reg.promote(state, candidate()), "Competing publish")
                tip, current = reg.read()
                self.assertEqual(current, other)
                self.assertEqual(reg.git("ls-tree", "--name-only", tip), "registry.json")
                registered = cli.publish(dict(stale, base=tip), "candidate", HEAD)
                tip, staged = reg.read()
                self.assertEqual(staged["default"], OLD)
                self.assertEqual(staged["pins"], other["pins"])
                self.assertEqual(reg.resolve(staged, registered), private_candidate())
                self.assertEqual(reg.bind(staged, "8", "default")[1]["release"], reg.BASELINE)
                self.assertEqual(reg.bind(staged, "9", registered)[1]["release"], private_candidate())
                release = cli.publish(dict(stale, base=tip), registered, HEAD)
                self.assertEqual(release, reg.validate(private_candidate()))
                self.assertEqual(reg.read()[1]["pins"], other["pins"])
                self.assertEqual(cli.publish(dict(base=reg.read()[0], release=reg.BASELINE),
                                             OLD, HEAD), OLD)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg")
    def test_interrupted_generation_resumes_with_old_binding_after_promotion(self):
        self.exercise_resume(False)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg")
    def test_controlled_pause_preserves_both_frames_across_promotion(self):
        self.exercise_resume(True)

    def exercise_resume(self, controlled):
        import chain_flux
        from tools.verify_recursive_preview import ROOT, Fixture, inspect_video
        state, original = reg.bind(reg.initial(), "101", "pause:" + OLD if controlled else "default")
        fixture = Fixture(12345)
        board = json.loads((ROOT / "tests/fixtures/recursive-preview.json").read_bytes())
        board["timeline"][0]["seed"] = 12345

        def interrupt(request, timeout):
            if len(fixture.sequence) == 8:
                raise InterruptedError("Pause after two checkpoints")
            return fixture(request, timeout)

        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(ROOT):
            root = Path(tmp).resolve()
            source, saved, resumed = root / "source", root / "saved", root / "resumed"
            path = root / "board.json"
            path.write_text(json.dumps(board), encoding="utf8")
            args = ["chain_flux.py", "--storyboard", str(path), "--image",
                    str(ROOT / "samples/starters/seed1.png"), "--output"]
            with (patch("urllib.request.urlopen", interrupt), patch.object(sys, "argv", args + [str(source)]),
                  self.assertRaises(SystemExit if controlled else InterruptedError) as stopped):
                if controlled:
                    with patch.object(chain_flux.Checkpoint, "write_frame", chain_flux.Checkpoint.write_frame):
                        exec(job.PAUSE_ENGINE, {})
                else:
                    chain_flux.main()
            if controlled:
                self.assertEqual(stopped.exception.code, 0)
            self.assertEqual(len(fixture.sequence), 8)
            self.assertFalse((source / "preview.mp4").exists())
            job.checkpoint_copy(source, saved, original["pin"], restore=False)

            def verify(folder, count):
                volume = MagicMock()
                volume.read_file.side_effect = lambda name: [(folder / name.split("/", 2)[2]).read_bytes()]
                return cli.client.verify_checkpoint(volume, "101", original["pin"], count)

            prior = verify(saved, 2)
            with self.assertRaises(ValueError):
                verify(saved, 4)
            state = reg.promote(state, candidate())
            state, next_step = reg.bind(state, "102", "resume:101")
            self.assertEqual(next_step["release"], reg.BASELINE)
            self.assertEqual(next_step["resume"], "101")
            self.assertEqual(next_step["pin"], original["pin"])
            self.assertEqual(state["pins"]["102"], state["pins"]["101"])
            self.assertNotIn("private", next_step["pin"])
            self.assertNotIn("checkpoint", next_step)
            job.checkpoint_copy(saved, resumed, next_step["pin"], restore=True)
            with patch("urllib.request.urlopen", fixture), patch.object(sys, "argv", args + [str(resumed), "--resume"]):
                chain_flux.main()
            self.assertEqual(len(fixture.sequence), 16)
            inspect_video(resumed / "preview.mp4")
            final = root / "final"
            job.checkpoint_copy(resumed, final, next_step["pin"], restore=False)
            self.assertEqual(verify(final, 4)[:2], prior)
            (saved / "frame_000001.png").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify(saved, 2)

    def test_checkpoint_copy_and_tamper(self):
        pin = reg.binding(reg.BASELINE, "7")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src"
            (src / ".checkpoint").mkdir(parents=True)
            for name in ("checkpoint.json", "workflow.json", "plan.json", "starter.png",
                         "run_config.json", "frame_000000.png", ".checkpoint/000000.json", ".env"):
                (src / name).write_bytes(b"data")
            saved = root / "saved"
            job.checkpoint_copy(src, saved, pin, restore=False)
            job.checkpoint_copy(saved, root / "restored", pin, restore=True)
            self.assertFalse((saved / ".env").exists())
            self.assertEqual((root / "restored/frame_000000.png").read_bytes(), b"data")
            with self.assertRaises(job.Failure):
                job.checkpoint_copy(saved, root / "wrong", reg.binding(candidate(), "7"), restore=True)
            (saved / "frame_000000.png").write_bytes(b"changed")
            with self.assertRaises(job.Failure):
                job.checkpoint_copy(saved, root / "corrupt", pin, restore=True)

    def private_event(self):
        env = dict(GITHUB_ACTOR='bmantoni', GITHUB_TRIGGERING_ACTOR='bmantoni',
                   GITHUB_REPOSITORY=cli.build.REPOSITORY, GITHUB_EVENT_NAME='workflow_dispatch',
                   GITHUB_RUN_ATTEMPT='1', GITHUB_REF='refs/heads/main', GITHUB_SHA=HEAD,
                   GITHUB_RUN_ID='19', GITHUB_EVENT_PATH='event.json', RUNNER_TEMP='.',
                   MODAL_ENVIRONMENT=job.ENVIRONMENT)
        budget = dict(startup_seconds=10, render_seconds=70, total_seconds=90,
                      max_cost_micros=900, rate_micros_per_second=10, checkpoint_seconds=5)
        inputs = dict(reviewed_sha=HEAD, approve_private_render='true', bounds_confirmed='true',
                      target='private:' + 'b' * 32 + ':default', private_budget=json.dumps(budget))
        return env, inputs, budget

    def test_private_authorization_and_dispatch_isolation(self):
        from render_settings import RenderBudget
        env, inputs, budget = self.private_event()
        with (patch.object(subprocess, 'check_output', return_value=HEAD),
              patch.dict(env, MODAL_TOKEN_ID=MagicMock(), MODAL_TOKEN_SECRET=MagicMock()),
              patch.object(reg, 'read') as read, patch.object(reg, 'publish') as publish,
              patch.object(cli.client, 'run') as compute, patch.object(cli, 'private_dispatch') as dispatch):
            for operation in ('bind', 'render'):
                for selector in ('default', 'c' * 64, 'resume:17'):
                    target = 'private:' + 'b' * 32 + ':' + selector
                    event = dict(inputs, target=target)
                    with (self.subTest(operation=operation, selector=selector),
                          patch.object(Path, 'read_bytes', return_value=json.dumps({'inputs': event}).encode())):
                        self.assertEqual(cli.authorize(env, event, operation), (HEAD, '19', target))
                        cli.main(operation, env)
                        dispatch.assert_called_once_with(operation, env, HEAD, '19',
                                                         ('b' * 32, selector, RenderBudget(**budget)))
                        dispatch.reset_mock()
            read.assert_not_called()
            publish.assert_not_called()
            compute.assert_not_called()

    def test_private_dispatch_denials_before_handoff(self):
        env, inputs, budget = self.private_event()
        invalid = [{k: v for k, v in inputs.items() if k != missing} for missing in inputs]
        invalid.extend([dict(inputs, approve_private_render='false'), dict(inputs, bounds_confirmed='false'),
                        dict(inputs, reviewed_sha='d' * 40), dict(inputs, approve_render='true'),
                        dict(inputs, extra='unexpected'), dict(inputs, target=None)])
        packaged = dict(inputs, approve_render='true')
        del packaged['approve_private_render']
        invalid.append(packaged)
        invalid.append({k: v for k, v in packaged.items() if k != 'private_budget'})
        prefix = 'private:' + 'b' * 32 + ':'
        invalid.extend(dict(inputs, target=target) for target in (
            'private:', 'private:../bundle:default', 'private:' + 'a' * 64 + ':default',
            'private:' + 'b' * 31 + ':default', prefix + 'retry:17', prefix + 'resume:0',
            prefix + 'resume:01', prefix + 'resume:17:default', prefix + 'pause:' + OLD,
            prefix + 'default\n', prefix + 'candidate', prefix + 'c' * 63))
        invalid.extend(dict(inputs, private_budget=json.dumps({k: v for k, v in budget.items() if k != missing}))
                       for missing in budget)
        for changes in (dict(total_seconds=901), dict(total_seconds=0), dict(startup_seconds=91),
                        dict(render_seconds=91), dict(checkpoint_seconds=90), dict(max_cost_micros=50),
                        dict(rate_micros_per_second=False), dict(render_seconds=1.5), dict(extra=1)):
            invalid.append(dict(inputs, private_budget=json.dumps(dict(budget, **changes))))
        invalid.extend(dict(inputs, private_budget=raw) for raw in (
            None, '', '[]', 'null', '{', budget, ' ' * 513,
            '{"total_seconds":1,' + inputs['private_budget'][1:]))
        with (patch.object(subprocess, 'check_output', return_value=HEAD),
              patch.dict(env, MODAL_TOKEN_ID=MagicMock(), MODAL_TOKEN_SECRET=MagicMock()),
              patch.object(cli, 'private_dispatch') as dispatch, patch.object(reg, 'read') as read,
              patch.object(cli.client, 'run') as compute):
            for operation in ('bind', 'render'):
                for index, event in enumerate(invalid):
                    with (self.subTest(operation=operation, case=index),
                          patch.object(Path, 'read_bytes', return_value=json.dumps({'inputs': event}).encode()),
                          self.assertRaises(ValueError)):
                        cli.main(operation, env)
                for key in ('GITHUB_ACTOR', 'GITHUB_TRIGGERING_ACTOR', 'GITHUB_REPOSITORY',
                            'GITHUB_EVENT_NAME', 'GITHUB_RUN_ATTEMPT', 'GITHUB_REF', 'GITHUB_SHA'):
                    with patch.dict(env, {key: '2'}), self.assertRaises(ValueError):
                        cli.authorize(env, inputs, operation)
            for key in ('MODAL_ENVIRONMENT', 'MODAL_TOKEN_ID', 'MODAL_TOKEN_SECRET'):
                with patch.dict(env, {key: ''}), self.assertRaises(ValueError):
                    cli.authorize(env, inputs, 'render')
            with self.assertRaises(ValueError):
                cli.authorize(env, inputs, 'prepare')
            dispatch.assert_not_called()
            read.assert_not_called()
            compute.assert_not_called()

    def test_private_handoff_fails_closed_until_connected(self):
        env, inputs, _ = self.private_event()
        with (patch.object(subprocess, 'check_output', return_value=HEAD),
              patch.object(Path, 'read_bytes', return_value=json.dumps({'inputs': inputs}).encode()),
              patch.object(reg, 'publish') as publish, patch.object(cli.client, 'run') as compute,
              self.assertRaisesRegex(ValueError, 'handoff unavailable')):
            cli.main('bind', env)
        publish.assert_not_called()
        compute.assert_not_called()

    def test_packaged_approval_remains_separate(self):
        env, _, _ = self.private_event()
        with (patch.object(subprocess, 'check_output', return_value=HEAD),
              patch.dict(env, MODAL_TOKEN_ID=MagicMock(), MODAL_TOKEN_SECRET=MagicMock())):
            for operation in ('bind', 'render'):
                for target in ('default', OLD, 'redux:' + OLD, 'pause:' + OLD, 'resume:17', 'retry:17'):
                    inputs = dict(reviewed_sha=HEAD, approve_render='true', bounds_confirmed='true', target=target)
                    self.assertEqual(cli.authorize(env, inputs, operation), (HEAD, '19', target))
                    with self.assertRaises(ValueError):
                        cli.authorize(env, dict(inputs, approve_private_render='true'), operation)

    def test_owner_approval_and_attempt(self):
        env = dict(GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                   GITHUB_REPOSITORY=cli.build.REPOSITORY, GITHUB_EVENT_NAME="workflow_dispatch",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_REF="refs/heads/main", GITHUB_SHA=HEAD,
                   GITHUB_RUN_ID="19")
        inputs = dict(reviewed_sha=HEAD, approve_deploy="true", bounds_confirmed="true", target="build")
        with patch.object(subprocess, "check_output", return_value=HEAD):
            cli.authorize(env, inputs, "prepare")
            for key in env:
                with patch.dict(env, {key: ""}), self.assertRaises(ValueError):
                    cli.authorize(env, inputs, "prepare")
            for key in inputs:
                with patch.dict(inputs, {key: ""}), self.assertRaises(ValueError):
                    cli.authorize(env, inputs, "prepare")
            for operation in ("bind", "render", "build", "rehearse"):
                with self.assertRaises(ValueError):
                    cli.authorize(env, inputs, operation)

    def test_workflow_permissions(self):
        for name in ["deploy-engine", "render-engine"]:
            text = (cli.ROOT / f".github/workflows/{name}.yml").read_text()
            self.assertEqual(text.count("contents: write"), 1)
            self.assertEqual(text.count("github.run_attempt == 1"), 3)
            self.assertEqual(text.count("github.sha == inputs.reviewed_sha"), 3)
            self.assertEqual(text.count("default: false"), 2)
            self.assertIn("group: visualizer-modal", text)
            write_job = text.split("contents: write")[1].split("\n  hybrid:")[0].split("\n  render:")[0]
            self.assertNotIn("secrets.", write_job)
            self.assertEqual(text.count("contents: read"), 2)
            self.assertNotIn("${{ inputs.", text)
