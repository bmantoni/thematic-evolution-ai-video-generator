"""Exercise hybrid boundaries without a model server, credentials or weights."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools.hybrid.providers import shots as shot_backend, z_image
from tools.compute_estimate import compute_cost


def weights(graph):
    return {value for node in graph.values() for value in node['inputs'].values()
            if isinstance(value, str) and value.endswith('.safetensors')}


class HybridInstallation(unittest.TestCase):
    def run_isolated(self, command, unavailable):
        # A clean interpreter also catches accidental imports from the CLI launcher.
        result = subprocess.run([sys.executable, '-B', '-c', """
import runpy
import sys
for name in sys.argv[1].split(','):
    sys.modules[name] = None
sys.argv = ['visualizer', *sys.argv[2:]]
runpy.run_path('visualizer', run_name='__main__')
""", ','.join(unavailable), *command], cwd=Path(__file__).resolve().parents[1],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_hybrid_imports_without_legacy_deployment(self):
        result = subprocess.run([sys.executable, '-B', '-c', """
import importlib
import pkgutil
import sys
for module in ('deploy', 'chain_flux', 'tools.legacy_cli', 'tools.private_render',
               'tools.cloud_render', 'tools.render_progress', 'modal'):
    sys.modules[module] = None
from tools import hybrid, scene_readiness
for item in pkgutil.walk_packages(hybrid.__path__, 'tools.hybrid.'):
    importlib.import_module(item.name)
"""], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_plan_and_preview_without_legacy_or_live_clients(self):
        board = 'samples/porcelain-passage.json'
        offline = ['deploy', 'chain_flux', 'tools.legacy_cli', 'tools.cloud_render',
                   'tools.private_render', 'tools.render_progress', 'tools.keyframe_plan',
                   'tools.scene_readiness', 'tools.hybrid.finishing', 'modal',
                   'tools.hybrid.providers.local', 'tools.hybrid.providers.modal',
                   'tools.hybrid.providers.z_image', 'tools.hybrid.providers.comfy']
        plan = self.run_isolated(['plan', board, '--json'], offline + ['tools.hybrid.providers'])
        self.assertEqual(len(json.loads(plan)['shots']), 30)
        preview = self.run_isolated(['produce', board], offline)
        self.assertIn('Preview only. No provider requests.', preview)
        self.assertIn('L40S', preview)

    def test_v1_bundle_and_branch_cli_without_hybrid(self):
        for command in (['render', '--bundle', 'example', '--help'], ['branch', '--help']):
            with self.subTest(command=command):
                help_text = self.run_isolated(command, ['tools.hybrid', 'modal'])
                self.assertIn('--help', help_text)

    def test_finishing_without_generation_or_research_tools(self):
        result = subprocess.run([sys.executable, '-B', '-c', """
import sys
for name in ('tools.hybrid.production', 'tools.hybrid.discovery', 'tools.hybrid.providers',
             'tools.motion_study', 'tools.glide_study', 'tools.film_reference',
             'tools.legacy_cli', 'tools.scene_readiness', 'modal'):
    sys.modules[name] = None
from tools.hybrid.finishing import cli, continuity, glide, whole
"""], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unknown_saved_provider_never_falls_back_to_local(self):
        from tools.hybrid.providers import animation
        with self.assertRaisesRegex(ValueError, 'Unknown animation provider'):
            animation('unknown', 8188)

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
