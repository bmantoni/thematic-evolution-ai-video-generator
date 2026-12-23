"""Offline, one-pass search for a scene worth holding. Never invokes a renderer."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import subprocess
from urllib.parse import quote

from tools.frame_analysis import annotate, load_run, source_frames
from tools.scene_selection import Search, windows


def replay(frames, searches, hold_frames):
    if hold_frames < 2:
        raise ValueError('Allow at least two source frames for a generated hold')
    index = 0
    previous = None
    for expected, (row, image) in enumerate(frames):
        i = row['frame']
        if i != expected:
            raise ValueError('Source frames must start at zero and arrive in order')
        if index < len(searches):
            window = searches[index]
            if i == window['first']:
                search = Search(previous)
            if window['first'] <= i < window['end']:
                window['rows'].append(search.observe(row, image))
                if search.choice == i:
                    window['choice'] = i
                    window['skipped'] = min(hold_frames, window['end'] - i) - 1
                if i + 1 == window['end']:
                    window['thresholds'] = {round(100*k): v for k, v in search.choices.items()}
                    index += 1
        previous = image
    if index != len(searches):
        raise ValueError('Incomplete frame sequence')
    return searches


def study(label, bundle, folder, target, ranges, seconds, annotations=None):
    request, report, cues = load_run(bundle, folder)
    fps = request['plan']['generation_fps']
    searches = windows(ranges, cues, fps)
    if not 0 < seconds <= len(cues) / fps:
        raise ValueError('Choose a positive hold duration within the render length')
    replay(source_frames(folder, report, cues), searches, math.ceil((seconds - 1e-9) * fps))
    # No annotations, even phase names, enter the search.
    run = dict(job=request['id'], rows=cues, picks=[], notes={})
    if annotations:
        annotate(run, json.loads(annotations.read_bytes()))
    path = Path(os.path.relpath(folder.resolve(), target.resolve())).as_posix()
    for window in searches:
        window['picks'] = [i for i in run['picks'] if window['first'] <= i < window['end']]
        for row in window['rows']:
            row['pick'] = row['frame'] in window['picks']
            row['note'] = run['notes'].get(str(row['frame']), '')
        print(label, window['first'], 'through', window['end']-1,
              'selected', window['choice'], 'picks', window['picks'],
              'sensitivity', window['thresholds'], 'potential skips', window['skipped'])
    return dict(label=label, path=quote(path), job=request['id'], fps=fps,
                seconds=seconds, searches=searches)


def save(runs, target):
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    data = json.dumps(runs, allow_nan=False).replace('<', r'\u003c')
    target.mkdir(parents=True, exist_ok=False)
    for i, run in enumerate(runs, 1):
        with (target / f'candidates-{i}.csv').open('x', newline='', encoding='utf8') as stream:
            fields = list(run['searches'][0]['rows'][0])
            writer = csv.DictWriter(stream, ['first', 'end_exclusive'] + fields)
            writer.writeheader()
            for w in run['searches']:
                for row in w['rows']:
                    writer.writerow(dict(first=w['first'], end_exclusive=w['end'], **row))
    (target / 'index.html').write_text(template.replace('/*RUN_DATA*/', data), encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='append', required=True, nargs=3,
                        metavar=('LABEL', 'BUNDLE', 'OUTPUT'))
    parser.add_argument('--annotations', action='append', nargs=2, default=[], metavar=('LABEL', 'JSON'))
    parser.add_argument('--search', type=float, nargs=2, required=True, action='append',
                        metavar=('START_SECONDS', 'DURATION_SECONDS'))
    parser.add_argument('--hold-seconds', type=float, default=2)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    labels = {k for k, _, _ in args.run}
    notes = {k: Path(p) for k, p in args.annotations}
    if len(labels) != len(args.run) or len(notes) != len(args.annotations) or not notes.keys() <= labels:
        parser.error('Use unique labels and at most one annotations file per known label')
    if args.report.exists() or any(args.report.resolve().is_relative_to(Path(p).resolve())
                                   for _, b, d in args.run for p in (b, d)):
        parser.error('Choose a new report folder outside every bundle and render')
    try:
        runs = [study(k, Path(b), Path(d), args.report, args.search, args.hold_seconds, notes.get(k))
                for k, b, d in args.run]
        save(runs, args.report)
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(args.report / 'index.html')


if __name__ == '__main__':
    main()
