"""Texture coordinates for the closed courses of the sash, collar and travelling sleeves."""

import numpy as np


def courses(points, corners, columns, repeats, *, loop=False):
    """Run U around the opening and V along the cut in metres.

    Independently measuring both axes on every strip reverses some UV
    triangles at tight folds. Give each ring a shared longitudinal distance
    and ease the transverse spacing towards the mean across the pattern.
    A turned sash also closes along V, and gets one extra row at that seam.
    """
    if (not isinstance(columns, int) or columns < 3 or len(points) < 2 * columns or len(points) % columns
            or not isinstance(repeats, int) or repeats < 1 or points.shape[1:] != (3,)
            or not np.isfinite(points).all() or corners.ndim != 1 or corners.size % 4 or corners.dtype.kind not in "iu"
            or not corners.size or corners.min() < 0 or corners.max() >= len(points)):
        raise ValueError("Invalid woven panel")
    grid = points.reshape(-1, columns, 3)
    spacing = np.linalg.norm(np.roll(grid, -1, axis=1) - grid, axis=2)
    if loop:
        grid = np.concatenate((grid, grid[:1]))
        spacing = np.vstack((spacing, spacing[:1]))
    step = np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(axis=1)
    if spacing.min() <= 0 or step.min() <= 0:
        raise ValueError("Collapsed course in the cloth")

    arc = np.pad(spacing.cumsum(axis=1), ((0, 0), (1, 0)))
    arc /= arc[:, -1:]
    mean = arc[:-1].mean(axis=0) if loop else arc.mean(axis=0)
    u = repeats * (.65 * arc + .35 * mean)
    v = np.r_[0., step.cumsum()]

    row, col = np.divmod(corners.reshape(-1, 4), columns)
    for index, period in ((row, len(points) // columns if loop else None), (col, columns)):
        if period is not None:
            seam = (index.min(axis=1) == 0) & (index.max(axis=1) == period - 1)
            index[seam[:, None] & (index == 0)] = period
        if not np.all(np.ptp(index, axis=1) == 1):
            raise ValueError("Non-adjacent yarns in a panel")
    return np.column_stack((u[row, col].ravel(), v[row.ravel()]))


def check_winding(triangles, name):
    """A whole cut may be mirrored. An individual triangle may not turn inside out."""
    if triangles.ndim != 3 or triangles.shape[1:] != (3, 2) or not len(triangles) or not np.isfinite(triangles).all():
        raise ValueError(f"No finite UV triangles on {name}")
    a, b, c = triangles.astype(np.float64).transpose(1, 0, 2)
    u, v = (b - a).T
    s, t = (c - a).T
    cross = u * t - v * s
    if not (np.all(cross > 0.) or np.all(cross < 0.)):
        raise ValueError(f"Folded or collapsed UVs on {name}")
