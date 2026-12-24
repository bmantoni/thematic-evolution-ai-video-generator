"""Continue a verified render, never relaunch a running or uncertain job."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import uuid

from deploy.proof import custom_job
from render_inputs import _inventory
from render_settings import DEFAULT_LIMITS
from tools import cloud_render as cloud, jobs
from tools.private_render import job, read_bounded
from tools.preferences import MAX_RENDER_SECONDS
from tools.render_progress import compute_cost


def pinned_code(request):
    if request.get('mode') not in ('dev', 'release'):
        raise ValueError('This job predates pinned checkpoint support.')
    code, pin = cloud.select_engine(request['mode'] == 'dev', request.get('release'))
    # Promotion can change the registry revision, never the selected engine.
    if (request.get('scene_matcher') != pin.get('scene_matcher')
            or any(request.get(k) != v for k, v in pin.items() if k != 'registry')):
        raise ValueError('Incompatible engine, runner or model inventory. Use the original checkout.')
    return code


def original_inputs(store, request):
    key = request['id']
    raw = read_bounded(store, f'{key}/manifest.json', DEFAULT_LIMITS.max_manifest_bytes)
    if hashlib.sha256(raw).hexdigest() != request['manifest']:
        raise ValueError('The original input manifest changed.')
    _, _, _, hashes = _inventory(json.loads(raw), DEFAULT_LIMITS)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        job.write_new(folder, 'manifest.json', raw)
        remaining = DEFAULT_LIMITS.max_bundle_bytes
        for name in hashes:
            data = read_bounded(store, f'{key}/{name}', min(DEFAULT_LIMITS.max_image_bytes, remaining))
            remaining -= len(data)
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            job.write_new(folder, name, data)
        data, plan, crf, post, board = cloud.prepare(folder, local_scenes=cloud.scene_capable(request))
        if cloud.uses_scenes(board) != request.get('scenes', False):
            raise ValueError('Original scene selection changed.')
    if vars(plan) != request['plan'] or crf != request['crf'] or (
            hashlib.sha256(post).hexdigest() if post else None) != request.get('effects_sha256'):
        raise ValueError('The original render plan or effects changed.')
    return data, post


def recover_frames(store, request, output):
    key = request['id']
    names = {Path(item.path).name for item in store.listdir(key)}
    if 'resume.json' not in names:
        raise ValueError('No resumable checkpoint. Older PNG-only jobs lack the engine records.')
    frames = {name for name in names if name.startswith('frame_') and name.endswith('.png')}
    count = len(frames)
    if not count or frames != {f'frame_{i:06}.png' for i in range(count)}:
        raise ValueError('Need a continuous sequence of saved frames from frame zero.')
    records = {name for name in names if name.startswith('record_') and name.endswith('.json')}
    if records != {f'record_{i:06}.json' for i in range(count)}:
        raise ValueError('Missing or unmatched checkpoint record. Check again after storage sync.')

    print(f'Checking {count} saved frames before any new compute...', flush=True)
    def read(name):
        return read_bounded(store, f'{key}/{name}', DEFAULT_LIMITS.max_image_bytes)
    binding = custom_job.restore(read, output, count, request)
    return dict(id=key, binding=binding, count=count)


def continue_cloud(modal, folder, request, rife):
    prior = folder / 'continuation.json'
    if prior.exists():
        child = json.loads(prior.read_bytes())['id']
        print(f'Continuation already reserved. Check visualizer status {child[:12]}. No new worker.')
        return
    store = cloud.volume(modal, job.OUTPUTS)
    try:
        cloud.completion(store, request)
    except FileNotFoundError:
        pass
    else:
        print('Generation finished. Downloading the existing result.')
        return cloud.download(modal, request, folder, rife)

    marker = folder / 'sandbox.txt'
    if not marker.exists():
        raise ValueError('Worker status unknown. Check Modal before starting another job.')
    worker = modal.Sandbox.from_id(marker.read_text().strip())
    status = worker.poll()
    if status is None:
        print(f"Still running. Use visualizer watch {request['id'][:12]}.")
        return
    if status == 0:
        raise ValueError('Worker finished. Wait for the result and try download again.')
    total = request['plan']['generated_frames']
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / 'checkpoint'
        source = recover_frames(store, request, output)
        count = source['count']
        print(f'Verified {count}/{total} saved frames.')
        if count == total:
            print('All frames survived. Finishing locally without another worker.')
            for frame in output.glob('frame_*.png'):
                target = folder / frame.name
                if not target.exists():
                    job.write_new(folder, frame.name, frame.read_bytes())
                elif target.read_bytes() != frame.read_bytes():
                    raise ValueError(f'Different local frame: {target}')
            return cloud.finish_job(folder, request, rife)

    code = pinned_code(request)
    data, post = original_inputs(cloud.volume(modal, cloud.INPUTS), request)
    limit = request['timeout']
    if type(limit) is not int or not 1 <= limit <= MAX_RENDER_SECONDS:
        raise ValueError('Invalid original runtime limit')
    key = uuid.uuid4().hex
    child = dict(request, id=key, resume=source)
    destination = folder.parent / key
    cloud.bootstrap(code, child)
    print(f'{total-count} frames left. One new paid L40S worker for up to {limit}s. '
          f'Compute at the limit: {compute_cost(limit)} plus storage and transfer.')
    print('New output folder:', destination)
    if not sys.stdin.isatty() or input('Start this paid continuation? [y/N] ').strip().lower() not in ('y', 'yes'):
        print('Cancelled. No new worker.')
        return
    # Reserve once across copies of the same folder, including separate laptops.
    # Never clear an uncertain reservation automatically after a disconnect.
    claims = modal.Dict.from_name('visualizer-continuations', environment_name=job.ENVIRONMENT,
                                  create_if_missing=True)
    if not claims.put(request['id'], key, skip_if_exists=True):
        print(f"Already reserved as {claims.get(request['id'])}. No new worker.")
        return
    job.write_new(folder, prior.name, json.dumps(dict(id=key)).encode())
    destination.mkdir()
    if post:
        job.write_new(destination, 'effects.json', post)
    job.write_new(destination, 'request.json', json.dumps(child, indent=2).encode())
    jobs.remember(destination, key, f"Resume {request['id'][:12]}")
    print('Continuation ID:', key[:12], flush=True)
    cloud.launch(modal, child, code, data, destination)
    cloud.download(modal, child, destination, rife)


def resume(parser, folder, request, rife):
    plan = cloud.RenderPlan(**request['plan'])
    if 'effects_sha256' in request:
        effects = (folder / 'effects.json').read_bytes()
        if hashlib.sha256(effects).hexdigest() != request['effects_sha256']:
            raise ValueError('Saved effects changed')
    video = folder / ('modulated.mp4' if 'effects_sha256' in request else 'finished.mp4')
    if video.is_file():
        cloud.verify_video(video, plan)
        print('Already finished:', video)
        return
    cloud.check_tools(plan, rife)
    if request.get('mode') == 'local':
        data, saved_plan, _, _, board = cloud.prepare(folder / 'inputs', local_scenes=True)
        if request.get('engine') != cloud.local_engine(board):
            raise ValueError('A local continuation needs the original checkpoint-enabled checkout.')
        if data.manifest_sha256 != request['manifest'] or vars(saved_plan) != vars(plan):
            raise ValueError('Saved local inputs changed')
        if 'branch' in request:
            from checkpoint_store import digest
            for i, expected in enumerate(request['branch']['hashes']):
                frame = folder / f'frame_{i:06d}.png'
                if frame.exists() and digest(frame) != expected:
                    raise ValueError(f'Kept frame {i} changed. Restore the original PNG before resuming.')
        cloud.local_generation(data, folder, dry_run=False, total=plan.generated_frames, resume=True,
                               branch='branch' in request)
        return cloud.finish_job(folder, request, rife)
    return continue_cloud(cloud.modal_client(parser), folder, request, rife)
