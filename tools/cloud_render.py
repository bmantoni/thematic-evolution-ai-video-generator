"""Owner-run custom rendering. One Modal sandbox, followed by local encoding."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid
import zipfile

from render_validation import RenderPlan, validate_storyboard
from tools.private_inputs import capture_bundle
from tools.private_render import job, verified_mount, read_bounded
from tools.verify_proof_video import verify_video

ROOT = Path(__file__).resolve().parents[1]
# Use the deployed Redux runtime (CUDA, ComfyUI, weights) with a snapshot of
# this checkout's renderer. No release promotion or rebuilding the base image.
IMAGE = 'im-4Yw2S2L8LnaCC3jqXxFrOd'
INPUTS = 'visualizer-private-inputs'
ENGINE = ('chain_flux.py', 'checkpoint_store.py', 'storyboard_timing.py',
          'storyboard_resolution.py', 'precision_feedback.py', 'redux_reference.py',
          'render_inputs.py', 'render_settings.py', 'render_validation.py',
          'flux-fp16-image-to-image.json', job.REDUX_SOURCE,
          'deploy/proof/render_job.py', 'deploy/proof/custom_job.py')


def package():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in ENGINE:
            data = (ROOT / name).read_bytes()
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def bootstrap(code, request):
    # Only fixed repository files enter the Python path. Inputs arrive on a
    # separate read-only mount, never in this command or the sandbox logs.
    encoded = base64.b64encode(code).decode()
    program = f"""
import base64, io, os, sys, zipfile
root = '/tmp/visualizer'
os.mkdir(root)
with zipfile.ZipFile(io.BytesIO(base64.b64decode('{encoded}'))) as z:
    z.extractall(root)
