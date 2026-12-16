"""Standard-library worker sent as source to one private CPU sandbox."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

MANIFEST = "32cdd32121cbf2ad6044dcaa935a108cda2d42eacb1a081f65aada520be608fe"
REDUX_MANIFEST = "c45861b95a200afafbaf3201c802e86c11e7e3ffbead4ee1be1288921fe0c600"
RECEIPT = "verified.json"
CHUNK = 4 * 1024 * 1024


# Only these constant labels may cross the sandbox boundary.
FAILURES = {
    20: "Unreviewed model inventory",
    21: "Missing or malformed credential",
    22: "Volume mount missing or not a directory",
    39: "Volume identity check failed",
    23: "Unexpected or incomplete Volume",
    24: "Unexpected download destination",
    25: "Expected a complete download",
    26: "Oversized file",
    27: "Model size mismatch",
    28: "Model checksum mismatch",
    29: "Destination occupied",
    30: "Expected a regular model file",
    31: "Hugging Face authorization denied",
    32: "Download HTTP error",
    33: "Download connection failed",
    34: "Volume sync failed",
    35: "Filesystem or stream error",
    36: "Invalid download request",
    37: "Invalid inventory encoding",
    38: "Other worker failure",
}


class Rejected(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(FAILURES[code])


def validate(manifest, *, redux=False):
    expected = REDUX_MANIFEST if redux else MANIFEST
    if hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest() != expected:
        raise Rejected(20)
    return manifest["files"]


class PrivateRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        host = url.hostname or ""
        if (url.scheme != "https" or url.username is not None or url.port not in (None, 443)
                or not (host == "huggingface.co" or host.endswith((".hf.co", ".huggingface.co")))):
            raise Rejected(24)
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
            raise Rejected(26)
        digest.update(chunk)
        if output is not None:
            output.write(chunk)
    if size != item["bytes"]:
        raise Rejected(27)
    if digest.hexdigest() != item["sha256"]:
        raise Rejected(28)


def sync(root):
    subprocess.run(["sync", str(root)], check=True, timeout=180)


def mounted_root(root, challenge):
    # Only the platform-provided mount root may be indirect.
    if not root.is_dir():
        raise Rejected(22)
    root = root.resolve(strict=True)
    if not re.fullmatch("[a-f0-9]{64}", challenge):
        raise Rejected(39)
    probe = root / ("mount-" + challenge)
    if (probe.is_symlink() or not probe.is_file() or probe.stat().st_size != 32
            or hashlib.sha256(probe.read_bytes()).hexdigest() != challenge):
        raise Rejected(39)
    return root, probe


def provision(root, manifest, token, download=fetch, commit=sync, *, probe=None, redux=False):
    files = validate(manifest, redux=redux)
    token = token.strip()
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise Rejected(21)
    if root.is_symlink() or not root.is_dir():
        raise Rejected(22)
    paths = [root / f["folder"] / f["filename"] for f in files]
    marker = root / RECEIPT
    receipt = json.dumps(manifest, sort_keys=True).encode()
    folders = {path.parent for path in paths}
    expected = {marker, *paths, *folders}
    present = set(root.rglob("*"))
    present.discard(probe)
    # A rejected request may have created an empty destination folder.
    if all(p in folders and not p.is_symlink() and p.is_dir()
           for p in present):
        present = set()
    if present:
        if (present != expected or any(p.is_symlink() for p in present)
                or not marker.is_file() or marker.stat().st_size != len(receipt)
                or marker.read_bytes() != receipt):
            raise Rejected(23)
    else:
        for item, path in zip(files, paths):
            partial = path.with_suffix(".partial")
            with download(item, token) as source:
                if source.status != 200:
                    raise Rejected(25)
                path.parent.mkdir(exist_ok=True)
                with partial.open("xb") as output:
                    verify(source, item, output)
            if path.exists() or path.is_symlink():
                raise Rejected(29)
            partial.rename(path)
        commit(root)

    for item, path in zip(files, paths):
        if not path.is_file() or path.is_symlink():
            raise Rejected(30)
        with path.open("rb") as stream:
            verify(stream, item)
    if not present:
        with marker.open("xb") as output:
            output.write(receipt)
        commit(root)


def execute(root, payload, token, challenge, *, redux=False):
    try:
        manifest = json.loads(payload)
        validate(manifest, redux=redux)
        root, probe = mounted_root(root, challenge)
        provision(root, manifest, token, probe=probe, redux=redux)
    except Rejected as error:
        return error.code
    except HTTPError as error:
        return 31 if error.code in (401, 403) else 32
    except (URLError, TimeoutError):
        return 33
    except subprocess.SubprocessError:
        return 34
    except OSError:
        return 35
    except json.JSONDecodeError:
        return 37
    except ValueError:
        return 36
    except Exception:
        return 38
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("base", "redux"):
        sys.exit(20)
    code = execute(Path("/mnt/proof-models"), sys.argv[2], os.environ.get("HF_TOKEN", ""),
                   sys.argv[3], redux=sys.argv[1] == "redux")
    if code:
        print(FAILURES[code], file=sys.stderr)
    sys.exit(code)
