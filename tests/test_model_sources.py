import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ModelSources(unittest.TestCase):
    def test_pinned_inventory_covers_graph(self):
        graph = json.loads((ROOT / "flux-fp16-image-to-image.json").read_text())
        keys = {"unet_name": "diffusion_models", "vae_name": "vae",
                "clip_name1": "text_encoders", "clip_name2": "text_encoders"}
        expected = {value: keys[key] for node in graph.values()
                    for key, value in node["inputs"].items() if key in keys}
        manifest = json.loads((ROOT / "deploy/models/model-sources.json").read_text())
        self.assertEqual(manifest["provider"], "huggingface")
        files = manifest["files"]
        self.assertEqual(len(files), 4)
        self.assertEqual({f["filename"]: f["folder"] for f in files}, expected)
        for f in files:
            repo = ("comfyanonymous/flux_text_encoders" if f["folder"] == "text_encoders"
                    else "black-forest-labs/FLUX.1-dev")
            self.assertEqual(f["repo_id"], repo)
            self.assertRegex(f["revision"], "^[a-f0-9]{40}$")
            self.assertRegex(f["sha256"], "^[a-f0-9]{64}$")
            self.assertGreater(f["bytes"], 0)
