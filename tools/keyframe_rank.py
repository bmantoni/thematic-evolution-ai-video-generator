"""Select an arrival and a compact sequence of distinct visual steps."""
import itertools

import numpy as np
from PIL import Image


def texture(path):
    # Measure all of the widescreen image, including the sides omitted by CLIP.
    with Image.open(path) as img:
        gray = np.asarray(img.convert('L').resize((576, 324)), dtype=float)
    gy, gx = np.gradient(gray)
    edges = np.hypot(gy, gx)
    grid = edges.reshape(3, 108, 4, 144).mean(axis=(1, 3))
    detail = min(1., float(np.percentile(edges, 90)) / 28.)
    balance = float(grid.mean() / (grid.mean()+grid.std()+.001))
    exposure = float(np.mean((gray > 6) & (gray < 249)))
    return detail, balance * exposure


def rank(ctx, paths, clip):
    goal = ctx['target']
    new = clip.text(goal['prompt'] + ' ' + goal.get('elaboration', ''))
    old = clip.text(ctx['previous'])
    features = np.array([clip.image(path) for path in paths])
    prior = float(features[0] @ new)
    rows = []
    for v, path in zip(features, paths):
        fit, other = float(v @ new), float(v @ old)
        gain, margin = fit-prior, fit-other
        detail, composition = texture(path)
        # Relative evidence, not probabilities. Reward new meaning over texture alone.
        ready = gain >= .015 and margin >= .01
        score = gain + .5*min(.04, margin) + .04*detail + .025*composition
        rows.append(dict(ready=ready, **{k: round(x, 4) for k, x in dict(
            fit=fit, gain=gain, margin=margin, detail=detail,
            composition=composition, score=score).items()}))
    dest = max(range(1, len(rows)), key=lambda i: (rows[i]['ready'], rows[i]['score']))
    # Space guides by visual travel, with a penalty for one abrupt semantic jump.
    distance = np.linalg.norm(features[:, None] - features[None, :], axis=2)
    arc = np.r_[0., np.cumsum(distance.diagonal(1))]
    from tools.hybrid_director import guide_limit
    from tools.hybrid_storyboard import SPAN
    shots = (goal['arrival'] - ctx['start']) // SPAN
    count = min(dest, guide_limit(goal['transition'], shots, distance.diagonal(1)[:dest],
                                  version=ctx.get('director', 2)))

    def cost(prefix):
        picks = [0, *prefix, dest]
        steps = np.diff(arc[picks])
        jumps = distance[picks[:-1], picks[1:]]
        return np.var(steps) + .3*max(jumps)**2 - .003*sum(rows[i]['detail'] for i in prefix)
    guides = min(itertools.combinations(range(1, dest), count-1), key=cost)
    return rows, [*guides, dest]
