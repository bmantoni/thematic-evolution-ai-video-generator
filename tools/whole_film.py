"""Analyze an assembled movie once and combine compatible edits in one encode."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import tempfile

import cv2
import numpy as np

from tools.film_edit import timeline
from tools.film_reference import validate_timing
from tools.finish_film import joins
from tools.glide_study import reframe
from tools.hybrid_discovery import save_json
from tools.hybrid_storyboard import FPS, SPAN
from tools.motion_study import measure
from tools.reference_replay import digest, encode, read


def difference(a, b):
    return round(cv2.mean(cv2.absdiff(a, b))[0], 4)


def thumbnail(image):
    return cv2.cvtColor(cv2.resize(image, (672, 378), interpolation=cv2.INTER_AREA),
                        cv2.COLOR_BGR2GRAY)


def seam_stats(head, tail):
    """Compare the actual last and first images against nearby playback steps."""
    steps = [difference(a, b) for group in (head, tail) for a, b in zip(group, group[1:])]
    return dict(change=difference(tail[-1], head[0]), typical=float(np.median(steps)),
                peak=max(steps), anchor=difference(tail[0], head[0]))


def match_crop(left, right):
    """Accept only a large, isolated change explained by a centered magnification."""
    before = difference(left, right)
    if before < 5:
        return None
    def error(k):
        return difference(reframe(left, 1+k/1000), right)
    coarse = min(range(0, 181, 5), key=error)
    best = min(range(max(0, coarse-4), min(coarse+4, 180)+1), key=error)
    if best >= 15 and error(best) < min(6., .35*before):
        return 1+best/1000
    return None


def boundaries(video, count, motion=(), check=()):
    cap = cv2.VideoCapture(str(video))
    def at(index, length):
        if not cap.set(cv2.CAP_PROP_POS_FRAMES, index):
            raise ValueError('Cannot inspect the playback boundary')
        result = []
        for _ in range(length):
            ok, image = cap.read()
            if not ok:
                raise ValueError('Missing frame at the playback boundary')
            result.append(thumbnail(image))
        return result
    jumps = {}
    try:
        seam = seam_stats(at(0, 8), at(count-8, 8))
        for i in range(SPAN, len(motion), SPAN):
            # Match only outliers at actual joins. Sustained fast travel is intentional.
            nearby = [row[1] for row in motion[i-6:i-1]+motion[i:i+5]]
            if motion[i-1][0] < max(6., 3*np.median(nearby)):
                continue
            scale = match_crop(*at(i-1, 2))
            if scale:
                jumps[i] = scale
        changes = {i: difference(*at(i-1, 2)) for i in check}
        return seam, jumps, changes
    finally:
        cap.release()


def guide_frames(video, count, fingerprint):
    """Use the matching cut's saved timeline even when raw takes are elsewhere."""
    path = video.parent/'cut.json'
    if video.name != 'film.mp4' or not path.exists():
        return []
    cut = read(path)
    offset = count-cut['through']
    if (cut['film_sha256'] != fingerprint or offset < 0 or
            offset != cut['production'].get('prefix', {}).get('frames', 0)):
        raise ValueError('Film and cut metadata disagree')
    locks = set()
    for shot in cut['shots']:
        for key in shot['guides']:
            index = offset+shot['start']+int(key)
            if index < count:
                locks.add(index)
    return sorted(locks)


def decode(video, count):
    cap = cv2.VideoCapture(str(video))
    try:
        for i in range(count):
            ok, image = cap.read()
            if not ok or image.shape != (1008, 1792, 3):
                raise ValueError(f'Invalid input frame {i}')
            yield i, image
    finally:
        cap.release()


