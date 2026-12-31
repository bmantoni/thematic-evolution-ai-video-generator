"""Offline shortlist and guide placement from a saved recursive transition."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np

from tools.scene_readiness import Clip, Readiness
from tools.scene_selection import Search, analysis_image, measure

# Relative intervals, from room for an opening gesture to rapid change and release.
# These proportions come from the artist's preferred six-guide study.
RHYTHM = (4, 2, 1, 2, 3)
STILL = dict(zoom=1, pan_x=0, pan_y=0, rotation=0)


def positions(count, frames, stride):
    """Resample the rhythm and quantize cumulative times, keeping both endpoints."""
    if not all(type(x) is int and x > 0 for x in (count, frames, stride)):
        raise ValueError('Use positive integer counts')
    if count < 2 or frames % stride or count - 1 > frames // stride:
        raise ValueError('Guides must fit between two distinct aligned endpoints')
    if count == 2:
        return [0, frames]
    blocks = frames // stride
    weights = np.interp(np.linspace(0, len(RHYTHM)-1, count-1), np.arange(len(RHYTHM)), RHYTHM)
    times = [0]
    for i, t in enumerate(np.cumsum(weights)[:-1], 1):
        latest = blocks - (count-1-i)
        times.append(min(latest, max(times[-1]+1, round(blocks*t/sum(weights)))))
    return [t*stride for t in times] + [frames]


def thin(vectors, limit):
    """Remove the least distinctive neighbor first, preserving order and endpoints."""
    if limit < 2 or len(vectors) < 2:
        raise ValueError('Need an opening and a destination')
    keep = list(range(len(vectors)))
    while len(keep) > 2:
        def distance(a, b):
            return float(np.linalg.norm(vectors[a]-vectors[b]))

        def loss(j):
            a, b, c = keep[j-1:j+2]
            return min(distance(a, b), distance(b, c))

        j = min(range(1, len(keep)-1), key=loss)
        if len(keep) <= limit and loss(j) > 1e-6:
            break
        keep.pop(j)
    return keep


def shortlist(rows, vectors):
    """Rank within this transition only. Text evidence and structure have equal votes."""
    def ranks(field):
        values = [r[field] for r in rows]
        return [sum(x < y for x in values) for y in values]

    totals = [a+b for a, b in zip(ranks('destination'), ranks('score'))]
    # Prefer confirmed arrivals but leave uncertain takes available for human review.
    order = sorted(range(len(rows)), key=lambda i: (
        rows[i]['confirmed'], totals[i], rows[i]['destination']), reverse=True)
    picks = []
    while order and len(picks) < 3:
        if picks:
            # Reward differences between candidates, without letting an unrelated
            # outlier win solely because it is unlike the preferred image.
            def priority(i):
                v = vectors[rows[i]['frame']]
                distance = min(float(np.linalg.norm(v-vectors[p])) for p in picks)
                relevance = totals[i] / max(1, 2*(len(rows)-1))
                return rows[i]['confirmed'], distance * relevance

            order.sort(key=priority, reverse=True)
        f = rows[order[0]]['frame']
        picks.append(f)
        order = [i for i in order if abs(rows[i]['frame']-f) > 1
                 and float(vectors[rows[i]['frame']] @ vectors[f]) < .995]
    return picks


class Cache:
    def __init__(self, encoder, paths):
        self.text = encoder.text
        self.vectors = {p: encoder.image(p) for p in paths}

    def image(self, path):
        return self.vectors[path]


def inspect(spec, paths, cues, encoder):
    first, fps = spec['first'], spec['fps']
    end = first + len(paths)
    clip = Cache(encoder, paths)
    vectors = {i: clip.image(p) for i, p in enumerate(paths, first)}
    readiness = Readiness(dict(spec, end=end), first+1, fps, lambda i: paths[i-first], clip)

    def gray(path):
        im = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_GRAYSCALE)
        if im is None:
            raise ValueError(f'Cannot decode {path}')
        return analysis_image(im.astype(np.float32))

    previous = gray(paths[0])
    search = Search(previous)
    rows = []
    for i, p in enumerate(paths[1:], first+1):
        image = gray(p)
        if image.shape != previous.shape:
            raise ValueError('All source frames must have the same shape')
        cue = cues[i] if cues is not None else STILL
        evidence = readiness.check(i)
        stats = measure(image, previous, cue)
        row = search.observe({**cue, **stats, **evidence, 'frame': i, 'seconds': i/fps}, image)
        target = float(vectors[i] @ readiness.target)
        outgoing = float(vectors[i] @ readiness.before)
        # Offline review can use late frames which the live hold would have no time
        # to elaborate. Preserve the original live detector's choice separately.
        match = target-outgoing >= .01 and target-readiness.baseline >= .015
        row.update(destination=round(target, 5), outgoing=round(outgoing, 5), match=match,
                   confirmed=bool(match and rows and rows[-1]['match']))
        rows.append(row)
        previous = image
    return rows, vectors, search.choice


def plan(spec, base, encoder, pin=None, *, alternatives=False):
    first = spec['first']
    frames, stride, limit = (spec.get(k,v) for k, v in
                             [('frames',96),('stride',8),('max_guides',6)])
    if type(first) is not int or first < 0 or not 0 < spec['fps'] < math.inf:
        raise ValueError('Invalid opening frame or discovery rate')
    if type(limit) is not int or limit < 2:
        raise ValueError('At least two guides are needed')
    positions(2, frames, stride)
    paths = [(base/p).resolve() for p in spec['sources']]
    if len(paths) < 2 or len(set(paths)) != len(paths):
        raise ValueError('Supply distinct paths in discovery order')
    cues = json.loads((base/spec['camera_plan']).read_bytes()) if 'camera_plan' in spec else None
    if cues is not None and len(cues) < first+len(paths):
        raise ValueError('Camera plan must cover the original source indices')
    if pin is not None and not first < pin < first+len(paths):
        raise ValueError('Pin a source frame after the opening')
    rows, vectors, live = inspect(spec, paths, cues, encoder)
    picks = shortlist(rows, vectors)
    hashes = {}

    def guide(i, t):
        p = paths[i-first]
        if i not in hashes:
            hashes[i] = hashlib.sha256(p.read_bytes()).hexdigest()
        return dict(source=i, path=str(p), sha256=hashes[i], playback=t)

    def guides(arrival):
        seq = [vectors[i] for i in range(first, arrival+1)]
        ids = thin(seq, min(limit, frames//stride+1))
        return [guide(first+i, t) for i, t in zip(ids, positions(len(ids), frames, stride))]

    selected = pin if pin is not None else picks[0]
    status = 'pinned' if pin is not None else (
        'suggested' if rows[selected-first-1]['confirmed'] else 'needs review')
    result = dict(first=first, live_choice=live, candidates=picks, status=status,
                  selected=selected, guides=guides(selected), rows=rows)
    if alternatives:
        result['alternatives'] = {i: guides(i) for i in range(first+1, first+len(paths))}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--pin', type=int, help='Discovery frame to use as the arrival')
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_bytes())
        result = plan(spec, args.spec.parent, Clip(), args.pin)
        with args.output.open('x') as f:
            json.dump(result, f, indent=2)
        print(result['status'], result['selected'], 'shortlist', result['candidates'])
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
