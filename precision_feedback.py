"""Guarded texture blending and optional float camera and luma correction."""
import math

import cv2
import numpy as np
from PIL import Image


def rgb(values):
    return Image.fromarray(np.clip(np.rint(values), 0, 255).astype(np.uint8))


class HeldCamera:
    """Accumulate inverse camera maps and resample the original anchor only once."""

    def __init__(self, image):
        self.image = np.asarray(image)
        self.matrix = np.eye(3)

    def advance(self, cue):
        h, w = self.image.shape[:2]
        x, y = (w - 1) / 2, (h - 1) / 2
        a = math.radians(cue['rotation'])
        c, s = math.cos(a) / cue['zoom'], math.sin(a) / cue['zoom']
        step = [[c, s, x - c*x - s*y + w*cue['pan_x']],
                [-s, c, y + s*x - c*y + h*cue['pan_y']],
                [0, 0, 1]]
        self.matrix = self.matrix @ step

    def frame(self):
        h, w = self.image.shape[:2]
        pixels = cv2.warpAffine(self.image, self.matrix[:2], (w, h),
                                flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                                borderMode=cv2.BORDER_REFLECT)
        return Image.fromarray(pixels)


def camera(tiled, *args):
    planes = [np.asarray(ch.convert("F").transform(*args)) for ch in tiled.split()]
    return np.clip(np.stack(planes, axis=-1), 0, 255)


def _channels(values):
    r, g, b = values.transpose(2, 0, 1)
    y = .299*r + .587*g + .114*b
    return y, (b-y)/1.772 + 128, (r-y)/1.402 + 128


def _chroma_delta(channel, target, strength):
    def bins(values):
        return np.clip(np.rint(values), 0, 255).astype(np.uint8)

    def cdf(values):
        return np.bincount(values.ravel(), minlength=256).cumsum() / values.size

    idx = bins(channel)
    mapping = np.searchsorted(cdf(bins(target)), cdf(idx))
    return ((mapping - np.arange(256)) * strength).astype(np.float32)[idx]


def _color_match(mixed, reference, strength):
    y, cb, cr = _channels(mixed)
    _, rb, rr = _channels(np.asarray(reference, dtype=np.float32))
    dr = 1.402 * _chroma_delta(cr, rr, strength)
    db = 1.772 * _chroma_delta(cb, rb, strength)
    if not np.any(dr) and not np.any(db):
        return mixed
    dg = -(.299*dr + .114*db) / .587
    # Reduce chroma at gamut boundaries without moving the luma.
    chroma = mixed - y[..., None] + np.stack([dr, dg, db], axis=-1)
    upper = (255-y) / np.maximum(chroma.max(2), 1e-6)
    lower = y / np.maximum(-chroma.min(2), 1e-6)
    scale = np.minimum(1, np.minimum(upper, lower))
    return y[..., None] + chroma * scale[..., None]


def _midpoints(y):
    counts = np.bincount(y.ravel(), minlength=256)
    return (counts.cumsum() - .5*counts) / y.size, counts > 0


def blur(channel, sigma):
    return cv2.GaussianBlur(channel, (0, 0), sigma)


class DetailBlend:
    """Brightness bands shared by the renderer and the offline comparison."""

    def __init__(self, camera, generated, mix, weight):
        self.mix, self.weight = mix, weight
        a = cv2.cvtColor(camera, cv2.COLOR_RGB2GRAY)
        b = cv2.cvtColor(generated, cv2.COLOR_RGB2GRAY)
        low_a, low_b = blur(a, 2.5), blur(b, 2.5)
        self.difference = (b - low_b) - (a - low_a)
        base = a + weight * (b - a)
        # Stay within the two inputs' brightness range and within RGB gamut.
        self.lower = np.maximum(np.minimum(a, b) - base, -mix.min(axis=2))
        self.upper = np.minimum(np.maximum(a, b) - base, 255 - mix.max(axis=2))
        self.energy_a = blur(np.abs(blur(a, 1) - low_a), 5)
        self.energy_b = blur(np.abs(blur(b, 1) - low_b), 5)
        self.mismatch = blur(np.abs(low_b - low_a), 4)

    def replace(self, source):
        change = np.clip((source - self.weight) * self.difference, self.lower, self.upper)
        return self.mix + change[..., None]

    def guarded_choice(self):
        # Require structure on both sides and favor the incoming texture on near ties.
        shared = np.clip((np.minimum(self.energy_a, self.energy_b) - .35) / 1.5, 0, 1)
        use_new = blur((self.energy_b > 1.25 * self.energy_a).astype(np.float32), 2)
        confidence = shared * np.clip(2 - self.mismatch / 8, 0, 1)
        return self.replace(self.weight + confidence * (use_new - self.weight))


def feedback_mix(transformed, generated, weight, *, guarded=True):
    a = np.asarray(transformed, dtype=np.float32)
    b = np.asarray(generated, dtype=np.float32)
    mixed = a + weight * (b - a)
    if not guarded or weight in (0, 1):
        return mixed
    return DetailBlend(a, b, mixed, weight).guarded_choice()


def stabilize(generated, transformed, reference, blend, coherence, luminance, *,
              stages=None, guarded=True):
    mixed = feedback_mix(transformed, generated, blend, guarded=guarded)
    if stages is not None:
        stages['blend'] = mixed
    if coherence:
        mixed = _color_match(mixed, reference, coherence)
    # Use the same rounded RGB histogram as the validated single-pass preview.
    pixels = np.asarray(rgb(mixed))
    y = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY)
    if stages is not None:
        stages['chroma'] = pixels
    target = cv2.cvtColor(np.asarray(reference), cv2.COLOR_RGB2GRAY)
    quantiles, used = _midpoints(target)
    mapping = np.interp(_midpoints(y)[0], quantiles[used], np.flatnonzero(used))
    delta = (mapping - np.arange(256)).astype(np.float32)[y]
    return rgb(pixels.astype(np.float32) + (luminance * delta)[..., None])