def render(video, dest, plan, rife):
    samples = plan['samples']
    if not samples and not plan['glides']:
        shutil.copyfile(video, dest)
        return
    count = plan['frames']
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp)
        def source(i):
            return folder/f's{i}.png'
        if samples:
            exe = Path(rife).resolve(strict=True)
            model = (exe.parent/'rife-v4.6').resolve(strict=True)
            if not exe.is_file() or not model.is_dir():
                raise ValueError('Expected the RIFE executable and its rife-v4.6 model folder')
            print('Caching source frames for local interpolation', flush=True)
            needed = {n for a,b,_ in samples.values() for n in (a,b)}
            for i, image in decode(video, count):
                if i in needed and not cv2.imwrite(str(source(i)), image, [cv2.IMWRITE_PNG_COMPRESSION, 1]):
                    raise OSError('Could not cache interpolation input')

        def interpolate(i):
            a, b, fraction = samples[i]
            if a == b:
                return i, source(a)
            target = folder/f't{i}.png'
            subprocess.run([str(exe), '-m', str(model), '-0', str(source(a)), '-1', str(source(b)),
                            '-s', str(fraction), '-o', str(target)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            return i, target

        paths = {}
        # Limit the queue so an interpolation error stops after the current pair.
        indices = list(samples)
        with ThreadPoolExecutor(max_workers=2) as pool:
            for j in range(0, len(indices), 2):
                paths.update(pool.map(interpolate, indices[j:j+2]))
                if len(paths) % 100 == 0:
                    print(f'Prepared {len(paths)} of {len(samples)} samples', flush=True)

        def output_frames():
            for i, image in decode(video, count):
                if i in paths:
                    image = cv2.imread(str(paths[i]))
                    if image is None or image.shape != (1008,1792,3):
                        raise ValueError(f'Invalid interpolation at frame {i}')
                yield reframe(image, plan['magnification'][i]).tobytes()

        print('Encoding the finished film', flush=True)
        encode(output_frames(), folder/'render.mp4', True)
        validate_timing(folder/'render.mp4', count, FPS)
        (folder/'render.mp4').rename(dest)


def finish(video, output, pins=(), protect=(), story=None, rife=None, **options):
    if output.exists():
        raise ValueError('Choose a new output folder')
    fingerprint = digest(video)
    data = measure(video, diagnostics=True)
    count = len(data['motion'])+1
    if (data['width'], data['height']) != (1792, 1008):
        raise ValueError('Whole-film finishing requires 1792 x 1008 hybrid footage')
    validate_timing(video, count, FPS)
    if story and 'resolution' in story and story['resolution'] != [data['width'], data['height']]:
        raise ValueError('Use the storyboard that matches the film resolution')
    seam, data['jumps'], changes = boundaries(video, count, data['motion'], range(SPAN, count, SPAN))
    guides = guide_frames(video, count, fingerprint)
    plan = timeline(data, seam, story, pins, protect, guides, **options)
    plan.update(input_sha256=fingerprint, joins=joins(data), join_change=changes,
                detected_crops=data['jumps'])
    output.mkdir(parents=True)
    save_json(output/'plan.json', plan)
    for label, rows in [('Ease', plan['easing']), ('Glide', plan['glides'])]:
        for row in rows:
            print(f"{label} {row['start']/FPS:.2f} to {row['end']/FPS:.2f}s", row.get('reason', ''))
    for row in plan['cue_easing']:
        print(f"Ease into and out of the fixed cue at {row['cue']/FPS:g}s")
    for row in plan['cadence']:
        print(f"Smooth transformation at {row['start']/FPS:g}s")
    print(f"Last to first: {seam['change']:.2f} ({plan['seam']['decision']})")
    print(f"{len(plan['samples'])} samples. Plan saved in", output/'plan.json', flush=True)
    if not rife:
        return
    dest = output/'finished.mp4'
    render(video, dest, plan, rife)
    if digest(video) != fingerprint:
        raise ValueError('The input changed during finishing')
    after, _, result = boundaries(dest, count, check=changes)
    save_json(output/'result.json', dict(sha256=digest(dest), frames=count, fps=FPS, seam=after,
                                        join_change=result))
    for i in data['jumps']:
        print(f'Join at {i/FPS:g}s: {changes[i]:.2f} to {result[i]:.2f}')
    if plan['seam']['decision'] == 'blend' and after['change'] >= seam['change']:
        print('The loop adjustment did not reduce the jump. Compare with the original ending.')
    print(f"Verified {count} frames. Last to first: {after['change']:.2f}. Film saved in", dest)