sys.path.insert(0, root)
from deploy.proof.custom_job import run
run({request!r})
"""
    if len(program.encode()) > 125000:
        raise ValueError('Engine package exceeds the sandbox argument limit')
    return program


def prepare(bundle):
    data = capture_bundle(str(bundle.absolute()), image='private-uploader:local' if sys.platform == 'win32' else None)
    index = json.loads(data.manifest)
    board = json.loads(data.payloads[index['storyboard']].decode('utf-8-sig'))
    plan = validate_storyboard(board, data.payloads[index['starter']],
                               {p: data.payloads[p] for p in index['references']})
    if board.get('interpolation', {}).get('model', 'rife-v4') != 'rife-v4':
        raise ValueError('Use the supported rife-v4 model')
    return data, plan, board.get('interpolation', {}).get('crf', 17)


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


def launch(modal, request, code, data, destination):
    program = bootstrap(code, request)
    mounts = {
        job.MODEL_ROOT.as_posix(): verified_mount(modal, job.MODELS, '.engineering/model-sources.json', job.RECEIPT),
        job.REDUX_ROOT.as_posix(): verified_mount(modal, job.REDUX['models'], job.REDUX_SOURCE, job.REDUX['inventory']),
        '/results': volume(modal, job.OUTPUTS)}
    inputs = volume(modal, INPUTS, create=True)
    upload(inputs, request['id'], data)
    print('Private upload verified.', flush=True)
    mounts['/inputs'] = inputs.with_mount_options(read_only=True)
    with modal.App('visualizer-custom').run(environment_name=job.ENVIRONMENT) as app:
        started = time.monotonic()
        box = modal.Sandbox.create('python', '-I', '-u', '-c', program, app=app,
                                   image=modal.Image.from_id(IMAGE), volumes=mounts,
                                   block_network=True, gpu='L40S', cpu=(2, 4), memory=(16384, 32768),
                                   timeout=request['timeout'])
        try:
            (destination / 'sandbox.txt').write_text(box.object_id)
            for line in box.stdout:
                print(line.rstrip(), flush=True)
            box.wait()
            if box.returncode:
                print(box.stderr.read()[-1500:], file=sys.stderr)
                raise RuntimeError(f'GPU worker exited with status {box.returncode}. No retry.')
        finally:
            if box.returncode is None:
                box.terminate(wait=True)
        print(f'Sandbox elapsed {time.monotonic() - started:.1f}s', flush=True)


def retrieve(store, request, destination):
    key = request['id']
    report = json.loads(read_bounded(store, key + '/complete.json', 65536))
    if report['request'] != request:
        raise ValueError('Different render returned')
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
    return report


def check_tools(plan, rife):
    if not all(shutil.which(cmd) for cmd in ('ffmpeg', 'ffprobe')):
        raise ValueError('Install FFmpeg and FFprobe first')
    if plan.interpolation and (not rife or not rife.is_file() or not (rife.parent / 'rife-v4').is_dir()):
        raise ValueError('Supply --rife with the executable beside the rife-v4 directory')


def finish(destination, plan, crf, rife):
    video = destination / 'finished.mp4'
    if not video.exists():
        if plan.interpolation:
            command = [sys.executable, str(ROOT / 'interpolate_frames.py'), str(destination),
                       '--source-fps', str(plan.generation_fps), '--output-fps', str(plan.output_fps),
                       '--rife', str(rife), '--crf', str(crf), '--video-name', video.name]
        else:
            command = ['ffmpeg', '-n', '-loglevel', 'error', '-framerate', str(plan.generation_fps),
                       '-i', str(destination / 'frame_%06d.png'), '-vf', f'fps={plan.output_fps}',
                       '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(video)]
        subprocess.run(command, check=True)
    evidence = verify_video(video, plan)
    print(f"Verified {evidence['decoded_frames']} frames. Video saved to {video}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--rife', type=Path, default=shutil.which('rife-ncnn-vulkan'),
                        help='RIFE executable, defaults to rife-ncnn-vulkan on PATH')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--render', action='store_true', help='Upload privately and run one paid L40S')
    mode.add_argument('--retrieve', action='store_true', help='Download and finish only, no new GPU')
    parser.add_argument('--seconds', type=int, choices=range(1, 3601), metavar='1-3600')
    args = parser.parse_args()
    destination = args.output.absolute()
    if args.retrieve and (args.bundle or args.seconds):
        parser.error('Retrieval uses the saved request. Omit --bundle and --seconds.')
    receipt = destination / 'request.json'
    if args.retrieve:
        request = json.loads(receipt.read_bytes())
        plan = RenderPlan(**request['plan'])
        check_tools(plan, args.rife)
    else:
        if not args.bundle or (args.render and not args.seconds):
            parser.error('Supply --bundle and explicitly set --seconds when rendering')
        if destination.exists():
            parser.error('Use a new output folder, or --retrieve to finish an existing job.')
        if destination.resolve().is_relative_to(args.bundle.resolve()):
            parser.error('Choose an output folder outside the input bundle.')
        data, plan, crf = prepare(args.bundle)
        check_tools(plan, args.rife)
        code = package()
        request = dict(id=uuid.uuid4().hex, image=IMAGE, engine=hashlib.sha256(code).hexdigest(),
                       manifest=data.manifest_sha256, plan=vars(plan), timeout=args.seconds, crf=crf)
        bootstrap(code, request)
        print(f'{plan.width} x {plan.height}, {plan.generated_frames} generated frames, '
              f'{plan.output_frames} video frames at {plan.output_fps} FPS, {plan.duration_seconds:g}s',
              flush=True)
        if not args.render:
            print('Check passed. No upload or GPU requested.')
            return
        print(f'One L40S for up to {args.seconds} seconds. No automatic retries.', flush=True)
        destination.mkdir(parents=True)
        job.write_new(destination, receipt.name, json.dumps(request, indent=2).encode())
    import modal
    if args.render:
        launch(modal, request, code, data, destination)
    report = retrieve(volume(modal, job.OUTPUTS), request, destination)
    saved = destination / 'report.json'
    if saved.exists():
        if json.loads(saved.read_bytes()) != report:
            raise ValueError('Saved report differs from remote result')
    else:
        job.write_new(destination, saved.name, json.dumps(report, indent=2).encode())
    finish(destination, plan, request['crf'], args.rife)


if __name__ == '__main__':
    main()
