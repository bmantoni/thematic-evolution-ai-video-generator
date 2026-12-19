import hashlib
import io
import json
import os
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from redux_reference import References
from render_inputs import validate_bundle
from render_settings import DEFAULT_LIMITS


def png(color='red'):
    buffer = io.BytesIO()
    Image.new('RGB', (64, 32), color).save(buffer, 'PNG')
    return buffer.getvalue()


@unittest.skipUnless(hasattr(os, 'O_NOFOLLOW'), 'Requires Linux-style directory access')
class PrivateBundleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.parent = Path(temporary.name).resolve()
        self.root = self.parent / 'bundle'
        self.root.mkdir()
        self.output = self.parent / 'job'
        (self.root / 'refs').mkdir()
        self.board = {'duration': 1, 'start_image': 'starter.png',
                      'timeline': [{'seconds': 0, 'reference_image': 'refs/one.png'}]}
        self.files = {'starter.png': png(), 'refs/one.png': png('blue'),
                      'board.json': json.dumps(self.board).encode()}
        self.manifest = {'version': 1, 'storyboard': 'board.json', 'starter': 'starter.png',
                         'references': ['refs/one.png']}
        self.write_bundle()

    def write_bundle(self):
        for name, data in self.files.items():
            (self.root / name).write_bytes(data)
        self.manifest['sha256'] = {name: hashlib.sha256(data).hexdigest()
                                   for name, data in self.files.items()}
        self.write_manifest()

    def write_manifest(self):
        (self.root / 'manifest.json').write_text(json.dumps(self.manifest), encoding='utf-8')

    def validate(self, **kwargs):
        return validate_bundle(self.root, self.output, **kwargs)

    def test_snapshot_and_private_redux_never_reopen_inputs(self):
        result = self.validate()
        self.assertFalse(self.output.exists())
        self.assertEqual(result.output, self.output)
        self.assertEqual(result.storyboard, self.board)
        self.assertEqual(dict(result.hashes), self.manifest['sha256'])
        self.assertEqual(self.validate(expected_manifest_sha256=result.manifest_sha256).plan,
                         result.plan)
        result.storyboard['duration'] = 99
        self.assertEqual(result.storyboard['duration'], 1)
        (self.root / 'refs/one.png').unlink()
        refs = References(result.storyboard, self.root, self.output,
                          declared_assets=result.references)
        refs.apply(self.board['timeline'][0], 0)
        self.assertEqual(refs.active['sha256'], result.hashes['refs/one.png'])
        for request in ('random', 'starter.png', str(self.root / 'starter.png')):
            with self.subTest(request=request), self.assertRaises(ValueError):
                refs.apply({'reference_image': request}, 1)
        with self.assertRaises(TypeError):
            result.references['new.png'] = b''

    def test_hash_mismatch_and_changed_manifest(self):
        first = self.validate()
        (self.root / 'starter.png').write_bytes(png('green'))
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            self.validate()
        self.files['starter.png'] = png('green')
        self.write_bundle()
        with self.assertRaisesRegex(ValueError, 'Pinned'):
            self.validate(expected_manifest_sha256=first.manifest_sha256)

    def test_unsafe_names(self):
        for name in ('../x.png', '/tmp/x.png', 'x\\y.png', 'C:/x.png', 'refs//one.png',
                     'refs/./one.png', 'refs/../one.png', '.hidden.png', 'data:image/png'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.manifest['references'] = [name]
                self.write_manifest()
                self.validate()

    def test_exact_manifest_inventory(self):
        for change in ({'version': True}, {'limits': {}}, {'references': []},
                       {'references': ['refs/one.png', 'refs/one.png']}, {'sha256': {}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                (self.root / 'manifest.json').write_text(json.dumps({**self.manifest, **change}),
                                                         encoding='utf-8')
                self.validate()

    def test_extra_missing_and_non_regular_files(self):
        extra = self.root / 'extra.py'
        extra.write_bytes(b'pass')
        with self.assertRaisesRegex(ValueError, 'Undeclared'):
            self.validate()
        extra.unlink()
        extra.mkdir()
        with self.assertRaisesRegex(ValueError, 'Undeclared'):
            self.validate()
        extra.rmdir()
        starter = self.root / 'starter.png'
        starter.unlink()
        with self.assertRaisesRegex(ValueError, 'Missing'):
            self.validate()
        if hasattr(os, 'mkfifo'):
            os.mkfifo(starter)
            with self.assertRaises(ValueError):
                self.validate()

    def test_links(self):
        outside = self.parent / 'outside.png'
        outside.write_bytes(self.files['starter.png'])
        starter = self.root / 'starter.png'
        starter.unlink()
        starter.symlink_to(outside)
        with self.assertRaises(ValueError):
            self.validate()
        starter.unlink()
        os.link(outside, starter)
        with self.assertRaises(ValueError):
            self.validate()
        starter.unlink()
        starter.write_bytes(self.files['starter.png'])
        (self.root / 'refs').rename(self.parent / 'elsewhere')
        (self.root / 'refs').symlink_to(self.parent / 'elsewhere', target_is_directory=True)
        with self.assertRaises(ValueError):
            self.validate()

    def test_output_isolation(self):
        alias = self.parent / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        for path in (self.root, self.parent, self.root / 'job', alias / 'job',
                     self.parent / 'missing' / 'job'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate_bundle(self.root, path)
        self.output.mkdir()
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.validate()

    def test_json_limits_and_duplicate_keys(self):
        for data in (b'{"duration":1,"duration":2,"start_image":"starter.png"}',
                     b'{"duration":NaN}', b'{"duration":1e999}', b'\xff',
                     b'{"x":' + b'[' * 30 + b']' * 30 + b'}', b'[]'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.files['board.json'] = data
                self.write_bundle()
                self.validate()
        (self.root / 'manifest.json').write_bytes(b'{"version":1,"version":1}')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            self.validate()

    def test_independent_byte_and_node_caps(self):
        for key in ('max_manifest_bytes', 'max_storyboard_bytes', 'max_bundle_bytes',
                    'max_image_bytes', 'max_json_nodes'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.validate(limits=replace(DEFAULT_LIMITS, **{key: 8}))

    def test_declared_paths_must_match_storyboard(self):
        for key, value in [('start_image', '../starter.png'), ('output', '/tmp/out'),
                           ('timeline', [{'seconds': 0, 'reference_image': 'random'}]),
                           ('timeline', [{'seconds': 0, 'reference_image': '../one.png'}]),
                           ('timeline', [])]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.files['board.json'] = json.dumps({**self.board, key: value}).encode()
                self.write_bundle()
                self.validate()


if __name__ == '__main__':
    unittest.main()
