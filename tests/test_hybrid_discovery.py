"""Exercise discovery through production planning without a model or network service."""
import io
import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import numpy as np
from PIL import Image

from tools.hybrid.cli import main
from tools.hybrid.discovery import choices
from tools.hybrid.discovery.review import session
from tools.hybrid.discovery.search import collect, context
from tools.hybrid.files import save_json
from tools.hybrid.frames import pixels
from tools.hybrid.providers.z_image import graph
from tools.hybrid.records import resolve
from tools.hybrid.story import compile_story


class Encoder:
    def text(self, text):
        return np.array([0., 1.] if 'grove' in text else [1., 0.])

    def image(self, path):
        t = int(path.stem)*.47
        return np.array([np.cos(t), np.sin(t)])


class Client:
    def __init__(self):
        self.calls = []

    def generate(self, source, prompt, seed, strength, ref):
        self.calls.append((source, ref))
        out = io.BytesIO()
        Image.new('RGB', (32, 16), (len(self.calls)*38, 50, 20)).save(out, 'PNG')
        return out.getvalue(), dict(seed=seed)


class Discovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.story = self.root/'story.json'
        self.record = self.root/'story.production.json'
        Image.new('RGB', (32, 16), 'blue').save(self.root/'start.png')
        self.state = dict(version=1, guides={})
        self.board = dict(duration=16, starter='start.png', style='glass', resolution=[32, 16],
                          scenes=[dict(seconds=0, prompt='hills'),
                                  dict(seconds=12, transition_seconds=12, prompt='grove',
                                       reference='start.png', elaboration='leaves')])
        save_json(self.story, self.board)
        self.ctx = context(self.plan(), self.state, self.story, self.record)
        self.client = Client()
        choices.discover(self.ctx, self.record, self.client, 4, Encoder())

    def plan(self):
        return resolve(compile_story(self.board, self.root), self.state, self.root)

    def open(self):
        return choices.Review(self.plan(), self.state, self.story, self.record)

    def cli(self, cmd, *args):
        args = [str(self.root/a) if a in ('new.json', 'split.json') else a for a in args]
        with patch('sys.argv', ['visualizer', str(self.story), '--json', *args]), \
                patch('sys.stdout', new_callable=io.StringIO) as output:
            main(cmd)
            return json.loads(output.getvalue())

    def test_recursive_reuse_and_reference_release(self):
        files = collect(self.ctx, None, 4)
        for i, (src, ref) in enumerate(self.client.calls):
            self.assertEqual(src, files[i].read_bytes())
            self.assertEqual(bool(ref), i == 0)
            nodes = graph('input', 'text', 100, .6, 'ref' if ref else None)
            self.assertEqual(any(n['class_type']=='UntwistingRoPE' for n in nodes.values()), i == 0)
        self.assertEqual(self.open().auto, [1, 2, 3])
        with patch('tools.hybrid.providers.z_image.LocalComfy.generate', side_effect=AssertionError):
            result = self.cli('discover', '--generate')
        self.assertEqual(result['discovery']['selected'], [1, 2, 3])
        self.assertTrue(result['discovery']['scores'][3]['ready'])
        self.assertEqual(pixels(self.ctx['source']), pixels(files[0].read_bytes()))

    def test_cli_choices_restart_and_shot_boundaries(self):
        self.cli('review', '--select', '1,3,4')
        result = self.cli('plan')
        self.assertEqual(result['discovery']['selected'], [1, 3, 4])
        self.assertEqual(result['discovery']['automatic'], [1, 2, 3])
        shots = result['shots']
        for i in range(3):
            self.assertEqual(shots[i]['guides']['96'], shots[i+1]['guides']['0'])
            self.assertEqual(shots[i]['needs'], ['animate'])
        self.assertEqual(shots[2]['guides']['96']['origin'], 'chosen')
        self.assertEqual(self.cli('review', '--restore')['discovery']['selected'], [1, 2, 3])
        self.assertFalse(self.open().override.exists())

    def test_reject_changed_inputs_and_out_of_order(self):
        view = self.open()
        for value in ([3, 1], [False], [], [1, 1], [0], [5]):
            with self.assertRaises(ValueError):
                view.save(value, view.info()['revision'])
        self.board['scenes'][1]['prompt'] = 'lake'
        save_json(self.story, self.board)
        with self.assertRaisesRegex(ValueError, 'Stale discovery'):
            view.save([1], view.info()['revision'])
        self.board['scenes'][1]['prompt'] = 'grove'
        view.files[2].write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Stale discovery'):
            self.open()

    def test_split_collection_and_unattended_generation(self):
        # A separate production gets an isolated proposal. Simulate interruption
        # between collection and ranking, then verify no GPU retry is needed.
        with patch('tools.hybrid.providers.z_image.LocalComfy', return_value=Client()) as make:
            self.cli('discover', '--production', 'split.json', '--collect', '--candidates', '3')
            self.assertEqual(len(make.return_value.calls), 3)
        with patch('tools.scene_readiness.Clip', return_value=Encoder()), \
                patch('tools.hybrid.providers.z_image.LocalComfy.generate', side_effect=AssertionError):
            ranked = self.cli('discover', '--production', 'split.json', '--rank', '--candidates', '3')
        self.assertEqual(ranked['discovery']['selected'], [1, 2, 3])
        with patch('tools.hybrid.providers.z_image.LocalComfy', return_value=Client()) as make, \
                patch('tools.scene_readiness.Clip', return_value=Encoder()):
            once = self.cli('discover', '--production', 'new.json', '--generate', '--candidates', '3')
            self.assertEqual(len(make.return_value.calls), 3)
        self.assertEqual(once['discovery'], ranked['discovery'])
        self.assertEqual(once['discovery'], self.cli('review', '--production', 'new.json')['discovery'])

    def test_resume_only_missing_frames_and_suggest_uncertain_fallback(self):
        from tools.hybrid.discovery.rank import rank
        client = Client()
        files = collect(self.ctx, client, 5)
        self.assertEqual(len(client.calls), 1)
        self.assertIsNone(client.calls[0][1])
        self.assertEqual(client.calls[0][0], files[4].read_bytes())
        clip = Encoder()
        clip.image = lambda path: np.array([1., 0.])
        rows, picks = rank(self.ctx, files, clip)
        self.assertFalse(any(r['ready'] for r in rows))
        self.assertTrue(picks)
        self.assertEqual(picks, sorted(set(picks)))
        self.assertNotIn(0, picks)

    def test_review_exposes_film_offset_without_moving_chapter_guides(self):
        baseline = self.open().info()
        self.assertEqual(baseline['prefix_frames'], 0)
        bindings = dict(self.state, prefix=dict(frames=1536))
        review = choices.Review(self.plan(), bindings, self.story, self.record)
        info = review.info()
        self.assertEqual(info['prefix_frames'], 1536)
        self.assertEqual(info['timing'], baseline['timing'])
        self.assertEqual(info['selected'], baseline['selected'])

    def test_loopback_review(self):
        server, url = session(self.open())
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        parsed = urlsplit(url)

        def send(path, payload=None, origin='http://'+parsed.netloc):
            conn = HTTPConnection(parsed.netloc, timeout=5)
            try:
                conn.request('POST' if payload else 'GET', parsed.path+path,
                             json.dumps(payload) if payload else None,
                             {'Content-Type':'application/json', 'Origin':origin})
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()
        self.assertIn(b'Preview order', send('')[1])
        self.assertEqual(send('../story.json')[0], 404)
        self.assertEqual(send('1.png')[1], self.open().files[1].read_bytes())
        info = json.loads(send('state')[1])
        body = dict(selected=[2, 4], revision=info['revision'])
        self.assertEqual(send('save', body, 'https://outside.example')[0], 403)
        status, saved = send('save', body)
        self.assertEqual(status, 200)
        self.assertEqual(self.open().selected, [2, 4])
        self.assertEqual(send('save', body)[0], 409)
        self.assertEqual(send('save', dict(selected=None, revision=json.loads(saved)['revision']))[0], 200)
        view = self.open()
        self.assertEqual(view.selected, view.auto)
