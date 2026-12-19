"""Exercise private input pinning with the experiment's timing and sizes."""
import io
import json
import os
import unittest

from PIL import Image

from tests import test_render_inputs as fixtures


@unittest.skipUnless(hasattr(os, 'O_NOFOLLOW'), 'Requires Linux-style directory access')
class OfflineInputTests(unittest.TestCase):
    setUp = fixtures.PrivateBundleTests.setUp
    write_bundle = fixtures.PrivateBundleTests.write_bundle
    write_manifest = fixtures.PrivateBundleTests.write_manifest
    validate = fixtures.PrivateBundleTests.validate

    def configure(self, size):
        starter = io.BytesIO()
        Image.new('RGB', (1536, 864), 'purple').save(starter, 'PNG')
        self.files['starter.png'] = starter.getvalue()
        self.board.update(duration=30, generation_fps=4, output_fps=24,
                          resolution={'width': size[0], 'height': size[1]},
                          interpolation={'enabled': True, 'model': 'rife-v4', 'crf': 17})
        self.files['board.json'] = json.dumps(self.board).encode()
        self.write_bundle()

    def test_changed_bundle_members_fail_before_output_creation(self):
        self.configure((1024, 576))
        pinned = self.validate()
        for name, replacement in (
                ('board.json', json.dumps({**self.board, 'duration': 29}).encode()),
                ('starter.png', fixtures.png('green')),
                ('refs/one.png', fixtures.png('orange'))):
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(replacement)
                try:
                    with self.assertRaisesRegex(ValueError, 'SHA-256'):
                        self.validate(expected_manifest_sha256=pinned.manifest_sha256)
                    self.assertFalse(self.output.exists())
                finally:
                    path.write_bytes(self.files[name])
        self.assertEqual(self.validate(expected_manifest_sha256=pinned.manifest_sha256).plan,
                         pinned.plan)

    def test_rehashed_resolution_change_requires_a_new_pin(self):
        self.configure((1024, 576))
        first = self.validate()
        self.configure((1536, 864))
        with self.assertRaises(ValueError):
            self.validate(expected_manifest_sha256=first.manifest_sha256)
        second = self.validate()
        self.assertNotEqual(first.manifest_sha256, second.manifest_sha256)
        for name in ('starter.png', 'refs/one.png'):
            self.assertEqual(first.hashes[name], second.hashes[name])
        for bundle, size in ((first, (1024, 576)), (second, (1536, 864))):
            self.assertEqual((bundle.plan.width, bundle.plan.height), size)
            self.assertEqual((bundle.plan.generated_frames, bundle.plan.output_frames), (120, 720))
            self.assertEqual(bundle.plan.duration_seconds, 30)
            self.assertTrue(bundle.plan.interpolation)
        self.assertFalse(self.output.exists())

    def test_correct_hashes_do_not_authorize_invalid_settings(self):
        self.configure((1536, 864))
        for change in ({'duration': 31}, {'generation_fps': 0},
                       {'resolution': {'width': 1024, 'height': 575}},
                       {'resolution': {'width': 1024, 'height': 512}},
                       {'resolution': {'width': 1792, 'height': 1008, 'allow_upscale': True}}):
            with self.subTest(change=change):
                self.files['board.json'] = json.dumps({**self.board, **change}).encode()
                self.write_bundle()
                with self.assertRaises(ValueError):
                    self.validate()
                self.assertFalse(self.output.exists())
