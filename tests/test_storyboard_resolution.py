"""Offline regression coverage for storyboard sizing and starter pixels."""
import io
import unittest
import warnings

from PIL import Image, ImageOps

import chain_flux as renderer
from storyboard_resolution import fit_starter, parse_resolution


def png(image):
    stream = io.BytesIO()
    image.save(stream, format='PNG')
    stream.seek(0)
    return stream


def pattern(size):
    # Asymmetric channels and transparency expose cropping and conversion changes.
    ramp = Image.linear_gradient('L').resize(size)
    return Image.merge('RGBA', (ramp, ImageOps.flip(ramp),
                                ImageOps.invert(ramp), ramp))


def settings(width, height, **extra):
    return parse_resolution({'resolution': dict(width=width, height=height, **extra)})


class StoryboardResolutionTests(unittest.TestCase):
    def assertPixels(self, actual, expected):
        self.assertEqual(actual.mode, 'RGB')
        self.assertEqual(actual.size, expected.size)
        self.assertEqual(actual.tobytes(), expected.tobytes())

    def test_omitted_resolution_preserves_legacy_fitting(self):
        self.assertIsNone(parse_resolution({'start_image': 'starter.png'}))
        for size in ((79, 53), (65, 95), (80, 64)):
            for mode in ('RGBA', 'RGB', 'L'):
                with self.subTest(size=size, mode=mode):
                    image = pattern(size).convert(mode)
                    target = tuple(d // 16 * 16 for d in size)
                    expected = ImageOps.fit(image.convert('RGB'), target,
                                            Image.Resampling.LANCZOS,
                                            centering=(0.5, 0.5))
                    self.assertPixels(renderer.fit_starter(png(image)), expected)
                    self.assertPixels(fit_starter(png(image), parse_resolution({})), expected)

    def test_invalid_resolution_objects(self):
        for value in (None, False, 1024, '1024x576', [1024, 576], {},
                      {'width': 1024}, {'height': 576},
                      {'width': 1024, 'height': 576, 'crop': True}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'resolution'):
                parse_resolution({'resolution': value})

    def test_dimensions_are_strict_positive_multiples_of_sixteen(self):
        for key in ('width', 'height'):
            for value in (None, False, True, 0, -16, 15, 17, 16.0, '16', [], {}):
                values = {'width': 1024, 'height': 576}
                values[key] = value
                with self.subTest(key=key, value=value), self.assertRaisesRegex(
                        ValueError, f'resolution.{key}'):
                    parse_resolution({'resolution': values})
        self.assertEqual(settings(16, 16), (16, 16, False))

    def test_upscale_permission_requires_boolean(self):
        for value in (None, 0, 1, 'true', [], {}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'allow_upscale'):
                settings(1024, 576, allow_upscale=value)

    def test_native_and_downscaled_pixels(self):
        source = pattern((1536, 864))
        rgb = source.convert('RGB')
        with warnings.catch_warnings():
            warnings.simplefilter('error', UserWarning)
            native = renderer.fit_starter(png(source), settings(1536, 864))
            reduced = renderer.fit_starter(png(source), settings(1024, 576))
        self.assertPixels(native, rgb)
        self.assertPixels(reduced, rgb.resize((1024, 576), Image.Resampling.LANCZOS))

    def test_exact_aspect_ratio_required_before_resizing(self):
        for size in ((1535, 864), (1536, 865), (576, 1024), (512, 512)):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, 'aspect ratio'):
                fit_starter(png(pattern(size)), settings(1024, 576, allow_upscale=True))

    def test_upscaling_requires_opt_in_and_warns(self):
        source = pattern((128, 72))
        for resolution in (settings(256, 144), settings(256, 144, allow_upscale=False)):
            with self.assertRaisesRegex(ValueError, 'allow_upscale'):
                fit_starter(png(source), resolution)
        with self.assertWarnsRegex(UserWarning, 'Upscaling starter from 128x72 to 256x144'):
            actual = fit_starter(png(source), settings(256, 144, allow_upscale=True))
        self.assertPixels(actual, source.convert('RGB').resize(
            (256, 144), Image.Resampling.LANCZOS))


if __name__ == '__main__':
    unittest.main()
