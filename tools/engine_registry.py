"""Content-addressed engine releases and immutable render bindings on a data-only branch."""
from dataclasses import asdict
import hashlib
import json
import re
import subprocess
from urllib.request import Request, urlopen
from pathlib import Path

from deploy.proof import render_job as job
from tools import stage_proof_image as staging

BRANCH = "refs/heads/engine-releases"
BASELINE = json.loads((Path(__file__).resolve().parents[1] / "deploy/proof/baseline.json").read_bytes())
# Reconstruct historical layouts forward from the frozen baseline. Never
# infer a deployed image's contents by subtracting files from today's build.
PRE_REDUX_FILES = frozenset(BASELINE["files"]) | {"precision_feedback.py", "redux_reference.py"}
PRE_RESOLUTION_FILES = PRE_REDUX_FILES | frozenset(staging.REDUX_ASSETS)
FILES = PRE_RESOLUTION_FILES | {"storyboard_resolution.py"}
# v1.3.0 uses manifest version 2. Keep that inventory independent of new builds.
V2_FILES = FILES | frozenset(staging.PRIVATE_MODULES)
RELEASE_VERSION = 3
PRIVATE_CAPABILITY = "private_jobs"
SCENE_CAPABILITY = "clip-b32-v1"
PRIVATE_FILES = V2_FILES | frozenset(staging.SCENE_MODULES)
VERSIONED_FILES = {2: V2_FILES, RELEASE_VERSION: PRIVATE_FILES}
BOARD = BASELINE["files"][job.BOARD]


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def validate(release):
    if not isinstance(release, dict) or not isinstance(release.get("files"), dict):
        raise ValueError("Invalid engine release or file inventory")
    files = release["files"]
    names = set(files)
    keys = {"engine", "image", "files", "context", "models", "inventory"}
    versioned = "version" in release or "capabilities" in release
    if versioned:
        keys.update(("version", "capabilities"))
        version = release.get("version")
        capabilities = release.get("capabilities")
        if (type(version) is not int or names != VERSIONED_FILES.get(version)
                or not (capabilities == [PRIVATE_CAPABILITY] or
                        (version == 3 and capabilities == [PRIVATE_CAPABILITY, SCENE_CAPABILITY]))):
            raise ValueError("Incompatible release version, capabilities or private inventory")
    elif release != BASELINE and names not in (PRE_REDUX_FILES, PRE_RESOLUTION_FILES, FILES):
        raise ValueError("Invalid legacy engine inventory")
    if versioned or names in (PRE_RESOLUTION_FILES, FILES):
        keys.add("redux")
        if (release.get("redux") != job.REDUX
                or any(files[k] != v for k, v in staging.REDUX_ASSETS.items())):
            raise ValueError("Incompatible Redux inventory or assets")
    if (set(release) != keys
            or not isinstance(release["engine"], str)
            or not re.fullmatch("[0-9a-f]{40}", release["engine"])
            or not isinstance(release["image"], str)
            or not re.fullmatch("im-[a-zA-Z0-9_-]+", release["image"])
            or release["models"] != job.MODELS or release["inventory"] != job.RECEIPT
            or any(not isinstance(h, str) or not re.fullmatch("[0-9a-f]{64}", h)
                   for h in files.values())
            or release["context"] != digest(files)
            or files[job.BOARD] != staging.BOARD or files["samples/seed1.png"] != staging.STARTER
            or files["flux-fp16-image-to-image.json"] != BASELINE["files"]["flux-fp16-image-to-image.json"]):
        raise ValueError("Invalid or incompatible engine release")
    return digest(release)


def validate_private_release(release):
    """Require the complete versioned contract before accepting a private job."""
    key = validate(release)
    if PRIVATE_CAPABILITY not in release.get("capabilities", []):
        raise ValueError("Release lacks private job capability")
    return key


def resolve(state, selector):
    key = state["default"] if selector == "default" else selector
    release = state["releases"].get(key)
    if release is None or validate(release) != key:
        raise ValueError("Missing or changed release")
    return release


