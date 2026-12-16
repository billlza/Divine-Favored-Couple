"""Vertical support between triangulated pieces, in metres.

The height difference over the common projection of two triangles is affine.
Its maximum occurs at a projected vertex of either triangle or where their
edges cross. Just casting rays through the vertices misses long, thin strips.
"""

import numpy as np


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def coordinates(start, direction, origin, axis):
    """Find the two parameters of a projected segment crossing or barycentric coordinates."""
    delta = origin - start
    area = cross(direction, axis)
    regular = np.abs(area) > 1.e-16
    denominator = np.where(regular, area, 1.)
    u = cross(delta, axis) / denominator
    v = cross(delta, direction) / denominator
    return u, v, regular & (u >= 0) & (v >= 0) & (u <= 1) & (v <= 1)


def face_gaps(triangles, vertices):
    a, b, c = (column[:, None, :] for column in triangles.transpose(1, 0, 2))
    u, v, valid = coordinates(a, b - a, vertices, a - c)
    z = a[..., 2] + u * (b - a)[..., 2] + v * (c - a)[..., 2]
    return z - vertices[..., 2], valid & (u + v <= 1)


def crossings(support, item):
    a = support[:, :, None, :]
    b = item[:, None, :, :]
    along = np.roll(a, -1, axis=1) - a
    across = np.roll(b, -1, axis=2) - b
    u, v, valid = coordinates(a, along, b, across)
    delta = a[..., 2] + u * along[..., 2] - b[..., 2] - v * across[..., 2]
    return delta.reshape(-1, 9), valid.reshape(-1, 9)


def landing(support, item, sections):
    """First vertical contact per span of a strip. Group triangle pairs by their span."""
    for piece in (support, item):
        if piece.ndim != 3 or piece.shape[1:] != (3, 3) or not piece.size or not np.isfinite(piece).all():
            raise ValueError("Expected finite triangles for contact")
    if (sections.shape != (len(item),) or not np.issubdtype(sections.dtype, np.integer)
            or sections.min() != 0 or sections.max() >= len(item)):
        raise ValueError("Expected a span index per triangle")
    lo, hi = support.min(axis=1), support.max(axis=1)
    lower, upper = item.min(axis=1), item.max(axis=1)
    pairs = (lo[:, None, 0] <= upper[:, 0]) & (hi[:, None, 0] >= lower[:, 0])
    pairs &= (lo[:, None, 1] <= upper[:, 1]) & (hi[:, None, 1] >= lower[:, 1])
    row, column = np.nonzero(pairs)
    first, second = support[row], item[column]
    hits = np.full(int(sections.max()) + 1, -np.inf)
    for (gap, valid), sign in ((face_gaps(first, second), 1.), (face_gaps(second, first), -1.),
                               (crossings(first, second), 1.)):
        peak = np.max(sign * gap, axis=1, where=valid, initial=-np.inf)
        np.maximum.at(hits, sections[column], peak)
    if not np.isfinite(hits).all():
        raise ValueError("Unsupported span of garnish")
    return hits


def settle(hits):
    """Keep both ends of every span above its support as the cut ends sag.

    The highest contact pins both its end stations. Local averaging smooths
    the rest of the bend without lifting those two or cutting into any span.
    """
    if hits.ndim != 1 or not hits.size or not np.isfinite(hits).all():
        raise ValueError("Expected a contact height for each span")
    limit = np.maximum(np.r_[hits[0], hits], np.r_[hits, hits[-1]])
    bend = limit.copy()
    for _ in range(9):
        smooth = .25 * (bend[:-2] + bend[2:]) + .5 * bend[1:-1]
        bend[1:-1] = np.maximum(limit[1:-1], smooth)
    return bend
