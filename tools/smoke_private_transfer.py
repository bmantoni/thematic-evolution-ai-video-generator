"""Developer-only offline transfer check using a disposable synthetic job."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.private_inputs import PrivateStorage, cleanup_job, retrieve_job, select_snapshot, upload_bundle


def check(condition):
    if not condition:
        raise RuntimeError("Synthetic transfer check failed")


def rejected(action):
    try:
        action()
    except ValueError:
        return
    raise RuntimeError("Expected the unsafe action to fail")


def run(work):
    image = subprocess.check_output(
        ["docker", "image", "inspect", "--format", "{{.Id}}", "private-uploader:local"],
        text=True).strip()
    source = work / "bundle"
    source.mkdir()
    Image.new("RGB", (64, 32), "blue").save(source / "starter.png")
    board = dict(duration=1, start_image="starter.png", timeline=[dict(seconds=0, denoise=0.4)])
    (source / "board.json").write_text(json.dumps(board), encoding="utf8")

    def simulate(folder, *args):
        return subprocess.run(["powershell.exe", "-NoProfile", "-File",
                               str(Path(__file__).with_name("check-bundle.ps1")),
                               "-Bundle", str(folder), *args], capture_output=True)

    check(simulate(source, "-CreateManifest").returncode == 0)
    check(simulate(source).returncode == 0)
    check(simulate(source, "-CreateManifest").returncode != 0)
    storage = PrivateStorage()
    pin = upload_bundle(source, storage, image=image)
    check(upload_bundle(source, storage, image=image) == pin)
    check(select_snapshot(storage, pin, image=image).manifest_sha256 == pin)
    print("Upload and repeat selection passed.")

    alias = work / "alias"
    subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                    "New-Item -ItemType Junction -Path alias -Target (Get-Item bundle).FullName"],
                   cwd=work, check=True, capture_output=True)
    check(b"junctions" in simulate(alias).stderr)
    rejected(lambda: upload_bundle(alias, storage, image=image))
    (work / "second-name").hardlink_to(source / "starter.png")
    check(b"verified file link" in simulate(source).stderr)
    print("Junction and hard-link rejection passed.")

    data = b"synthetic result"
    record = dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())
    raw = json.dumps(dict(version=1, job_id="smoke", files={"result.txt": record})).encode()
    digest = hashlib.sha256(raw).hexdigest()
    prefix = "jobs/smoke/"
    check(storage.outputs.create(prefix + "result.txt", data))
    check(storage.outputs.create(prefix + "inventory.json", raw))
    destination = work / "download"
    retrieve_job(storage, "smoke", digest, destination)
    rejected(lambda: retrieve_job(storage, "smoke", digest, destination))
    preview = cleanup_job(storage, "smoke", digest)
    rejected(lambda: cleanup_job(storage, "smoke", digest, confirm="wrong"))
    check(preview == cleanup_job(storage, "smoke", digest))
    cleanup_job(storage, "smoke", digest, confirm=preview.confirmation)
    check(not storage.outputs.inventory(prefix))
    check(select_snapshot(storage, pin, image=image).manifest_sha256 == pin)
    check((destination / "result.txt").read_bytes() == data)
    print("Retrieval, overwrite protection and simulated cleanup passed.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder).resolve())
