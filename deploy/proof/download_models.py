"""Standard-library worker sent as source to one private CPU sandbox."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

MANIFEST = "32cdd32121cbf2ad6044dcaa935a108cda2d42eacb1a081f65aada520be608fe"
RECEIPT = "verified.json"
CHUNK = 4 * 1024 * 1024


def validate(manifest):
    if hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest() != MANIFEST:
        raise ValueError("Unreviewed model inventory")
    return manifest["files"]


class PrivateRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        host = url.hostname or ""
        if (url.scheme != "https" or url.username is not None or url.port not in (None, 443)
                or not (host == "huggingface.co" or host.endswith((".hf.co", ".huggingface.co")))):
            raise ValueError("Unexpected download destination")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(item, token):
    url = f"https://huggingface.co/{item['repo_id']}/resolve/{item['revision']}/{item['filename']}"
    req = Request(url, headers={"Accept-Encoding": "identity"})
    req.add_unredirected_header("Authorization", "Bearer " + token)
    return build_opener(PrivateRedirect()).open(req, timeout=90)


def verify(stream, item, output=None):
    size = 0
    digest = hashlib.sha256()
    while chunk := stream.read(CHUNK):
        size += len(chunk)
        if size > item["bytes"]:
            raise ValueError("Oversized file")
        digest.update(chunk)
        if output is not None:
            output.write(chunk)
    if size != item["bytes"] or digest.hexdigest() != item["sha256"]:
        raise ValueError("Model integrity check failed")


def sync(root):
    subprocess.run(["sync", str(root)], check=True, timeout=180)


def provision(root, manifest, token, download=fetch, commit=sync):
    files = validate(manifest)
    if not token.strip() or root.is_symlink() or not root.is_dir():
        raise ValueError("Missing credential or Volume")
    paths = [root / f["folder"] / f["filename"] for f in files]
    marker = root / RECEIPT
    receipt = json.dumps(manifest, sort_keys=True).encode()
    expected = {marker, *paths, *(path.parent for path in paths)}
    present = set(root.rglob("*"))
    if present:
        if (present != expected or any(p.is_symlink() for p in present)
                or not marker.is_file() or marker.stat().st_size != len(receipt)
                or marker.read_bytes() != receipt):
            raise ValueError("Unexpected or incomplete Volume")
    else:
        for item, path in zip(files, paths):
            path.parent.mkdir(exist_ok=True)
            partial = path.with_suffix(".partial")
            with download(item, token) as source:
                if source.status != 200:
                    raise ValueError("Expected a complete download")
                with partial.open("xb") as output:
                    verify(source, item, output)
            if path.exists() or path.is_symlink():
                raise ValueError("Destination occupied")
            partial.rename(path)
        commit(root)

    for item, path in zip(files, paths):
        if not path.is_file() or path.is_symlink():
            raise ValueError("Expected a regular model file")
        with path.open("rb") as stream:
            verify(stream, item)
    if not present:
        with marker.open("xb") as output:
            output.write(receipt)
        commit(root)


if __name__ == "__main__":
    try:
        provision(Path("/models"), json.loads(sys.argv[1]), os.environ["HF_TOKEN"])
    except Exception as error:
        # Signed URLs can be present in HTTP exceptions. Only report the category.
        sys.exit(f"Model provisioning failed ({type(error).__name__}). Inspect the private Volume.")
