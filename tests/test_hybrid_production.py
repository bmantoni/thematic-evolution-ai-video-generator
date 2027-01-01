"""Offline checks for the high-level authoring and production entry points."""
import contextlib
import io
import json
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from tools import hybrid_production as production
from tools.hybrid_story import compile_story
from tools.reference_replay import digest


class HybridStories(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.story = self.root / 'story.json'
        self.image = self.root / 'start.png'
        Image.new('RGB', (16, 16), 'blue').save(self.image)
        self.board = dict(duration=8, starter='start.png', style='mineral', resolution=[1792, 1008],
                          scenes=[dict(seconds=0, prompt='seed'),
                                  dict(seconds=4, prompt='bloom', transition='morph',
                                       camera='advance', elaboration='unfurl')])
        self.save()

    def save(self):
        self.story.write_text(json.dumps(self.board))

    def compile(self):
        return compile_story(self.board, self.root)

    def cli(self, cmd, *args):
        stdout = io.StringIO()
        with patch.object(sys, 'argv', [cmd, str(self.story), *map(str, args)]), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
            production.main(cmd)
        return stdout.getvalue()

    def test_expansion_and_musical_equivalence(self):
        expected = self.compile()
        self.assertEqual(expected, self.compile())
        self.assertEqual([s['behavior'] for s in expected['shots']], ['morph', 'elaboration'])
        self.assertEqual(expected['shots'][1]['depends_on'], 0)
        self.board['music'] = dict(bpm=120)
        cue = self.board['scenes'][1]
        del cue['seconds']
        cue.update(bar=3)
        self.assertEqual(expected, self.compile())
        cue.update(bar=5, transition_seconds=8)
        self.assertEqual([s['action'] for s in self.compile()['shots']], ['transform'] * 2)

    def test_longer_defaults_preserve_musical_arrivals_and_elaboration(self):
        self.board.update(duration=40, music=dict(bpm=120), scenes=[
            dict(seconds=0, prompt='A seed', elaboration='The seed rocks.'),
            dict(bar=9, prompt='A tree', transition='evolution'),
            dict(bar=17, prompt='A planet'),
            dict(bar=21, prompt='A valley', transition='journey_inward')])
        p = self.compile()
        self.assertEqual([(c['begin']//24, c['arrival']//24) for c in p['scenes'][1:]],
                         [(4, 16), (16, 32), (32, 40)])
        self.assertEqual(len(p['shots']), 10)
        self.assertEqual(p['shots'][0]['action'], 'elaborate')
        self.board['scenes'][1]['transition'] = 'journey_outward'
        self.assertEqual(self.compile()['scenes'][1]['begin'], 96)
        self.board['scenes'][1]['transition_seconds'] = 16
        self.assertEqual(self.compile()['scenes'][1]['begin'], 0)
        self.board['scenes'][1]['transition_seconds'] = 4
        self.assertEqual(self.compile()['scenes'][1]['begin'], 288)

    def test_tight_cues_leave_one_shot_and_never_move_arrivals(self):
        self.board['scenes'][0]['elaboration'] = 'A breeze passes.'
        self.assertEqual(self.compile()['scenes'][1]['begin'], 0)
        self.board['scenes'][1]['seconds'] = 8
        self.assertEqual(self.compile()['scenes'][1]['begin'], 96)

    def test_cli_retains_earlier_production_timing(self):
        self.board['duration'] = 20
        self.board['scenes'][1]['seconds'] = 20
        self.save()
        def begin():
            return json.loads(self.cli('plan', '--json'))['scenes'][1]['begin']
        self.assertEqual(begin(), 96)
        for version in (1, 2):
            self.story.with_suffix('.production.json').write_text(
                json.dumps(dict(version=version, guides={})))
            self.assertEqual(begin(), 384)
        self.board['scenes'][1]['transition_seconds'] = 12
        self.save()
        self.assertEqual(begin(), 192)

    def test_reject_bad_input(self):
        for change in (dict(bar=2), dict(seconds=3), dict(transition='moprh'),
                       dict(transition_seconds=8), dict(camera=''), dict(reference='missing.png'),
                       dict(foo='unknown')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compile_story(dict(self.board, scenes=[self.board['scenes'][0],
                              dict(self.board['scenes'][1], **change)]), self.root)
        for change in (dict(scenes=[]), dict(resolution=[True, 5]), dict(duration=0),
                       dict(starter='absent'), dict(style='')):
            with self.assertRaises(ValueError):
                compile_story(dict(self.board, **change), self.root)

    def test_revisions_change_intent(self):
        def keys():
            return [s['intent'] for s in self.compile()['shots']]
        old = keys()
        self.board['scenes'][1]['camera'] = 'pull back'
        self.assertNotEqual(keys()[0], old[0])
        self.board['scenes'][1]['camera'] = 'advance'
        Image.new('RGB', (16, 16), 'red').save(self.image)
        self.assertNotEqual(keys()[1], old[1])

    def test_pin_reopen_and_detect_changed_guide(self):
        self.cli('discover', '--guide', '24=start.png')
        m = json.loads(self.cli('review', '--json'))
        self.assertEqual(m['shots'][0]['guides']['24']['origin'], 'manual')
        with self.assertRaises(SystemExit):
            self.cli('discover', '--guide', '24=start.png')
        Image.new('RGB', (16, 16), 'gold').save(self.image)
        with self.assertRaises(SystemExit):
            self.cli('review')

    def test_invalid_guides_never_saved(self):
        for pair in ('-1=start.png', '9=start.png', '200=start.png', '8=missing.png'):
            with self.assertRaises(SystemExit):
                self.cli('discover', '--guide', pair)
        self.assertFalse(self.story.with_suffix('.production.json').exists())

    def bind(self):
        bundle = self.root / 'takes'
        bundle.mkdir()
        shots = [dict(start=i, guides={'0':'start.png'}, source='test', workflow='flow')
                 for i in (0, 96)]
        m = dict(frame_count=192, width=1792, height=1008, shots=shots,
                 files={'records/discovery/1/starter.png':digest(self.image),
                        'start.png': digest(self.image), 'flow':'key'})
        manifest = bundle / 'manifest.json'
        manifest.write_text(json.dumps(m))
        assets = {'records/board.json':self.root/'history', 'records/plan.json':self.root/'plan'}
        assets['records/board.json'].write_text(json.dumps(dict(timeline=[
            dict(seconds=0, scene='seed'), dict(seconds=4, scene='bloom')])))
        assets['records/plan.json'].write_text(json.dumps(self.compile()))
        with patch.object(production.reference_replay, 'verify', return_value=(m, assets, [])):
            self.cli('discover', '--bind-cache', bundle, '--sha256', digest(manifest))
        return manifest

    def test_cache_reuse_without_cloud_or_models(self):
        manifest = self.bind()
        with patch.object(production.reference_replay, 'replay') as replay, \
                patch.object(socket, 'create_connection', side_effect=AssertionError), \
                patch.object(subprocess, 'Popen', side_effect=AssertionError), \
                patch.object(production.shutil, 'which', return_value='ffmpeg'):
            self.cli('render')
            replay.assert_called_once()
            self.assertEqual(replay.call_args.args[2], digest(manifest))
            self.board['duration'] = 16
            self.board['scenes'].append(dict(seconds=12, prompt='forest', transition='evolution'))
            self.save()
            plan = json.loads(self.cli('plan', '--json'))
            self.assertEqual((plan['cached'], plan['pending']), (2, 2))
            with self.assertRaises(SystemExit):
                self.cli('render')
            self.cli('render', '--through', 8)
            self.assertEqual(replay.call_count, 2)
            self.board['scenes'][0]['prompt'] = 'changed'
            self.save()
            with self.assertRaises(SystemExit):
                self.cli('render', '--through', 8)
            self.assertEqual(replay.call_count, 2)

    def test_changed_manifest_blocks_reuse(self):
        manifest = self.bind()
        manifest.write_text('{}')
        with self.assertRaises(SystemExit):
            self.cli('review')

    def test_fresh_plan_needs_no_render_backend(self):
        with patch.dict(sys.modules, {"tools.hybrid_run": None}):
            self.cli("plan")

    def test_entry_point_has_no_cloud_dependency(self):
        cli = Path(__file__).resolve().parents[1] / 'visualizer'
        result = subprocess.run([sys.executable, str(cli), 'plan', str(self.story), '--json'],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)['pending'], 2)
