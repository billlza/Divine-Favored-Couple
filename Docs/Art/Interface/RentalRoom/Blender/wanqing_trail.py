"""Saturated clay with rain hollows, in shelter space and metres."""

import numpy as np

LEVEL = -.024
EXTENT = (2.12, 6.54, .18, 5.4)
# The hollows are in the gaps between planted paws. Paired ellipses join at the sill.
BASINS = (
    (3.88, .998, .54, .298, -.18), (3.52, 1.082, .40, .187, .149),
    (4.32, .788, .318, .141, .41), (4.62, 1.36, .285, .133, .75),
    (4.909, 1.701, .346, .238, -.33), (5.61, 1.412, .481, .168, .26),
    (3.064, 1.816, .362, .221, -.217), (3.36, 1.994, .202, .136, .52),
    (4.68, 2.317, .217, .142, .32), (5.104, 2.873, .271, .106, -.689),
    (4.447, 3.492, .533, .246, .347), (5.059, 3.578, .267, .157, .44),
    (3.105, 3.662, .283, .116, .691), (5.912, 3.787, .142, .095, -.07),
)


def hollows(x, y, basins=BASINS):
    d = np.full(np.broadcast(x, y).shape, np.inf)
    for cx, cy, a, b, angle in basins:
        dx, dy = x - cx, y - cy
        u = (np.cos(angle) * dx + np.sin(angle) * dy) / a
        v = (-np.sin(angle) * dx + np.cos(angle) * dy) / b
        d = np.minimum(d, u * u + v * v)
    ragged = .157 * np.cos(27 * x - 12 * y + np.sin(31 * y)) + .135 * np.sin(21 * y + 17 * x)
    ragged += .093 * np.sin(57 * x + 30 * y) * np.cos(74 * y)
    t = np.clip((1.55 - d + ragged) / 1.33, 0., 1.)
    return t * t * (3 - 2 * t)


def sampling():
    # Concentrate the vertices along the shoreline, keeping the original grid in the distance.
    x = np.r_[np.linspace(-4, 2.16, 32, endpoint=False), np.linspace(2.16, 6.40, 151, endpoint=False), np.linspace(6.4, 13.6, 37)]
    y = np.r_[np.linspace(-3, .29, 19, endpoint=False), np.linspace(.29, 4.33, 145, endpoint=False), np.linspace(4.33, 12.84, 48)]
    return x, y, hollows(x[None, :], y[:, None])
