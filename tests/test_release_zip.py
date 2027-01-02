import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import cloud_render as cli, engine_registry as registry, package_release as package
from tests.test_engine_releases import private_candidate, private_v2


class ReleaseZip(unittest.TestCase):
    def test_extracted_client_resolves_tag_and_default_without_git(self):
        release = private_candidate()
        prior = private_v2()
        state = registry.promote(registry.register(registry.initial(), prior), release)
        version = 'v9.0.0'
        commit = 'a' * 40
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'engine-versions.json').write_text(json.dumps({
                version: state['default'], 'v1.3.0': registry.digest(prior)}))
            with (patch.object(cli, 'ROOT', root), patch.object(cli, 'package', return_value=b'runner'),
                  patch.object(registry, 'git', side_effect=AssertionError),
                  patch.object(registry, 'urlopen') as fetch):
                for selector, expected in ((version, release), ('default', release), ('v1.3.0', prior)):
                    fetch.side_effect = [io.BytesIO(json.dumps({'object': {'sha': commit}}).encode()),
                                         io.BytesIO(json.dumps(state).encode())]
                    _, pin = cli.select_engine(False, selector)
                    self.assertEqual(pin['release'], registry.digest(expected))
                    self.assertEqual(pin['registry'], commit)
                    self.assertTrue(fetch.call_args.args[0].full_url.endswith('?ref=' + commit))
                with self.assertRaisesRegex(ValueError, 'Unknown engine version'):
                    cli.select_engine(False, 'v0.0.0')

    def test_unreachable_registry_fails_closed(self):
        with patch.object(registry, 'urlopen', side_effect=TimeoutError):
            with self.assertRaisesRegex(ValueError, 'public engine registry'):
                registry.read_public()

    def test_mismatched_engine_blocks_packaging(self):
        release = private_candidate()
        state = registry.promote(registry.initial(), release)
        with zipfile.ZipFile(io.BytesIO(), 'w') as archive:
            archive.writestr('RELEASE-NOTES.md', '# v9.0.0')
            archive.writestr('engine-versions.json', json.dumps({'v9.0.0': state['default']}))
            for name in release['files']:
                archive.writestr(package.source_path(name), b'wrong')
            with self.assertRaisesRegex(ValueError, 'differs'):
                package.verify_payload(archive, '', 'v9.0.0', state)


class HybridReleaseZip(unittest.TestCase):
    def test_public_links_and_tag(self):
        root = package.ROOT
        version = 'v2.0.0'
        notes = (root/'RELEASE-NOTES.md').read_text(encoding='utf8')
        self.assertIn(version, notes.splitlines()[0].split())
        video = 'https://youtu.be/X_WO8QgdEOU'
        self.assertIn(video, notes)
        self.assertIn(video, (root/'README.md').read_text(encoding='utf8').split('## ')[0])
        self.assertIn(video, (root/'samples/README.md').read_text(encoding='utf8'))
        for path in ('samples/porcelain-passage.json', 'samples/starters/wolf1.png'):
            self.assertIn(f'/blob/{version}/{path}', notes)
            self.assertTrue((root/path).is_file())

    def test_package_uses_archived_inputs(self):
        from tools.hybrid import deployment as ops
        from tools.hybrid.files import signature
        from tools.hybrid.providers import releases, shots
        from tests.test_hybrid_deployment import Volume

        catalog = Volume()
        with tempfile.TemporaryDirectory() as tmp:
            item = releases.descriptor('a'*40, 'im-test', ops.stage(Path(tmp)))
        key = signature(item)
        releases.write_json(catalog, key, item)
        files = {name: (package.ROOT/name).read_bytes() for name in ops.CONTEXT}
        files['tools/hybrid/models.json'] = (package.ROOT/'tools/hybrid/models.json').read_bytes()
        files['tools/hybrid/versions.json'] = json.dumps({'v2.0.0': key}).encode()
        with patch.object(releases, 'VERSIONS') as versions:
            versions.read_bytes.return_value = files['tools/hybrid/versions.json']
            self.assertEqual(releases.resolve(catalog, 'v2.0.0', local=True)[0], key)
            with self.assertRaisesRegex(ValueError, 'Unknown hybrid version'):
                releases.resolve(catalog, 'v9.9.9', local=True)

        def verify(**changed):
            with zipfile.ZipFile(io.BytesIO(), 'w') as archive:
                for name, data in {**files, **changed}.items():
                    archive.writestr('app/'+name, data)
                return package.verify_hybrid(archive, 'app/', 'v2.0.0', catalog)

        self.assertEqual(verify(), key)
        for name in ('tools/ltx/worker.py', 'samples/starters/wolf1.png', 'deploy/hybrid/Dockerfile'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'differ'):
                verify(**{name: b'changed'})
        with self.assertRaisesRegex(ValueError, 'differ'):
            verify(**{'tools/hybrid/models.json': files['tools/hybrid/models.json'].replace(
                shots.MODELS[0][-1].encode(), b'0'*64)})
        with self.assertRaisesRegex(ValueError, 'immutable'):
            verify(**{'tools/hybrid/versions.json': b'{"v2.0.0":"default"}'})
