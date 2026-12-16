"""Redux storyboard planning, archive recovery, and ComfyUI graph tests."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from PIL import Image

import chain_flux
import redux_reference
from checkpoint_store import write_json
from redux_reference import References, add_branch
from tests.test_checkpoint_resume import FakeComfy, WORKFLOW


class ReduxTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='redux-test-'))
        self.library = self.root / 'references'
        self.library.mkdir()
        for filename, color in [('z.png', 'orange'), ('a.png', 'cyan')]:
            Image.new('RGB', (32, 32), color).save(self.library / filename)

    def test_random_selection_repeats_only_on_activation_and_resumes_from_archive(self):
        directory = self.root / 'render'
        directory.mkdir()
        board = {'reference_seed': 17}
        with patch.object(redux_reference, 'LIBRARY', self.library):
            states = References(board, self.root, directory)
            states.apply({'reference_image': 'random'}, 2)
            first = states.plan_fields()['redux_reference']
            states.apply({'reference_strength': 1.5}, 3)
            self.assertEqual(states.plan_fields()['redux_reference'], first)
            self.assertEqual(states.plan_fields()['reference_strength'], 1.5)
            states.apply({'reference_image': 'random'}, 4)
            repeat = References(board, self.root, directory)
            repeat.apply({'reference_image': 'random'}, 2)
            repeat.apply({'reference_image': 'random'}, 4)
            self.assertEqual(states.activations, repeat.activations)
            self.assertEqual(len(states.activations), 2)
            states.save(write_json)
        # A resumed run does not consult a changed or missing reference library.
        with patch.object(redux_reference, 'LIBRARY', self.root / 'missing'):
            resumed = References(board, self.root, directory, resume=True)
            resumed.apply({'reference_image': 'random'}, 2)
            resumed.apply({'reference_image': 'random'}, 4)
            self.assertEqual(resumed.activations, states.activations)
            self.assertEqual(resumed.assets, states.assets)
        resumed.apply({'reference_image': None}, 5)
        self.assertEqual(resumed.plan_fields(), {})

    def test_random_requires_a_readable_library(self):
        state = References({}, self.root, self.root / 'render')
        with patch.object(redux_reference, 'LIBRARY', self.root / 'missing'):
            with self.assertRaisesRegex(ValueError, 'No readable'):
                state.apply({'reference_image': 'random'}, 0)

    def test_graph_changes_only_positive_conditioning(self):
        standard = json.loads(WORKFLOW.read_text(encoding='utf-8'))
        graph = json.loads(WORKFLOW.read_text(encoding='utf-8'))
        add_branch(graph, 'ref.png', 1.5)
        self.assertEqual(graph['23005']['inputs']['strength_type'], 'multiply')
        self.assertEqual(graph['23005']['inputs']['strength'], 1.5)
        self.assertEqual(graph['23001']['inputs']['image'], 'ref.png')
        self.assertEqual(graph['23005']['inputs']['conditioning'], standard['56:52']['inputs']['positive'])
        self.assertEqual(graph['56:52']['inputs']['positive'], ['23005', 0])
        graph['56:52']['inputs']['positive'] = standard['56:52']['inputs']['positive']
        self.assertEqual({k: graph[k] for k in standard}, standard)

    def test_renderer_activates_switches_and_disables_at_unified_frame_boundaries(self):
        story = self.root / 'story.json'
        output = self.root / 'render'
        story.write_text(json.dumps({
            'storyboard_version': 2, 'duration': 1.5, 'music': {'bpm': 120},
            'generation_fps': 4, 'start_image': str(self.library / 'a.png'),
            'timeline': [
                {'seconds': .1, 'reference_image': str(self.library / 'a.png')},
                {'seconds': .5, 'reference_strength': 1.5},
                {'bar': 1, 'beat': 2.5, 'reference_image': str(self.library / 'z.png')},
                {'seconds': 1, 'reference_image': None},
            ]}), encoding='utf-8')
        api = FakeComfy()
        graphs = []

        def request(req, timeout):
            if urlsplit(req.full_url).path == '/prompt':
                graphs.append(json.loads(req.data)['prompt'])
            return api.request(req, timeout)

        def render(resume=False):
            args = ['chain_flux.py', '--storyboard', str(story), '--workflow', str(WORKFLOW),
                    '--output', str(output)]
            if resume:
                args.append('--resume')
            with patch.object(sys, 'argv', args), patch.object(chain_flux.shutil, 'which', return_value=None), \
                    patch.object(chain_flux.urllib.request, 'urlopen', side_effect=request):
                chain_flux.main()

        api.interrupt_at = 3
        with self.assertRaises(KeyboardInterrupt):
            render()
        api.interrupt_at = None
        render(resume=True)
        plan = json.loads((output / 'plan.json').read_text())
        self.assertEqual([v.get('reference_strength') for v in plan], [None, 1, 1.5, 1.5, None, None])
        self.assertEqual([v.get('redux_reference', {}).get('name') for v in plan],
                         [None, 'a.png', 'a.png', 'z.png', None, None])
        self.assertEqual(['23005' in graph for graph in graphs], [False, True, True, True, True, False, False])


if __name__ == '__main__':
    unittest.main()
