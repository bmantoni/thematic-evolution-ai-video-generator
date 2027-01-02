"""Verify and reassemble a private hybrid production from cached assets only."""
import argparse
from pathlib import Path
import zipfile

from tools.hybrid.archive import replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--output', type=Path, help='Replay in a new folder. Omit to verify only.')
    parser.add_argument('--sha256', help='Expected SHA-256 of the captured manifest')
    args = parser.parse_args()
    try:
        replay(args.bundle, args.output, args.sha256)
    except (ValueError, KeyError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        parser.exit(1, f'Reference replay failed: {exc}\n')


if __name__ == '__main__':
    main()
