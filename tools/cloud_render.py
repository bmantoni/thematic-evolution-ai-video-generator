"""Render a checked bundle with local ComfyUI or one Modal sandbox. Use --check for a preview."""
import argparse
from contextlib import chdir
import base64
import hashlib
import io
import json
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile

from render_validation import RenderPlan, validate_storyboard
from storyboard_timing import uses_scenes
from tools import engine_registry as registry, jobs, preferences, render_progress
from tools.bundle_manifest import build_manifest
from tools.private_inputs import capture_bundle
from tools.private_render import job, verified_mount, read_bounded, resources
from tools.verify_proof_video import verify_video

ROOT = Path(__file__).resolve().parents[1]
# Only explicit development renders overlay a checkout on the tested Redux runtime.
DEV_IMAGE = 'im-4Yw2S2L8LnaCC3jqXxFrOd'
INPUTS = 'visualizer-private-inputs'
ENGINE = ('chain_flux.py', 'checkpoint_store.py', 'storyboard_timing.py',
          'storyboard_resolution.py', 'precision_feedback.py', 'redux_reference.py', 'modulate_video.py',
          'render_inputs.py', 'render_settings.py', 'render_validation.py',
          'flux-fp16-image-to-image.json', job.REDUX_SOURCE,
          'deploy/proof/render_job.py', 'deploy/proof/custom_job.py')


LOCAL_SCENE_FILES = registry.staging.SCENE_MODULES


LEGACY_RUNNER = ('deploy/proof/render_job.py', 'deploy/proof/custom_job.py')
RUNNER = LEGACY_RUNNER + ('deploy/proof/scene_job.py',)


def read_registry():
    metadata = ROOT / '.git'
    if not metadata.exists():
        return registry.read_public()
    if sys.platform == 'linux' and metadata.is_file():
        # A worktree created by Git for Windows can contain a drive-letter gitdir.
        gitdir = metadata.read_text(encoding='utf-8').strip().removeprefix('gitdir: ')
        if PureWindowsPath(gitdir).is_absolute():
            return registry.read_public()
    with chdir(ROOT):
        return registry.read()


def check_release_limits(pin, plan, held=0):
    if pin.get('mode') != 'release':
        return
    versions = json.loads((ROOT / 'engine-versions.json').read_bytes())
    if held and pin['release'] == versions.get('v1.3.0'):
        raise ValueError('v1.3.0 predates camera holds. Use --local or --dev.')
    if pin['release'] == versions.get('v1.3.0') and (
            plan.width * plan.height > 1_327_104 or plan.generated_frames > 120
            or plan.output_frames > 720):
        raise ValueError('This plan exceeds v1.3.0 limits. Use --dev for the Full HD trial '
                         'or reduce the resolution or frame count.')


def select_engine(dev, selector):
    if dev:
        code = package()
        return code, dict(mode='dev', image=DEV_IMAGE, engine=hashlib.sha256(code).hexdigest(),
                          inventory=job.RECEIPT, models=job.MODELS, redux=job.REDUX)
    if selector.startswith('v'):
        versions = json.loads((ROOT / 'engine-versions.json').read_bytes())
        if selector not in versions:
            raise ValueError(f'Unknown engine version {selector}. Use a listed version or full release ID.')
        selector = versions[selector]
    revision, state = read_registry()
    release = registry.resolve(state, selector)
    if registry.PRIVATE_CAPABILITY not in release.get('capabilities', []):
        raise ValueError(f"Release {registry.digest(release)} cannot render private bundles. "
                         "Select a compatible --release ID or explicitly use --dev.")
    key = registry.validate_private_release(release)
    capable = registry.SCENE_CAPABILITY in release['capabilities']
    code = package(RUNNER if capable else LEGACY_RUNNER)
    extra = {'scene_matcher': registry.SCENE_CAPABILITY} if capable else {}
    return code, dict(mode='release', registry=revision, release=key, image=release['image'], **extra,
                      engine=release['engine'], inventory=release['inventory'], models=release['models'],
                      redux=release['redux'], runner=hashlib.sha256(code).hexdigest())