def resolve_private(state, selector):
    """Resolve a private job's engine without upgrading historical records."""
    release = resolve(state, selector)
    validate_private_release(release)
    return release


def register(state, release):
    key = validate(release)
    return dict(state, releases={**state["releases"], key: release})


def promote(state, release):
    return dict(register(state, release), default=digest(release))


def initial():
    return promote(dict(releases={}, pins={}), BASELINE)


def private_target(target):
    """Parse an opaque job reference and a fresh or resume selector."""
    if not isinstance(target, str):
        raise ValueError('Invalid render target')
    match = re.fullmatch(
        r'private:([0-9a-f]{32}):(default|[0-9a-f]{64}|resume:[1-9][0-9]{0,19})',
        target)
    if match is None:
        raise ValueError('Invalid private render target')
    reference, selector = match.groups()
    if selector.startswith('resume:'):
        job.job_id(selector.partition(':')[2])
    return reference, selector


def bind(state, run, selection):
    job.job_id(run)
    if run in state["pins"]:
        raise ValueError("Run already bound")
    action, sep, source = selection.partition(":")
    if sep and action in ("pause", "redux"):
        release = resolve(state, source)
        if source != validate(release):
            raise ValueError("Expected an explicit release ID")
        root = run
    elif sep:
        if action not in ("resume", "retry"):
            raise ValueError("Unknown continuation")
        job.job_id(source)
        previous = state["pins"].get(source)
        if not isinstance(previous, dict) or previous.get("storyboard") != BOARD:
            raise ValueError("Expected a prior packaged render binding")
        release = resolve(state, previous.get("release"))
        root = previous.get("root")
        if (not isinstance(root, str) or previous != binding(release, root)
                or state["pins"].get(root) != previous):
            raise ValueError("Inconsistent prior binding")
    else:
        release = resolve(state, selection)
        root = run
    pin = binding(release, root)
    if action == "redux" and sep:
        if "redux" not in release:
            raise ValueError("Release lacks Redux inputs")
        pin["storyboard"] = release["files"][job.REDUX_BOARD]
    updated = dict(state, pins={**state["pins"], run: pin})
    config = dict(release=release, pin=pin, resume=source if action == "resume" and sep else None)
    if action == "pause":
        config["pause"] = True
    return updated, config


def _private_binding(release, root, inputs, limits):
    """Project a verified snapshot onto the public registry schema.

    The manifest commits to roles and names. Keep duplicate payload digests
    but omit their private keys and any ordering derived from those keys.
    """
    job.job_id(root)
    return dict(root=root, release=validate_private_release(release),
                inventory=release["inventory"],
                redux_inventory=release["redux"]["inventory"],
                private=dict(version=1, manifest_sha256=inputs.manifest_sha256,
                             payload_sha256=sorted(inputs.hashes.values()),
                             plan=asdict(inputs.plan), limits=asdict(limits)))


