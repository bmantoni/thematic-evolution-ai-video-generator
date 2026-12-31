"""Frame measurements and one-pass anchor selection shared by rendering and offline replay."""
import math

import cv2
import numpy as np


def analysis_image(gray):
    """Measure large scenes at the scale used to tune the pixel-based filters."""
    height, width = gray.shape
    longest = max(height, width)
    if longest <= 1024:
        return gray
    scale = 1024 / longest
    size = max(1, round(width * scale)), max(1, round(height * scale))
    return cv2.resize(gray, size, interpolation=cv2.INTER_AREA)


def align(previous, cue):
    """Apply the planned inverse camera map to the previous luma at pixel centers."""
    h, w = previous.shape
    a = math.radians(cue['rotation'])
    c, s = math.cos(a) / cue['zoom'], math.sin(a) / cue['zoom']
    x, y = (w - 1) / 2, (h - 1) / 2
    matrix = np.array([[c, s, x - c*x - s*y + w*cue['pan_x']],
                       [-s, c, y + s*x - c*y + h*cue['pan_y']]])
    return cv2.warpAffine(previous, matrix, (w, h),
                          flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_REFLECT)


def center(y):
    h, w = y.shape
    return y[round(.1*h):h-round(.1*h), round(.1*w):w-round(.1*w)]


def high(y):
    if np.ptp(y) == 0:
        return np.zeros_like(y)
    return y - cv2.GaussianBlur(y, (0, 0), 1)


def measure(image, previous=None, cue=None):
    y = center(image)
    fine = high(y)
    mid = y - fine - cv2.GaussianBlur(y, (0, 0), 4)
    if np.ptp(y) == 0:
        mid.fill(0)
    metrics = dict(fine=np.abs(fine).mean(), mid=np.abs(mid).mean(),
                   change=None, consistency=None)
    if previous is not None:
        ref = center(align(previous, cue))
        metrics['change'] = np.abs(y - ref).mean()
        detail = high(ref)
        scale = math.sqrt(float(np.mean(detail*detail)) * float(np.mean(fine*fine)))
        if scale > 1e-6:
            metrics['consistency'] = np.clip(np.mean(detail*fine) / scale, -1, 1)
    return {k: None if v is None else round(float(v), 5) for k, v in metrics.items()}


def layout(image):
    """A small, low-frequency map insensitive to a uniform brightness change."""
    thumb = cv2.resize(center(image), (64, 36), interpolation=cv2.INTER_AREA)
    thumb = cv2.GaussianBlur(thumb, (5, 5), 1)
    return thumb - thumb.mean()


def difference(before, now):
    a, b = layout(before), layout(now)
    scale = float(np.linalg.norm(a) * np.linalg.norm(b))
    if scale < 1e-5:
        return 0.
    return float(np.clip(1 - np.sum(a * b) / scale, 0, 1))


EASING = (.15, .20, .25)
DEFAULT = .20


class Search:
    """Make one irrevocable recommendation. Later scores only explain misses."""
    def __init__(self, reference):
        self.reference = reference
        self.max_change = self.max_texture = 0.
        self.choices = dict.fromkeys(EASING)

    @property
    def choice(self):
        return self.choices[DEFAULT]

    def observe(self, row, image):
        self.reference = align(self.reference, row)
        novelty = difference(self.reference, image)
        return self.rate(row, novelty)

    def rate(self, row, novelty):
        texture = math.sqrt(row['fine'] * row['mid'])
        self.max_texture = max(texture, self.max_texture)
        self.max_change = max(row['change'], self.max_change)
        retained = texture / self.max_texture if self.max_texture else 0
        easing = 1 - row['change'] / self.max_change if self.max_change else 0
        agreement = max(0., row['consistency'] or 0.)
        score = 45 * retained + 35 * min(1, novelty / .5) + 20 * min(1, agreement / .4)
        if row.get('bridging'):
            reason = 'Transition prompt still active'
        elif row.get('waiting'):
            reason = row['waiting']
        elif row['mid'] < 1 or row['fine'] > 2 * row['mid']:
            reason = 'Weak structure or excess fine noise'
        elif novelty < .2:
            reason = 'Still close to the previous scene'
        elif agreement < .08:
            reason = 'Too little detail carries over'
        elif score < 70:
            reason = 'Score below 70'
        else:
            reason = 'Ready to hold'
            for threshold in EASING:
                if easing >= threshold and self.choices[threshold] is None:
                    self.choices[threshold] = row['frame']
            if easing < DEFAULT:
                reason = 'Change still near its peak'
        return dict(frame=row['frame'], seconds=row['seconds'], fine=row['fine'], mid=row['mid'],
                    change=row['change'], consistency=row['consistency'], novelty=round(novelty, 5),
                    retained=round(retained, 5), easing=round(easing, 5), score=round(score, 3),
                    reason=reason, chosen=row['frame'] == self.choice)


def windows(ranges, cues, fps):
    result = []
    for start, duration in ranges:
        stop = start + duration
        if not (0 < start < stop <= len(cues) / fps + 1e-9):
            raise ValueError('Each search needs a preceding frame and must fit the render')
        first, end = (math.ceil((t - 1e-9) * fps) for t in (start, stop))
        if first < 1 or first >= end or (result and first < result[-1]['end']):
            raise ValueError('Use ordered, nonempty, nonoverlapping search windows')
        # A camera hold already specified by the author takes precedence,
        # including the frame used as its generated anchor.
        if any('hold_anchor' in c for c in cues[first:end+1]):
            raise ValueError('Keep searches clear of explicit holds and their anchors')
        result.append(dict(first=first, end=end, rows=[], choice=None, skipped=0))
    return result
