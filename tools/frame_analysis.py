"""Compare saved source frames locally. No worker, upload, interpolation or generation."""
import argparse
import ast
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

import cv2
import numpy as np

from tools import scene_selection


ROOT = Path(__file__).resolve().parents[1]


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Hash mismatch for {path}')
    return data


def resolve_plan(bundle, request):
    """Use the engine's own event timing, defaults and easing without loading a GPU."""
    manifest = json.loads(checked(bundle / 'manifest.json', request['manifest']))
    board = bundle / 'board.json'
    checked(board, manifest['sha256']['board.json'])
    return dry_run(board, request)


def dry_run(board, request):
    result = subprocess.run(
        [sys.executable, '-B', 'chain_flux.py', '--storyboard', str(board.resolve()),
         '--dry-run', '--skip-interpolation'], cwd=ROOT, check=True,
        capture_output=True, env={**os.environ, 'PYTHONIOENCODING': 'utf8'}, text=True, encoding='utf8')
    rows = []
    for line in result.stdout.splitlines():
        fields = line.split(' ', 2)
        if fields[0].isdigit():
            if int(fields[0]) != len(rows):
                raise ValueError('Unexpected dry-run frame order')
            rows.append(ast.literal_eval(fields[2]))
    if len(rows) != request['plan']['generated_frames']:
        raise ValueError('Dry-run plan length differs from the render receipt')
    return rows


