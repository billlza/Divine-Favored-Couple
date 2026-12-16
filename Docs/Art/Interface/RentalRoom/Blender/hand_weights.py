"""Diffuse finger weights along the posed skin, never between fingertips that happen to touch."""

import numpy as np

# On the twice-subdivided playing hand this spans the web from the
# first rigid palm row to the first rigid pad. A few local passes
# leave a hard crease in the short edges between middle and ring fingers.
PASSES = 768


def webbing(weights, edges, points):
    """Blend six influences on the grip in pose space before inverting the bind."""
    count = len(weights)
    if (weights.shape != (count, 6) or not count or not np.issubdtype(weights.dtype, np.floating)
            or not np.all(weights >= 0) or not np.allclose(weights.sum(axis=1), 1.)):
        raise ValueError("Invalid anatomical weights")
    if edges.ndim != 2 or edges.shape[1] != 2 or not np.issubdtype(edges.dtype, np.integer):
        raise ValueError("Invalid hand topology")
    if not len(edges) or edges.min() < 0 or edges.max() >= count or (edges[:, 0] == edges[:, 1]).any():
        raise ValueError("Missing or collapsed palm edge")
    if points.shape != (count, 3) or not np.isfinite(points).all():
        raise ValueError("Invalid playing hand coordinates")
    start, end = np.concatenate((edges, edges[:, ::-1])).T
    delta = points[start].astype(np.float64) - points[end]
    length2 = np.einsum("ij,ij->i", delta, delta)
    if not np.isfinite(length2).all() or np.any(length2 < 1.e-14):
        raise ValueError("Collapsed webbing in the playing pose")

    # Penalise large weight changes per unit length. A very short edge
    # needs almost identical influences at its ends to keep the moving
    # surface normal continuous when only one finger is lifted.
    conductance = 1. / length2
    total = np.bincount(start, conductance, minlength=count)
    if (total == 0).any():
        raise ValueError("Isolated point in the hand")
    active = (weights[:, 0] > 0) & (weights[:, 0] < 1)
    moving = active[start]
    here, there = start[moving], end[moving]
    share = conductance[moving] / total[here]
    free = np.flatnonzero(active)
    result = weights.copy()
    for _ in range(PASSES):
        neighbours = result[there]
        for j in range(result.shape[1]):
            local = np.bincount(here, share * neighbours[:, j], minlength=count)
            result[free, j] += .79 * (local[free] - result[free, j])
    # Four influences per point in the game skin. Restore the partition of unity.
    tail = np.argpartition(result, 2, axis=1)[:, :2]
    np.put_along_axis(result, tail, 0., axis=1)
    result[result < .00001] = 0.
    return result / result.sum(axis=1, keepdims=True)
