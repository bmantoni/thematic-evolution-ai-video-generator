"""Owner-dispatched release preparation, verification, atomic publication and render binding."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import build_proof as build, engine_registry as registry, private_render as client

job = client.job
BUILD_TARGETS = ("candidate", "build")


def private_request(inputs):
    """Decode explicit owner limits without accepting defaults or duplicate keys."""
    from dataclasses import fields
    from render_settings import RenderBudget

    reference, selector = registry.private_target(inputs.get('target'))
    raw = inputs.get('private_budget')
    if not isinstance(raw, str) or not raw or len(raw) > 512:
        raise ValueError('Missing or invalid private budget')

    def unique_object(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError('Duplicate private budget field')
        return result

    try:
        values = json.loads(raw, object_pairs_hook=unique_object)
        if type(values) is not dict or set(values) != {field.name for field in fields(RenderBudget)}:
            raise ValueError('Incomplete private budget')
        budget = RenderBudget(**values)
        if (budget.total_seconds > 900 or budget.startup_seconds > budget.total_seconds
                or budget.render_seconds > budget.total_seconds):
            raise ValueError('Private budget exceeds dispatch limits')
    except (ValueError, TypeError, RecursionError):
        raise ValueError('Invalid private render budget') from None
    return reference, selector, budget


class PrivateDispatch:
    """Trusted in-process dependencies for the offline owner dispatch.

    snapshots maps opaque references to uploaded manifest digests. checkpoints
    maps (reference, source run) to independently recorded (root, inventory
    SHA-256) pairs. Neither mapping comes from workflow inputs. Keep this
    context and its registry private across bind, render and continuation.
    """

    def __init__(self, storage, state, snapshots, checkpoints, output, worker):
        self.storage = storage
        self.state = state
        self.snapshots = snapshots
        self.checkpoints = checkpoints
        self.output = output
        self.worker = worker
        self.pending = {}

    def dispatch(self, operation, head, run, request):
        from render_settings import RenderBudget

        reference, selector, budget = request
        if type(budget) is not RenderBudget:
            raise ValueError('Explicit private render budget required')
        if operation not in ('bind', 'render'):
            raise ValueError('Invalid private operation')
        try:
            digest = self.snapshots[reference]
            root = inventory = None
            if selector.startswith('resume:'):
                source = selector.partition(':')[2]
                root, inventory = self.checkpoints[reference, source]
            identity = (head, request, digest, root, inventory)
            if operation == 'bind':
                if run in self.pending:
                    raise ValueError('Duplicate private binding')
                pin = client.run_private(
                    self.storage, digest, self.state, run, selector, self.output,
                    self.worker, budget=budget, expected_root=root,
                    checkpoint_sha256=inventory, preflight_only=True, dispatch=True)
                self.pending[run] = (identity, pin)
                return None
            approved, pin = self.pending[run]
            if identity != approved:
                raise ValueError('Changed private request')
        except Exception:
            raise ValueError('Private dispatch preflight failed') from None

        # A fresh default was resolved at bind time. Never silently switch
        # releases between approval and execution, even after promotion.
        selected = pin['release'] if selector == 'default' else selector
        del self.pending[run]
        self.state, result = client.run_private(
            self.storage, digest, self.state, run, selected, self.output,
            self.worker, budget=budget, expected_root=root,
            checkpoint_sha256=inventory, expected_pin=pin, dispatch=True)
        return result


def private_dispatch(operation, env, head, run, request, *, context=None):
    """Keep private selections out of packaged publication and compute."""
    if context is None:
        raise ValueError('Private storage and worker handoff unavailable')
    return context.dispatch(operation, head, run, request)


def authorize(env, inputs, operation):
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    run = env["GITHUB_RUN_ID"]
    job.evidence(run, head)
    expected = dict(GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                    GITHUB_REPOSITORY=build.REPOSITORY, GITHUB_EVENT_NAME="workflow_dispatch",
                    GITHUB_RUN_ATTEMPT="1", GITHUB_REF="refs/heads/main", GITHUB_SHA=head)
    rendering = operation in ('bind', 'render')
    if not isinstance(inputs, dict) or not isinstance(inputs.get('target'), str):
        raise ValueError('Invalid release inputs')
    target = inputs['target']
    private = target.startswith('private:')
    approval = 'approve_render' if rendering else 'approve_deploy'
    required = dict(reviewed_sha=head, bounds_confirmed='true', target=target)
    if private:
        if not rendering:
            raise ValueError('Private target requires render dispatch')
        approval = 'approve_private_render'
        required['private_budget'] = inputs.get('private_budget')
    required[approval] = 'true'
    if (any(env.get(k) != value for k, value in expected.items())
            or inputs != required or not target):
        raise ValueError('Unapproved release operation')
    if private:
        private_request(inputs)
    if operation in ("build", "rehearse", "render"):
        if (env.get("MODAL_ENVIRONMENT") != job.ENVIRONMENT
                or not all(env.get(k, "").strip() for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"))):
            raise ValueError("Invalid Modal environment")
    return head, run, target


def emit(env, key, value):
    with Path(env["GITHUB_OUTPUT"]).open("a", encoding="utf8") as out:
        print(key + "=" + json.dumps(value, sort_keys=True, separators=(",", ":")), file=out)


def prepare(temp, head, target):
    inventory = json.loads((ROOT / "deploy/models/model-sources.json").read_bytes())
    if registry.digest(inventory) != job.RECEIPT:
        raise ValueError("Incompatible model inventory")
    base, state = registry.read(bootstrap=target in ("build", "baseline"))
    if target in BUILD_TARGETS:
        extension = json.loads((ROOT / "deploy/models/redux-model-sources.json").read_bytes())
        if registry.digest(extension) != job.REDUX["inventory"]:
            raise ValueError("Incompatible Redux inventory")
        root = temp / "proof-context"
        if build.staging.stage(root) != head:
            raise ValueError("Unexpected checkout")
        files = build.file_hashes(root)
        context = registry.digest(files)
        # Validate the complete staged contract before handing it to the builder.
        candidate_manifest(head, "im-pending", files, context)
        return dict(base=base, context=context)
    release = registry.BASELINE if target == "baseline" else registry.resolve(state, target)
    return dict(base=base, release=release)


def candidate_manifest(head, image, files, context):
    release = dict(version=registry.RELEASE_VERSION, capabilities=[registry.PRIVATE_CAPABILITY, registry.SCENE_CAPABILITY],
                   engine=head, image=image, files=files, context=context,
                   inventory=job.RECEIPT, models=job.MODELS, redux=job.REDUX)
    registry.validate_private_release(release)
    return release


def candidate(env, temp, head, prepared):
    root = temp / "proof-context"
    context = prepared["context"]
    candidate_manifest(head, "im-pending", build.file_hashes(root), context)
    image = build.build(root, dict(env, CONTEXT_SHA256=context))
    return candidate_manifest(head, image, build.file_hashes(root), context)


def rehearse(modal, release, head, run):
    selection = dict(release=release, pin=registry.binding(release, run), resume=None)
    with job.selected(selection):
        client.run(modal, run, head)
    return release


def publish(verified, target, head):
    base, state = registry.read(bootstrap=verified["base"] == "empty")
    if base != verified["base"]:
        raise ValueError("Registry advanced during verification")
    release = verified["release"]
    if target in BUILD_TARGETS:
        registry.validate_private_release(release)
        if (release["version"] != registry.RELEASE_VERSION or release["engine"] != head
                or registry.SCENE_CAPABILITY not in release["capabilities"]):
            raise ValueError("Candidate version or revision mismatch")
    elif release != (registry.BASELINE if target == "baseline" else registry.resolve(state, target)):
        raise ValueError("Rollback target changed")
    if target == "candidate":
        if base == "empty":
            raise ValueError("A candidate requires an existing default")
        updated = registry.register(state, release)
        key = registry.validate(release)
        registry.publish(base, updated, "Register engine candidate " + key)
        return key
    updated = registry.promote(state, release)
    registry.publish(base, updated, "Promote engine " + updated["default"])
    return updated["default"]


def main(operation, env, *, private_context=None):
    inputs = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_bytes())["inputs"]
    if inputs.get('engine') == 'legacy':
        inputs.pop('engine')
    head, run, target = authorize(env, inputs, operation)
    if operation in ('bind', 'render') and target.startswith('private:'):
        options = {} if private_context is None else {'context': private_context}
        return private_dispatch(operation, env, head, run, private_request(inputs), **options)
    temp = Path(env["RUNNER_TEMP"])
    if operation == "prepare":
        emit(env, "prepared", prepare(temp, head, target))
    elif operation == "build":
        emit(env, "release", candidate(env, temp, head, json.loads(env["PREPARED"])))
    elif operation == "rehearse":
        import modal
        prepared = json.loads(env["PREPARED"])
        release = json.loads(env["BUILT"]) if target in BUILD_TARGETS else prepared["release"]
        if target in BUILD_TARGETS:
            registry.validate_private_release(release)
            if release["engine"] != head or release["context"] != prepared["context"]:
                raise ValueError("Candidate differs from prepared context")
        checked = rehearse(modal, release, head, run)
        emit(env, "verified", dict(base=prepared["base"], release=checked))
    elif operation == "publish":
        verified = json.loads(env["VERIFIED"])
        key = publish(verified, target, head)
        with Path(env["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as out:
            title = "Verified candidate (default unchanged)" if target == "candidate" else "Default engine"
            print(f"### {title}\n\nRelease `{key}`\n\nEngine `{verified['release']['engine']}` "
                  f"in `{verified['release']['image']}`", file=out)
            if "redux" in verified["release"]:
                print(f"\nRead-only base and Redux inventories verified. "
                      f"Redux receipt `{job.REDUX['inventory']}`. CPU graph discovery passed.", file=out)
    elif operation == "bind":
        base, state = registry.read()
        updated, selection = registry.bind(state, run, target)
        registry.publish(base, updated, "Pin render " + run)
        emit(env, "selection", selection)
        print("Pinned release", selection["pin"]["release"])
    elif operation == "render":
        import modal
        selection = json.loads(env["SELECTION"])
        key = registry.validate(selection["release"])
        action, sep, source = target.partition(":")
        if sep and action in ("resume", "retry"):
            job.job_id(source)
            if (selection["resume"] != (source if action == "resume" else None)
                    or selection["pin"]["root"] == run):
                raise ValueError("Continuation approval mismatch")
        elif (target not in ("default", key, "redux:" + key, "pause:" + key)
              or selection["pin"]["root"] != run or selection["resume"] is not None):
            raise ValueError("Packaged render approval mismatch")
        if target.startswith("redux:") or selection["pin"]["storyboard"] != registry.BOARD:
            if (target != "redux:" + key or selection["pin"]["root"] != run
                    or selection["pin"]["storyboard"] != registry.staging.REDUX_ASSETS[job.REDUX_BOARD]):
                raise ValueError("Redux approval mismatch")
        if target.startswith("pause:") or selection.get("pause"):
            if (target != "pause:" + key or selection.get("pause") is not True
                    or selection["pin"]["root"] != run):
                raise ValueError("Pause approval mismatch")
        with job.selected(selection):
            video = client.run(modal, run, head, gpu=True)
            if job.pausing():
                with Path(env["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as out:
                    print(f"### Two checkpoints verified on `{key}`\n\n"
                          f"After approval, select `resume:{run}` to complete the private preview.", file=out)
            else:
                job.write_new(temp, "preview.mp4", video)
    else:
        raise ValueError("Unknown release operation")


if __name__ == "__main__":
    try:
        main(sys.argv[1], os.environ)
    except job.Failure as error:
        sys.exit(job.ERRORS.get(error.args[0], "Sandbox stopped unexpectedly"))
    except Exception as error:
        sys.exit(f"Engine {sys.argv[1]} failed ({type(error).__name__}). Inspect before any new dispatch.")