def package(files=ENGINE):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            data = (ROOT / registry.staging.source_path(name)).read_bytes()
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def bootstrap(code, request):
    # Only fixed repository files enter the Python path. Inputs arrive on a
    # separate read-only mount, never in this command or the sandbox logs.
    encoded = base64.b64encode(code).decode()
    entry = 'scene_job' if scene_capable(request) else 'custom_job'
    program = f"""
import base64, io, os, sys, zipfile
root = '/tmp/visualizer'
os.mkdir(root)
with zipfile.ZipFile(io.BytesIO(base64.b64decode('{encoded}'))) as z:
    z.extractall(root)
sys.path.insert(0, root)
from deploy.proof.{entry} import run
from deploy.proof.render_job import PROOF
from pathlib import Path
engine = PROOF if {request.get('mode') == 'release'} else Path(root)
sys.path.insert(0, str(engine))
run({request!r}, engine)
"""
    if len(program.encode()) > 125000:
        raise ValueError('Engine package exceeds the sandbox argument limit')
    return program


def local_engine(board):
    """Pin the scene modules used to recover local decisions."""
    digest = hashlib.sha256(package())
    if uses_scenes(board):
        for name in LOCAL_SCENE_FILES:
            digest.update(hashlib.sha256((ROOT / name).read_bytes()).digest())
    return digest.hexdigest()


def scene_capable(pin):
    return pin.get('mode') == 'release' and pin.get('scene_matcher') == registry.SCENE_CAPABILITY


def prepare(bundle, *, local_scenes=False):
    try:
        data = capture_bundle(str(bundle.absolute()), make_manifest=build_manifest, local_scenes=local_scenes,
                              image='private-uploader:local' if sys.platform == 'win32' else None)
    except ValueError as exc:
        if sys.platform == 'win32':
            raise ValueError('Check Docker Desktop, rebuild the validator if needed, and recheck '
                             'the bundle with tools/check-bundle.ps1.') from exc
        raise
    index = json.loads(data.manifest)
    board = json.loads(data.payloads[index['storyboard']].decode('utf-8-sig'))
    plan = validate_storyboard(board, data.payloads[index['starter']],
                               {p: data.payloads[p] for p in index['references']}, local_scenes=local_scenes)
    if board.get('interpolation', {}).get('model', 'rife-v4') != 'rife-v4':
        raise ValueError('Use the supported rife-v4 model')
    post = None
    if board.get('storyboard_version') == 2:
        from storyboard_timing import modulation_for_stage, split_storyboard
        config = modulation_for_stage(split_storyboard(board)[2], 'post')
        if config.get('enabled', True) and (config['events'] or config['modulations']):
            from modulate_video import schedule
            events = schedule(config, plan.output_frames / plan.output_fps)
            if events:
                print(f'{len(events)} post effects scheduled for local finishing.')
                post = data.payloads[index['storyboard']]
    return data, plan, board.get('interpolation', {}).get('crf', 17), post, board


def volume(modal, name, create=False):
    return modal.Volume.from_name(name, version=2, environment_name=job.ENVIRONMENT,
                                  create_if_missing=create)


def upload(store, key, data):
    with store.batch_upload() as batch:
        for name, content in data.payloads.items():
            batch.put_file(io.BytesIO(content), f'/{key}/{name}')
    with store.batch_upload() as batch:
        batch.put_file(io.BytesIO(data.manifest), f'/{key}/manifest.json')
    for name, content in {**data.payloads, 'manifest.json': data.manifest}.items():
        if read_bounded(store, f'{key}/{name}', len(content)) != content:
            raise ValueError('Remote bundle does not match local input')


def camera_frames(data, total):
    # Continuations use the same verified input snapshot as fresh jobs.
    name = json.loads(data.manifest).get('storyboard')
    if name is None:
        return {}
    board = json.loads(data.payloads[name].decode('utf-8-sig'))
    return render_progress.camera_frames(board, total)


def launch(modal, request, code, data, destination):
    program = bootstrap(code, request)
    mounts = {
        job.MODEL_ROOT.as_posix(): verified_mount(modal, job.MODELS, 'deploy/models/model-sources.json', job.RECEIPT),
        job.REDUX_ROOT.as_posix(): verified_mount(modal, job.REDUX['models'], 'deploy/models/redux-model-sources.json', job.REDUX['inventory']),
        '/results': volume(modal, job.OUTPUTS)}
    inputs = volume(modal, INPUTS, create=True)
    print('Uploading and checking inputs...', flush=True)
    upload(inputs, request['id'], data)
    print('Private upload verified.', flush=True)
    mounts['/inputs'] = inputs.with_mount_options(read_only=True)
    # An independent sandbox survives a disconnected local monitor.
    app = modal.App.lookup('visualizer-custom', environment_name=job.ENVIRONMENT,
                           create_if_missing=True)
    print('Starting the Modal worker...', flush=True)
    total = request['plan']['generated_frames']
    progress = render_progress.Progress(total, request['timeout'], held=camera_frames(data, total))
    box = modal.Sandbox.create('python', '-I', '-u', '-c', program, app=app,
                               image=modal.Image.from_id(request['image']), volumes=mounts,
                               block_network=True,
                               **resources(rehearsal=False, sandbox_seconds=request['timeout']))
    try:
        (destination / 'sandbox.txt').write_text(box.object_id)
        progress.monitor(box.stdout)
        box.wait()
        if box.returncode:
            print(box.stderr.read()[-1500:], file=sys.stderr)
            raise RuntimeError(f'GPU worker exited with status {box.returncode}. No retry.')
    except (Exception, KeyboardInterrupt) as exc:
        if box.returncode is None:
            print(f"Monitor disconnected. Run visualizer watch {request['id'][:12]}. Do not relaunch.", flush=True)
        if isinstance(exc, KeyboardInterrupt):
            raise SystemExit(130) from None
        raise
    progress.complete()


