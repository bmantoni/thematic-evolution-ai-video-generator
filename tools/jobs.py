"""Find local receipts and reconnect to an existing Modal render."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
import time

from tools import preferences


def index():
    return preferences.location().parent / 'jobs'


def remember(folder, key, name):
    # A pointer also finds custom outputs after the default root changes.
    try:
        index().mkdir(parents=True, exist_ok=True)
        with (index() / f'{key}.json').open('x', encoding='utf-8') as stream:
            json.dump({'folder': str(folder.resolve()), 'name': name}, stream)
    except OSError:
        print('Could not save a history shortcut. Use the output folder as the job argument.',
              file=sys.stderr)


def receipt(folder):
    request = json.loads((folder / 'request.json').read_bytes())
    if not isinstance(request, dict) or not isinstance(request.get('id'), str) or not request['id'].isalnum():
        raise ValueError('Invalid render ID')
    if not isinstance(request.get('plan'), dict) or type(request['plan'].get('generated_frames')) is not int:
        raise ValueError('Invalid render plan')
    return request


def history(root):
    folders = {p.parent.resolve(): None for p in root.glob('*/request.json')}
    for pointer in index().glob('*.json'):
        try:
            entry = json.loads(pointer.read_bytes())
            folder = Path(entry['folder'])
            if folder.is_absolute() and (folder / 'request.json').is_file():
                folders[folder] = (pointer.stem, entry['name'])
        except (OSError, ValueError, KeyError, TypeError):
            continue
    items = []
    for folder, shortcut in folders.items():
        try:
            request = receipt(folder)
            stamp = (folder / 'request.json').stat().st_mtime
        except (OSError, ValueError):
            print(f'Skipping unreadable receipt in {folder}', file=sys.stderr)
            continue
        name = shortcut[1] if shortcut and shortcut[0] == request['id'] else folder.name
        items.append((stamp, folder, name, request))
    return sorted(items, key=lambda item: item[0], reverse=True)


def resolve(selector, root):
    path = Path(selector).expanduser()
    if (path / 'request.json').is_file():
        return path.resolve(), receipt(path)
    matches = [(folder, req) for _, folder, _, req in history(root)
               if req['id'].startswith(selector)]
    if len(matches) != 1:
        raise ValueError('Ambiguous job ID. Use the output path or a longer ID.' if matches else
                         'Job not found. Supply the original output folder or check visualizer jobs.')
    return matches[0]


def local_state(folder, request):
    video = 'modulated.mp4' if 'effects_sha256' in request else 'finished.mp4'
    if (folder / video).is_file():
        return f'Video on disk: {video}'
    if request.get('mode') == 'local':
        return 'Local video incomplete'
    if (folder / 'report.json').is_file():
        return 'Downloaded, finishing pending'
    return None


def on_disk(folder, request):
    state = local_state(folder, request)
    if state:
        return state
    if (folder / 'sandbox.txt').is_file():
        return 'Check Modal with status'
    return 'No worker ID saved'


def list_jobs(root):
    items = history(root)
    if not items:
        print(f'No saved jobs. Checked {root} and saved shortcuts.')
    for stamp, folder, name, request in items:
        target = 'local' if request.get('mode') == 'local' else 'Modal'
        date = datetime.fromtimestamp(stamp).strftime('%Y-%m-%d %H:%M')
        print(f"{request['id'][:12]}  {date}  {target}  {name}  {on_disk(folder, request)}")
        print(f'  {folder}')


def observe(modal, folder, request, watch):
    from tools import cloud_render as cloud
    store = cloud.volume(modal, cloud.job.OUTPUTS)
    key = request['id']
    total = request['plan']['generated_frames']
    worker_file = folder / 'sandbox.txt'
    worker = None
    grace = 3
    last_count = None
    while True:
        try:
            report = cloud.completion(store, request)
        except FileNotFoundError:
            report = None
        if report is not None:
            print(f'Ready to download. Run visualizer download {key[:12]} or use the output folder.')
            return
        if not worker_file.is_file():
            print('No worker ID or completed result found. Check Modal before starting another render.')
            return
        if worker is None:
            worker = modal.Sandbox.from_id(worker_file.read_text().strip())
        code = worker.poll()
        try:
            names = {Path(item.path).name for item in store.listdir(key)}
        except (FileNotFoundError, modal.exception.NotFoundError):
            # The result directory may not exist while the worker starts.
            names = set()
        count = sum(f'frame_{i:06}.png' in names for i in range(total))
        if code is not None:
            if code:
                print(f'Worker stopped with exit code {code}. {count}/{total} source frames visible. No retry.')
            elif watch and grace:
                print('Worker exited. Waiting for saved results...', flush=True)
                grace -= 1
                time.sleep(5)
                continue
            else:
                print('Worker exited successfully. Result not yet visible. Check status again shortly.')
            return
        if count != last_count:
            print(f'Running on Modal. {count}/{total} source frames visible.', flush=True)
            last_count = count
        if not watch:
            return
        time.sleep(10)


def main(command):
    parser = argparse.ArgumentParser(description={
        'jobs': 'List saved render folders offline, newest first.',
        'status': 'Check one job without starting compute.',
        'watch': 'Follow an existing Modal job. Ctrl+C stops watching only.',
        'resume': 'Continue compatible work. New paid compute requires confirmation.',
        'download': 'Retrieve and finish an existing Modal render without launching compute.',
    }[command])
    parser.add_argument('--root', type=Path, help='Search this folder instead of the default output root, plus saved shortcuts')
    if command != 'jobs':
        parser.add_argument('job', help='Unique job ID prefix or original output folder')
    if command in ('download', 'resume'):
        parser.add_argument('--rife', type=Path)
    args = parser.parse_args()
    try:
        settings = preferences.load()
        root = args.root or preferences.output_root(settings)
        if command == 'jobs':
            return list_jobs(root)
        folder, request = resolve(args.job, root)
        print(f"Job {request['id']} · {folder}")
        if command == 'resume':
            from tools.resume_render import resume
            return resume(parser, folder, request, args.rife or preferences.rife_path(settings))
        state = local_state(folder, request)
        if command != 'download' and state:
            print(state)
            return
        from tools import cloud_render as cloud
        if command == 'download':
            if request.get('mode') == 'local':
                parser.error('Local jobs already use the output folder.')
            rife = args.rife or preferences.rife_path(settings)
            cloud.check_tools(cloud.RenderPlan(**request['plan']), rife)
            return cloud.download(cloud.modal_client(parser), request, folder, rife)
        if command == 'watch':
            print('Checking every 10 seconds. Ctrl+C stops watching and leaves the worker running.', flush=True)
        observe(cloud.modal_client(parser), folder, request, command == 'watch')
    except KeyboardInterrupt:
        print('Stopped the client. No remote worker was stopped.')
        raise SystemExit(130) from None
    except FileNotFoundError as exc:
        parser.error(f'File or result unavailable. Check the output folder and job status. {exc}')
    except ConnectionError:
        parser.error('Connection lost. Run status or watch again using the same job ID.')
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    except Exception as exc:
        parser.error(f'{exc} Check the saved job status before retrying.')
