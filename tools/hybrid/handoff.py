"""Use a verified LTX shot as the opening of a new chapter."""
from pathlib import Path
import os

from tools.hybrid.files import digest, read
from tools.hybrid.frames import pixels, png


def bind(run, folder, project=True):
    run = run.resolve()
    binding = dict(path=Path(os.path.relpath(run, folder)).as_posix(),
                   receipt=digest(run/'receipt.json'), project=project)
    return binding


def load(binding, folder, size):
    root = (folder/binding['path']).resolve()
    receipt = root/'receipt.json'
    if digest(receipt) != binding['receipt']:
        raise ValueError('Changed handoff receipt. Start a new production.')
    manifest = read(receipt)
    hashes = manifest['frames']

    def frame(i):
        import hashlib
        name = f'frame_{i:03d}.png'
        data = (root/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != hashes[name]:
            raise ValueError(f'Changed handoff frame {i}')
        return png(data, size, crop=True)

    source = frame(96)
    info = dict(endpoint=hashes['frame_096.png'], pixels=pixels(source), projected=False)
    if manifest.get('kind') == 'forward-glide':
        info['film_sha256'] = manifest['film_sha256']
    if not binding['project']:
        return source, source, dict(info, reason='Artist chose the exact endpoint')
    before, after = frame(84), frame(94)
    return forecast(before, after, source, info)


def forecast(before, after, source, info):
    """Estimate coherent camera travel. Only the next still seed can be projected."""
    import cv2 as cv
    import numpy as np

    def decode(data):
        return cv.imdecode(np.frombuffer(data, np.uint8), cv.IMREAD_COLOR)

    base = decode(source)
    h, w = base.shape[:2]
    scale = min(1., 896 / w)
    width, height = round(w*scale), round(h*scale)

    def fallback(reason):
        return source, source, dict(info, reason=reason)

    if min(width, height) < 96:
        return fallback('Too small for reliable motion')

    def gray(data):
        frame = cv.resize(decode(data), (width, height), interpolation=cv.INTER_AREA)
        return cv.cvtColor(frame, cv.COLOR_BGR2GRAY)

    a, b = gray(before), gray(after)
    y, x = np.mgrid[12:height-12:12, 12:width-12:12].astype('float32')
    points = np.stack([x, y], axis=-1).reshape(-1, 1, 2)
    opts = dict(winSize=(25, 25), maxLevel=3)
    dest, ok, error = cv.calcOpticalFlowPyrLK(a, b, points, None, **opts)
    back, rev, _ = cv.calcOpticalFlowPyrLK(b, a, dest, None, **opts)
    good = (ok & rev & (error < 18) & (np.linalg.norm(back-points, axis=2) < 1.5)).ravel().astype(bool)
    info['tracked'] = round(float(good.mean()), 3)
    if good.mean() < .35 or good.sum() < 12:
        return fallback('Too few consistent tracks')
    p, q = points[good, 0], dest[good, 0]
    matrix, mask = cv.estimateAffinePartial2D(p, q, ransacReprojThreshold=3.)
    if matrix is not None and mask.mean() >= .45:
        keep = mask.ravel().astype(bool)
        info['model'] = 'similarity'
    else:
        # Parallax can defeat a single fit even when surfaces agree on direction.
        center = np.array([width, height]) / 2
        direction = p - center
        motion = q-p
        radius = np.linalg.norm(direction, axis=1)
        amount = np.sum(motion*direction, axis=1)
        slope = np.median(amount / np.maximum(1., radius**2))
        aligned = amount * np.sign(slope) / np.maximum(.001, radius*np.linalg.norm(motion, axis=1))
        keep = aligned > .65
        if keep.mean() < .7:
            return fallback('No coherent camera movement')
        for x in (-1, 1):
            for y in (-1, 1):
                region = (np.sign(direction) == [x, y]).all(axis=1)
                if region.sum() < 6 or keep[region].mean() < .45:
                    return fallback('Movement is confined to part of the image')
        matrix = np.column_stack((np.eye(2)*(1+slope), -slope*center))
        info['model'] = 'radial'
    info['consensus'] = round(float(keep.mean()), 3)
    if min(np.ptp(p[keep], axis=0) / [width, height]) < .55:
        return fallback('Movement is confined to part of the image')
    delta = p[keep] @ matrix[:, :2].T + matrix[:, 2] - p[keep]
    travel = float(np.median(np.linalg.norm(delta, axis=1)))
    info['travel'] = round(travel / width, 5)
    if travel < .6 or travel > .09 * width:
        return fallback('Movement too small or too large to extrapolate')
    # Advance at most two measured intervals. Cap edge travel at 6% of the shorter side.
    matrix[:, 2] /= scale
    change = matrix - np.eye(2, 3)
    corners = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]])
    peak = np.linalg.norm(corners @ change.T, axis=1).max()
    transform = np.eye(2, 3) + change * min(2., .06 * min(w, h) / peak)
    projected = cv.warpAffine(base, transform, (w, h), flags=cv.INTER_CUBIC,
                              borderMode=cv.BORDER_REFLECT_101)
    ok, data = cv.imencode('.png', projected)
    if not ok:
        raise ValueError('Could not encode projected starting view')
    return source, data.tobytes(), dict(info, projected=True, transform=transform.tolist(),
                                        reason='Coherent movement in the preceding shot')


def prefix_metadata(path):
    from tools.hybrid.video import inspect_video, check_times
    from tools.hybrid.timing import FPS, SPAN
    info = inspect_video(path)
    check_times(info, FPS, len(info))
    import cv2
    video = cv2.VideoCapture(str(path))
    size = tuple(int(video.get(field)) for field in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
    video.release()
    if len(info) % SPAN or size != (1792, 1008):
        raise ValueError('Prefix must be a 1792 x 1008 hybrid film of complete shots')
    return dict(frames=len(info), sha256=digest(path))
