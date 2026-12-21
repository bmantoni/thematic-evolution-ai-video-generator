"""Offline recursive rendering and decoded video timing without GPU services."""
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from PIL import Image

import interpolate_frames
from tests import test_checkpoint_resume as fixtures
from tools.verify_proof_video import verify_video


class OfflineRenderTests(unittest.TestCase):
    setUp = fixtures.RenderTests.setUp
    save_config = fixtures.RenderTests.save_config
    render = fixtures.RenderTests.render

    def tearDown(self):
        shutil.rmtree(self.root)

    def assert_generated(self, output, size, count):
        frames = sorted(output.glob('frame_*.png'))
        self.assertEqual(len(frames), count)
        for index, path in enumerate(frames):
            self.assertEqual(path.name, f'frame_{index:06d}.png')
            with Image.open(path) as image:
                self.assertEqual(image.size, size)
                image.load()

    def test_decoded_fractional_preview_matches_preflight_at_half_frame(self):
        from render_validation import validate_storyboard

        board = {'start_image': 'input.png', 'duration': 1,
                 'generation_fps': 2.4, 'output_fps': 2}
        plan = validate_storyboard(board, self.starter.read_bytes(), {})
        self.config = dict(board, start_image=str(self.starter))
        self.save_config()
        output = self.root / 'fractional-preview'
        args = ['chain_flux.py', '--storyboard', str(self.storyboard),
                '--workflow', str(fixtures.WORKFLOW), '--output', str(output)]
        api = fixtures.FakeComfy()
        with patch.object(sys, 'argv', args), patch.object(
                fixtures.renderer.urllib.request, 'urlopen', side_effect=api.request):
            fixtures.renderer.main()
        self.assert_generated(output, (32, 32), plan.generated_frames)
        probe = subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
            '-show_entries', 'stream=width,height,nb_read_frames,avg_frame_rate,duration',
            '-of', 'json', str(output / 'preview.mp4')])
        stream = json.loads(probe)['streams'][0]
        self.assertEqual((stream['width'], stream['height']), (32, 32))
        self.assertEqual(int(stream['nb_read_frames']), plan.output_frames)
        self.assertEqual(Fraction(stream['avg_frame_rate']), plan.output_fps)
        self.assertAlmostEqual(float(stream['duration']), plan.duration_seconds, places=6)
        self.assertEqual(verify_video(output / 'preview.mp4', plan),
                         {'verified': True, 'decoded_frames': plan.output_frames})

    def video_plan(self):
        from render_validation import validate_storyboard

        board = {'start_image': 'input.png', 'duration': 1,
                 'generation_fps': 4, 'output_fps': 4}
        return validate_storyboard(board, self.starter.read_bytes(), {})

    def synthetic_video(self, name, *, size='32x32', rate=4, count=4, uneven=False):
        path = self.root / (name + '.mp4')
        args = ['ffmpeg', '-nostdin', '-v', 'error', '-n', '-f', 'lavfi',
                '-i', f'color=c=blue:s={size}:r={rate}', '-frames:v', str(count)]
        if uneven:
            # Shift only frame one by 1/8 s. The first and last timestamps,
            # overall duration and average rate still match the plan.
            args += ['-vf', 'settb=1/8,setpts=2*N+eq(N\\,1)',
                     '-enc_time_base', '1:8', '-fps_mode', 'passthrough']
        subprocess.run(args + ['-c:v', 'libx264', '-threads', '1', '-bf', '0',
                               '-pix_fmt', 'yuv420p', str(path)], check=True, timeout=15)
        return path

    def test_finished_video_matches_plan_and_preserves_existing_media(self):
        plan = self.video_plan()
        path = self.synthetic_video('finished')
        original = path.read_bytes()
        self.assertEqual(verify_video(path, plan), {'verified': True, 'decoded_frames': 4})
        self.assertEqual(path.read_bytes(), original)

    def test_finished_video_rejects_incorrect_synthetic_media(self):
        plan = self.video_plan()
        for name, options in [('short', dict(count=3)), ('extra', dict(count=5)),
                              ('width', dict(size='48x32')), ('height', dict(size='32x48')),
                              ('rate', dict(rate=5)), ('uneven', dict(uneven=True))]:
            with self.subTest(name=name):
                path = self.synthetic_video(name, **options)
                original = path.read_bytes()
                if name == 'uneven':
                    metadata = json.loads(subprocess.check_output([
                        'ffprobe', '-v', 'error', '-show_entries',
                        'stream=avg_frame_rate,duration,nb_frames:frame=pts_time',
                        '-of', 'json', str(path)], timeout=15))
                    stream, = metadata['streams']
                    self.assertEqual(Fraction(stream['avg_frame_rate']), 4)
                    self.assertEqual(Fraction(stream['duration']), 1)
                    self.assertEqual(int(stream['nb_frames']), 4)
                    self.assertEqual([Fraction(frame['pts_time']) for frame in metadata['frames']],
                                     [0, Fraction(3, 8), Fraction(1, 2), Fraction(3, 4)])
                with self.assertRaisesRegex(ValueError, '^Private video verification failed$'):
                    verify_video(path, plan)
                self.assertEqual(path.read_bytes(), original)

    def test_finished_video_rejects_truncated_or_missing_file_privately(self):
        plan = self.video_plan()
        source = self.synthetic_video('source')
        path = self.root / 'sensitive-name.mp4'
        for missing in (True, False):
            if not missing:
                data = source.read_bytes()
                path.write_bytes(data[:len(data) // 2])
            with self.assertRaisesRegex(ValueError, '^Private video verification failed$') as error:
                verify_video(path, plan)
            self.assertIsNone(error.exception.__context__)
            self.assertEqual(path.exists(), not missing)

    def test_finished_video_checks_each_decoded_frame_and_independent_count(self):
        plan = self.video_plan()
        path = self.synthetic_video('boundary')
        stream = dict(width=32, height=32, avg_frame_rate='8/2', time_base='1/100',
                      start_pts=0, duration_ts=100, nb_frames='4')
        frames = [dict(width=32, height=32, pts=index * 25) for index in range(4)]
        for change, frame_change, pixels in [({}, {'width': 48}, 12),
                                             ({}, {'height': 48}, 12),
                                             ({}, {'pts': 51}, 12),
                                             ({'duration_ts': 101}, {}, 12),
                                             ({'avg_frame_rate': '4001/1000'}, {}, 12),
                                             ({}, {}, 9), ({}, {}, 15), ({}, {}, 12)]:
            with self.subTest(change=change, frame=frame_change, pixels=pixels):
                records = [frame.copy() for frame in frames]
                records[2].update(frame_change)
                data = dict(streams=[dict(stream, **change)], frames=records)

                def simulate(args, **kwargs):
                    self.assertTrue(kwargs['check'])
                    self.assertIn(str(path.resolve()), args)
                    if args[0] == 'ffprobe':
                        self.assertIn('-show_frames', args)
                        output = json.dumps(data).encode()
                    else:
                        self.assertEqual(args[0], 'ffmpeg')
                        self.assertIn('-xerror', args)
                        self.assertEqual(args[args.index('-fps_mode') + 1], 'passthrough')
                        self.assertEqual(args[args.index('-frames:v') + 1], '5')
                        output = bytes(pixels)
                    return subprocess.CompletedProcess(args, 0, stdout=output, stderr=b'')

                with patch.object(subprocess, 'run', side_effect=simulate) as run:
                    if change or frame_change or pixels != 12:
                        with self.assertRaises(ValueError):
                            verify_video(path, plan)
                    else:
                        self.assertTrue(verify_video(path, plan)['verified'])
                    self.assertEqual(run.call_count, 1 if change or frame_change else 2)

    def test_legacy_recursive_board_without_resolution(self):
        Image.new('RGB', (79, 47), (120, 30, 70)).save(self.starter)
        self.assertNotIn('resolution', self.config)
        original = self.storyboard.read_bytes()
        output = self.root / 'legacy'
        api = self.render(output)
        self.assertEqual(api.upload_sizes, [(64, 32)] * 8)
        self.assert_generated(output, (64, 32), 8)
        self.assertEqual(self.storyboard.read_bytes(), original)

    def interpolate(self, output):
        # Keep the production frame selection, count calculation and encoder.
        # Replace only RIFE with six held samples per generated frame.
        rife = self.root / 'simulated-rife'
        rife.touch(exist_ok=True)
        (self.root / 'rife-v4').mkdir(exist_ok=True)
        run = subprocess.run
        calls = []

        def simulate(command, **kwargs):
            if command[0] != str(rife.resolve()):
                self.assertIn(Path(command[0]).name.lower(), ('ffmpeg', 'ffmpeg.exe'))
                # Bound CPU and memory independently of host core count.
                command = [*command[:-1], '-threads', '2', '-preset', 'ultrafast',
                           '-loglevel', 'error', command[-1]]
                return run(command, timeout=75, **kwargs)
            source = Path(command[command.index('-i') + 1])
            destination = Path(command[command.index('-o') + 1])
            count = int(command[command.index('-n') + 1])
            inputs = sorted(source.glob('*.png'))
            self.assertEqual(len(inputs), 120)
            self.assertEqual(count, 720)
            calls.append(count)
            for index in range(count):
                target = destination / f'{index + 1:08d}.png'
                if sys.platform == 'win32':
                    shutil.copyfile(inputs[index // 6], target)
                else:
                    target.hardlink_to(inputs[index // 6])
            return subprocess.CompletedProcess(command, 0)

        args = ['interpolate_frames.py', str(output), '--rife', str(rife)]
        with patch.object(sys, 'argv', args), patch.object(subprocess, 'run', side_effect=simulate):
            interpolate_frames.main()
        self.assertEqual(calls, [720])
        return output / 'interpolated_24fps.mp4'

    def assert_decoded(self, video, size):
        # FFprobe's show_frames decodes the stream. Check every presentation
        # timestamp so a correct average cannot conceal irregular cadence.
        result = subprocess.run([
            'ffprobe', '-v', 'error', '-threads', '2', '-select_streams', 'v:0',
            '-show_streams', '-show_frames', '-show_entries',
            'stream=codec_name,width,height,avg_frame_rate,time_base,duration_ts,nb_frames:'
            'frame=width,height,best_effort_timestamp', '-of', 'json', str(video),
        ], check=True, capture_output=True, timeout=45)
        self.assertEqual(result.stderr, b'')
        data = json.loads(result.stdout)
        stream, = data['streams']
        self.assertEqual(stream['codec_name'], 'h264')
        self.assertEqual((stream['width'], stream['height']), size)
        self.assertEqual(Fraction(stream['avg_frame_rate']), 24)
        self.assertEqual(int(stream['nb_frames']), 720)
        tick = Fraction(stream['time_base'])
        self.assertEqual(int(stream['duration_ts']) * tick, 30)
        self.assertEqual(len(data['frames']), 720)
        for index, frame in enumerate(data['frames']):
            self.assertEqual((frame['width'], frame['height']), size)
            self.assertEqual(int(frame['best_effort_timestamp']) * tick, Fraction(index, 24))

    def test_enabled_board_automatically_interpolates_and_decodes(self):
        output = self.root / 'automatic-interpolation'
        rife = self.root / 'simulated-rife'
        rife.touch()
        model = self.root / 'test-model'
        model.mkdir()
        self.config = {
            'start_image': str(self.starter), 'duration': 1,
            'generation_fps': 4, 'output_fps': 12,
            'interpolation': {'enabled': True, 'model': model.name,
                              'crf': 21, 'rife': str(rife)},
        }
        self.save_config()
        api = fixtures.FakeComfy()
        real_run = subprocess.run
        calls = []

        def simulate(command, **kwargs):
            if command[0] == sys.executable:
                self.assertEqual(Path(command[1]).resolve(), Path(interpolate_frames.__file__).resolve())
                self.assertEqual(Path(command[2]), output.resolve())
                self.assertEqual(Fraction(command[command.index('--source-fps') + 1]), 4)
                self.assertEqual(command[command.index('--output-fps') + 1], '12')
                self.assertEqual(command[command.index('--model') + 1], model.name)
                self.assertEqual(command[command.index('--crf') + 1], '21')
                self.assertEqual(command[command.index('--rife') + 1], str(rife.resolve()))
                self.assertTrue(kwargs.get('check'))
                calls.append('handoff')
                with patch.object(sys, 'argv', command[1:]):
                    interpolate_frames.main()
                return subprocess.CompletedProcess(command, 0)
            if command[0] == str(rife.resolve()):
                self.assertEqual(Path(command[command.index('-m') + 1]), model.resolve())
                self.assertEqual(command[command.index('-n') + 1], '12')
                self.assertEqual(command[command.index('-f') + 1], '%08d.png')
                self.assertEqual(kwargs['cwd'], rife.resolve().parent)
                source = Path(command[command.index('-i') + 1])
                destination = Path(command[command.index('-o') + 1])
                frames = sorted(source.glob('*.png'))
                self.assertEqual(len(frames), 4)
                for index in range(12):
                    shutil.copyfile(frames[index // 3], destination / f'{index + 1:08d}.png')
                calls.append('rife')
                return subprocess.CompletedProcess(command, 0)
            self.assertIn(Path(command[0]).name.lower(), ('ffmpeg', 'ffmpeg.exe'))
            if '-crf' in command:
                self.assertEqual(command[command.index('-crf') + 1], '21')
                self.assertEqual(command[command.index('-framerate') + 1], '12')
                calls.append('encode')
            else:
                calls.append('preview')
            return real_run([*command[:-1], '-threads', '2', '-loglevel', 'error', command[-1]],
                            timeout=30, **kwargs)

        args = ['chain_flux.py', '--storyboard', str(self.storyboard),
                '--workflow', str(fixtures.WORKFLOW), '--output', str(output)]
        with patch.object(sys, 'argv', args), patch.object(
                fixtures.renderer.urllib.request, 'urlopen', side_effect=api.request), patch.object(
                subprocess, 'run', side_effect=simulate):
            fixtures.renderer.main()
        self.assertEqual(calls, ['preview', 'handoff', 'rife', 'encode'])
        self.assert_generated(output, (32, 32), 4)
        self.assertTrue((output / 'preview.mp4').is_file())
        video = output / 'interpolated_12fps.mp4'
        result = subprocess.run([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams',
            '-show_frames', '-show_entries',
            'stream=codec_name,width,height,avg_frame_rate,time_base,duration_ts:'
            'frame=width,height,best_effort_timestamp', '-of', 'json', str(video),
        ], check=True, capture_output=True, timeout=30)
        self.assertEqual(result.stderr, b'')
        decoded = json.loads(result.stdout)
        stream, = decoded['streams']
        self.assertEqual(stream['codec_name'], 'h264')
        self.assertEqual((stream['width'], stream['height']), (32, 32))
        self.assertEqual(Fraction(stream['avg_frame_rate']), 12)
        tick = Fraction(stream['time_base'])
        self.assertEqual(int(stream['duration_ts']) * tick, 1)
        self.assertEqual(len(decoded['frames']), 12)
        for index, frame in enumerate(decoded['frames']):
            self.assertEqual((frame['width'], frame['height']), (32, 32))
            self.assertEqual(int(frame['best_effort_timestamp']) * tick, Fraction(index, 12))

    def test_thirty_seconds_at_both_experiment_sizes(self):
        Image.new('RGB', (1536, 864), (120, 30, 70)).save(self.starter)
        original = self.starter.read_bytes()
        self.config = {
            'start_image': str(self.starter), 'duration': 30,
            'generation_fps': 4, 'output_fps': 24,
            'timeline': [{'seconds': 0, 'seed': 12345, 'seed_mode': 'increment',
                          'prompt': 'geometry', 'zoom': 1, 'color_coherence': 0,
                          'feedback_blend': 1}],
        }
        baseline = None
        for size in ((1024, 576), (1536, 864)):
            with self.subTest(size=size):
                self.config['resolution'] = dict(width=size[0], height=size[1])
                self.save_config()
                output = self.root / f'render-{size[0]}'
                api = self.render(output)
                self.assertEqual(api.upload_sizes, [size] * 120)
                self.assertEqual(len(api.samplers), 120)
                self.assert_generated(output, size, 120)
                self.assertEqual(self.starter.read_bytes(), original)
                settings = (api.samplers, api.prompts)
                if baseline is None:
                    baseline = settings
                else:
                    self.assertEqual(settings, baseline)
                self.assert_decoded(self.interpolate(output), size)
                shutil.rmtree(output)
