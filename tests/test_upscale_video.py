"""Integration coverage for the optional upscale pipeline without a GPU."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import upscale_video


@unittest.skipUnless(all(shutil.which(tool) for tool in ('ffmpeg', 'ffprobe')), 'Requires FFmpeg and ffprobe')
class UpscaleTests(unittest.TestCase):
    def test_resume_preserves_frame_order_fractional_rate_and_original_audio(self):
        root = Path(tempfile.mkdtemp(prefix='upscale-test-'))
        source, output, model = (root / name for name in ('source.mp4', 'upscaled.mp4', 'model'))
        model.write_bytes(b'test model identity')
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-f', 'lavfi',
                        '-i', 'testsrc2=size=64x48:rate=24000/1001',
                        '-f', 'lavfi', '-i', 'sine=frequency=440:duration=0.4',
                        '-frames:v', '9', '-c:v', 'libx264', '-c:a', 'aac', str(source)], check=True)
        seen = []

        def fake_upscaler(path, video, scale):
            def upscale(raw):
                seen.append(raw)
                image = np.frombuffer(raw, np.uint8).reshape(video.height, video.width, 3)
                return image.repeat(scale, axis=0).repeat(scale, axis=1).tobytes()
            return upscale

        encode_chunk = upscale_video.encode_chunk

        def interrupt(source, pending, video, target, start, count, upscale):
            if start:
                raise KeyboardInterrupt
            encode_chunk(source, pending, video, target, start, count, upscale)

        with patch.object(upscale_video, 'CHUNK_FRAMES', 4), patch.object(
            upscale_video, 'make_upscaler', side_effect=fake_upscaler
        ):
            with patch.object(upscale_video, 'encode_chunk', side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):
                    upscale_video.run(source, output, model, 2)
            self.assertFalse(output.exists())
            self.assertEqual(len(seen), 4)
            with self.assertRaisesRegex(ValueError, 'incompatible'):
                upscale_video.run(source, output, model, 4)
            upscale_video.run(source, output, model, 2)
            with self.assertRaises(FileExistsError):
                upscale_video.run(source, output, model, 2)

        original = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(source),
                                           '-map', '0:V:0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'])
        self.assertEqual(b''.join(seen), original)
        info = upscale_video.probe(output)
        self.assertEqual((info.width, info.height, info.frames, info.audio), (128, 96, 9, 1))
        self.assertEqual(str(info.fps), '24000/1001')

        def audio_hash(path):
            return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0',
                                            '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-'])
        self.assertEqual(audio_hash(source), audio_hash(output))


if __name__ == '__main__':
    unittest.main()
