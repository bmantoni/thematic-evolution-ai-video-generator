"""Check a bundle locally or emit its manifest for the Windows Docker wrapper."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.private_inputs import _capture, _docker, _validate, capture_bundle


def build_manifest(files):
    if 'manifest.json' in files:
        raise ValueError('A manifest already exists')
    board = json.loads(files['board.json'].decode('utf-8-sig'))
    references = list(dict.fromkeys(event['reference_image']
                                    for event in board.get('timeline', [])
                                    if event.get('reference_image') is not None))
    result = dict(version=1, storyboard='board.json', starter=board['start_image'],
                  references=references,
                  sha256={name: hashlib.sha256(data).hexdigest() for name, data in files.items()})
    return json.dumps(result, sort_keys=True).encode()


def manifest(directory, *, image=None):
    files = _capture(directory)
    raw = build_manifest(files).decode()
    payloads = {**files, 'manifest.json': raw.encode()}
    if image is None:
        _validate(payloads)
    else:
        verified = _docker(payloads, image)
        if verified != {name: hashlib.sha256(data).hexdigest() for name, data in payloads.items()}:
            raise ValueError('Validator returned a different bundle')
    return raw


def check_main():
    parser = argparse.ArgumentParser(description='Check a private bundle without uploading or generating.')
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--local', action='store_true', help='Allow local scene storyboards')
    parser.add_argument('--create-manifest', action='store_true',
                        help='Write manifest.json only after validation. Never replace an existing file.')
    args = parser.parse_args()
    root = args.bundle.absolute()
    image = 'private-uploader:local' if sys.platform == 'win32' else None
    try:
        if args.create_manifest:
            target = root / 'manifest.json'
            if target.exists():
                parser.error('Manifest already exists. Omit --create-manifest to verify it.')
            if args.local:
                data = capture_bundle(str(root), image=image, make_manifest=build_manifest,
                                      local_scenes=True).manifest
            else:
                data = manifest(root, image=image).encode('utf-8')
            with target.open('xb') as output:
                output.write(data)
            print('Created manifest.json.')
        else:
            capture_bundle(str(root), image=image, local_scenes=args.local)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        hint = ' Check Docker Desktop and the checker image.' if image else ''
        parser.error(f'Check board.json, the starter, references and manifest.{hint} {exc}')
    print('Bundle verified. No upload or GPU requested.')


if __name__ == '__main__':
    try:
        print(manifest(sys.argv[1]))
    except Exception:
        raise SystemExit('Cannot prepare manifest. Check board.json, image names and bundle contents.') from None
