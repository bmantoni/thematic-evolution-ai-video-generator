"""Verify upstream source before extraction. Never import ComfyUI during build."""
import ast
import hashlib
import io
import json
from pathlib import Path
import tarfile
import urllib.request

REVISION = "a277b5bf213e8a44fa34817b7770b54f86ef4cea"
SHA256 = "adc831a3215d6181a8b3f6e801222a710f3baa8056101b9afdca1a05ed4973a3"
URL = "https://codeload.github.com/Comfy-Org/ComfyUI/tar.gz/" + REVISION


def install(data, destination, inputs):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Unexpected ComfyUI source archive")
    prefix = "ComfyUI-" + REVISION
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for entry in archive:
            if not (entry.isfile() or entry.isdir()) or entry.name.split("/")[0] != prefix:
                raise ValueError("Unexpected archive entry")
        req = archive.extractfile(prefix + "/requirements.txt").read().decode().strip()
        declared = (inputs / "requirements.in").read_text().split("\n", 1)[1]
        if not declared.startswith(req + "\n"):
            raise ValueError("Upstream requirements changed")
        tree = ast.parse(archive.extractfile(prefix + "/nodes.py").read())
        mapping, = [n.value for n in tree.body if isinstance(n, ast.Assign)
                    and any(getattr(t, "id", "") == "NODE_CLASS_MAPPINGS" for t in n.targets)]
        graph = json.loads((inputs / "flux-fp16-image-to-image.json").read_text())
        missing = {node["class_type"] for node in graph.values()} - {k.value for k in mapping.keys}
        if missing:
            raise ValueError(f"Missing built-in nodes: {sorted(missing)}")
        def strip_root(entry, path):
            if entry.name == prefix:
                return None
            relative = entry.name.removeprefix(prefix + "/")
            return tarfile.data_filter(entry.replace(name=relative), path)

        destination.mkdir()
        archive.extractall(destination, filter=strip_root)


if __name__ == "__main__":
    with urllib.request.urlopen(URL, timeout=90) as response:
        install(response.read(64 * 1024 * 1024), Path("/opt/ComfyUI"), Path.cwd())
