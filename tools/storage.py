"""Inspect and clean one render's Modal storage without starting compute."""
import argparse
from collections import defaultdict
from datetime import datetime
import os
import re
import sys

from tools import cloud_render as cloud


def inventory(modal):
    """Only include recognized job directories in the two render volumes."""
    result = defaultdict(dict)
    for volume, pattern in ((cloud.INPUTS, r'[0-9a-f]{32}'),
                            (cloud.job.OUTPUTS, r'[0-9a-f]{32}|issue-39-[0-9]+')):
        store = cloud.volume(modal, volume)
        try:
            store.hydrate()
        except modal.exception.NotFoundError:
            # The inputs volume is created on the first private render.
            continue
        for entry in store.iterdir('/', recursive=True):
            key, _, name = entry.path.lstrip('/').partition('/')
            if not re.fullmatch(pattern, key):
                continue
            kind = entry.type.name
            if not name and kind != 'DIRECTORY':
                continue
            result[key].setdefault(volume, {})[name] = (kind, entry.size, entry.mtime)
    return dict(result)


def usage(files):
    return sum(size for kind, size, _ in files.values() if kind == 'FILE')


def describe(parts):
    outputs = parts.get(cloud.job.OUTPUTS, {})
    if 'complete.json' in outputs:
        return 'completed render'
    if 'rehearsal.json' in outputs:
        return 'rehearsal'
    if 'manifest.json' in outputs and 'preview.mp4' in outputs:
        return 'preview'
    if outputs:
        return 'unfinished or unknown'
    return 'inputs only'


def summary(items):
    print(f'Modal · {cloud.job.ENVIRONMENT} · render storage only')
    print(f'{"Job":<23} {"Last write":<12} {"Inputs":>10} {"Outputs":>10}  Contents')
    total = 0
    for key, parts in sorted(items.items()):
        short = key if key.startswith('issue-') else key[:12]
        stamp = max(t for files in parts.values() for _, _, t in files.values())
        sizes = [usage(parts.get(v, {})) for v in (cloud.INPUTS, cloud.job.OUTPUTS)]
        total += sum(sizes)
        print(f'{short:<23} {datetime.fromtimestamp(stamp):%Y-%m-%d}   '
              f'{sizes[0]/1e6:>7.3f} MB {sizes[1]/1e6:>7.3f} MB  {describe(parts)}')
    print(f'{len(items)} jobs · {total:,} bytes total. Shared models excluded.')


def select(items, selector):
    matches = [key for key in items if key.startswith(selector)]
    if not selector or not matches:
        raise ValueError('No matching Modal job. Run visualizer storage.')
    if len(matches) != 1:
        raise ValueError('Ambiguous ID. Use a longer prefix.')
    return matches[0]


def preview(key, parts):
    print(f'Modal · {cloud.job.ENVIRONMENT} · {key} · {describe(parts)}')
    for volume, files in parts.items():
        count = sum(kind == 'FILE' for kind, _, _ in files.values())
        print(f'  {volume}:/{key}/  ({count} files, {usage(files):,} bytes)')
    print('Deletes everything in these folders, including any checkpoints. '
          'Remote download and resume will be lost. Local files and shared models stay intact.')


def cleanup(modal, selector, dry_run=False):
    items = inventory(modal)
    key = select(items, selector)
    parts = items[key]
    preview(key, parts)
    if dry_run or not sys.stdin.isatty():
        print('Preview only. For deletion, run cleanup in a terminal without --dry-run.')
        return
    short = key if key.startswith('issue-') else key[:12]
    if input(f'Type delete {short} to confirm, or press Enter to cancel: ').strip() != f'delete {short}':
        print('Cancelled. Nothing deleted.')
        return
    remove_confirmed(modal, key, parts)


def remove_confirmed(modal, key, parts):
    if inventory(modal).get(key) != parts:
        raise ValueError('Storage changed since preview. Nothing deleted. Preview again.')
    if any(modal.Sandbox.list()):
        raise ValueError('A Modal worker is active in this environment. Wait until it stops.')
    for volume in parts:
        cloud.volume(modal, volume).remove_file('/' + key, recursive=True)
        print(f'Removed {volume}:/{key}/', flush=True)
    if key in inventory(modal):
        raise ValueError('Job still visible. Check visualizer storage before retrying.')
    print(f'Cleaned {key} · {sum(map(usage, parts.values())):,} bytes removed.')


def main(command):
    parser = argparse.ArgumentParser(description=__doc__)
    if command == 'cleanup':
        parser.add_argument('job', help='Unique ID or prefix from visualizer storage')
        parser.add_argument('--dry-run', action='store_true', help='Preview without prompting')
    args = parser.parse_args()
    # Sandbox.list uses the selected environment, unlike the named volume lookups.
    os.environ['MODAL_ENVIRONMENT'] = cloud.job.ENVIRONMENT
    modal = cloud.modal_client(parser)
    try:
        if command == 'storage':
            summary(inventory(modal))
        else:
            cleanup(modal, args.job, args.dry_run)
    except (EOFError, KeyboardInterrupt):
        raise SystemExit('Stopped. Check visualizer storage for remaining files.') from None
    except Exception as exc:
        parser.error(f'{exc} Check visualizer storage before retrying.')
