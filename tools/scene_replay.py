"""Compare automatic scene choices on saved frames, without generating or uploading."""
import argparse
from contextlib import redirect_stdout
import io
from pathlib import Path
import subprocess

from checkpoint_store import Checkpoint, digest
from tools import branch, jobs
from tools.adaptive_holds import AdaptiveHolds
from tools.scene_readiness import CLIP, Clip


def compare(parent):
    """Both detectors see the same history. A choice never alters the next PNG."""
    cues, report = parent.cues, parent.report
    windows = [c['adaptive_hold'] for c in cues if 'adaptive_hold' in c]
    if not any(w.get('evolution') == 'scene-v1' for w in windows):
        raise ValueError('Choose a take with automatic scenes.')
    use_clip = any(w.get('readiness') == CLIP for w in windows)
    matcher = report.get('scenes', {}).get('matcher', {}).get('model')
    if matcher and (matcher != CLIP or not use_clip):
        raise ValueError('Install the original CPU scene model before replaying this take.')
    clip = Clip() if use_clip else None
    source = Checkpoint(parent.folder)
    detectors = [AdaptiveHolds(cues, {}, source, 0, parent.plan.generation_fps,
                               clip=clip, grid_from=boundary) for boundary in (None, 0)]
    for i in range(len(cues)):
        path = source.frame(i)
        if digest(path) != report['frames'][path.name]:
            raise ValueError(f'Changed source frame {i}')
        for detector in detectors:
            detector.observe(i, restoring=True)
    return list(zip(*(d.decisions for d in detectors), strict=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Completed job folder')
    parser.add_argument('--bundle', type=Path, help='Original inputs for a downloaded job')
    args = parser.parse_args()
    try:
        request = jobs.receipt(args.folder)
        parent = branch.load_parent(args.folder, request, args.bundle or args.folder / 'inputs')
        with redirect_stdout(io.StringIO()):
            decisions = compare(parent)

        def choice(window):
            return 'none' if window['choice'] is None else str(window['choice'])

        for native, scaled in decisions:
            print(f"Cue {native['first']}  native {choice(native)}  normalized {choice(scaled)}")
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