def bind_private(state, run, selector, directory, output, *, limits=None, expected_root=None,
                 budget=None):
    """Bind a private root or continue it with resume:<run> or retry:<run>.

    Continuations resolve the original engine independently of the default.
    For resume and retry, supply expected_root from independent job metadata.

    Only the state and config are serializable public records. The caller
    retains the verified inputs locally and must never publish them.
    """
    job.job_id(run)
    if run in state["pins"]:
        raise ValueError("Run already bound")
    if not isinstance(selector, str):
        raise ValueError("Invalid private selector")
    action, sep, source = selector.partition(":")
    root = run
    if sep:
        if action not in ("resume", "retry"):
            raise ValueError("Unknown private continuation")
        job.job_id(source)
        if expected_root is None:
            raise ValueError("Private continuation requires an expected root")
        previous = state["pins"].get(source)
        if not isinstance(previous, dict) or not isinstance(previous.get("private"), dict):
            raise ValueError("Expected a prior private render binding")
        root = previous.get("root")
        if not isinstance(root, str):
            raise ValueError("Invalid private root")
        job.job_id(root)
        original = state["pins"].get(root)
        if not isinstance(original, dict) or encode(original) != encode(previous):
            raise ValueError("Inconsistent private root binding")
        key = original.get("release")
        if not isinstance(key, str) or not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("Invalid pinned private release")
        release = resolve_private(state, key)
    else:
        release = resolve_private(state, selector)
    if expected_root is not None and expected_root != root:
        raise ValueError("Unexpected private root")

    # Keep image validation dependencies optional for packaged registry use.
    from render_inputs import validate_bundle
    from render_settings import DEFAULT_LIMITS, RenderLimits

    if limits is None:
        limits = DEFAULT_LIMITS
    if type(limits) is not RenderLimits:
        raise ValueError("Expected trusted RenderLimits")
    inputs = validate_bundle(directory, output, limits=limits)
    pin = _private_binding(release, root, inputs, limits)
    from render_settings import RenderBudget
    if sep and budget is None and 'budget' in original['private']:
        budget = RenderBudget(**original['private']['budget'])
    if budget is not None:
        if type(budget) is not RenderBudget:
            raise ValueError('Expected trusted RenderBudget')
        pin['private']['budget'] = asdict(budget)
    if sep and encode(pin) != encode(original):
        raise ValueError("Changed private render binding")
    updated = dict(state, pins={**state["pins"], run: pin})
    # Do not give config consumers mutable aliases into the registry.
    resume = source if sep and action == "resume" else None
    config = json.loads(encode(dict(release=release, pin=pin, resume=resume)))
    return updated, config, inputs


def binding(release, root):
    job.job_id(root)
    pin = dict(root=root, release=validate(release), storyboard=BOARD, inventory=job.RECEIPT)
    if "redux" in release:
        pin["redux_inventory"] = release["redux"]["inventory"]
    return pin


def git(*args, data=None):
    # Never check out or execute files from the registry. Only Actions supplies GH_TOKEN.
    cmd = ["git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
           "-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
           *args]
    return subprocess.run(cmd, input=data, stdout=subprocess.PIPE, check=True).stdout.decode().strip()


def read(*, bootstrap=False):
    if not git("ls-remote", "origin", BRANCH):
        if not bootstrap:
            raise ValueError("Deploy Engine must initialize the registry first")
        return "empty", initial()
    git("fetch", "--no-tags", "origin", BRANCH)
    base = git("rev-parse", "FETCH_HEAD")
    state = json.loads(git("show", base + ":registry.json"))
    resolve(state, "default")
    return base, state


def read_public():
    """Resolve the branch once, then fetch only data at that immutable commit."""
    api = 'https://api.github.com/repos/bmantoni/thematic-evolution-ai-video-generator'

    def fetch(path, accept, limit):
        request = Request(api + path, headers={'Accept': accept, 'User-Agent': 'thematic-visualizer'})
        with urlopen(request, timeout=20) as response:
            body = response.read(limit + 1)
        if len(body) > limit:
            raise ValueError('Unexpected registry response size')
        return body

    try:
        ref = json.loads(fetch('/git/ref/heads/engine-releases', 'application/vnd.github+json', 16384))
        revision = ref['object']['sha']
        if not re.fullmatch('[a-f0-9]{40}', revision):
            raise ValueError('Unexpected registry revision')
        state = json.loads(fetch('/contents/registry.json?ref=' + revision,
                                 'application/vnd.github.raw+json', 8 * 1024 * 1024))
        resolve(state, 'default')
        return revision, state
    except (OSError, TypeError, KeyError, ValueError, AttributeError) as exc:
        raise ValueError(f'Could not read the public engine registry from GitHub: {exc}') from exc


def publish(base, state, message):
    # One ordinary fast-forward push. Competing writers produce sibling commits.
    blob = git("hash-object", "-w", "--stdin", data=encode(state) + b"\n")
    tree = git("mktree", data=f"100644 blob {blob}\tregistry.json\n".encode())
    parents = [] if base == "empty" else ["-p", base]
    commit = git("commit-tree", tree, *parents, "-m", message)
    git("push", "origin", commit + ":" + BRANCH)
    return commit
