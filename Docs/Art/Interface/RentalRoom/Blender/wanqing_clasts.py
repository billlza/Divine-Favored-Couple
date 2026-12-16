"""Round the six groups of emergent stones nearest the river camera.

Use the measured cross sections from riverbank.shingle, including their sloping crowns
and asymmetric flanks. Only these 36 silhouettes warrant extra vertices in the reflection.
"""

import numpy as np

CLUSTERS = 6
GROUP = 6
NEAR = CLUSTERS * GROUP


def dimensions(count, sides):
    rows, remainder = divmod(count - 2, sides) if sides >= 8 else (0, 1)
    if remainder or not 4 <= rows <= 39 or sides > 96:
        raise ValueError(f"Unknown gravel profile with {count} points and {sides} meridians")
    return rows


def refine(sequence, steps):
    """Interpolate the middle spans of a row of four or more stations with uniform cubic tangents."""
    a, b, c, d = sequence[:-3], sequence[1:-2], sequence[2:-1], sequence[3:]
    t = (np.arange(steps) / steps).reshape(-1, 1, 1)
    p = b[:, None] + .5 * (c - a)[:, None] * t
    p += .5 * (2 * a - 5 * b + 4 * c - d)[:, None] * t ** 2
    p += .5 * (3 * (b - c) + d - a)[:, None] * t ** 3
    return p.reshape(-1, *b.shape[1:])


def worn(points, sides, steps):
    """Continuous angular interpolation, a rounded pole at each end, small world-space fractures."""
    rows = dimensions(len(points), sides)
    if steps not in (3, 4) or rows not in (4, 9) or sides > 24 or not np.isfinite(points).all():
        raise ValueError("Expected a registered forebank profile")
    grid = points[:-2].reshape(rows, sides, 3)
    # Round the sharp corners without moving the locally flat faces off their strata.
    grid = .68 * grid + .16 * (np.roll(grid, -1, axis=1) + np.roll(grid, 1, axis=1))
    wrap = np.take(grid, np.arange(-1, sides + 2), axis=1, mode="wrap")
    grid = refine(wrap.swapaxes(0, 1), steps).swapaxes(0, 1)
    sides *= steps
    limits = np.broadcast_to(points[-2:, None, :], (2, sides, 3))
    # Continue over each pole along the opposite meridian to avoid a conical tip.
    foot, cap = np.roll(grid[[0, -1]], sides // 2, axis=1)
    profile = np.concatenate((foot[None], limits[:1], grid, limits[1:], cap[None]))
    refined = refine(profile, steps)[1:]
    xyz = np.concatenate((refined.reshape(-1, 3), points[-2:]))
    centre = points[-2:].mean(axis=0)
    x, y, z = xyz.T
    line = np.sin(32 * x + 19 * y - 56 * z)
    grain = np.sin(103 * x - 64 * y + 41 * z) * np.sin(61 * y - 75 * z)
    weather = .007 * line + .006 * grain - .009 * np.exp(-np.square(8. * line))
    return xyz + weather[:, None] * (xyz - centre)


def topology(count, sides):
    """Wound quads on the sides and independent closed fans at both poles."""
    rows = dimensions(count, sides)
    rings = np.arange(rows * sides).reshape(rows, sides)
    nxt = np.roll(rings, -1, axis=1)
    quads = np.stack((rings[:-1], nxt[:-1], nxt[1:], rings[1:]), axis=-1).reshape(-1, 4)
    bottom = np.column_stack((np.full(sides, count - 2), nxt[0], rings[0]))
    top = np.column_stack((np.full(sides, count - 1), rings[-1], nxt[-1]))
    return quads.tolist() + bottom.tolist() + top.tolist()
