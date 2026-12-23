"""Replay float feedback pairs on CPU. No inference or recursive generation."""
import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from precision_feedback import DetailBlend, blur, feedback_mix, stabilize
from tools.scene_selection import align, high


METHODS = dict(current='Weighted blend', camera='Camera detail', generated='FLUX detail',
               local='Local choice', guarded='Guarded camera', stable='Guarded choice')


def gray(rgb):
    return cv2.cvtColor(rgb.astype(np.float32, copy=False), cv2.COLOR_RGB2GRAY)


def alternatives(camera, generated, mix, weight):
    """Keep broad tones and chroma. Replace the high band of brightness only."""
    if weight in (0, 1):
        for name in METHODS:
            if name != 'current':
                yield name, mix
        return
    bands = DetailBlend(camera, generated, mix, weight)
    yield 'camera', bands.replace(0)
    yield 'generated', bands.replace(1)
    source = blur((bands.energy_b > bands.energy_a).astype(np.float32), 2)
    support = np.clip((np.maximum(bands.energy_a, bands.energy_b) - .35) / 1.5, 0, 1)
    yield 'local', bands.replace(weight + support * (source - weight))
    agreement = np.clip(1 - bands.mismatch / 16, 0, 1)
    yield 'guarded', bands.replace(weight * (1 - support * agreement))
    yield 'stable', bands.guarded_choice()


def read_frame(folder):
    with (folder / 'settings.json').open(encoding='utf8') as file:
        cue = json.load(file)
    if 'hold_anchor' in cue:
        raise ValueError('Held frames have no FLUX pair. Select generated frames for replay.')
    if not cue.get('luminance_coherence') or not (folder / 'camera.npy').exists():
        raise ValueError(f'{folder.name} needs a floating-point feedback capture')
    camera = np.load(folder / 'camera.npy', allow_pickle=False)
    mix = np.load(folder / 'blend.npy', allow_pickle=False)

    def image(name):
        data = cv2.imread(str(folder / (name + '.png')), cv2.IMREAD_COLOR)
        if data is None or data.shape != camera.shape:
            raise ValueError(f'Missing or mismatched {name} in {folder.name}')
        return cv2.cvtColor(data, cv2.COLOR_BGR2RGB)

    gen = image('generated').astype(np.float32)
    weight = cue['feedback_blend']
    algorithm = cue.get('feedback_algorithm', 'linear')
    if algorithm not in ('linear', 'guarded-v1') or not 0 <= weight <= 1:
        raise ValueError('Unknown capture settings')
    expected = feedback_mix(camera, gen, weight, guarded=algorithm == 'guarded-v1')
    if not np.array_equal(expected, mix):
        raise ValueError(f'Blend mismatch in {folder.name}')
    reference = image('reference')

    def correct(pixels):
        # Reuse the engine's exact chroma, rounding and luminance path.
        return np.asarray(stabilize(pixels, pixels, reference, 0,
                                    cue['color_coherence'], cue['luminance_coherence']))

    baseline = correct(mix)
    if not np.array_equal(baseline, image('corrected')):
        raise ValueError(f'Corrected output mismatch in {folder.name}')
    mix = camera + weight * (gen - camera)
    outputs = {'current': correct(mix)}
    for name, pixels in alternatives(camera, gen, mix, weight):
        outputs[name] = correct(pixels)
    return cue, gray(camera), gray(gen), outputs


def mean(a):
    return float(np.mean(a, dtype=np.float64))


def metrics(outputs, camera, gen, previous, cue, regions):
    baseline = outputs['current'].astype(np.float32)
    original = gray(baseline)
    # Measure smooth areas common to both inputs using the same mask for all methods.
    flat = (blur(np.abs(high(camera)), 4) < .35) & (blur(np.abs(high(gen)), 4) < .35)
    low, top = np.minimum(camera, gen), np.maximum(camera, gen)
    for method, rgb in outputs.items():
        y = gray(rgb)
        fine = high(y)
        mid = y - fine - blur(y, 4)
        delta = y - original
        chroma = np.abs((rgb - baseline) - delta[..., None]).mean(axis=2)
        # Compare adjacent *outputs* with planned camera motion removed.
        change = None
        if method in previous:
            change = np.abs(fine - high(align(previous[method], cue)))
        previous[method] = y
        outside = (y < low - 2) | (y > top + 2)
        for name, (x, t, w, h) in regions.items():
            r = np.s_[t:t+h, x:x+w]
            smooth = flat[r]
            yield dict(region=name, method=method, fine=mean(np.abs(fine[r])),
                       mid=mean(np.abs(mid[r])), change=None if change is None else mean(change[r]),
                       smooth=mean(np.abs(fine[r][smooth])) if smooth.any() else None,
                       brightness=mean(delta[r]), chroma=mean(chroma[r]),
                       outside_pct=100 * mean(outside[r]))


def replay(capture, target, crops, fps):
    if target.resolve().is_relative_to(capture.resolve()):
        raise ValueError('Save the report outside the capture folder')
    info = json.loads((capture / 'capture.json').read_text(encoding='utf8'))
    indices = info['selected']
    if (not indices or not all(type(i) is int and 0 <= i < info['total'] for i in indices)
            or indices != sorted(set(indices)) or info['source'] not in ('simulated', 'local-comfyui')):
        raise ValueError('Invalid capture metadata')
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError('Use a positive generation frame rate')
    previous, rows = {}, []
    last = None
    for i in indices:
        folder = f'frame_{i:06d}'
        cue, camera, gen, outputs = read_frame(capture / folder)
        if last is None:
            height, width = camera.shape
            x, y = round(width*.1), round(height*.1)
            regions = {'Center': (x, y, width-2*x, height-2*y)}
            for label, left, top, w, h in crops:
                left, top, w, h = map(int, (left, top, w, h))
                if (not label or label in regions or min(left, top) < 0 or min(w, h) <= 0
                        or left+w > width or top+h > height):
                    raise ValueError(f'Invalid or duplicate region {label}')
                regions[label] = (left, top, w, h)
            target.mkdir(parents=True, exist_ok=False)
        if camera.shape != (height, width):
            raise ValueError('Frame sizes differ')
        if last != i-1:
            previous.clear()
        last = i
        dest = target / folder
        dest.mkdir()
        for name, pixels in outputs.items():
            path = dest / (name + '.png')
            if not cv2.imwrite(str(path), cv2.cvtColor(pixels, cv2.COLOR_RGB2BGR)):
                raise OSError(f'Cannot write {path}')
        for row in metrics(outputs, camera, gen, previous, cue, regions):
            rows.append(dict(frame=i, weight=cue['feedback_blend'], denoise=cue['denoise'], **row))
        print(f'Frame {i} verified and replayed', flush=True)

    with (target / 'measurements.csv').open('x', newline='', encoding='utf8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    data = dict(source=info['source'], frames=indices, fps=fps, methods=METHODS,
                regions=regions, width=width, height=height, rows=rows)
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    (target / 'index.html').write_text(
        template.replace('__STUDY__', json.dumps(data).replace('<', r'\u003c')), encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--fps', required=True, type=float, help='Source generation rate')
    parser.add_argument('--crop', action='append', nargs=5, default=[],
                        metavar=('NAME', 'X', 'Y', 'WIDTH', 'HEIGHT'))
    args = parser.parse_args()
    try:
        replay(args.capture, args.report, args.crop, args.fps)
    except (OSError, ValueError, KeyError, cv2.error) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
