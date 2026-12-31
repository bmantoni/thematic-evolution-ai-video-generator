"""Carry an incoming push through a hybrid chapter and into its next handoff."""
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

from tools.finish_film import check_times, inspect_video
from tools.glide_study import scales, reframe
from tools.hybrid_discovery import save_json
from tools.hybrid_story import signature
from tools.hybrid_storyboard import SPAN, FPS
from tools.hybrid_takes import inspect
from tools.motion_study import measure
from tools.reference_replay import digest, encode, read


def pass_through(motion, height):
    """Hold framing across brief occlusions during fast forward travel."""
    radial, speed, confidence = motion.T
    lost = confidence < .35
    keep = np.zeros(len(motion), dtype=bool)
    edges = np.flatnonzero(np.diff(np.r_[False, lost, False]))
    for a, b in edges.reshape(-1, 2):
        # Require measurable forward travel immediately on both sides.
        # A long gap, a possible cut, or a reversal still needs review.
        if a < 3 or b+3 > len(motion) or b-a > FPS:
            continue
        borders = np.r_[a-3:a, b:b+3]
        if (np.all(confidence[borders] >= .35)
                and np.all(radial[borders] > height*.001)
                and np.median(speed[a:b]) > height*.005):
            keep[a:b] = True
    return keep


def path_for_chapter(data):
    """One crop budget across all shots, including the unseen handoff frame."""
    motion = np.array(data['motion'], dtype=float, copy=True)
    advance = motion[SPAN:, 0]
    if len(advance) < SPAN-1 or (len(advance)+1) % SPAN:
        raise ValueError('Expected an approach and complete hybrid shots')
    keep = pass_through(motion[SPAN:], data['height'])
    # Texture changes can spoil one flow sample between two nearly still
    # views. Estimate only that camera step. Keep the raw report intact.
    for i in np.flatnonzero((motion[SPAN:, 2] < .35) & ~keep) + SPAN:
        if i == SPAN or i+1 == len(motion):
            continue
        sides = motion[[i-1, i+1]]
        if (np.all(sides[:, 2] >= .9) and np.all(sides[:, 1] < .001*data['height'])
                and motion[i, 2] >= .25 and motion[i, 1] < .01*data['height']):
            motion[i] = sides.mean(axis=0)
    advance = np.where(motion[SPAN:, 2] < .35, 0., advance)
    # A sustained pullback is a different camera decision. Do not fight it.
    if any(np.median(advance[i:i+FPS//2]) < -.0002*data['height']
           for i in range(0, len(advance)-FPS//2+1, FPS//4)):
        raise ValueError('Detected a pullback. Keep the original cut or choose a shorter chapter.')
    return scales(dict(data, motion=motion), SPAN/FPS, hold=keep)[SPAN:]


def chapter_frames(cap, factors, handoff):
    for i, factor in enumerate(factors):
        ok, image = cap.read()
        if not ok:
            raise ValueError('Incomplete chapter')
        image = reframe(image, factor)
        index = i - len(factors) + SPAN
        if index in (84, 94):
            write_frame(handoff, index, image)
        yield image.tobytes()


def write_frame(folder, index, image):
    if not cv2.imwrite(str(folder/f'frame_{index:03d}.png'), image):
        raise OSError('Could not save glide handoff')


def finish_chapter(video, output):
    if output.exists():
        raise ValueError('Choose a new output folder')
    cut = read(video.parent/'cut.json')
    parent = video.parent.parent
    store = parent/'.visualizer'
    if cut.pop('film_sha256') != digest(video) or not cut['takes']:
        raise ValueError('Expected the assembled film and its matching cut')
    saved = store/f'cut-{signature(cut)}.json'
    if not saved.is_file() or read(saved) != cut:
        raise ValueError('Keep the assembled cut beside its original production store')
    prefix = cut['production'].get('prefix')
    if not prefix or cut['through'] != SPAN * len(cut['takes']):
        raise ValueError('Glide needs a hybrid chapter with a previous film attached using --prefix')
    first = prefix['frames']
    intro = parent/prefix['path']
    if first < SPAN or digest(intro) != prefix['sha256']:
        raise ValueError('Missing or changed opening')
    action, end = inspect(store/cut['takes'][-1])
    if action != 'reuse':
        raise ValueError('Missing final take for camera handoff')
    total = first + cut['through']
    check_times(inspect_video(video), FPS, total)
    data = measure(video, start_frame=first-SPAN)
    factors = path_for_chapter(data)
    if len(factors) != cut['through']:
        raise ValueError('Incomplete motion measurements')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp)
        result = root/'result'
        handoff = result/'handoff'
        handoff.mkdir(parents=True)
        final = result/'finished.mp4'
        cap = cv2.VideoCapture(str(video))
        try:
            if not cap.set(cv2.CAP_PROP_POS_FRAMES, first):
                raise ValueError('Could not locate chapter')
            frames = chapter_frames(cap, factors, handoff)
            if factors[-1] > 1:
                encode(frames, result/'chapter.mp4', True)
            else:
                shutil.copyfile(video, final)
                for i in (84, 94):
                    cap.set(cv2.CAP_PROP_POS_FRAMES, total-SPAN+i)
                    ok, image = cap.read()
                    if not ok:
                        raise ValueError('Incomplete camera handoff')
                    write_frame(handoff, i, image)
        finally:
            cap.release()
        if factors[-1] > 1:
            shutil.copyfile(intro, root/'intro.mp4')
            (root/'parts.txt').write_text("file 'intro.mp4'\nfile 'result/chapter.mp4'\n")
            subprocess.run(['ffmpeg', '-v', 'error', '-n', '-f', 'concat', '-i', 'parts.txt',
                            '-c', 'copy', '-movflags', '+faststart', 'result/finished.mp4'],
                           cwd=root, check=True)
        check_times(inspect_video(final), FPS, total)
        # Frame 96 is the real endpoint omitted from the half-open video.
        # Apply the terminal framing, then let discovery project from it once.
        image = cv2.imread(str(end))[8:-8]
        write_frame(handoff, SPAN, reframe(image, factors[-1]))
        hashes = {p.name: digest(p) for p in handoff.glob('*.png')}
        save_json(handoff/'receipt.json', dict(kind='forward-glide', source=digest(end),
                  film_sha256=digest(final), frames=hashes))
        save_json(result/'glide.json', dict(source=digest(video), start_frame=first,
                  magnification=factors.tolist(), approach_and_chapter=data))
        result.rename(output)
    print(f'Verified {total} frames. Glide from {first/FPS:g}s ends at {factors[-1]:.3f}x.')
    print('Continue with --from-shot', output/'handoff', '--prefix', output/'finished.mp4')
