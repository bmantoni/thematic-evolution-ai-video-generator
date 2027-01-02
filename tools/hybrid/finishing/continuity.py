"""Detect uneven transformation cadence and repair it between fixed visual cues."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import tempfile

import cv2
import numpy as np

from tools.hybrid.archive import encode
from tools.hybrid.files import digest, read, save_json, signature
from tools.hybrid.finishing.camera import reframe
from tools.hybrid.finishing.motion import constraints
from tools.hybrid.receipts import inspect
from tools.hybrid.timing import FPS, SPAN
from tools.hybrid.video import check_times, inspect_video


def alternating(changes):
    """Find weak steps immediately preceding large ones, in either phase."""
    # A burst needs four uneven pairs out of five. A single jump isn't a burst.
    best = []
    for phase in (0, 1):
        count = (len(changes)-phase)//2
        if count < 5:
            continue
        small, large = changes[phase:phase+count*2].reshape(-1, 2).T
        hit = (large > 2.2*small) & (large-small > 1.)
        windows = np.convolve(hit, np.ones(5), 'valid') >= 4
        picked = np.flatnonzero(hit & (np.convolve(windows, np.ones(5)) > 0))
        if len(picked) > len(best):
            best = (phase+2*picked+1).tolist()
    return best


def interval(changes, dropped):
    """Spread a compressed change locally, retaining a 35% contribution from real time."""
    n = len(changes)
    anchors = np.delete(np.arange(n+1), dropped)
    energy = np.r_[0., changes.cumsum()][anchors]
    gaps = np.diff(anchors)
    signal = np.repeat(np.diff(energy)/gaps, gaps)
    sigma = min(7., n/5)
    radius = int(3*sigma)
    kernel = np.exp(-.5*(np.arange(-radius, radius+1)/sigma)**2)
    target = np.convolve(np.pad(signal, radius, mode='reflect'), kernel/kernel.sum(), 'valid')
    mass = np.r_[0., target.cumsum()]
    desired = .65*mass/mass[-1] + .35*np.arange(n+1)/n
    original = .65*energy/energy[-1] + .35*anchors/n
    # Keep progress monotone and limit the shift to a quarter second.
    times = np.interp(desired, original, anchors)
    times = np.arange(n+1) + np.clip(times-np.arange(n+1), -FPS/4, FPS/4)
    for i, t in enumerate(times[1:-1], 1):
        k = np.searchsorted(anchors, t)
        a, b = int(anchors[k-1]), int(anchors[k])
        fraction = float(t-a)/(b-a)
        if fraction < .001:
            b = a
        elif fraction > .999:
            a = b
        if i != a or a != b:
            yield i, a, b, round(fraction, 5) if a != b else 0.


def plan_shot(changes, pins=(), protected=()):
    """Return local frame numbers, source pairs and RIFE fractions for one shot."""
    x = np.asarray(changes, dtype=float)
    if x.ndim != 1 or len(x) not in (SPAN-1, SPAN) or not np.isfinite(x).all() or min(x) < 0:
        raise ValueError('Expected one complete shot of finite frame changes')
    edges = {0, len(x)}
    # Keep both sides of likely cuts. Do not borrow from a neighboring shot.
    for i in np.flatnonzero(x > 24.):
        edges.update((int(i), int(i+1)))
    for a, b in protected:
        edges.update((a, b))
    pins = set(pins)
    if min(edges | pins) < 0 or max(edges | pins) > len(x):
        raise ValueError('Frame constraint outside shot')
    edits, weak = [], []
    # Measure one cadence across a guide, but use each guide as an immutable anchor.
    detected = set()
    barriers = sorted(edges)
    for a, b in zip(barriers, barriers[1:]):
        detected.update(a+i for i in alternating(x[a:b]))
    keys = sorted(edges | pins)
    for left, right in zip(keys, keys[1:]):
        if any(a <= left and right <= b for a, b in protected):
            continue
        span = x[left:right]
        drop = sorted(i-left for i in detected if left < i < right)
        if not drop:
            continue
        weak.extend(left+i for i in drop)
        if len(drop) < 4:
            edits.extend([left+i, left+i-1, left+i+1, .5] for i in drop)
            continue
        edits.extend([left+i, left+a, left+b, frac] for i, a, b, frac in interval(span, drop))
    return dict(locks=keys, weak=weak, edits=edits)


def sources(video, total):
    """Walk verified chapter links. Plain video has no raw-frame or guide metadata."""
    shots = {}
    while True:
        folder = video.parent
        root = folder.parent
        glide = folder/'glide.json'
        cutfile = folder/'cut.json'
        if glide.exists() and video.name == 'finished.mp4':
            data = read(glide)
            if read(folder/'handoff/receipt.json')['film_sha256'] != digest(video):
                raise ValueError('Changed glide movie')
            cutfile = next((p for p in sorted(root.glob('*/cut.json'))
                            if read(p).get('film_sha256') == data['source']), None)
            if cutfile is None:
                raise ValueError('Keep the original cut beside the glide folder')
            scales = data['magnification']
        elif cutfile.exists() and video.name == 'film.mp4':
            scales = None
        else:
            break
        cut = read(cutfile)
        if cut.pop('film_sha256') != (data['source'] if scales is not None else digest(video)):
            raise ValueError('Changed cut movie')
        store = root/'.visualizer'
        if read(store/f'cut-{signature(cut)}.json') != cut:
            raise ValueError('Cut does not match the saved production')
        length = SPAN*len(cut['takes'])
        start = total-length
        if length == 0 or start < 0:
            raise ValueError('Invalid chapter length')
        if scales is not None and (data['start_frame'] != start or len(scales) != length
                                   or not all(1 <= v <= 1.180001 for v in scales)):
            raise ValueError('Invalid camera path')
        for i, key in enumerate(cut['takes']):
            take = store/key
            if inspect(take)[0] != 'reuse':
                raise ValueError('Incomplete take')
            positions = read(take/'job.json')['positions']
            shots[start+i*SPAN] = (take/'run', positions,
                                   scales[i*SPAN:(i+1)*SPAN] if scales is not None else None)
        prefix = cut['production'].get('prefix')
        if not prefix:
            break
        video = (root/prefix['path']).resolve()
        if prefix['frames'] != start or digest(video) != prefix['sha256']:
            raise ValueError('Opening does not match this chapter')
        total = start
    return shots


def frame_path(root, n):
    return root/f'frame_{n:03d}.png'


def changes(images):
    last = None
    result = []
    for image in images:
        gray = cv2.resize(image, (672, 378), interpolation=cv2.INTER_AREA)
        if last is not None:
            result.append(cv2.mean(cv2.absdiff(last, gray))[0])
        last = gray
    return result


def analyze(video, count, shots, pins, protected):
    if any(a >= b for a, b in protected):
        raise ValueError('Protection needs increasing times')
    cap = cv2.VideoCapture(str(video))
    try:
        if (cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) != (1792, 1008):
            raise ValueError('Expected a 1792 x 1008 hybrid film')
        def decoded():
            for _ in range(SPAN):
                ok, image = cap.read()
                if not ok:
                    raise ValueError('Missing video frame')
                yield cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        for start in range(0, count, SPAN):
            if start in shots:
                root, guides, _ = shots[start]
                delta = changes(cv2.imread(str(frame_path(root, i)), 0)[8:-8]
                                for i in range(SPAN+1))
                if start+SPAN not in shots and start+SPAN < count:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, start+SPAN)
            else:
                guides = []
                delta = changes(decoded())
            end = start+len(delta)
            locks = set(guides) | {f-start for f in pins if start <= f <= end}
            blocks = [(max(a-start, 0), min(b, end)-start)
                      for a, b in protected if a < end and b > start]
            plan = plan_shot(delta, locks, blocks)
            yield dict(start=start, raw=start in shots, guides=guides, **plan)
    finally:
        cap.release()

def restore_shot(video, work, plan, source, exe):
    """Interpolate from retained images only, then apply the original output-time zoom."""
    start = plan['start']
    cache = work/str(start)
    cache.mkdir()
    if source:
        root, _, zoom = source
    else:
        root, zoom = cache, None
        cap = cv2.VideoCapture(str(video))
        try:
            if not cap.set(cv2.CAP_PROP_POS_FRAMES, start):
                raise ValueError('Cannot read source shot')
            for i in range(SPAN):
                ok, image = cap.read()
                if not ok or not cv2.imwrite(str(frame_path(root, i)), image):
                    raise ValueError('Missing source frame')
        finally:
            cap.release()
    model = (exe.parent/'rife-v4.6').resolve(strict=True)

    def synthesize(edit):
        i, a, b, fraction = edit
        left = frame_path(root, a)
        if a == b:
            return i, left
        target = cache/f'step-{i}.png'
        args = [str(exe), '-m', str(model), '-0', str(left), '-1', str(frame_path(root, b)),
                '-s', str(fraction), '-o', str(target)]
        subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return i, target

    with ThreadPoolExecutor(max_workers=2) as pool:
        samples = dict(pool.map(synthesize, plan['edits']))
    for i in range(SPAN):
        image = cv2.imread(str(samples.get(i, frame_path(root, i))))
        if image is None:
            raise ValueError(f'Missing interpolation result at {start+i}')
        if source:
            image = image[8:-8]
        if image.shape != (1008, 1792, 3):
            raise ValueError('Unexpected frame dimensions')
        if zoom is not None:
            image = reframe(image, zoom[i])
        yield image.tobytes()


def regions(keyframes, plans, count):
    """Use independent coded sections for stream copy, and never split a repair."""
    changed = {p['start'] for p in plans}
    boundaries = sorted({0, count, *(k for k in keyframes if k % SPAN == 0)})
    spans = []
    for left, right in zip(boundaries, boundaries[1:]):
        process = any(left <= f < right for f in changed)
        if spans and spans[-1][2] == process:
            spans[-1] = (spans[-1][0], right, process)
        else:
            spans.append((left, right, process))
    return spans


def render(video, dest, shots, flagged, count, exe):
    lines = subprocess.check_output(
        ['ffprobe', '-v', 'error', '-skip_frame', 'nokey', '-select_streams', 'v:0',
         '-show_entries', 'frame=pts_time', '-of', 'csv=p=0', str(video)], text=True)
    keys = [round(float(row.split(',')[0])*FPS) for row in lines.splitlines() if row.strip(',')]
    plan = {p['start']: p for p in flagged}
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp).resolve()

        def section(left, right):
            cap = cv2.VideoCapture(str(video))
            try:
                for n in range(left, right, SPAN):
                    if n in plan:
                        print(f'Smoothing {n/FPS:g}–{(n+SPAN)/FPS:g}s', flush=True)
                        yield from restore_shot(video, work, plan[n], shots.get(n), exe)
                    else:
                        if not cap.set(cv2.CAP_PROP_POS_FRAMES, n):
                            raise ValueError('Could not seek to unchanged shot')
                        for _ in range(SPAN):
                            ok, frame = cap.read()
                            if not ok:
                                raise ValueError('Incomplete input')
                            yield frame.tobytes()
            finally:
                cap.release()

        parts = []
        for a, b, change in regions(keys, flagged, count):
            piece = work/f'part-{a}.mp4'
            if change:
                encode(section(a, b), piece, True)
            else:
                subprocess.run(['ffmpeg', '-n', '-v', 'error', '-ss', str(a/FPS), '-i', str(video),
                                '-map', '0:v:0', '-frames:v', str(b-a), '-c', 'copy', str(piece)],
                               check=True)
            check_times(inspect_video(piece), FPS, b-a)
            parts.append(f"file '{piece.name}'")
        (work/'parts.txt').write_text('\n'.join(parts)+'\n')
        subprocess.run(['ffmpeg', '-v', 'error', '-n', '-f', 'concat', '-i', 'parts.txt',
                        '-c', 'copy', '-movflags', '+faststart', 'finished.mp4'], cwd=work, check=True)
        final = work/'finished.mp4'
        check_times(inspect_video(final), FPS, count)
        final.rename(dest)

def export_handoff(video, dest, fingerprint, last_changed):
    """Preserve the actual endpoint. Estimate motion from the final visible frames."""
    receipt = video.parent/'handoff/receipt.json'
    if video.name != 'finished.mp4' or not receipt.exists() or not (video.parent/'glide.json').exists():
        return
    info = read(receipt)
    handoff = dest.parent/'handoff'
    handoff.mkdir()
    for n in (84, 94, 96):
        frame = frame_path(receipt.parent, n)
        if digest(frame) != info['frames'][frame.name]:
            raise ValueError('Changed handoff frame')
        shutil.copyfile(frame, handoff/frame.name)
    if last_changed:
        cap = cv2.VideoCapture(str(dest))
        try:
            start = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))-SPAN
            for i in (84, 94):
                path = frame_path(handoff, i)
                if not cap.set(cv2.CAP_PROP_POS_FRAMES, start+i):
                    raise ValueError('Could not seek to final motion sample')
                ok, image = cap.read()
                if not ok or not cv2.imwrite(str(path), image):
                    raise ValueError('Could not export final motion sample')
                info['frames'][path.name] = digest(path)
        finally:
            cap.release()
    save_json(handoff/'receipt.json', dict(info, film_sha256=fingerprint))


def finish(video, output, pins=(), protect=(), story=None, rife=None):
    if output.exists():
        raise ValueError('Use a new output folder')
    times = inspect_video(video)
    count = len(times)
    check_times(times, FPS, count)
    if count % SPAN:
        raise ValueError('Use complete four-second hybrid shots')
    pins, ranges = constraints(FPS, count, pins, protect, story)
    shots = sources(video, count)
    plans = list(analyze(video, count, shots, pins, ranges))
    output.mkdir(parents=True)
    save_json(output/'plan.json', dict(input_sha256=digest(video), frames=count,
                                       fps=FPS, shots=plans))
    flagged = [p for p in plans if p['edits']]
    print(f'{len(flagged)} of {len(plans)} shots need transformation smoothing.')
    for p in flagged:
        print(f"{p['start']/FPS:g}–{(p['start']+SPAN)/FPS:g}s · {len(p['weak'])} uneven steps")
    print('Plan saved in', output/'plan.json', flush=True)
    if rife is None:
        return
    dest = output/'finished.mp4'
    if flagged:
        render(video, dest, shots, flagged, count, Path(rife).resolve(strict=True))
    else:
        shutil.copyfile(video, dest)
    check_times(inspect_video(dest), FPS, count)
    fingerprint = digest(dest)
    export_handoff(video, dest, fingerprint, any(p['start'] == count-SPAN for p in flagged))
    save_json(output/'result.json', dict(sha256=fingerprint, frames=count))
    print(f'Verified {count} frames at {FPS} fps in {dest}')