def completion(store, request):
    report = json.loads(read_bounded(store, request['id'] + '/complete.json', 65536))
    if not isinstance(report, dict) or report.get('request') != request:
        raise ValueError('Different render returned')
    return report


def retrieve(store, request, destination):
    key = request['id']
    print('Retrieving and verifying source frames...', flush=True)
    report = completion(store, request)
    archive = destination / 'frames.zip'
    if not archive.exists():
        partial = destination / ('download-' + uuid.uuid4().hex)
        with partial.open('xb') as stream:
            for chunk in store.read_file(key + '/frames.zip'):
                stream.write(chunk)
        partial.rename(archive)
    with zipfile.ZipFile(archive) as frames:
        for index in range(request['plan']['generated_frames']):
            name = f'frame_{index:06}.png'
            data = frames.read(name)
            if hashlib.sha256(data).hexdigest() != report['frames'][name]:
                raise ValueError('Changed frame')
            path = destination / name
            if path.exists() and path.read_bytes() == data:
                continue
            job.write_new(destination, name, data)
    print(f"Retrieved {len(report['frames'])} frames in {report['generation_seconds']}s of generation.")
    if request.get('scenes'):
        detail = report['scenes']
        for item in detail['anchors']:
            choice = item['anchor']
            outcome = 'no anchor' if choice is None else f'anchor {choice}'
            print(f"Scene at frame {item['first']}: {outcome}")
        if 'matcher' in detail:
            timing = detail['matcher']
            print(f"CPU CLIP: {timing['startup_seconds']:.2f}s startup, "
                  f"{timing['images']} images in {timing['image_seconds']:.2f}s, "
                  f"{timing['prompts']} prompts in {timing['text_seconds']:.2f}s")
    return report


def check_tools(plan, rife):
    if not all(shutil.which(cmd) for cmd in ('ffmpeg', 'ffprobe')):
        raise ValueError('Install FFmpeg and FFprobe first')
    if plan.interpolation and not preferences.valid_rife(rife):
        raise ValueError('Supply --rife with the executable beside the rife-v4 directory')


def finish(destination, plan, crf, rife):
    video = destination / 'finished.mp4'
    if not video.exists():
        print('Interpolating and encoding locally...' if plan.interpolation else 'Encoding locally...', flush=True)
        if plan.interpolation:
            command = [sys.executable, str(ROOT / 'interpolate_frames.py'), str(destination),
                       '--source-fps', str(plan.generation_fps), '--output-fps', str(plan.output_fps),
                       '--rife', str(rife), '--crf', str(crf), '--video-name', video.name]
        else:
            command = ['ffmpeg', '-n', '-loglevel', 'error', '-framerate', str(plan.generation_fps),
                       '-i', str(destination / 'frame_%06d.png'), '-vf', f'fps={plan.output_fps}',
                       '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(video)]
        subprocess.run(command, check=True)
    print('Verifying the video...', flush=True)
    evidence = verify_video(video, plan)
    print(f"Verified {evidence['decoded_frames']} frames. Video saved to {video}")


def local_generation(data, destination, *, dry_run, total=None, resume=False, branch=False):
    # Keep the exact paths used by the engine so checkpoint identity is stable.
    index = json.loads(data.manifest)
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) if dry_run else destination / 'inputs'
        output = destination / 'generation'
        if not resume:
            source.mkdir(exist_ok=dry_run)
            for name, content in {**data.payloads, 'manifest.json': data.manifest}.items():
                path = source / name
                path.parent.mkdir(exist_ok=True, parents=True)
                job.write_new(path.parent, path.name, content)
        command = [sys.executable, '-B', '-u', str(ROOT / 'chain_flux.py'),
                   '--storyboard', str(source / index['storyboard']),
                   '--image', str(source / index['starter']), '--output', str(output),
                   '--skip-interpolation']
        if dry_run:
            subprocess.run(command + ['--dry-run'], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
            return
        if branch:
            command.extend(['--branch-request', str(destination / 'request.json')])
        if resume:
            command.append('--resume')
        print('Starting local generation...', flush=True)
        progress = render_progress.Progress(total, held=camera_frames(data, total))
        with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, text=True,
                              errors='replace') as process:
            progress.monitor(process.stdout)
            if process.wait():
                raise subprocess.CalledProcessError(process.returncode, command)
        progress.complete()
        # Preserve the CLI's existing top-level source frame paths.
        for index in range(total):
            frame = output / f'frame_{index:06}.png'
            target = destination / frame.name
            if target.exists():
                if target.read_bytes() != frame.read_bytes():
                    raise ValueError(f'Different local frame: {target}')
                continue
            try:
                target.hardlink_to(frame)
            except OSError:
                job.write_new(destination, target.name, frame.read_bytes())


