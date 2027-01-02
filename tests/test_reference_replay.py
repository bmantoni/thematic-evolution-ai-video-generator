"""Small, model-free checks for private reference replay."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools.hybrid.archive import replay, shot_frames, validate_timeline, verify
from tools.hybrid.files import digest


class ReplayTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.manifest = self.root / 'manifest.json'
        self.shot = dict(start=0, frames=96, archive='frames.zip', workflow='graph.json',
                         receipt='receipt.json', guides={'0': 'start.png'}, prompt='move')
        self.positions = list(range(96))
        self.positions[4] = 4.25
        hashes = {}
        with zipfile.ZipFile(self.root / 'frames.zip', 'x') as archive:
            for i in range(97):
                name = f'frame_{i:03d}.png'
                data = bytes([i])
                archive.writestr(name, data)
                hashes[name] = hashlib.sha256(data).hexdigest()
        graph = {'3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': 'move'}},
                 '6': {'class_type': 'LoadImage', 'inputs': {'image': 'start.png'}}}
        (self.root / 'graph.json').write_text(json.dumps(graph))
        (self.root / 'motion.json').write_text(json.dumps(dict(source=self.positions)))
        (self.root / 'start.png').write_bytes(b'guide')
        (self.root / 'cache').mkdir()
        (self.root / 'cache/4.png').write_bytes(b'interpolation')
        receipt = dict(frames=hashes, workflow_sha256=digest(self.root / 'graph.json'),
                       archive_sha256=digest(self.root / 'frames.zip'))
        (self.root / 'receipt.json').write_text(json.dumps(receipt))
        self.m = dict(version=1, fps=24, width=1792, height=1008, frame_count=96,
                      shots=[self.shot], motion='motion.json', samples={'4': 'cache/4.png'},
                      files={p.relative_to(self.root).as_posix(): digest(p)
                             for p in self.root.rglob('*') if p.is_file()})
        self.manifest.write_text(json.dumps(self.m))

    def test_archive_keeps_endpoint_out_of_display(self):
        m, assets, _ = verify(self.root, digest(self.manifest))
        self.assertEqual(b''.join(shot_frames(m, assets)), bytes(range(96)))

    def test_checks_fail_before_encoding(self):
        with patch('tools.hybrid.archive.encode') as encode:
            for name in ('graph.json', 'cache/4.png', 'frames.zip'):
                p = self.root / name
                original = p.read_bytes()
                p.write_bytes(b'damaged')
                with self.assertRaisesRegex(ValueError, 'changed asset'):
                    replay(self.root, self.root / 'dest')
                p.write_bytes(original)
            (self.root / 'start.png').unlink()
            with self.assertRaisesRegex(ValueError, 'Missing'):
                replay(self.root, self.root / 'dest')
            encode.assert_not_called()
            self.assertFalse((self.root / 'dest').exists())

    def test_time_and_order(self):
        for position in [0, 4, 95]:
            altered = self.positions.copy()
            altered[position] = 7
            with self.assertRaises(ValueError):
                validate_timeline(self.m, altered)
        self.shot['start'] = 96
        with self.assertRaises(ValueError):
            validate_timeline(self.m, self.positions)

    def test_manifest_pin_and_existing_folder(self):
        with self.assertRaisesRegex(ValueError, 'Manifest'):
            verify(self.root, '0' * 64)
        with self.assertRaises(FileExistsError):
            replay(self.root, self.root)

    def test_verify_only_skips_encoder(self):
        with patch('tools.hybrid.archive.encode') as encode:
            replay(self.root, None)
            encode.assert_not_called()
