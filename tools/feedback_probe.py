"""Capture selected local ComfyUI feedback steps for offline analysis."""
import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import chain_flux
from tools.frame_analysis import measure


def appearance(pixels):
    """Whole-frame 8-bit RGB diagnostics. A channel endpoint is not a white or black pixel."""
    if pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3:
        raise ValueError('Expected 8-bit RGB pixels')
    y = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY)
    local_range = cv2.dilate(y, None, iterations=2) - cv2.erode(y, None, iterations=2)
    red, green, blue = cv2.split(pixels)
    low = cv2.min(cv2.min(red, green), blue)
    high = cv2.max(cv2.max(red, green), blue)

    def percent(mask):
        return round(100 * float(mask.mean()), 5)

    return dict(mean_luma=round(float(y.mean()), 5),
                near_white_pct=percent(y >= 245), near_black_pct=percent(y <= 10),
                zero_channel_pct=percent(low == 0), full_channel_pct=percent(high == 255),
                zero_red_pct=percent(red == 0), zero_green_pct=percent(green == 0),
                zero_blue_pct=percent(blue == 0), hard_edges_pct=percent(local_range >= 100),
                color_span=round(float((high - low).mean()), 5))


class FeedbackProbe:
    """Only observe values after checkpoint publication. Never feed captures back."""

    def __init__(self, root, frames, *, simulated=False):
        self.root = Path(root)
        self.frames = frozenset(frames)
        self.source = 'simulated' if simulated else 'local-comfyui'

    def validate(self, count, output):
        if not self.frames or any(type(i) is not int or not 0 <= i < count for i in self.frames):
            raise ValueError(f'Select source frame numbers from 0 to {count - 1}')
        target, render = self.root.resolve(), Path(output).resolve()
        if target.is_relative_to(render) or render.is_relative_to(target):
            raise ValueError('Use separate capture and render folders')
        target.mkdir(parents=True, exist_ok=False)
        (target / 'capture.json').write_text(json.dumps(dict(
            source=self.source, selected=sorted(self.frames), total=count), indent=2), encoding='utf8')

    def save(self, index, cue, stages):
        folder = self.root / f'frame_{index:06d}'
        folder.mkdir()
        rows = []
        for name in ('camera', 'upload', 'raw', 'generated', 'blend', 'chroma', 'corrected', 'reference'):
            if name not in stages:
                continue
            pixels = np.asarray(stages[name])
            if pixels.dtype != np.uint8:
                # Preserve the exact float feedback inputs for later blend experiments.
                np.save(folder / (name + '.npy'), pixels, allow_pickle=False)
                pixels = np.clip(np.rint(pixels), 0, 255).astype(np.uint8)
            Image.fromarray(pixels).save(folder / (name + '.png'))
            gray = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY).astype(np.float32)
            metrics = measure(gray)
            del metrics['change'], metrics['consistency']
            rows.append(dict(frame=index, source=self.source, stage=name,
                             width=gray.shape[1], height=gray.shape[0], **metrics, **appearance(pixels)))
        keys = ('feedback_algorithm', 'hold_anchor', 'anchor', 'phase', 'anchor_weight', 'denoise', 'seed', 'feedback_blend', 'color_coherence', 'luminance_coherence',
                'zoom', 'pan_x', 'pan_y', 'rotation', 'reference_strength')
        (folder / 'settings.json').write_text(
            json.dumps({k: cue[k] for k in keys if k in cue}, indent=2), encoding='utf8')
        with (folder / 'metrics.csv').open('x', encoding='utf8', newline='') as stream:
            writer = csv.DictWriter(stream, list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--storyboard', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='New local render folder')
    parser.add_argument('--capture', type=Path, required=True, help='Separate new diagnostics folder')
    parser.add_argument('--frames', type=int, nargs='+', required=True, help='Zero-based source indices')
    args = parser.parse_args()
    if args.output.exists() or args.capture.exists():
        parser.error('Choose new output and capture directories')
    probe = FeedbackProbe(args.capture, args.frames)
    chain_flux.main(['--storyboard', str(args.storyboard), '--output', str(args.output),
                     '--skip-interpolation'], probe=probe)


if __name__ == '__main__':
    main()
