"""Regression tests for interrupted generation and independent interpolation."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from PIL import Image

import chain_flux as renderer
import checkpoint_store
import interpolate_frames

WORKFLOW = Path(renderer.__file__).with_name('flux-fp16-image-to-image.json')


def png_bytes(image):
    stream = io.BytesIO()
    image.save(stream, format='PNG')
    return stream.getvalue()


class FakeComfy:
    def __init__(self, interrupt_at=None):
        self.interrupt_at = interrupt_at
        self.samplers = []
        self.prompts = []
        self.input = None
        self.upload_sizes = []

    def request(self, request, timeout):
        path = urlsplit(request.full_url).path
        if path == '/upload/image':
            payload = request.data.split(b'\r\n\r\n', 1)[1]
            self.input = Image.open(io.BytesIO(payload)).convert('RGB')
            self.upload_sizes.append(self.input.size)
            return io.BytesIO(b'{"name":"input.png"}')
        if path == '/prompt':
            if len(self.samplers) == self.interrupt_at:
                raise KeyboardInterrupt
            graph = json.loads(request.data)['prompt']
            self.samplers.append(graph['56:52']['inputs'])
            self.prompts.append(graph['56:51']['inputs']['text'])
            return io.BytesIO(b'{"prompt_id":"job"}')
        if path == '/history/job':
            return io.BytesIO(b'{"job":{"outputs":{"9":{"images":[{"filename":"raw.png"}]}}}}')
        if path == '/view':
            sampler = self.samplers[-1]
            tone = sampler['seed'] % 256, round(sampler['denoise'] * 255), 180
            result = Image.blend(self.input, Image.new('RGB', self.input.size, tone), .75)
            return io.BytesIO(png_bytes(result))
        raise AssertionError(path)


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='flux-checkpoint-test-'))
        self.starter = self.root / 'input.png'
        Image.new('RGB', (32, 32), (120, 30, 70)).save(self.starter)
        self.storyboard = self.root / 'test.json'
        self.config = {
            'start_image': str(self.starter),
            'duration': 2, 'generation_fps': 4, 'output_fps': 24,
            'adaptive_denoise': {'enabled': True, 'hold_seconds': .25},
            'timeline': [
                {'seconds': 0, 'seed': 123, 'seed_mode': 'fixed', 'color_coherence': .7},
                {'seconds': .25, 'seed_mode': 'increment', 'denoise': .85, 'prompt': 'geometry'},
                {'seconds': .5, 'seed_mode': 'random', 'color_reference': 'current'},
                {'seconds': 1, 'prompt': 'spirals', 'pan_y': -.005},
                {'seconds': 1.5, 'color_reference': 'original'},
            ],
        }
        self.save_config()

    def save_config(self):
        self.storyboard.write_text(json.dumps(self.config), encoding='utf-8')

    def render(self, output, *, resume=False, interrupt_at=None):
        api = FakeComfy(interrupt_at)
        args = ['chain_flux.py', '--storyboard', str(self.storyboard),
                '--workflow', str(WORKFLOW), '--output', str(output)]
        if resume:
            args.append('--resume')
        with patch.object(sys, 'argv', args), patch.object(renderer.shutil, 'which', return_value=None), \
                patch.object(renderer.urllib.request, 'urlopen', side_effect=api.request):
            renderer.main()
        return api

    def frames(self, output):
        return [path.read_bytes() for path in sorted(output.glob('frame_*.png'))]

    def test_resume_before_and_after_palette_events_matches_uninterrupted(self):
        baseline = self.root / 'baseline'
        expected = self.render(baseline)
        for stop in (0, 2, 3, 5, 6, 7):
            with self.subTest(stop=stop):
                output = self.root / f'interrupted-{stop}'
                with self.assertRaises(KeyboardInterrupt):
                    self.render(output, interrupt_at=stop)
                before = [(path, path.stat().st_mtime_ns) for path in output.glob('frame_*.png')]
                actual = self.render(output, resume=True)
                self.assertEqual(actual.samplers, expected.samplers[stop:])
                self.assertEqual(actual.prompts, expected.prompts[stop:])
                self.assertEqual(self.frames(output), self.frames(baseline))
                self.assertEqual([path.stat().st_mtime_ns for path, _ in before],
                                 [mtime for _, mtime in before])

    def test_recovers_png_staged_before_publication(self):
        output = self.root / 'pending'
        real_publish = checkpoint_store.publish

        def interrupt(source, target):
            if target.name == 'frame_000002.png':
                raise KeyboardInterrupt
            real_publish(source, target)

        with patch.object(checkpoint_store, 'publish', side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.render(output)
        self.assertFalse((output / 'frame_000002.png').exists())
        self.assertEqual(len(self.render(output, resume=True).samplers), 5)
        self.assertEqual(len(self.frames(output)), 8)

    def test_corrupt_tail_is_preserved_and_regenerated(self):
        output = self.root / 'corrupt'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=3)
        (output / 'frame_000002.png').write_bytes(b'incomplete')
        self.assertEqual(len(self.render(output, resume=True).samplers), 6)
        self.assertEqual(len(self.frames(output)), 8)
        [quarantined] = (output / '.checkpoint').glob('quarantine-*-frame_000002.png')
        self.assertEqual(quarantined.read_bytes(), b'incomplete')

    def test_interior_corruption_preserves_later_frames(self):
        output = self.root / 'interior'
        self.render(output)
        (output / 'frame_000002.png').write_bytes(b'incomplete')
        before = self.frames(output)
        with self.assertRaisesRegex(ValueError, 'Invalid frame 2'):
            self.render(output, resume=True)
        self.assertEqual(self.frames(output), before)

    def test_existing_outputs_and_configuration_are_protected(self):
        output = self.root / 'existing'
        self.render(output)
        before = self.frames(output)
        with self.assertRaises(FileExistsError):
            self.render(output)
        self.config['timeline'][0]['seed'] += 1
        self.save_config()
        with self.assertRaisesRegex(ValueError, 'Incompatible resume configuration: plan'):
            self.render(output, resume=True)
        self.assertEqual(self.frames(output), before)

    def test_missing_frame_with_later_outputs_is_rejected(self):
        output = self.root / 'gap'
        self.render(output)
        path = output / 'frame_000002.png'
        path.rename(output / 'held.png')
        with self.assertRaisesRegex(ValueError, 'Invalid frame 2'):
            self.render(output, resume=True)
        self.assertFalse(path.exists())

    def copy_controller_inventory(self, source, destination, count):
        # Mirror deploy/proof/render_job.py checkpoint_names without importing
        # deployment dependencies or carrying any extra local run files.
        names = ['checkpoint.json', 'workflow.json', 'plan.json', 'starter.png', 'run_config.json']
        for index in range(count):
            names.extend([f'frame_{index:06d}.png', f'.checkpoint/{index:06d}.json'])
        (destination / '.checkpoint').mkdir(parents=True)
        for name in names:
            (destination / name).write_bytes((source / name).read_bytes())
        self.assertFalse((destination / 'storyboard.json').exists())

    def test_four_frame_controller_continuation_preserves_resolution(self):
        self.config.update(duration=1, resolution={'width': 16, 'height': 16})
        self.config['timeline'] = self.config['timeline'][:3]
        self.save_config()
        baseline = self.root / 'four-frame-baseline'
        self.render(baseline)
        source = self.root / 'four-frame-source'
        with self.assertRaises(KeyboardInterrupt):
            self.render(source, interrupt_at=2)
        restored = self.root / 'four-frame-restored'
        self.copy_controller_inventory(source, restored, 2)
        self.assertEqual(len(self.render(restored, resume=True).samplers), 2)
        self.assertEqual(self.frames(restored), self.frames(baseline))
        checkpoint = checkpoint_store.Checkpoint(restored)
        starter, _ = checkpoint.load()
        self.assertEqual(starter.size, (16, 16))
        self.assertEqual(checkpoint.validate(4), 4)

    def test_controller_rejects_changed_archived_resolution(self):
        source = self.root / 'changed-source'
        with self.assertRaises(KeyboardInterrupt):
            self.render(source, interrupt_at=2)
        restored = self.root / 'changed-restored'
        self.copy_controller_inventory(source, restored, 2)
        config = restored / 'run_config.json'
        archived = json.loads(config.read_text())
        archived['storyboard']['resolution'] = {'width': 16, 'height': 16}
        config.write_text(json.dumps(archived))
        with self.assertRaisesRegex(ValueError, 'resolution changed'):
            self.render(restored, resume=True)

    def test_current_checkpoint_requires_archived_config(self):
        output = self.root / 'missing-config'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=2)
        (output / 'run_config.json').unlink()
        with self.assertRaisesRegex(ValueError, 'run_config.json'):
            self.render(output, resume=True)
        self.assertEqual(len(self.frames(output)), 2)

    def test_wrong_size_survives_malformed_tail_record(self):
        output = self.root / 'combined-corruption'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=2)
        checkpoint = checkpoint_store.Checkpoint(output)
        checkpoint.load()
        Image.new('RGB', (16, 32)).save(checkpoint.frame(1))
        checkpoint.record(1).write_text('{', encoding='utf-8')
        before = checkpoint.frame(1).read_bytes()
        with self.assertRaisesRegex(ValueError, 'size'):
            checkpoint.validate(8, recover=True)
        self.assertEqual(checkpoint.frame(1).read_bytes(), before)
        self.assertEqual(checkpoint.record(1).read_text(), '{')
        self.assertFalse(list(checkpoint.directory.glob('quarantine-*')))

    def test_pending_publication_waits_for_later_record_checks(self):
        output = self.root / 'pending-before-untracked'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=2)
        checkpoint = checkpoint_store.Checkpoint(output)
        checkpoint.load()
        staged = checkpoint.directory / json.loads(checkpoint.record(0).read_text())['staged']
        checkpoint.frame(0).rename(staged)
        checkpoint.record(1).unlink()
        before = {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()}
        with self.assertRaisesRegex(FileExistsError, 'Untracked frame'):
            checkpoint.validate(8, recover=True)
        self.assertEqual(before, {p.relative_to(output): p.read_bytes()
                                  for p in output.rglob('*') if p.is_file()})

    def test_positional_timing_wrapper_supports_both_checkpoint_versions(self):
        initialize = checkpoint_store.Checkpoint.initialize
        calls = []

        def begin(instance, *args):
            initialize(instance, *args)
            calls.append(len(args))

        legacy = self.root / 'legacy-wrapper'
        legacy.mkdir()
        current = self.root / 'current-wrapper'
        with patch.object(checkpoint_store.Checkpoint, 'initialize', begin):
            checkpoint_store.Checkpoint(legacy).initialize({}, Image.new('RGB', (32, 32)))
            with self.assertRaises(KeyboardInterrupt):
                self.render(current, interrupt_at=2)
        self.assertEqual(calls, [2, 3])
        self.assertEqual(json.loads((legacy / 'checkpoint.json').read_text())['version'], 1)
        manifest = json.loads((current / 'checkpoint.json').read_text())
        self.assertEqual(manifest['version'], 2)
        self.assertEqual(manifest['inputs']['effective_size'], [32, 32])

    def test_interpolation_changes_fail_before_recovery_writes(self):
        output = self.root / 'interpolation-identity'
        self.config['interpolation'] = {'enabled': True}
        self.save_config()

        def resume_or_start(resume):
            api = FakeComfy(interrupt_at=2)
            args = ['chain_flux.py', '--storyboard', str(self.storyboard),
                    '--workflow', str(WORKFLOW), '--output', str(output),
                    '--skip-interpolation']
            if resume:
                args.append('--resume')
            with patch.object(sys, 'argv', args), patch.object(
                    renderer.shutil, 'which', return_value=None), patch.object(
                    renderer.urllib.request, 'urlopen', side_effect=api.request):
                renderer.main()

        with self.assertRaises(KeyboardInterrupt):
            resume_or_start(False)
        manifest = json.loads((output / 'checkpoint.json').read_text())
        self.assertEqual(manifest['compatibility']['interpolation'],
                         {'enabled': True, 'model': 'rife-v4', 'crf': 17})
        tail = output / 'frame_000001.png'
        tail.write_bytes(b'incomplete')
        before = {p.relative_to(output): p.read_bytes() for p in output.rglob('*') if p.is_file()}
        for change in ({'enabled': False}, {'model': 'other'}, {'crf': 21}):
            with self.subTest(change=change):
                self.config['interpolation'] = {'enabled': True, **change}
                self.save_config()
                with self.assertRaisesRegex(ValueError, 'interpolation'):
                    resume_or_start(True)
                self.assertEqual(before, {p.relative_to(output): p.read_bytes()
                                          for p in output.rglob('*') if p.is_file()})

    def test_archived_interpolation_and_default_equivalence(self):
        output = self.root / 'archived-interpolation'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=2)
        archive = output / 'run_config.json'
        original = archive.read_bytes()
        data = json.loads(original)
        data['storyboard']['interpolation'] = {'enabled': True}
        archive.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'interpolation'):
            self.render(output, resume=True)
        self.assertEqual(len(self.frames(output)), 2)
        archive.write_bytes(original)
        self.config['interpolation'] = {'enabled': False, 'model': 'rife-v4', 'crf': 17}
        self.save_config()
        self.assertEqual(len(self.render(output, resume=True).samplers), 6)

    def test_resume_preserves_historical_count_at_float_boundary(self):
        self.config.update(duration=100, generation_fps=1.1, output_fps=2, timeline=[])
        self.save_config()
        old = self.root / 'float-count'
        # Reproduce the pre-decimal renderer's plan and version 1 manifest.
        with patch.object(renderer, 'generation_count', return_value=111), self.assertRaises(KeyboardInterrupt):
            self.render(old, interrupt_at=0)
        manifest = old / 'checkpoint.json'
        saved = json.loads(manifest.read_text())
        saved['version'] = 1
        del saved['inputs']
        manifest.write_text(json.dumps(saved))
        plan = json.loads((old / 'plan.json').read_text())
        self.assertEqual(len(plan), 111)
        self.assertEqual(saved['compatibility']['plan'], checkpoint_store.signature(plan))
        with self.assertRaises(KeyboardInterrupt):
            self.render(old, resume=True, interrupt_at=1)
        self.assertEqual(len(self.frames(old)), 1)
        fresh = self.root / 'decimal-count'
        with self.assertRaises(KeyboardInterrupt):
            self.render(fresh, interrupt_at=0)
        self.assertEqual(len(json.loads((fresh / 'plan.json').read_text())), 110)
        with self.assertRaises(KeyboardInterrupt):
            self.render(fresh, resume=True, interrupt_at=1)
        self.config['timeline'] = [{'seconds': 0, 'prompt': 'changed'}]
        self.save_config()
        with self.assertRaisesRegex(ValueError, 'plan'):
            self.render(old, resume=True, interrupt_at=0)

    def test_musical_count_matches_private_preflight(self):
        from render_validation import validate_storyboard
        for bpm, expected in ((150, 24), (149.99, 25)):
            with self.subTest(bpm=bpm):
                board = dict(storyboard_version=2, start_image='input.png', duration_bars=3,
                             music=dict(bpm=bpm, beats_per_bar=4), generation_fps=5, timeline=[])
                plan = validate_storyboard(board, self.starter.read_bytes(), {})
                self.assertEqual(plan.generated_frames, expected)
                self.config = dict(board, start_image=str(self.starter))
                self.save_config()
                output = self.root / str(bpm)
                with self.assertRaises(KeyboardInterrupt):
                    self.render(output, interrupt_at=0)
                self.assertEqual(len(json.loads((output / 'plan.json').read_text())), expected)

    def test_historical_checkpoint_without_source_hash_can_resume(self):
        output = self.root / 'historical'
        with self.assertRaises(KeyboardInterrupt):
            self.render(output, interrupt_at=2)
        manifest = output / 'checkpoint.json'
        data = json.loads(manifest.read_text())
        data['version'] = 1
        del data['inputs']
        del data['compatibility']['interpolation']
        manifest.write_text(json.dumps(data))
        for record in (output / '.checkpoint').glob('*.json'):
            entry = json.loads(record.read_text())
            del entry['identity']
            record.write_text(json.dumps(entry))
        transferred = self.root / 'historical-restored'
        self.copy_controller_inventory(output, transferred, 2)
        (transferred / 'run_config.json').unlink()
        self.config['resolution'] = {'width': 32, 'height': 32}
        self.save_config()
        with self.assertRaisesRegex(ValueError, 'resolution'):
            self.render(transferred, resume=True)
        del self.config['resolution']
        self.save_config()
        self.assertEqual(len(self.render(transferred, resume=True).samplers), 6)
        restored = checkpoint_store.Checkpoint(transferred)
        image, _ = restored.load()
        self.assertEqual(image.size, (32, 32))
        self.assertEqual(restored.validate(8), 8)

    def test_interpolation_can_retry_after_rife_or_ffmpeg_failure(self):
        for failed_stage in ('rife', 'ffmpeg'):
            with self.subTest(stage=failed_stage):
                output = self.root / f'interpolation-{failed_stage}'
                self.render(output)
                before = self.frames(output)
                rife = self.root / 'rife-ncnn-vulkan'
                rife.touch()
                (self.root / 'rife-v4').mkdir(exist_ok=True)
                args = ['interpolate_frames.py', str(output), '--rife', str(rife)]
                failure = [failed_stage]

                def run(command, **kwargs):
                    stage = 'rife' if command[0] == str(rife) else 'ffmpeg'
                    if stage == 'rife':
                        target = Path(command[command.index('-o') + 1])
                        count = int(command[command.index('-n') + 1])
                        self.assertEqual(count, 48)
                        if failure == ['rife']:
                            count = 1
                        for index in range(1, count + 1):
                            (target / f'{index:08d}.png').touch()
                    else:
                        Path(command[-1]).write_bytes(b'encoded')
                    if failure == [stage]:
                        failure.clear()
                        raise subprocess.CalledProcessError(1, command)

                with patch.object(sys, 'argv', args), patch.object(interpolate_frames.shutil, 'which', return_value='ffmpeg'), \
                        patch.object(interpolate_frames.subprocess, 'run', side_effect=run):
                    with self.assertRaises(subprocess.CalledProcessError):
                        interpolate_frames.main()
                    self.assertEqual(list(output.glob('*.mp4')), [])
                    interpolate_frames.main()
                    (output / 'frame_000000.png').write_bytes(b'corrupt')
                    with self.assertRaises(SystemExit):
                        interpolate_frames.main()
                    (output / 'frame_000000.png').write_bytes(before[0])
                [video] = output.glob('*.mp4')
                self.assertEqual(video.read_bytes(), b'encoded')
                self.assertEqual(self.frames(output), before)


if __name__ == '__main__':
    unittest.main()

