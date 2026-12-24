"""Choose the last source frame to keep. Preview only, without running a worker."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

from tools import jobs, preferences


def load_parent(folder, request, bundle):
    from checkpoint_store import Checkpoint, signature
    from tools import cloud_render as cloud, frame_analysis as study

    if not (bundle / 'board.json').is_file():
        raise ValueError('Supply --bundle with the original folder containing board.json, starter and references.')
    try:
        data, plan, crf, post, board = cloud.prepare(bundle, local_scenes=True)
    except ValueError as exc:
        raise ValueError('Check the original --bundle, including its starter, references and manifest.') from exc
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
    else:
        if not (folder / 'report.json').is_file():
            raise ValueError('Download the completed Modal job first with ./visualizer download JOB.')
        report = json.loads((folder / 'report.json').read_bytes())
        if report['request'] != request:
            raise ValueError('The downloaded report belongs to different job settings.')
        cues = study.dry_run(bundle / 'board.json', request)
    return plan, board, report, cues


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
    print('Preview only. No render, upload or changes to the original.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job', help='Job ID prefix or output folder')
    parser.add_argument('--root', type=Path, help='Search this output root for the job ID')
    parser.add_argument('--bundle', type=Path, help='Original input folder for a downloaded Modal job')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--after-frame', type=int, help='Last zero-based source frame to keep')
    mode.add_argument('--view', type=Path, help='Create a frame picker in a new folder')
    parser.add_argument('--check', action='store_true', help='Check only (currently the only mode)')
    parser.add_argument('--seed', type=int, help='Preview an alternate seed. Omit to keep the original seeds.')
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--local', action='store_true', help='Preview local work (default)')
    target.add_argument('--modal', action='store_true', help='Estimate a Modal ending offline')
    args = parser.parse_args()
    if args.seed is not None and not 0 <= args.seed < 2**64:
        parser.error('Use an unsigned 64-bit seed.')
    try:
        settings = preferences.load()
        folder, request = jobs.resolve(args.job, args.root or preferences.output_root(settings))
        bundle = args.bundle.expanduser().resolve() if args.bundle else folder / 'inputs'
        count = request['plan']['generated_frames']
        if count < 2:
            parser.error('A branch needs at least two source frames.')
        if args.after_frame is not None and not 0 <= args.after_frame < count - 1:
            parser.error(f'Keep through a source frame from 0 to {count-2}. Leave at least one new frame.')
        print(f"Parent {request['id']} · {folder}", flush=True)
        plan, board, report, cues = load_parent(folder, request, bundle)
        from tools import frame_analysis as study
        if args.view:
            target = args.view.expanduser().resolve()
            if target.exists() or target.is_relative_to(folder) or target.is_relative_to(bundle):
                parser.error('Choose a new viewer folder outside the input bundle and original job.')
            run = study.analyze_frames(folder.name, folder, report, cues, [], target)
            command = ['./visualizer', 'branch', str(folder)]
            if args.bundle:
                command += ['--bundle', str(bundle)]
            if args.seed is not None:
                command += ['--seed', str(args.seed)]
            command += ['--modal' if args.modal else '--local', '--check', '--after-frame']
            run['branch'] = shlex.join(command)
            study.save([run], target)
            print('Open in a browser:', target / 'index.html')
            print('The viewer links to your original frames. Keep it private and leave the files in place.')
            return
        for i in range(count):
            study.verified_frame(folder, report, i)
        print(f'Verified {count} source PNGs and the original bundle.')
        preview(plan, board, cues, args.after_frame+1, args.seed, args.modal, settings.get('seconds'))
    except FileNotFoundError as exc:
        parser.error(f'Missing saved file {exc.filename}. Finish or download the original job first.')
    except subprocess.CalledProcessError as exc:
        parser.error(f'Could not reconstruct the original storyboard. {exc.stderr or exc}')
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        parser.error(f'Incomplete job records. Check the original request, frames and settings ({exc}).')
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        parser.error(str(exc))
