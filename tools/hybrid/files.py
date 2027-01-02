"""File checks, stable content identifiers and atomic production writes."""
import hashlib
import json
import os
import tempfile


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def signature(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        fp.write(data)
    os.replace(fp.name, path)


def save_json(path, data):
    save(path, json.dumps(data, indent=2, allow_nan=False).encode())
