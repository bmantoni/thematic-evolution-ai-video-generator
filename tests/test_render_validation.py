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

    def test_unified_feedback_pulses(self):
        def validate(**changes):
            effect = dict(stage='pre_flux', effect='hue_pulse', strength=18,
                          attack_beats=1, decay_beats=4)
            effect.update(changes)
            return self.plan(storyboard_version=2, music=dict(bpm=130),
                             timeline=[dict(bar=1, effects=[effect])])

        self.assertEqual(validate().generated_frames, 4)
        self.assertEqual(validate(effect='saturation_pulse', strength=.6).generated_frames, 4)
        for changes in (dict(stage='unknown'), dict(effect='bloom_pulse'), dict(decay_beats=0),
                        dict(strength=float('nan')), dict(path='other')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate(**changes)

    def test_combined_generation_and_finishing(self):
        music = dict(bpm=120, bloom_persistence_seconds=.375,
                     exclude_ranges=[[{'bar': 2}, {'bar': 3}]],
                     modulations=[dict(every_bars=1, effect='brightness_pulse', strength=.4)])
        entry = dict(bar=1, seed_mode='random', effects=[
            dict(stage='pre_flux', effect='hue_pulse', strength=18),
            dict(effect='bloom_pulse', strength=21, attack_beats=2, decay_beats=8)])
        def check(**changes):
            return self.plan(storyboard_version=2, music={**music, **changes}, timeline=[entry])
        self.assertEqual(check().generated_frames, 4)
        rule = music['modulations'][0]
        for invalid in (dict(every_bars=0), dict(effect='unknown'), dict(stage='pre_flux'),
                        dict(strength=float('nan')), dict(path='external')):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check(modulations=[{**rule, **invalid}])
        with self.assertRaises(ValueError):
            check(bloom_persistence_seconds=-1)

    def test_decimal_generation_count_at_integer_boundary(self):
        self.assertEqual(self.plan(duration=100, generation_fps=1.1, output_fps=2).generated_frames, 110)
        self.assertEqual(self.plan(duration=100.01, generation_fps=1.1, output_fps=2).generated_frames, 111)

    def test_schedule_checks_each_frame_and_inherited_steps(self):
        for denoise in (0, 5e-324, .00999):
            with self.subTest(denoise=denoise), self.assertRaisesRegex(ValueError, 'schedule'):
                self.plan(timeline=[dict(seconds=0, steps=10, denoise=denoise)])
        timeline = [dict(seconds=0, steps=10, denoise=.01)]
        self.assertEqual(self.plan(timeline=timeline).generated_frames, 4)
        with self.assertRaisesRegex(ValueError, 'schedule limit at frame 2'):
            self.plan(timeline=timeline + [dict(seconds=.5, steps=11)])

    def test_adaptive_schedule_rejects_decay_but_honors_retrigger(self):
        adaptive = dict(enabled=True, baseline=0, decay_rate=20, hold_seconds=0)
        timeline = [dict(seconds=0, denoise=1, steps=10)]
        with self.assertRaisesRegex(ValueError, 'schedule limit at frame 1'):
            self.plan(timeline=timeline, adaptive_denoise=adaptive)
        self.plan(timeline=timeline + [dict(seconds=i/4, denoise=1) for i in range(1, 4)],
                  adaptive_denoise=adaptive)

    def test_defaults_and_legacy_rounding(self):
        self.starter = image((79, 47))
        plan = self.plan()
        self.assertEqual((plan.width, plan.height), (64, 32))
        self.assertEqual((plan.generated_frames, plan.output_frames), (4, 24))
        self.assertEqual(plan.duration_seconds, 1)
        self.assertFalse(plan.interpolation)

    def test_preview_only_half_frame_rounds_up(self):
        for settings in ({}, {'interpolation': {'enabled': False}}):
            with self.subTest(settings=settings):
                plan = self.plan(duration=.5, generation_fps=2, output_fps=1, **settings)
                self.assertEqual((plan.generated_frames, plan.output_frames), (1, 1))
                self.assertEqual(plan.duration_seconds, 1)
                self.assertFalse(plan.interpolation)
        with self.assertRaisesRegex(ValueError, 'frame count'):
            self.plan(duration=.25, generation_fps=4, output_fps=1)
        with self.assertRaises(ValueError):
            self.plan(duration=.5, generation_fps=2, output_fps=1,
                      interpolation={'enabled': True})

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

    def test_native_minute(self):
        self.starter = image((1920, 1080))
        size = dict(width=1920, height=1080)
        plan = self.plan(duration=60, resolution=size)
        self.assertEqual((plan.generated_frames, plan.output_frames), (240, 1440))
        with self.assertRaises(ValueError):
            self.plan(duration=60.25, resolution=size)

    def test_limits_are_trusted_and_configurable(self):
        self.assertEqual(DEFAULT_LIMITS.max_pixels, 2_073_600)
        for value in (True, 0, -1, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                RenderLimits(max_pixels=value)
        with self.assertRaises(ValueError):
            self.plan(max_pixels=99999999)
        with self.assertRaisesRegex(ValueError, 'resolution'):
            validate_storyboard(self.board, self.starter, {}, replace(DEFAULT_LIMITS, max_pixels=1024))
        larger = replace(DEFAULT_LIMITS, max_generated_frames=244, max_output_frames=1464)
        plan = validate_storyboard({**self.board, 'duration': 61}, self.starter, {}, larger)
        self.assertEqual((plan.generated_frames, plan.output_frames), (244, 1464))
        self.assertEqual(DEFAULT_LIMITS.max_generated_frames, 240)

    def test_inherited_sampling_limits_apply_before_delayed_overrides(self):
        for key, value, limits in (
                ('steps', 10, replace(DEFAULT_LIMITS, max_steps=10)),
                ('prompt', 'short', replace(DEFAULT_LIMITS, max_prompt_bytes=5))):
            for timeline in ([], [{'seconds': .25, key: value}]):
                with self.subTest(key=key, timeline=timeline), self.assertRaisesRegex(ValueError, key):
                    validate_storyboard({**self.board, 'timeline': timeline}, self.starter, {}, limits)
            with self.subTest(key=key, override='immediate'):
                board = {**self.board, 'timeline': [{'seconds': 0, key: value}]}
                self.assertEqual(validate_storyboard(board, self.starter, {}, limits).generated_frames, 4)

    def test_effective_sampling_uses_sorted_events_and_independent_fields(self):
        limits = replace(DEFAULT_LIMITS, max_steps=10, max_prompt_bytes=5)
        board = {**self.board, 'timeline': [
            {'seconds': .5, 'steps': 8}, {'seconds': 0, 'prompt': 'short'},
            {'seconds': 0, 'steps': 10}, {'seconds': .25, 'prompt': 'blue'}]}
        self.assertEqual(validate_storyboard(board, self.starter, {}, limits).generated_frames, 4)
        board['timeline'][2]['seconds'] = .25
        with self.assertRaisesRegex(ValueError, 'steps'):
            validate_storyboard(board, self.starter, {}, limits)

    def test_jpeg_rejects_concatenation_and_disguised_trailing_bytes(self):
        jpeg = image(fmt='JPEG')
        for tail in (jpeg, b'payload\xff\xd9', b'\xff\xd9', b'payload'):
            with self.subTest(length=len(tail)), self.assertRaisesRegex(ValueError, 'JPEG'):
                validate_image(jpeg + tail, 'start.jpg')
        for malformed in (jpeg[:-2], jpeg[:2] + b'\xff\xfe\x00\x01' + jpeg[2:],
                          jpeg[:2] + b'\xff\xfe\xff\xff' + jpeg[2:]):
            with self.assertRaisesRegex(ValueError, 'JPEG'):
                validate_image(malformed, 'start.jpg')

    def test_jpeg_accepts_progressive_scans_and_embedded_marker_bytes(self):
        buffer = io.BytesIO()
        Image.new('RGB', (64, 32), 'purple').save(buffer, 'JPEG', progressive=True)
        jpeg = buffer.getvalue()
        # A legal comment segment containing FF D9 is not the image ending.
        commented = jpeg[:2] + b'\xff\xfe\x00\x06a\xff\xd9b' + jpeg[2:]
        self.assertEqual(validate_image(commented, 'start.jpeg'), (64, 32))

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

    def test_preview_rate_must_survive_ffmpeg_rational_parsing(self):
        with self.assertRaisesRegex(ValueError, 'generation_fps'):
            self.plan(duration=.6, generation_fps=4.000000001, output_fps=2)
        plan = self.plan(duration=1, generation_fps=2.4, output_fps=2)
        self.assertEqual((plan.generated_frames, plan.output_frames), (3, 3))
        self.assertEqual(plan.duration_seconds, 1.5)

    def test_generated_sequence_drives_output_count(self):
        plan = self.plan(duration=1.01, generation_fps=4, output_fps=24)
        self.assertEqual((plan.generated_frames, plan.output_frames), (5, 30))
        self.assertEqual(plan.duration_seconds, 1.25)
        with self.assertRaisesRegex(ValueError, 'Generated frame'):
            self.plan(duration=60.01)
        with self.assertRaisesRegex(ValueError, 'Output frame'):
            self.plan(duration=60.01, generation_fps=2)
        with self.assertRaisesRegex(ValueError, 'Output frame'):
            self.plan(duration=60, output_fps=25)

    def test_references_must_reach_a_generated_frame(self):
        def validate(*timeline):
            return validate_storyboard(dict(self.board, generation_fps=4, timeline=list(timeline)),
                                       self.starter, {'ref.png': image()})

        last = dict(seconds=.75, reference_image='ref.png')
        late = dict(seconds=.9, reference_image='ref.png')
        clear = dict(seconds=.75, reference_image=None)
        for events in [(late,), (last, clear), (clear, dict(seconds=.6, reference_image='ref.png'))]:
            with self.subTest(events=events), self.assertRaisesRegex(ValueError, 'Every declared reference'):
                validate(*events)
        self.assertEqual(validate(clear, last).generated_frames, 4)
        self.assertEqual(validate(last, late).generated_frames, 4)
        self.assertEqual(validate(dict(seconds=0, reference_image='ref.png'), clear).generated_frames, 4)
        with self.assertRaisesRegex(ValueError, 'declared private reference'):
            validate(last, dict(late, reference_image='unknown.png'))

    def test_unified_timing_and_generation_settings(self):
        board = {'storyboard_version': 2, 'duration_bars': 2, 'music': {'bpm': 120},
                 'start_image': 'start.png', 'camera_easing': {'duration_beats': 1},
                 'adaptive_denoise': {'enabled': True},
                 'timeline': [{'bar': 1, 'seed': 42, 'prompt': 'A violet garden', 'steps': 20},
                              {'bar': 2, 'beat': 2, 'zoom': 1.02, 'reference_image': 'ref.jpg'},
                              {'seconds': 3, 'reference_image': None}]}
        plan = validate_storyboard(board, self.starter, {'ref.jpg': image(fmt='JPEG')})
        self.assertEqual((plan.generated_frames, plan.output_frames), (16, 96))
        for change in ({'music': {'bpm': 0}}, {'music': {'bpm': 120, 'modulations': [{}]}},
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
