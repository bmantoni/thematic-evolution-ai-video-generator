"""Private scene dispatch, engine capability and interrupted worker recovery."""
import io
import json
from http.server import HTTPServer
from pathlib import Path
import sys
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch
import zipfile

from PIL import Image

from deploy.proof import custom_job as worker, scene_job
from tests.test_engine_releases import private_candidate, private_v2
from tests.test_resume_render import Comfy, Store
from tools import cloud_render as cloud, engine_registry as registry, resume_render, scene_readiness


class SceneRelease(unittest.TestCase):
    def setUp(self):
        self.old, self.new = private_v2(), private_candidate()
        self.state = registry.register(registry.promote(registry.initial(), self.old), self.new)
        self.enterContext(patch.object(cloud, 'read_registry', return_value=('original', self.state)))
        self.code, self.pin = cloud.select_engine(False, registry.digest(self.new))

    def test_capability_is_explicit_and_worker_is_pinned(self):
        self.assertEqual(self.pin['scene_matcher'], scene_readiness.CLIP)
        self.assertIn('from deploy.proof.scene_job import run', cloud.bootstrap(self.code, self.pin))
        self.assertEqual(resume_render.pinned_code(self.pin), self.code)
        with self.assertRaises(ValueError):
            resume_render.pinned_code(dict(self.pin, scene_matcher='timing-v1'))
        old_code, old_pin = cloud.select_engine(False, 'default')
        self.assertEqual(old_code, cloud.package(cloud.LEGACY_RUNNER))
        self.assertNotIn('scene_matcher', old_pin)
        self.assertEqual(resume_render.pinned_code(old_pin), old_code)
        with zipfile.ZipFile(io.BytesIO(old_code)) as z:
            self.assertNotIn('deploy/proof/scene_job.py', z.namelist())
        for record in (dict(self.new, capabilities=['private_jobs']), self.old):
            state = registry.promote(self.state, record)
            with patch.object(cloud, 'read_registry', return_value=('later', state)):
                self.assertFalse(cloud.scene_capable(cloud.select_engine(False, 'default')[1]))
        with self.assertRaises(ValueError):
            registry.validate(dict(self.old, capabilities=self.new['capabilities']))

    @unittest.skipUnless(sys.platform == 'linux', 'native bundle checks')
    def test_cli_rejects_incompatible_targets_before_launch(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        bundle = root / 'board'
        scene_bundle(bundle)
        args = ['render', '--bundle', str(bundle), '--output', str(root/'out'), '--check']
        with (patch.object(cloud, 'check_tools'), patch.object(cloud, 'launch') as launch,
              patch.object(cloud, 'modal_client') as modal, patch.object(sys, 'stderr', io.StringIO()) as errors,
              patch.object(sys, 'stdout', io.StringIO()) as log):
            for options in (['--modal'], ['--dev']):
                with patch.object(sys, 'argv', args + options), self.assertRaises(SystemExit):
                    cloud.main()
            self.assertEqual(errors.getvalue().count('Select a scene-capable release or --local.'), 2)
            with patch.object(sys, 'argv', args + ['--release', self.pin['release']]):
                cloud.main()
            self.assertIn('CPU CLIP', log.getvalue())
            self.assertFalse((root/'out').exists())
            launch.assert_not_called()
            modal.assert_not_called()


def scene_bundle(folder):
    folder.mkdir()
    Image.new('RGB', (64, 32), 'navy').save(folder / 'starter.png')
    Image.new('RGB', (64, 32), 'teal').save(folder / 'guide.png')
    board = dict(storyboard_version=2, start_image='starter.png', duration=3,
                 generation_fps=4, output_fps=4, music=dict(enabled=False, bpm=120),
                 timeline=[dict(seconds=0, scene='private wolf', seed=30),
                           dict(seconds=1, transition_prompt='growing ridges', scene='private valley',
                                reference_image='guide.png', elaboration_prompt='water flows')])
    (folder/'board.json').write_text(json.dumps(board))


@unittest.skipUnless(sys.platform == 'linux', 'Linux scene worker')
class SceneWorker(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.inputs = self.root / 'inputs'
        self.outputs = self.root / 'outputs'
        self.outputs.mkdir()
        bundle = self.root / 'board'
        scene_bundle(bundle)
        self.data, plan, crf, _, _ = cloud.prepare(bundle, local_scenes=True)
        self.request = dict(id='trial', mode='release', scenes=True, scene_matcher=scene_readiness.CLIP,
                            manifest=self.data.manifest_sha256, plan=vars(plan), crf=crf)
        self.enterContext(patch.object(worker.job, 'OUTPUT_ROOT', self.outputs))
        self.enterContext(patch.object(worker.job, 'SELECTION', None))
        self.enterContext(patch.object(worker.job, 'check_inventory'))
        self.enterContext(patch.object(worker.job, 'discovery_graph'))
        self.server = self.enterContext(patch.object(
            worker.job, 'check_server', side_effect=lambda graph, gpu, on_ready: on_ready()))
        self.enterContext(patch.object(worker, 'sync_results'))

    def run_worker(self, request):
        path = self.inputs / request['id']
        path.mkdir(parents=True)
        for name, data in {**self.data.payloads, 'manifest.json': self.data.manifest}.items():
            (path / name).write_bytes(data)
        work = self.root / 'work'
        work.mkdir()
        try:
            scene_job.run(request, cloud.ROOT, work=work, inputs=self.inputs)
        finally:
            work.rename(self.root / ('work-' + request['id']))
        return cloud.completion(Store(self.outputs), request)

    def test_missing_model_stops_before_comfy(self):
        with patch.object(scene_readiness, 'MODEL', self.root/'missing'):
            with self.assertRaisesRegex(ValueError, 'model asset'):
                self.run_worker(self.request)
        self.server.assert_not_called()

    def test_scene_replay_and_resume_with_redux(self):
        # The release test image has no weights. Run the real matcher when installed.
        if scene_readiness.mode() != scene_readiness.CLIP:
            self.enterContext(patch.object(scene_readiness, 'verify'))
            stub = """
from tools import scene_readiness as r
import numpy as np
class Matcher:
    def text(self, prompt): return np.array([1., 0.])
    def image(self, path): return np.array([0., 1.])
    def timings(self):
        return dict(provider='cpu', model=r.CLIP, prompts=2, images=6,
                    image_seconds=.2, text_seconds=.01, startup_seconds=.1)
r.Clip = Matcher
r.mode = lambda: r.CLIP
"""
            self.enterContext(patch.object(worker, 'ENGINE_MAIN', stub + worker.ENGINE_MAIN))
        server = self.enterContext(HTTPServer(('127.0.0.1', 0), Comfy))
        self.enterContext(patch.object(worker.job, 'PORT', server.server_port))
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        server.stop, server.seeds = None, []
        full = self.run_worker(dict(self.request, id='baseline'))
        seeds = server.seeds
        server.stop, server.seeds = 9, []
        with self.assertRaisesRegex(RuntimeError, 'Generation failed'):
            self.run_worker(self.request)
        self.assertEqual(len(server.seeds), 9)
        source = resume_render.recover_frames(Store(self.outputs), self.request, self.root/'checked')
        self.assertEqual(source['count'], 9)
        inputs, _ = resume_render.original_inputs(Store(self.inputs), self.request)
        self.assertEqual(inputs.manifest_sha256, self.data.manifest_sha256)
        server.stop = None
        child = dict(self.request, id='continued', resume=source)
        resumed = self.run_worker(child)
        self.assertEqual(server.seeds, seeds)
        self.assertEqual(full['frames'], resumed['frames'])
        self.assertEqual(full['scenes']['anchors'], resumed['scenes']['anchors'])
        self.assertEqual([d['first'] for d in full['scenes']['anchors']], [0, 4])
        timing = resumed['scenes']['matcher']
        self.assertEqual(timing['provider'], 'cpu')
        self.assertGreater(timing['images'], 0)
        self.assertNotIn('private valley', json.dumps(resumed))
        destination = self.root / 'download'
        destination.mkdir()
        with patch.object(sys, 'stdout', io.StringIO()) as log:
            cloud.retrieve(Store(self.outputs), child, destination)
        self.assertIn('CPU CLIP', log.getvalue())
        self.assertIn('Scene at frame 4', log.getvalue())
