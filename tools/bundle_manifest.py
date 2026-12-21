"""Emit a validated manifest for a read-only bundle on Linux."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.private_inputs import _capture, _validate


def manifest(directory):
    files = _capture(directory)
    if 'manifest.json' in files:
        raise ValueError('A manifest already exists')
    board = json.loads(files['board.json'].decode('utf-8-sig'))
    references = list(dict.fromkeys(event['reference_image']
                                    for event in board.get('timeline', [])
                                    if event.get('reference_image') is not None))
    result = dict(version=1, storyboard='board.json', starter=board['start_image'],
                  references=references,
                  sha256={name: hashlib.sha256(data).hexdigest() for name, data in files.items()})
    raw = json.dumps(result, sort_keys=True)
    _validate({**files, 'manifest.json': raw.encode()})
    return raw


if __name__ == '__main__':
    try:
        print(manifest(sys.argv[1]))
    except Exception:
        raise SystemExit('Cannot prepare manifest. Check board.json, image names and bundle contents.') from None
