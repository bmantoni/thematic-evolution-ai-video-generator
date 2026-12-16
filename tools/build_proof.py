"""Build the reviewed image in an ephemeral app. No functions or deployments."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys

if __package__:
    from . import stage_proof_image as staging
else:
    import stage_proof_image as staging

ENVIRONMENT = "visualizer-dev"
REPOSITORY = "bmantoni/thematic-evolution-ai-video-generator"


def authorize(env, inputs):
    sha = env["GITHUB_SHA"]
    expected = dict(GITHUB_ACTOR="bmantoni", GITHUB_TRIGGERING_ACTOR="bmantoni",
                    GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_RUN_ATTEMPT="1",
                    GITHUB_REF="refs/heads/main", GITHUB_REPOSITORY=REPOSITORY)
    if (any(env.get(k) != v for k, v in expected.items())
            or not re.fullmatch("[0-9a-f]{40}", sha)
            or inputs != dict(reviewed_sha=sha, approve_build="true", bounds_confirmed="true")):
        raise ValueError("Expected an approved first dispatch on reviewed main")
    return sha


def file_hashes(root):
    allow = {*staging.DEFINITION, *staging.RENDERER, staging.STORYBOARD}
    directories = {parent.as_posix() for file in allow for parent in Path(file).parents}
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Missing build context")
    hashes = {}
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise ValueError("Link in build context")
        if name in directories and path.is_dir():
            continue
        if name not in allow or not path.is_file():
            raise ValueError("Unexpected build input")
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if hashes.keys() != allow:
        raise ValueError("Incomplete build context")
    return hashes


def fingerprint(root):
    return hashlib.sha256(json.dumps(file_hashes(root), sort_keys=True).encode()).hexdigest()


def build(root, env):
    if (env.get("MODAL_ENVIRONMENT") != ENVIRONMENT
            or not all(env.get(k, "").strip() for k in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"))
            or fingerprint(root) != env.get("CONTEXT_SHA256")):
        raise ValueError("Missing credentials, incorrect environment or changed files")
    import modal

    image = modal.Image.from_dockerfile(root / "Dockerfile", context_dir=root,
                                         platform="linux/amd64", gpu=None)
    with modal.App("visualizer-proof-build").run(environment_name=ENVIRONMENT) as app:
        result = image.build(app)
        image_id = result.object_id
        if not re.fullmatch(r"im-[a-zA-Z0-9_-]+", image_id):
            raise ValueError("Unexpected image identity")
    return image_id


def main(mode, env):
    inputs = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text())["inputs"]
    sha = authorize(env, inputs)
    temp = Path(env["RUNNER_TEMP"])
    root = temp / "proof-context"
    if mode == "prepare":
        if staging.stage(root, storyboard=temp / "storyboard.json") != sha:
            raise ValueError("Checkout differs from reviewed main")
        print("context=" + fingerprint(root))
    elif mode == "build":
        image_id = build(root, env)
        with Path(env["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as summary:
            summary.write(f"### CPU image built or reused in {ENVIRONMENT}\n\n"
                          f"- Image `{image_id}`\n- Revision `{sha}`\n"
                          f"- Context SHA-256 `{env['CONTEXT_SHA256']}`\n"
                          "- No inference, deployment or model transfer requested.\n")
    else:
        raise ValueError("Unsupported mode")


if __name__ == "__main__":
    try:
        main(sys.argv[1], os.environ)
    except Exception as error:
        # Keep raw SDK errors and build output out of the Actions log.
        sys.exit(f"Proof image step failed ({type(error).__name__}). Check Modal before any new approval.")
