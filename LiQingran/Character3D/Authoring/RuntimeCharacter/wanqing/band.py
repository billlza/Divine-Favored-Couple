"""Repartition the closed waistband. Distances are in the dressed H pattern, in metres."""

import numpy as np

from .loom import smooth

# The uncut tube in garments.band has eight exterior courses, three
# around each rolled edge and eight on the inside. Keep both rolls and
# both ends of the lining. Reuse its third and sixth rows at the front.
ROWS = 22
LINING_RELEASE = (13, 16)
FOLD = slice(1, 5)


def courses(angles):
    """Trade two courses of the concealed lining for the lip of the diagonal overlap."""
    if angles.ndim != 1 or not len(angles) or not np.isfinite(angles).all():
        raise ValueError("Invalid sash bearings")
    area = smooth(.048, .198, angles) * smooth(.742, .532, angles)
    slope = np.clip((angles - .184) / .359, 0., 1.)
    # Drift from the middle of the folded end up to the turned edge.
    lip = 2.29 - 1.82 * slope
    return_fold = lip + .286
    bias = np.stack((np.minimum(.94, .66 * lip), lip, return_fold, 2.784 - .19 * slope))
    straight = np.array([.64, 1., 1.58, 2.14])[:, None]
    row = straight + area * (bias - straight)
    fixed = np.delete(np.arange(ROWS, dtype=float), (1, 2, *LINING_RELEASE))
    side = np.broadcast_to(fixed[:, None], (len(fixed), len(angles)))
    paths = np.vstack((side[:1], row, side[1:]))
    if np.any(np.diff(paths, axis=0) <= 0.):
        raise ValueError("Crossed courses in the diagonal fold")
    return paths, area


def turn(points, weights, columns):
    """Fold both the surface and its skin weights along the same bias."""
    if (not isinstance(columns, int) or columns < 4 or points.shape != (ROWS * columns, 3)
            or weights.ndim != 2 or len(weights) != len(points) or not weights.shape[1]
            or not np.isfinite(points).all() or not np.all(weights >= 0.) or not np.allclose(weights.sum(axis=1), 1.)):
        raise ValueError("Incomplete sash")
    outer = points.reshape(-1, columns, 3)
    row, amount = courses(np.arctan2(outer[1, :, 0], -outer[1, :, 1]))
    # Exact samples use their own point, including the last turn of
    # the rim. No extrapolation across the closing edge.
    index = row.astype(int)
    following = np.ceil(row).astype(int)
    fraction = (row - index)[..., None]
    across = np.arange(columns)

    def sample(data):
        grid = data.reshape(len(row), columns, -1)
        low = grid[index, across]
        return (1. - fraction) * low + fraction * grid[following, across]

    folded = sample(points)
    if np.any(np.diff(folded[:10, :, 2], axis=0) > -.001):
        raise ValueError("Pinched waistband")
    xy = folded[FOLD, :, :2]
    span = np.linalg.norm(xy, axis=-1)
    if np.min(span) < .035:
        raise ValueError("Collapsed waistband")
    relief = np.array([.00079, .0014, .00461, .00034])[:, None]
    xy *= 1. + (amount * relief / span)[..., None]
    return folded.reshape(-1, 3), sample(weights).reshape(weights.shape)


def pressed_edges(points, columns, edges):
    """Split the normal at the lips of the return, never down a warp thread.

    Use the midpoint of each edge of the rolled top to locate its turn.
    The result is independent of which end Blender lists first.
    """
    if (not isinstance(columns, int) or columns < 4 or points.shape != (ROWS * columns, 3) or not np.isfinite(points).all()
            or edges.ndim != 2 or edges.shape[1] != 2 or not len(edges) or not np.issubdtype(edges.dtype, np.integer)
            or edges.min() < 0 or edges.max() >= len(points) or np.any(edges[:, 0] == edges[:, 1])):
        raise ValueError("Invalid waistband edges")
    rows, yarn = np.divmod(edges, columns)
    around = (rows[:, 0] == rows[:, 1]) & (rows[:, 0] >= 2) & (rows[:, 0] <= 5)
    x, y = points[yarn, :2].mean(axis=1).T
    bearing = np.arctan2(x, -y)
    return around & (bearing > .084) & (bearing < .567)
