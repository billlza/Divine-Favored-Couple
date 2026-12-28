"""Check the actual animated bodies and tails against the bridge and water."""

from itertools import combinations

import numpy as np
from prop_contact import moving_meshes


def verify_pond(scene):
    receiver = "Veranda | reflecting pool"
    timber = "Veranda | pegged decking"
    parts, ticks = moving_meshes(scene, lambda key: key.startswith("Carp | ") or key in (receiver, timber))
    surface = parts.pop(receiver)
    deck = parts.pop(timber)
    level = surface.points[:, 2]
    if np.ptp(level) > 0.0001 or abs(level.mean() - 5.913) > 0.0001:
        raise ValueError("Inconsistent pond height")

    bodies = {}
    for label, group in parts.items():
        key, role = label.rsplit(" ", 1)
        bodies.setdefault(key, {})[role] = group
    if len(bodies) != 10 or ticks != 481:
        raise ValueError("Incomplete pond ensemble")
    headroom = np.inf
    paths = {}
    for key, pair in bodies.items():
        if set(pair) != {"scales", "fan"}:
            raise ValueError(f"Missing fins or spine on {key}")
        body, tail = pair["scales"], pair["fan"]
        if body.motion is None or tail.motion is None or body.motion is tail.motion:
            raise ValueError(f"Unarticulated swimmer {key}")
        start = [part.points.copy() for part in (body, tail)]
        centres = []
        for tick in range(ticks):
            for part in (body, tail):
                part.step(tick)
                gap = level.min() - part.bound[1][2]
                if gap < 0.01 or part.bound[0][2] < level.min() - 0.63 or part.crosses(deck):
                    raise ValueError(f"{part.name} left the water or hit a piling at {tick}/48")
                headroom = min(headroom, gap)
            centre = body.points.mean(0)
            if any(np.max(np.linalg.norm(p.points - centre, axis=1)) > 0.399 for p in (body, tail)):
                raise ValueError(f"Spine or fin outside the envelope for {key}")
            centres.append(centre)
        for part, first in zip((body, tail), start, strict=True):
            if np.max(np.abs(first - part.points)) > 0.0001:
                raise ValueError(f"Unclosed swimming cycle {part.name}")
        path = np.asarray(centres)
        step = np.linalg.norm(np.diff(path, axis=0), axis=1)
        if np.ptp(path[:, 0]) < 1.9 or step.min() < 0.002 or step.max() > 0.043:
            raise ValueError(f"Stalled or discontinuous swimming on {key}")
        paths[key] = path
    # A centre separation greater than both bounding radii leaves the
    # tails clear even on the inside of a turn.
    for a, b in combinations(paths, 2):
        if np.linalg.norm(paths[a] - paths[b], axis=1).min() < 0.80:
            raise ValueError(f"Shoals crossed: {a}, {b}")
    print(f"Pond: {len(paths)} swimmers, {ticks} poses, {1000 * headroom:.2f} mm minimum cover", flush=True)
