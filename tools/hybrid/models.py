"""Pinned hybrid assets and an offline, read-only installation check."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys


STAGES = ('discovery', 'ranking', 'animation', 'reference', 'finishing')
ANIMATION = ('ltx', 'gemma', 'upscaler')


def inventory():
    data = json.loads(Path(__file__).with_suffix('.json').read_bytes())
    if data['version'] != 1:
        raise ValueError('Unsupported hybrid inventory version')
    return data


INVENTORY = inventory()
WEIGHTS = INVENTORY['huggingface']


def filename(key):
    return PurePosixPath(WEIGHTS[key]['path']).name


def animation_rows(weights=None):
    """Keep the original wire format and order for saved takes and Modal volumes."""
    weights = WEIGHTS if weights is None else weights
    rows = []
    for key in ANIMATION:
        entry = weights[key]
        rows.append([entry['repository'], entry['revision'], entry['source'],
                     str(PurePosixPath(entry['path']).parent), entry['bytes'], entry['sha256']])
    return rows


def files(stage):
    if stage in ('reference', 'finishing'):
        return INVENTORY[stage]['files']
    return {item['path']: item for item in WEIGHTS.values() if item['group'] == stage}


def check(path, expected, *, text=False):
    """Reference source tolerates Windows line endings. Weights match byte for byte."""
    try:
        if text:
            data = path.read_bytes().replace(b'\r\n', b'\n')
            digest = hashlib.sha256(data).hexdigest()
        else:
            if path.stat().st_size != expected['bytes']:
                return 'wrong size'
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    except FileNotFoundError:
        return 'missing'
    except OSError as exc:
        return str(exc)
    if digest != expected['sha256']:
        return 'checksum mismatch'
    return None


def main():
    parser = argparse.ArgumentParser(description='List hybrid assets or check a local installation offline.')
    parser.add_argument('stage', nargs='?', choices=STAGES)
    parser.add_argument('--check', type=Path, nargs='?', const=True, metavar='DIRECTORY',
                        help='Check files under this root. For ranking, omit it to use this Python environment.')
    args = parser.parse_args()
    root = args.check
    if root is not None and not args.stage:
        parser.error('Select one stage to check.')
    if root is True:
        if args.stage != 'ranking':
            parser.error('Supply a directory after --check for this stage.')
        root = Path(sys.prefix) / 'share' / 'visualizer' / 'clip-b32-v1'

    failed = False
    print(f"Hybrid inventory v{INVENTORY['version']}")
    for stage in ([args.stage] if args.stage else STAGES):
        items = files(stage)
        total = sum(item['bytes'] for item in items.values())
        print(f'{stage} · {total:,} bytes')
        for name, item in items.items():
            if root is None:
                print(' ', name)
            else:
                error = check(root / name, item, text=stage == 'reference')
                failed |= error is not None
                print(f"  {error or 'OK'}  {root / name}", flush=True)
    if failed:
        raise SystemExit(1)
