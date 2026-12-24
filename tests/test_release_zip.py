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
