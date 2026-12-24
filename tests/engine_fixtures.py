"""Recreate the released worker's input paths for offline Redux tests."""
import contextlib
from pathlib import Path
import shutil

from tools import stage_proof_image as stage


@contextlib.contextmanager
def redux_workspace(directory):
    for name in (*stage.REDUX_ASSETS, "flux-fp16-image-to-image.json"):
        target = Path(directory) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(stage.ROOT / stage.source_path(name), target)
    with contextlib.chdir(directory):
        yield
