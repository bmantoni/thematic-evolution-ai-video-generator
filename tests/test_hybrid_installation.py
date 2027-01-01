"""Exercise hybrid boundaries without a model server, credentials or weights."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools import shot_backend, z_image
from tools.compute_estimate import compute_cost


def weights(graph):
    return {value for node in graph.values() for value in node['inputs'].values()
            if isinstance(value, str) and value.endswith('.safetensors')}


class HybridInstallation(unittest.TestCase):
    def test_hybrid_imports_without_legacy_deployment(self):
        # Use a fresh interpreter so earlier tests cannot mask an import.
        result = subprocess.run([sys.executable, '-B', '-c', """
import sys
for module in ('deploy', 'chain_flux', 'tools.private_render', 'tools.cloud_render',
               'tools.render_progress', 'modal'):
    sys.modules[module] = None
from tools import hybrid_production, hybrid_coordinator, hybrid_run, whole_film
from tools import hybrid_assembly, keyframe_review, keyframe_rank, scene_readiness
"""], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_graphs_only_load_expected_weights(self):
        for ref in (None, 'reference.png'):
            graph = z_image.graph('source.png', 'An arch', 42, .5, reference=ref)
            self.assertEqual(weights(graph), {'z_image_bf16.safetensors',
                                              'qwen_3_4b.safetensors', 'ae.safetensors'})
        expected = {Path(row[2]).name for row in shot_backend.MODELS}
        for name in ('single.json', 'pair.json'):
            graph = json.loads((shot_backend.ROOT / name).read_text())
            self.assertEqual(weights(graph), expected)

    def test_estimate_uses_the_shot_worker_profile(self):
        profile = shot_backend.RESOURCES
        self.assertEqual(compute_cost(135, profile), '$0.08–$0.10')
        self.assertEqual(compute_cost(900, profile), '$0.55–$0.61')
        self.assertEqual(compute_cost(135, dict(profile, gpu=None)), 'price unavailable')
