"""Personal CLI defaults. Provider credentials stay in the provider's own client."""
import argparse
from importlib.util import find_spec
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile


MAX_RENDER_SECONDS = 8400


def location():
    if sys.platform == 'win32':
        root = Path(os.getenv('APPDATA') or Path.home() / 'AppData/Roaming')
    else:
        root = Path(os.getenv('XDG_CONFIG_HOME') or Path.home() / '.config')
    return root / 'visualizer' / 'settings.json'


def load():
    path = location()
    try:
        settings = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise ValueError(f'Cannot read {path}. Check the file before continuing.') from exc
    if (not isinstance(settings, dict)
            or settings.get('target', 'modal') not in ('modal', 'local')
            or set(settings) - {'target', 'seconds', 'rife', 'output_root'}
            or any(not isinstance(settings[k], str) or not Path(settings[k]).is_absolute()
                   for k in ('rife', 'output_root') if k in settings)
            or ('seconds' in settings and (type(settings['seconds']) is not int
                                           or not 1 <= settings['seconds'] <= MAX_RENDER_SECONDS))):
        raise ValueError(f'Invalid defaults in {path}. Correct or move that file.')
    return settings


def rife_path(settings):
    value = settings.get('rife') or shutil.which('rife-ncnn-vulkan')
    return Path(value) if value else None


def valid_rife(path):
    return bool(path and path.is_file() and os.access(path, os.X_OK)
                and (path.parent / 'rife-v4').is_dir())


def output_root(settings):
    return Path(settings.get('output_root', Path.home() / 'Videos' / 'Visualizer'))


def add_render_limit(parser, description):
    def seconds(value):
        number = int(value)
        if not 1 <= number <= MAX_RENDER_SECONDS:
            raise argparse.ArgumentTypeError(f'Choose a maximum runtime from 1 to {MAX_RENDER_SECONDS} seconds.')
        return number

    options = dict(dest='seconds', type=seconds, metavar='SECONDS')
    parser.add_argument('--modal-max-render-time', **options,
                        help=f'{description} in seconds (1-{MAX_RENDER_SECONDS}). Video length comes from the storyboard.')
    parser.add_argument('--seconds', '--modal-timeout-seconds', **options, help=argparse.SUPPRESS)


def main():
    parser = argparse.ArgumentParser(description='Check this computer and save personal defaults for future renders. Video length comes from the storyboard.')
    parser.add_argument('--target', choices=['local', 'modal'])
    parser.add_argument('--output-root', type=Path, help='Parent folder for new jobs')
    parser.add_argument('--rife', type=Path, help='Path to the interpolation executable')
    add_render_limit(parser, 'Default maximum Modal runtime per job')
    args = parser.parse_args()
    try:
        settings = load()
    except ValueError as exc:
        parser.error(str(exc))
    if args.rife and not valid_rife(args.rife):
        parser.error('Choose an executable next to the rife-v4 directory.')
    if args.output_root and args.output_root.exists() and not args.output_root.is_dir():
        parser.error('Choose a directory for --output-root.')
    changes = {k: str(v.absolute()) if isinstance(v, Path) else v
               for k, v in vars(args).items() if v is not None}
    settings.update(changes)
    path = location()
    if changes:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as temp:
            json.dump(settings, temp, indent=2)
        os.replace(temp.name, path)
        print('Saved', path)
    print('Target:', settings.get('target', 'modal'))
    print('Output folders under:', output_root(settings))
    print('Maximum Modal runtime:', str(settings['seconds']) + ' seconds' if 'seconds' in settings
          else 'unset (set --modal-max-render-time before a cloud run)')
    missing = [cmd for cmd in ('ffmpeg', 'ffprobe') if not shutil.which(cmd)]
    if sys.platform == 'win32' and not shutil.which('docker'):
        missing.append('Docker Desktop')
    missing += [package for module, package in [('PIL', 'Pillow'), ('numpy', 'numpy'),
                                                ('cv2', 'opencv-python-headless')]
                if find_spec(module) is None]
    rife = rife_path(settings)
    print('RIFE:', rife if valid_rife(rife) else 'set --rife for interpolation')
    print('Modal client:', 'installed' if find_spec('modal') else 'install modal==1.7.0 for cloud jobs')
    if missing:
        parser.error('Missing client dependencies: ' + ', '.join(missing))
    print('Client dependencies found. Run render --check to verify a particular bundle.')