def patches(y):
    side = min(32, *y.shape)
    h, w = (n // side for n in y.shape)
    return y[:h*side, :w*side].reshape(h, side, w, side).transpose(0, 2, 1, 3).reshape(h*w, -1)


def measure(image, previous=None, cue=None):
    """Add report-only metrics to the exact measurements used for live selection."""
    metrics = scene_selection.measure(image, previous, cue)
    y = scene_selection.center(image)
    tiles = patches(y)
    bins = np.minimum(31, tiles.astype(np.int32) // 8)
    bins += 32 * np.arange(len(tiles))[:, None]
    freq = np.bincount(bins.ravel(), minlength=len(tiles)*32).reshape(-1, 32) / tiles.shape[1]
    entropy = -(freq * np.log2(np.maximum(freq, 1e-12))).sum(axis=1)
    edges = cv2.Canny(y.astype(np.uint8), 50, 100)
    metrics.update(edges=round(float(100 * np.mean(edges > 0)), 5),
                   entropy=round(float(entropy.mean()), 5),
                   contrast=round(float(tiles.std(axis=1).mean()), 5))
    return metrics


def candidates(rows, fps):
    """Suggest local peaks in two spatial bands, independently of owner annotations."""
    scores = [math.sqrt(r['fine'] * r['mid']) for r in rows]
    radius = max(1, round(fps / 2))
    peaks = []
    for i, score in enumerate(scores):
        window = scores[max(0, i-radius):i+radius+1]
        if score > 0 and score == max(window) and score > 1.05 * np.median(window):
            if not peaks or i - peaks[-1] > radius:
                peaks.append(i)
    return peaks


def load_run(bundle, folder):
    request = json.loads((folder / 'request.json').read_bytes())
    report = json.loads((folder / 'report.json').read_bytes())
    if report['request'] != request:
        raise ValueError(f'Receipts disagree in {folder}')
    cues = resolve_plan(bundle, request)
    return request, report, cues


def verified_frame(folder, report, i):
    name = f'frame_{i:06d}.png'
    digest = report['frames'][name]
    data = checked(folder / name, digest)
    plan = report['request']['plan']
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError(f'Invalid PNG {folder / name}')
    gray = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
    if gray is None or gray.shape != (plan['height'], plan['width']):
        raise ValueError(f'Invalid frame {folder / name}')
    return digest, gray


def source_frames(folder, report, cues):
    """Yield each verified source and its measurements in render order."""
    plan = report['request']['plan']
    fps = plan['generation_fps']
    previous = None
    for i, cue in enumerate(cues):
        digest, gray = verified_frame(folder, report, i)
        image = gray.astype(np.float32)
        yield dict(frame=i, seconds=i/fps, sha256=digest,
                         **{k: cue[k] for k in ('denoise', 'feedback_blend', 'zoom', 'rotation',
                                               'pan_x', 'pan_y', 'luminance_coherence', 'hold_anchor') if k in cue},
                         redux=0 if 'hold_anchor' in cue else cue.get('reference_strength', 0),
                         **measure(image, previous, cue)), image
        previous = image


def analyze(label, bundle, folder, picks, target):
    request, report, cues = load_run(bundle, folder)
    return analyze_frames(label, folder, report, cues, picks, target)


def analyze_frames(label, folder, report, cues, picks, target):
    request = report['request']
    plan = request['plan']
    fps = plan['generation_fps']
    if not cues or any(i < 0 or i >= len(cues) for i in picks):
        raise ValueError(f'Invalid frame range for {label}')
    rows = [row for row, _ in source_frames(folder, report, cues)]
    path = Path(os.path.relpath(folder.resolve(), target.resolve())).as_posix()
    return dict(label=label, job=request['id'], phases={}, notes={}, path=quote(path), fps=fps, width=plan['width'], height=plan['height'],
                peaks=candidates(rows, fps), picks=sorted(set(picks)), rows=rows)


def annotate(run, data):
    """A phase starts at its key and continues up to the next phase boundary."""
    if not isinstance(data, dict) or data.get('job') != run['job']:
        raise ValueError('Annotations must match the selected render ID')
    valid = range(len(run['rows']))
    picks = data.get('picks', [])
    if not isinstance(picks, list) or any(type(i) is not int or i not in valid for i in picks):
        raise ValueError('Invalid preferred frames')
    run['picks'] = sorted(set(picks + run['picks']))
    for key in ('phases', 'notes'):
        values = data.get(key, {})
        if not isinstance(values, dict) or any(
                str(k) not in {str(i) for i in valid} or not isinstance(v, str) or not v.strip()
                for k, v in values.items()):
            raise ValueError(f'Invalid {key} annotation')
        run[key] = {str(k): v.strip() for k, v in values.items()}


def save(runs, target):
    template = Path(__file__).with_name('frame_analysis.html').read_text(encoding='utf8')
    data = json.dumps(runs, allow_nan=False).replace('<', r'\u003c')
    target.mkdir(parents=True, exist_ok=False)
    for i, run in enumerate(runs):
        fields = list(dict.fromkeys(k for row in run['rows'] for k in row))
        with (target / f'run-{i+1}.csv').open('x', newline='', encoding='utf8') as stream:
            writer = csv.DictWriter(stream, fields + ['phase', 'note', 'pick', 'peak'])
            writer.writeheader()
            phase = ''
            for row in run['rows']:
                k = str(row['frame'])
                phase = run['phases'].get(k, phase)
                note = run['notes'].get(k, '')
                writer.writerow(dict(row, phase=phase, note=note,
                                     peak=row['frame'] in run['peaks'], pick=row['frame'] in run['picks']))
    (target / 'index.html').write_text(template.replace('/*RUN_DATA*/', data), encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='append', required=True, nargs=3,
                        metavar=('LABEL', 'BUNDLE', 'OUTPUT'))
    parser.add_argument('--picks', action='append', nargs=2, default=[], metavar=('LABEL', '0,40,50'))
    parser.add_argument('--annotations', action='append', nargs=2, default=[], metavar=('LABEL', 'JSON'))
    parser.add_argument('--report', type=Path, required=True, help='New directory outside the input folders')
    args = parser.parse_args()
    labels = [item[0] for item in args.run]
    if len(set(labels)) != len(labels) or any(k not in labels for k, _ in args.picks):
        parser.error('Give each run a unique label and use those labels for picks.')
    annotations = dict(args.annotations)
    if len(annotations) != len(args.annotations) or not annotations.keys() <= set(labels):
        parser.error('Use at most one annotations file per known run label.')
    if args.report.exists() or any(args.report.resolve().is_relative_to(Path(p).resolve())
                                   for _, b, d in args.run for p in (b, d)):
        parser.error('Choose a new report folder outside every bundle and render.')
    try:
        runs = []
        for label, b, d in args.run:
            picks = [int(i) for k, values in args.picks if k == label for i in values.split(',')]
            run = analyze(label, Path(b), Path(d), picks, args.report)
            if label in annotations:
                annotate(run, json.loads(Path(annotations[label]).read_bytes()))
            print(label, len(run['rows']), 'frames verified. Texture peaks', run['peaks'], flush=True)
            runs.append(run)
        save(runs, args.report)
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(args.report / 'index.html')


if __name__ == '__main__':
    main()
