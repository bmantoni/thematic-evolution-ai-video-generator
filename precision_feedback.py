"""Opt-in float camera and feedback with reference-based luma correction."""
import cv2
import numpy as np
from PIL import Image


def rgb(values):
    return Image.fromarray(np.clip(np.rint(values), 0, 255).astype(np.uint8))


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


def stabilize(generated, transformed, reference, blend, coherence, luminance):
    mixed = transformed + blend * (np.asarray(generated, dtype=np.float32) - transformed)
    if coherence:
        mixed = _color_match(mixed, reference, coherence)
    # Use the same rounded RGB histogram as the validated single-pass preview.
    pixels = np.asarray(rgb(mixed))
    y = cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY)
    target = cv2.cvtColor(np.asarray(reference), cv2.COLOR_RGB2GRAY)
    quantiles, used = _midpoints(target)
    mapping = np.interp(_midpoints(y)[0], quantiles[used], np.flatnonzero(used))
    delta = (mapping - np.arange(256)).astype(np.float32)[y]
    return rgb(pixels.astype(np.float32) + (luminance * delta)[..., None])
