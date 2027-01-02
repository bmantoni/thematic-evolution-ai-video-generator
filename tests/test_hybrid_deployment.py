"""Offline coverage for hybrid deployments. No SDK, credentials or real weights."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from deploy.hybrid import download, install, preview
from deploy.proof import install_comfy
from tools.hybrid import deployment as ops
from tools.hybrid.files import signature
from tools.hybrid.providers import releases, shots


HEAD = 'a'*40


class Volume:
    def __init__(self):
        self.data = {}

    def batch_upload(self, force=False):
        self.force = force
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def put_file(self, file, name):
        if name in self.data and not self.force:
            raise FileExistsError(name)
        self.data[name] = file.read()

    def read_file(self, name):
        yield self.data[name]

    def iterdir(self, *args, **kwargs):
        return [SimpleNamespace(path=k, size=len(v)) for k, v in self.data.items()]

    def with_mount_options(self, *, read_only):
        if not read_only:
            raise ValueError('Writable model mount')
        return 'readonly'


class Dispatch(unittest.TestCase):
    def test_only_reviewed_manual_dispatch(self):
        env = dict(GITHUB_REPOSITORY='bmantoni/thematic-evolution-ai-video-generator',
                   GITHUB_EVENT_NAME='workflow_dispatch', GITHUB_REF='refs/heads/main',
                   GITHUB_ACTOR='bmantoni', GITHUB_TRIGGERING_ACTOR='bmantoni',
                   GITHUB_RUN_ATTEMPT='1', GITHUB_RUN_ID='1', GITHUB_SHA=HEAD,
                   MODAL_ENVIRONMENT='visualizer-dev', MODAL_TOKEN_ID='test', MODAL_TOKEN_SECRET='test')
        for op, extra in [
                ('provision', dict(access_confirmed='true', approve_transfer='true')),
                ('build', dict(target='candidate', approve_deploy='true')),
                ('deploy', dict(target='promote:'+'b'*64, approve_deploy='true')),
                ('render', dict(target='default', approve_render='true'))]:
            args = dict(engine='hybrid', reviewed_sha=HEAD, bounds_confirmed='true', **extra)
            self.assertEqual(ops.authorize(op, env, args, HEAD), extra.get('target'))
            for key in args:
                with self.assertRaises(ValueError):
                    ops.authorize(op, env, dict(args, **{key:'false'}), HEAD)
            for key in env:
                with self.assertRaises(ValueError):
                    ops.authorize(op, dict(env, **{key:''}), args, HEAD)

    def test_workflow_routes_keep_secrets_in_bounded_operations(self):
        for action in ['deploy-engine', 'render-engine', 'provision-models']:
            yaml = (ops.ROOT/'.github/workflows'/(action+'.yml')).read_text()
            self.assertIn('options: [hybrid, legacy]', yaml)
            if action == 'provision-models':
                self.assertIn('tools.hybrid.deployment provision', yaml)
                self.assertIn('tools/provision_models.py', yaml)
                continue
            legacy, hybrid = yaml.split('\n  hybrid:')
            self.assertEqual(legacy.count("inputs.engine == 'legacy'"), 2)
            for check in ("inputs.engine == 'hybrid'", 'github.run_attempt == 1',
                          'environment: modal-dev', 'github.sha == inputs.reviewed_sha',
                          'contents: read', 'persist-credentials: false',
                          'tools.hybrid.deployment '+action.split('-')[0]):
                self.assertIn(check, hybrid)
            self.assertNotIn('contents: write', hybrid)
            self.assertNotIn('secrets.', hybrid.split('builder.lock')[0])
            self.assertEqual(hybrid.count('secrets.'), 4 if action.startswith('deploy') else 2)

    def test_staged_context_is_self_contained(self):
        self.assertEqual((install.REVISION, install.SHA256), (install_comfy.REVISION, install_comfy.SHA256))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ops.stage(folder)
            self.assertEqual(json.loads((folder/'models.json').read_bytes()), shots.MODELS)
            self.assertEqual({f.name for f in folder.iterdir()},
                             {Path(p).name for p in ops.CONTEXT} | {'models.json'})
            for line in (folder/'Dockerfile').read_text().splitlines():
                if line.startswith('COPY '):
                    for file in line.split()[1:-1]:
                        self.assertTrue((folder/file).is_file())
            # Exercise the actual image's CPU input packaging with a stub server.
            subprocess.run([sys.executable, '-B', '-I', '-c',
                            'import sys; sys.path.insert(0,sys.argv[1]); '
                            'import preview; preview.rehearse=lambda *args:None; '
                            'preview.main("rehearse", sys.argv[2])', tmp, shots.MODEL_ID], check=True)


class Transfer(unittest.TestCase):
    def test_source_verification_resume_and_rehearsal(self):
        data = b'model'
        rows = [['org/repo', HEAD, 'split/m.bin', 'checkpoints', len(data), hashlib.sha256(data).hexdigest()]]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for bad in [b'short file', b'bad!!', b'x']:
                with patch.object(download, 'urlopen', return_value=io.BytesIO(bad)), self.assertRaises(ValueError):
                    download.provision(root, rows)
                self.assertFalse((root/'ok.json').exists())
            with patch.object(download, 'urlopen', return_value=io.BytesIO(data)) as fetch:
                download.provision(root, rows)
                fetch.assert_called_once_with(f'https://huggingface.co/org/repo/resolve/{HEAD}/split/m.bin',
                                              timeout=110)
            preview.check_weights(root, rows)
            (root/'checkpoints/m.bin').write_bytes(b'other')
            with self.assertRaises(ValueError):
                preview.check_weights(root, rows)
            with self.assertRaises(ValueError):
                download.provision(root, rows)


class Deployment(unittest.TestCase):
    def setUp(self):
        self.api = MagicMock()
        self.volumes = {}
        self.api.Volume.from_name.side_effect = lambda name, **kw: self.volumes.setdefault(name, Volume())
        self.models = ops.volume(self.api, shots.WEIGHTS)
        self.models.data['/ok.json'] = json.dumps(shots.MODELS).encode()
        self.models.iterdir = lambda *a, **kw: [SimpleNamespace(path='ok.json', size=1)] + [
            SimpleNamespace(path=kind+'/'+Path(name).name, size=size)
            for _, _, name, kind, size, _ in shots.MODELS]
        self.catalog = ops.volume(self.api, releases.CATALOG)
        self.box = self.api.Sandbox.create.return_value
        self.box.returncode = 0
        self.api.Image.from_dockerfile.return_value.build.return_value.object_id = 'im-example'

    def test_verified_volume_skips_transfer_and_rejects_drift(self):
        ops.provision(self.api, None)
        self.models.data['/ok.json'] = b'[]'
        with self.assertRaises(ValueError):
            ops.provision(self.api, None)
        self.api.Sandbox.create.assert_not_called()

    def test_new_provision_is_one_cpu_transfer(self):
        self.models.data.clear()
        self.models.iterdir = lambda *a, **kw: []
        with self.assertRaises(KeyError):
            ops.provision(self.api, None)
        self.api.Sandbox.create.assert_called_once()
        args = self.api.Sandbox.create.call_args
        self.assertNotIn('gpu', args.kwargs)
        self.assertNotIn('secrets', args.kwargs)
        self.assertEqual(args.kwargs['timeout'], 900)
        self.assertEqual(json.loads(args.args[-1]), shots.MODELS)

    def test_cli_refuses_incompatible_contract_before_upload(self):
        from tools.hybrid.providers.modal import Cloud
        built = dict(ops.build(self.api, None, HEAD), contracts={})
        key = signature(built)
        releases.write_json(self.catalog, key, built)
        with patch.dict('sys.modules', modal=self.api), patch.dict('os.environ', clear=True,
                VISUALIZER_LTX_RELEASE=key):
            with self.assertRaisesRegex(ValueError, 'Local worker'):
                Cloud().start(None, {})
        self.api.Volume.objects.create.assert_not_called()
        self.api.Sandbox.create.assert_not_called()

    def test_failed_rehearsal_never_registers(self):
        item = ops.build(self.api, None, HEAD)
        self.box.returncode = 1
        with self.assertRaises(RuntimeError):
            ops.deploy(self.api, None, HEAD, 'candidate', json.dumps(item))
        self.assertFalse(self.catalog.data)
        self.assertNotIn('gpu', self.api.Sandbox.create.call_args.kwargs)
        self.assertEqual(self.api.Sandbox.create.call_args.kwargs['timeout'], 360)
        with self.assertRaises(ValueError):
            ops.deploy(self.api, None, HEAD, 'candidate', json.dumps(dict(item, context='changed')))
        self.api.Sandbox.create.assert_called_once()

    def test_candidate_promotion_pin_and_old_release(self):
        built = ops.build(self.api, None, HEAD)
        key = signature(built)
        ops.deploy(self.api, None, HEAD, 'candidate', json.dumps(built))
        self.assertNotIn('/default.json', self.catalog.data)
        ops.deploy(self.api, None, HEAD, 'promote:'+key, '')
        self.assertEqual(releases.resolve(self.catalog, 'default', local=True), (key, built))
        newer = dict(built, image='im-new')
        ops.deploy(self.api, None, HEAD, 'candidate', json.dumps(newer))
        self.assertEqual(releases.resolve(self.catalog, 'default')[0], key)
        ops.deploy(self.api, None, HEAD, 'promote:'+signature(newer), '')
        output = ops.volume(self.api, 'visualizer-ltx-preview-9')

        def finish(*args, **kwargs):
            self.assertEqual(releases.read_json(output, 'binding')['release'], key)
            self.assertEqual(kwargs['volumes']['/weights'], 'readonly')
            self.assertTrue(kwargs['block_network'])
            self.assertEqual((kwargs['gpu'], kwargs['timeout']), ('L40S', 900))
            output.data['/preview.mp4'] = b'film'
            releases.write_json(output, 'preview', dict(size=4, inventory=shots.MODEL_ID,
                                                       sha256=hashlib.sha256(b'film').hexdigest()))
            return self.box
        self.api.Sandbox.create.reset_mock()
        self.api.Sandbox.create.side_effect = finish
        self.assertIn(key, ops.render(self.api, None, key, '9'))
        self.api.Sandbox.create.assert_called_once()
        self.api.Image.from_id.assert_called_with('im-example')
        self.catalog.data['/'+key+'.json'] = json.dumps(newer).encode()
        with self.assertRaises(ValueError):
            ops.render(self.api, None, key, '10')
        self.api.Sandbox.create.assert_called_once()
