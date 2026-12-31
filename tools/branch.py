"""Choose the last source frame to keep. Preview a cut or generate a separate local take."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from render_validation import RenderPlan
    from tools.private_inputs import Snapshot

from tools import jobs, preferences


@dataclass(frozen=True)
class Parent:
    folder: Path
    bundle: Path
    plan: 'RenderPlan'
    board: dict
    report: dict
    cues: list
    data: 'Snapshot'
    post: bytes | None
    changes: list | None = None


def load_parent(folder, request, bundle):
    from checkpoint_store import Checkpoint, signature
    from tools import cloud_render as cloud, frame_analysis as study

    if not (bundle / 'board.json').is_file():
        raise ValueError('Supply --bundle with the original folder containing board.json, starter and references.')
    try:
        data, plan, crf, post, board = cloud.prepare(bundle, local_scenes=True)
    except ValueError as exc:
        raise ValueError(f'Check the original --bundle, starter, references and manifest. {exc}') from exc
    if (data.manifest_sha256 != request['manifest'] or vars(plan) != request['plan']
            or crf != request['crf'] or request.get('effects_sha256') != (
                hashlib.sha256(post).hexdigest() if post else None)):
        raise ValueError('Bundle or settings differ from the saved job. Use the original, unedited bundle.')
    if request.get('mode') == 'local':
        cp = Checkpoint(folder / 'generation')
        _, saved = cp.load()
        cues = json.loads((cp.root / 'plan.json').read_bytes())
        if (signature(cues) != saved['plan'] or len(cues) != plan.generated_frames
                or cp.size != (plan.width, plan.height)
                or json.loads((cp.root / 'storyboard.json').read_bytes()) != board
                or cp.inputs['source_sha256'] != hashlib.sha256(data.payloads[board['start_image']]).hexdigest()):
            raise ValueError('Local checkpoint settings differ from the saved job.')
        # Checkpoint.validate can publish pending frames. A preview must only read.
        hashes = {}
        for i in range(plan.generated_frames):
            record = json.loads(cp.record(i).read_bytes())
            if record.get('identity') != cp.identity:
                raise ValueError(f'Frame {i} belongs to a different checkpoint.')
            hashes[cp.frame(i).name] = record['sha256']
        report = dict(request=request, frames=hashes)
        if 'scene_grid_1024_from' in saved:
            report['scene_grid_1024_from'] = saved['scene_grid_1024_from']
    else:
        if not (folder / 'report.json').is_file():
            raise ValueError('Download the completed Modal job first with ./visualizer download JOB.')
        report = json.loads((folder / 'report.json').read_bytes())
        if report['request'] != request:
            raise ValueError('The downloaded report belongs to different job settings.')
        cues = study.dry_run(bundle / 'board.json', request)
    return Parent(folder, bundle, plan, board, report, cues, data, post)


def take_settings(request, report, cues, keep, seed):
    """Keep the original frame clock, including seeds inherited from earlier takes."""
    import random
    from checkpoint_store import signature

    seeds = [cue['seed'] if i < keep or seed is None else
             random.Random(f'{seed}:{i}').getrandbits(64) for i, cue in enumerate(cues)]
    expected = [dict(cue, seed=value) for cue, value in zip(cues, seeds, strict=True)]
    # Keep earlier scene decisions on nested cuts, including a cut mid-search.
    grid = report.get('scene_grid_1024_from', keep)
    return dict(parent=request['id'], parent_engine=request.get('engine'),
                scene_grid_1024_from=min(keep, grid),
                after_frame=keep-1, seed=seed, seeds=seeds, plan=signature(expected),
                hashes=[report['frames'][f'frame_{i:06d}.png'] for i in range(keep)])


def verify_local_plan(parent):
    """Check the unedited plan independently of any proposed variation."""
    from checkpoint_store import signature
    from tools import frame_analysis

    request = parent.report['request']
    if request.get('mode') != 'local':
        return
    current = frame_analysis.dry_run(parent.bundle / 'board.json', request)
    # A local parent may already have inherited another take's seeds.
    for cue, saved in zip(current, parent.cues, strict=True):
        cue['seed'] = saved['seed']
    if signature(current) != signature(parent.cues):
        raise ValueError('Use the original scene model and engine. The local frame settings have changed.')


def create_take(args, settings, parent):
    from uuid import uuid4
    from tools import cloud_render as cloud, frame_analysis as study

    key = uuid4().hex
    destination = (args.output or preferences.output_root(settings) / key).expanduser().resolve()
    if destination.exists() or destination.is_relative_to(parent.folder) or destination.is_relative_to(parent.bundle):
        raise ValueError('Choose a new output folder outside the original job and bundle.')

    request = parent.report['request']
    rife = args.rife or preferences.rife_path(settings)
    cloud.check_tools(parent.plan, rife)
    matcher = parent.report.get('scenes', {}).get('matcher', {}).get('model')
    if matcher:
        from tools.scene_readiness import mode
        if mode() != matcher:
            raise ValueError(f'Install the original CPU scene model ({matcher}) before branching.')
    branch = take_settings(request, parent.report, parent.cues, args.after_frame+1, args.seed)
    if parent.changes:
        branch.update(changes=parent.changes, parent_manifest=request['manifest'])
    child = dict(id=key, mode='local', engine=cloud.local_engine(parent.board),
                 manifest=parent.data.manifest_sha256, plan=vars(parent.plan),
                 crf=request['crf'], timeout=None, branch=branch)
    destination.mkdir(parents=True)
    # Independent copies, even on filesystems with hard links. Recheck at copy time.
    for i, digest in enumerate(branch['hashes']):
        name = f'frame_{i:06d}.png'
        cloud.job.write_new(destination, name, study.checked(parent.folder / name, digest))
    if parent.post:
        child['effects_sha256'] = hashlib.sha256(parent.post).hexdigest()
        cloud.job.write_new(destination, 'effects.json', parent.post)
    cloud.job.write_new(destination, 'request.json', json.dumps(child, indent=2).encode())
    jobs.remember(destination, key, f"Branch of {request['id'][:12]} after #{args.after_frame}")
    print(f'Local take {key} · {destination}', flush=True)
    try:
        cloud.local_generation(parent.data, destination, dry_run=False,
                               total=parent.plan.generated_frames, branch=True)
        cloud.finish_job(destination, child, rife)
    except (subprocess.CalledProcessError, KeyboardInterrupt) as exc:
        if not (destination / 'generation/checkpoint.json').exists():
            raise ValueError('Setup stopped before generation. Check the error and choose a new output folder.') from exc
        raise ValueError(f'Take interrupted. After fixing the error use ./visualizer resume {key[:12]} '
                         'with the same RIFE settings.') from exc


def preview(plan, board, cues, keep, seed, modal, limit):
    from tools import render_progress
    total, fps = plan.generated_frames, plan.generation_fps
    calls = sum('hold_anchor' not in cue for cue in cues[keep:])
    print(f'Keep {keep} source frames through #{keep-1} at {(keep-1)/fps:.3f}s.')
    print(f'First new frame #{keep} at {keep/fps:.3f}s. Replace {total-keep} frames '
          f'({calls} FLUX calls, {total-keep-calls} camera only).')
    print(f'Full take: {plan.output_frames} frames at {plan.output_fps:g} FPS.')
    print('Keep the original seeds.' if seed is None else f'New seed sequence from #{keep}: {seed}')
    if modal:
        print('Target: Modal L40S. Estimate only, no engine selected. Replay time can vary.')
        render_progress.preview(plan, limit, board, start=keep)
    else:
        print('Target: local ComfyUI. No Modal cost.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', help='Job ID prefix or output folder')
    parser.add_argument('--root', type=Path, help='Search this output root for the job ID')
    parser.add_argument('--bundle', type=Path, help='Original input folder for a downloaded Modal job')
    parser.add_argument('--after-frame', type=int, help='Last source frame to keep, or initial frame in the picker')
    parser.add_argument('--view', type=Path, help='Create a frame picker in a new folder')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--check', action='store_true', help='Preview only (default)')
    action.add_argument('--render', action='store_true', help='Generate the ending locally with --local')
    parser.add_argument('--output', type=Path, help='New local take folder')
    parser.add_argument('--rife', type=Path, help='RIFE executable for interpolation')
    parser.add_argument('--seed', type=int, help='Use an alternate seed. Omit to keep the original seeds.')
    from tools import branch_edits
    branch_edits.add_arguments(parser)
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--local', action='store_true', help='Target local ComfyUI (default for previews)')
    target.add_argument('--modal', action='store_true', help='Estimate a Modal ending offline')
    args = parser.parse_args()
    if args.after_frame is None and not args.view:
        parser.error('Select --after-frame or use --view to choose a frame.')
    if args.render and (not args.local or args.view):
        parser.error('Rendering a branch requires --local and --after-frame. Modal is preview only.')
    if not args.render and (args.output or args.rife):
        parser.error('Use --output and --rife only with --local --render.')
    if args.seed is not None and not 0 <= args.seed < 2**64:
        parser.error('Use an unsigned 64-bit seed.')
    try:
        prompts = branch_edits.edits_requested(args)
        if args.view and (prompts or args.storyboard):
            parser.error('Pick a frame first. Add edits to the copied preview command.')
        settings = preferences.load()
        folder, request = jobs.resolve(args.job, args.root or preferences.output_root(settings))
        bundle = args.bundle.expanduser().resolve() if args.bundle else folder / 'inputs'
        count = request['plan']['generated_frames']
        if count < 2:
            parser.error('A branch needs at least two source frames.')
        if args.after_frame is not None and not 0 <= args.after_frame < count - 1:
            parser.error(f'Keep through a source frame from 0 to {count-2}. Leave at least one new frame.')
        print(f"Parent {request['id']} · {folder}", flush=True)
        parent = load_parent(folder, request, bundle)
        from tools import frame_analysis as study
        if args.view:
            target = args.view.expanduser().resolve()
            if target.exists() or target.is_relative_to(folder) or target.is_relative_to(bundle):
                parser.error('Choose a new viewer folder outside the input bundle and original job.')
            run = study.analyze_frames(folder.name, folder, parent.report, parent.cues, [], target)
            run['cut'] = args.after_frame or 0
            command = ['./visualizer', 'branch', str(folder)]
            if args.bundle:
                command += ['--bundle', str(bundle)]
            if args.seed is not None:
                command += ['--seed', str(args.seed)]
            command += ['--modal' if args.modal else '--local', '--check', '--after-frame']
            if sys.platform == 'win32':
                run['shell'] = 'PowerShell'
                run['branch'] = r'.\visualizer.cmd ' + ' '.join(
                    arg if arg.startswith('--') else "'" + arg.replace("'", "''") + "'"
                    for arg in command[1:])
            else:
                run['branch'] = shlex.join(command)
            study.save([run], target)
            print('Open in a browser:', target / 'index.html')
            print('The viewer links to your original frames. Keep it private and leave the files in place.')
            return
        for i in range(count):
            study.verified_frame(folder, parent.report, i)
        print(f'Verified {count} source PNGs and the original bundle.')
        if args.render or prompts or args.storyboard:
            verify_local_plan(parent)
        if prompts or args.storyboard:
            parent = branch_edits.revise(parent, args.after_frame+1, args.storyboard, prompts)
        preview(parent.plan, parent.board, parent.cues, args.after_frame+1,
                args.seed, args.modal, settings.get('seconds'))
        if args.render:
            return create_take(args, settings, parent)
        print('Preview only. No render, upload or changes to the original.')
    except FileNotFoundError as exc:
        parser.error(f'Missing saved file {exc.filename}. Finish or download the original job first.')
    except subprocess.CalledProcessError as exc:
        parser.error(f'Could not reconstruct the original storyboard. {exc.stderr or exc}')
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        parser.error(f'Incomplete job records. Check the original request, frames and settings ({exc}).')
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        parser.error(str(exc))
