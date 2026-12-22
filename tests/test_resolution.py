"""Offline recursive generation and recovery at explicit storyboard sizes."""
import io
import json
import shutil
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from PIL import Image, PngImagePlugin

import checkpoint_store
from tests import test_checkpoint_resume as fixtures


class ResolutionTests(unittest.TestCase):
    setUp = fixtures.RenderTests.setUp
    save_config = fixtures.RenderTests.save_config
    render = fixtures.RenderTests.render
    frames = fixtures.RenderTests.frames

    def tearDown(self):
        shutil.rmtree(self.root)

    def configure(self, size):
        Image.new('RGB', (1536, 864), (120, 30, 70)).save(self.starter)
        self.config.update(duration=.75, resolution={'width': size[0], 'height': size[1]})
        self.config['timeline'] = self.config['timeline'][:3]
        self.save_config()

    def snapshot(self, output):
        return {path.relative_to(output): (path.read_bytes(), path.stat().st_mtime_ns)
                for path in output.rglob('*') if path.is_file()}

    def assert_rejected(self, output, message):
        before = self.snapshot(output)
        with patch.object(fixtures.FakeComfy, 'request', side_effect=AssertionError('unexpected GPU request')):
            with self.assertRaisesRegex(ValueError, message):
                self.render(output, resume=True)
        self.assertEqual(self.snapshot(output), before)

    def test_native_full_hd_feedback(self):
        self.configure((1920, 1080))
        Image.new('RGB', (1920, 1080), (120, 30, 70)).save(self.starter)
        output = self.root / 'full-hd'
        run = self.render(output)
        self.assertEqual(run.upload_sizes, [(1920, 1088)] * 3)
        for path in output.glob('*.png'):
            with Image.open(path) as image:
                self.assertEqual(image.size, (1920, 1080))

    def test_recursive_uploads_and_restored_frames_match_uninterrupted(self):
        for size in ((1024, 576), (1536, 864)):
            with self.subTest(size=size):
                self.configure(size)
                baseline = self.root / f'baseline-{size[0]}'
                resumed = self.root / f'resumed-{size[0]}'
                expected = self.render(baseline)
                self.assertEqual(expected.upload_sizes, [size] * 3)
                with self.assertRaises(KeyboardInterrupt):
                    self.render(resumed, interrupt_at=2)
                actual = self.render(resumed, resume=True)
                self.assertEqual(actual.upload_sizes, [size])
                self.assertEqual(actual.samplers, expected.samplers[2:])
                self.assertEqual(self.frames(resumed), self.frames(baseline))
                checkpoint = checkpoint_store.Checkpoint(resumed)
                starter, _ = checkpoint.load()
                self.assertEqual(starter.size, size)
                self.assertEqual(checkpoint.inputs['effective_size'], list(size))
                self.assertEqual(checkpoint.inputs['source_sha256'], checkpoint_store.digest(self.starter))
                self.assertEqual(checkpoint.validate(3), 3)
                for path in resumed.glob('*.png'):
                    with Image.open(path) as image:
                        self.assertEqual(image.size, size)

    def test_changed_source_bytes_even_with_identical_pixels_and_changed_resolution(self):
        self.configure((1024, 576))
        output = self.root / 'changed'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=1)
        original = self.starter.read_bytes()
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text('comment', 'different source bytes')
        with Image.open(io.BytesIO(original)) as image:
            image.save(self.starter, pnginfo=metadata)
        self.assert_rejected(output, 'starter bytes changed')
        self.starter.write_bytes(original)
        self.config['resolution'] = {'width': 1536, 'height': 864}
        self.save_config()
        self.assert_rejected(output, 'resolution')
        del self.config['resolution']
        self.save_config()
        self.assert_rejected(output, 'resolution')

    def test_wrong_engine_dimensions_never_enter_feedback_or_checkpoint(self):
        self.configure((1024, 576))
        output = self.root / 'wrong-engine-size'
        request = fixtures.FakeComfy.request

        def wrong_size(api, req, timeout):
            if urlsplit(req.full_url).path == '/view':
                return io.BytesIO(fixtures.png_bytes(Image.new('RGB', (1536, 864))))
            return request(api, req, timeout)

        with patch.object(fixtures.FakeComfy, 'request', wrong_size):
            with self.assertRaisesRegex(ValueError, 'Generated image size'):
                self.render(output)
        self.assertEqual(self.frames(output), [])
        self.assertEqual(list((output / '.checkpoint').iterdir()), [])

    def test_foreign_or_wrong_size_tail_is_preserved(self):
        self.configure((1024, 576))
        output = self.root / 'foreign'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=2)
        checkpoint = checkpoint_store.Checkpoint(output)
        checkpoint.load()
        record = checkpoint.record(1)
        entry = json.loads(record.read_text())
        record.write_text(json.dumps(dict(entry, identity='0' * 64)))
        self.assert_rejected(output, 'identity mismatch')
        target = checkpoint.frame(1)
        Image.new('RGB', (1536, 864)).save(target)
        entry['sha256'] = checkpoint_store.digest(target)
        record.write_text(json.dumps(entry))
        self.assert_rejected(output, 'size')
        target.rename(checkpoint.directory / entry['staged'])
        self.assert_rejected(output, 'size')
        self.assertFalse(target.exists())

    def test_inconsistent_manifest_is_rejected_before_recovery(self):
        self.configure((1536, 864))
        output = self.root / 'manifest'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=1)
        manifest = output / 'checkpoint.json'
        saved = json.loads(manifest.read_text())
        saved['size'] = [1024, 576]
        manifest.write_text(json.dumps(saved))
        self.assert_rejected(output, 'effective resolution mismatch')