def finish_job(destination, request, rife):
    plan = RenderPlan(**request['plan'])
    config = destination / 'effects.json'
    if 'effects_sha256' in request:
        if hashlib.sha256(config.read_bytes()).hexdigest() != request['effects_sha256']:
            raise ValueError('Saved storyboard for post effects changed')
    finish(destination, plan, request['crf'], rife)
    if 'effects_sha256' in request:
        video = destination / 'modulated.mp4'
        if not video.exists():
            print('Applying storyboard effects locally...', flush=True)
            subprocess.run([sys.executable, str(ROOT / 'modulate_video.py'),
                            str(destination / 'finished.mp4'), '--config', str(config),
                            '--crf', str(request['crf']), '--output', str(video)], check=True)
        verify_video(video, plan)
        print('Verified video with storyboard effects:', video)


def modal_client(parser):
    try:
        import modal
    except ImportError:
        parser.error('Install the Modal client with python -m pip install modal==1.7.0')
    return modal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path)
    parser.add_argument('--output', type=Path)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--modal', action='store_true', help='Use the promoted Modal engine')
    selection.add_argument('--local', action='store_true', help='Use local ComfyUI and checkout code')
    selection.add_argument('--release', help='Version tag or full release ID (defaults to the promoted release)')
    selection.add_argument('--dev', action='store_true', help='Use local renderer code on the development image')
    parser.add_argument('--rife', type=Path,
                        help='RIFE executable, defaults to rife-ncnn-vulkan on PATH')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Validate only, without starting or prompting')
    mode.add_argument('--render', action='store_true', help='Start immediately without confirmation (paid on Modal)')
    mode.add_argument('--retrieve', action='store_true', help='Download and finish only, no new GPU')
    preferences.add_render_limit(parser, 'Maximum Modal runtime for this job')
    args = parser.parse_args()
    try:
        settings = preferences.load()
    except ValueError as error:
        parser.error(str(error))
    args.rife = args.rife or preferences.rife_path(settings)
    if not (args.retrieve or args.modal or args.dev or args.release is not None or args.local):
        args.local = settings.get('target') == 'local'
    if args.local and (args.retrieve or args.seconds):
        parser.error('--retrieve and --modal-max-render-time apply only to Modal jobs')
    if args.retrieve and args.modal:
        parser.error('Retrieval uses the saved target.')
    if args.retrieve and not args.output:
        parser.error('Supply --output pointing at the existing job')
    key = uuid.uuid4().hex
    destination = (args.output or preferences.output_root(settings) / key).absolute()
    if args.retrieve and (args.bundle or args.seconds or args.dev or args.release is not None):
        parser.error('Retrieval uses the saved request. Omit bundle, runtime limit and engine options.')
    receipt = destination / 'request.json'
    if args.retrieve:
        print('Job:', destination.name, flush=True)
        request = json.loads(receipt.read_bytes())
        if request.get('mode') == 'local':
            parser.error('Local renders do not use Modal retrieval')
        plan = RenderPlan(**request['plan'])
        check_tools(plan, args.rife)
    else:
        if not args.bundle:
            parser.error('Supply --bundle with the folder containing board.json')
        if args.render and not args.local and not args.seconds:
            parser.error('Explicit --render on Modal requires --modal-max-render-time. Omit --render to confirm interactively.')
        print('Job:', args.bundle.resolve().name, '·', key[:12], flush=True)
        if not args.local:
            args.seconds = args.seconds or settings.get('seconds')
        if destination.exists():
            parser.error('Use a new output folder, or --retrieve to finish an existing job.')
        if destination.resolve().is_relative_to(args.bundle.resolve()):
            parser.error('Choose an output folder outside the input bundle.')
        if args.local:
            pin = dict(mode='local')
            print('Local ComfyUI at 127.0.0.1:8188 with the checkout engine')
        else:
            try:
                code, pin = select_engine(args.dev, 'default' if args.release is None else args.release)
            except (ValueError, subprocess.CalledProcessError) as error:
                parser.error(str(error))
            if args.dev:
                print('Modal engine: development checkout', pin['engine'][:12], flush=True)
            else:
                versions = json.loads((ROOT / 'engine-versions.json').read_bytes())
                version = next((tag for tag, key in versions.items() if key == pin['release']), '')
                selection_label = 'pinned' if args.release else 'promoted'
                print(f"Modal engine: {selection_label} {version} ({pin['release'][:12]})", flush=True)
        try:
            data, plan, crf, post, board = prepare(args.bundle, local_scenes=True)
            scenes = uses_scenes(board)
            if scenes and not args.local and not scene_capable(pin):
                parser.error('This engine lacks scene support. Select a scene-capable release or --local.')
            if args.local:
                pin['engine'] = local_engine(board)
            held = len(render_progress.camera_frames(board, plan.generated_frames))
            check_release_limits(pin, plan, held)
            check_tools(plan, args.rife)
        except ImportError as error:
            parser.error(f'{error}. Install numpy and opencv-python-headless for storyboard effects.')
        except ValueError as error:
            parser.error(str(error))
        request = dict(id=key, **pin,
                       manifest=data.manifest_sha256, plan=vars(plan), timeout=args.seconds, crf=crf)
        if post:
            request['effects_sha256'] = hashlib.sha256(post).hexdigest()
        if not args.local:
            if scenes:
                request['scenes'] = True
            bootstrap(code, request)
        if scenes:
            print('Automatic scenes enabled. Anchors are chosen during generation.')
            if not args.local:
                print('The selected Modal engine includes CPU CLIP for destination checks.')
            elif any('scene' in event for event in board.get('timeline', [])):
                from tools.scene_readiness import CLIP, mode
                if mode() == CLIP:
                    print('Local CPU CLIP available for scene destination checks.')
                else:
                    print('Timing and visual checks only. Install the local model for destination checks.')
        if held or scenes:
            print(f'{plan.generated_frames - held} FLUX calls, {held} camera-only frames.')
        print(f'{plan.width} x {plan.height}, {plan.generated_frames} source frames, '
              f'{plan.output_frames} video frames at {plan.output_fps} FPS, video length {plan.duration_seconds:g}s',
              flush=True)
        print('Output folder:', destination, flush=True)
        if not args.local:
            render_progress.preview(plan, args.seconds, board)
            if not args.seconds:
                print('Set --modal-max-render-time on setup or render before launching.')
        if not args.render:
            if args.local:
                local_generation(data, destination, dry_run=True)
            if args.check or not sys.stdin.isatty() or not (args.local or args.seconds):
                print('Check passed. No upload or GPU requested.')
                return
            question = ('Start local generation?' if args.local else
                        'Upload this bundle and start one paid Modal job?')
            try:
                confirmed = input(question + ' [y/N] ').strip().lower() in ('y', 'yes')
            except EOFError:
                confirmed = False
            if not confirmed:
                print('Cancelled. No upload or GPU requested.')
                return
            args.render = True
        if not args.local:
            modal = modal_client(parser)
        destination.mkdir(parents=True)
        if post:
            job.write_new(destination, 'effects.json', post)
        job.write_new(destination, receipt.name, json.dumps(request, indent=2).encode())
        jobs.remember(destination, key, args.bundle.resolve().name)
        if args.local:
            local_generation(data, destination, dry_run=False, total=plan.generated_frames)
            finish_job(destination, request, args.rife)
            return
    if args.retrieve:
        modal = modal_client(parser)
    else:
        launch(modal, request, code, data, destination)
    download(modal, request, destination, args.rife)


def download(modal, request, destination, rife):
    report = retrieve(volume(modal, job.OUTPUTS), request, destination)
    saved = destination / 'report.json'
    if saved.exists():
        if json.loads(saved.read_bytes()) != report:
            raise ValueError('Saved report differs from remote result')
    else:
        job.write_new(destination, saved.name, json.dumps(report, indent=2).encode())
    finish_job(destination, request, rife)


if __name__ == '__main__':
    main()
