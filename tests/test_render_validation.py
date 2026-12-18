from dataclasses import replace
import io
import unittest
from unittest.mock import patch

from PIL import Image

from render_settings import DEFAULT_LIMITS, RenderLimits
from render_validation import validate_image, validate_storyboard


def image(size=(64, 32), fmt='PNG'):
    buffer = io.BytesIO()
    Image.new('RGB', size, 'purple').save(buffer, fmt)
    return buffer.getvalue()


class PrivateRenderValidationTests(unittest.TestCase):
    def setUp(self):
        self.starter = image()
        self.board = {'start_image': 'start.png', 'duration': 1}

    def plan(self, **fields):
        return validate_storyboard({**self.board, **fields}, self.starter, {})

    def test_defaults_and_legacy_rounding(self):
        self.starter = image((79, 47))
        plan = self.plan()
        self.assertEqual((plan.width, plan.height), (64, 32))
        self.assertEqual((plan.generated_frames, plan.output_frames), (4, 24))
        self.assertEqual(plan.duration_seconds, 1)
        self.assertFalse(plan.interpolation)

    def test_owner_baseline_and_native_limits(self):
        self.starter = image((1536, 864))
        for width, height in ((1024, 576), (1536, 864)):
            with self.subTest(width=width):
                plan = self.plan(duration=30, resolution={'width': width, 'height': height},
                                 interpolation={'enabled': True, 'model': 'rife-v4', 'crf': 17})
                self.assertEqual((plan.width, plan.height), (width, height))
                self.assertEqual((plan.generated_frames, plan.output_frames), (120, 720))
                self.assertEqual(plan.duration_seconds, 30)
                self.assertTrue(plan.interpolation)

    def test_limits_are_trusted_and_configurable(self):
        self.assertEqual(DEFAULT_LIMITS.max_pixels, 1_327_104)
        for value in (True, 0, -1, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                RenderLimits(max_pixels=value)
        with self.assertRaises(ValueError):
            self.plan(max_pixels=99999999)
        with self.assertRaisesRegex(ValueError, 'resolution'):
            validate_storyboard(self.board, self.starter, {}, replace(DEFAULT_LIMITS, max_pixels=1024))
        larger = replace(DEFAULT_LIMITS, max_generated_frames=124, max_output_frames=744)
        plan = validate_storyboard({**self.board, 'duration': 31}, self.starter, {}, larger)
        self.assertEqual((plan.generated_frames, plan.output_frames), (124, 744))
        self.assertEqual(DEFAULT_LIMITS.max_generated_frames, 120)

    def test_oversized_target_rejected_before_resize(self):
        with patch('render_validation.fit_starter') as fit:
            with self.assertRaisesRegex(ValueError, 'resolution'):
                self.plan(resolution={'width': 16384, 'height': 8192, 'allow_upscale': True})
            fit.assert_not_called()

    def test_resolution_and_upscale_policy(self):
        for resolution in ({'width': 32, 'height': 32}, {'width': 128, 'height': 64},
                           {'width': 63, 'height': 32}, {'width': True, 'height': 32}):
            with self.subTest(resolution=resolution), self.assertRaises(ValueError):
                self.plan(resolution=resolution)
        with self.assertWarnsRegex(UserWarning, 'Upscaling'):
            plan = self.plan(resolution={'width': 128, 'height': 64, 'allow_upscale': True})
        self.assertEqual((plan.width, plan.height), (128, 64))
        self.starter = image((15, 15))
        with self.assertRaises(ValueError):
            self.plan()

    def test_generated_sequence_drives_output_count(self):
        plan = self.plan(duration=1.01, generation_fps=4, output_fps=24)
        self.assertEqual((plan.generated_frames, plan.output_frames), (5, 30))
        self.assertEqual(plan.duration_seconds, 1.25)
        with self.assertRaisesRegex(ValueError, 'Generated frame'):
            self.plan(duration=30.01)
        with self.assertRaisesRegex(ValueError, 'Output frame'):
            self.plan(duration=30.01, generation_fps=2)
        with self.assertRaisesRegex(ValueError, 'Output frame'):
            self.plan(duration=30, output_fps=25)

    def test_unified_timing_and_generation_settings(self):
        board = {'storyboard_version': 2, 'duration_bars': 2, 'music': {'bpm': 120},
                 'start_image': 'start.png', 'camera_easing': {'duration_beats': 1},
                 'adaptive_denoise': {'enabled': True},
                 'timeline': [{'bar': 1, 'seed': 42, 'prompt': 'A violet garden', 'steps': 20},
                              {'bar': 2, 'beat': 2, 'zoom': 1.02, 'reference_image': 'ref.jpg'},
                              {'seconds': 3, 'reference_image': None}]}
        plan = validate_storyboard(board, self.starter, {'ref.jpg': image(fmt='JPEG')})
        self.assertEqual((plan.generated_frames, plan.output_frames), (16, 96))
        for change in ({'music': {'bpm': 0}}, {'music': {'bpm': 120, 'modulations': []}},
                       {'timeline': [{'bar': 1, 'effects': []}]}, {'duration': 3}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_storyboard({**board, **change}, self.starter, {})

    def test_unsupported_options_and_invalid_timing(self):
        for change in ({'output': 'anything'}, {'workflow': 'run.json'}, {'audio': 'x'},
                       {'duration': True}, {'duration': float('inf')}, {'duration': '1'},
                       {'generation_fps': 0}, {'generation_fps': 31}, {'output_fps': 24.5},
                       {'output_fps': True}, {'timeline': [{}]}, {'timeline': 'bad'},
                       {'interpolation': {'enabled': True, 'rife': '/tmp/run'}},
                       {'interpolation': {'model': '../model'}}, {'interpolation': {'crf': 52}},
                       {'interpolation': {'enabled': 1}},
                       {'interpolation': {'enabled': True}, 'duration': 0.1},
                       {'interpolation': {'enabled': True}, 'output_fps': 4}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.plan(**change)

    def test_event_bounds_even_after_last_generation_time(self):
        for field, value in [('steps', 51), ('steps', True), ('seed', -1), ('seed', 2**64),
                             ('pan_x', 0.6), ('prompt', 'x' * 4097), ('cfg', float('nan')),
                             ('denoise', -1), ('reference_strength', 0), ('zoom', 0),
                             ('sampler_name', 'unknown'), ('scheduler', 'unknown'),
                             ('reference_image', 'random'), ('seconds', 1), ('seconds', -1)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.plan(timeline=[{'seconds': 0.99, 'prompt': 'test', field: value}])

    def test_image_format_decode_and_expansion_bounds(self):
        self.assertEqual(validate_image(image(fmt='JPEG'), 'x.jpeg'), (64, 32))
        for data, name in [(b'not an image', 'x.png'), (self.starter, 'x.jpg'),
                           (self.starter[:-10], 'x.png'), (image(fmt='GIF'), 'x.gif'),
                           (self.starter + b'extra', 'x.png')]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_image(data, name)
        with self.assertRaisesRegex(ValueError, 'dimensions'):
            validate_image(self.starter, 'x.png', replace(DEFAULT_LIMITS, max_source_pixels=100))
        with self.assertRaisesRegex(ValueError, 'byte'):
            validate_image(self.starter, 'x.png', replace(DEFAULT_LIMITS, max_image_bytes=8))
        with self.assertRaises(ValueError):
            validate_storyboard({**self.board, 'timeline': [
                {'seconds': 0, 'reference_image': 'ref.png'}]}, self.starter, {'ref.png': b'bad'})

    def test_compressed_png_metadata_rejected_before_decode(self):
        from PIL.PngImagePlugin import PngInfo
        metadata = PngInfo()
        metadata.add_text('private', 'x' * 10000, zip=True)
        stream = io.BytesIO()
        Image.new('RGB', (32, 32)).save(stream, 'PNG', pnginfo=metadata)
        with patch('render_validation.Image.open') as decoder:
            with self.assertRaisesRegex(ValueError, 'metadata'):
                validate_image(stream.getvalue(), 'x.png')
            decoder.assert_not_called()


if __name__ == '__main__':
    unittest.main()
