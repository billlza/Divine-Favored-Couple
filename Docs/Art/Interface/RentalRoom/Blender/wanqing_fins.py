"""The fins of the braised fish. Work in local millimetres until placing the closed shells."""

import numpy as np
import wanqing_braise as braise
from wanqing_pottery import base
from workshop import mesh


def envelope(plate, name, grid):
    """Keep both sides, including a strip of finite thickness around the fork and each ray."""
    rows, cols = grid.shape[1:3]
    top = np.arange(rows * cols).reshape(rows, cols)
    lower = top.size
    surface = np.stack((top[:-1, :-1], top[1:, :-1], top[1:, 1:], top[:-1, 1:]), axis=2).reshape(-1, 4)
    rim = np.r_[top[:-1, 0], top[-1, :-1], top[:0:-1, -1], top[0, :0:-1]]
    end = np.roll(rim, -1)
    side = np.stack((end, rim, rim + lower, end + lower), axis=1)
    faces = np.vstack((surface, surface[:, ::-1] + lower, side))
    vertices = grid.reshape(-1, 3) * .001
    obj = mesh(name, vertices, faces, "Fin", plate, smooth=True)

    # Rays use the same lines on both sides. Unwrap the thin edge separately
    # in the atlas padding to keep the tangent frame defined there.
    chart = np.stack(np.meshgrid(np.linspace(.03, .97, rows), np.linspace(.03, .97, cols), indexing="ij"), axis=2)
    uv = chart.reshape(-1, 2)[faces % lower]
    uv[-len(side):, 2:] += .024 * (uv[-len(side):, 2:] - .5)
    obj.data.uv_layers.new(name="Fin rays").uv.foreach_set("vector", uv.astype(np.float32).ravel())


def fan(plate, name, x, y, z):
    """Add pleats, small notches at the outer margin and relief along the branching rays."""
    # Top faces run from the base to the tip, then across the membrane.
    x, y, z = np.broadcast_arrays(x, y, z)

    # Check both possible triangular splits. A notch can reverse a corner even
    # if the tangent at the root-facing corner of the same quad is well formed.
    def edges(coords):
        row, col = np.diff(coords, axis=0), np.diff(coords, axis=1)
        return np.stack((row[:, :-1], row[:, 1:]))[:, None], np.stack((col[:-1], col[1:]))[None]

    dx, du = edges(x)
    dy, dv = edges(y)
    determinant = dx * dv - dy * du
    if np.all(determinant < 0):
        x, y, z = x[:, ::-1], y[:, ::-1], z[:, ::-1]
    elif not np.all(determinant > 0):
        raise ValueError(f"Folded fan on {name}")
    s = np.linspace(0., 1., x.shape[0])[:, None]
    t = np.linspace(0., 1., x.shape[1])[None, :]
    rib = braise.rays(s, t)
    height = z + .31 * np.sin(23.1 * t + 4.7 * s) * s + (.068 + .156 * s) * rib
    thickness = .53 - .42 * s + .066 * rib
    height = np.maximum(height, base(x * .001, y * .001) * 1000 + thickness + .078)
    grid = np.stack([np.stack((x, y, height + side * thickness), axis=2) for side in (1, -1)])
    envelope(plate, name, grid)


def drape(plate, skin):
    """The near fin turns across the cheek. The other two emerge from below the flank."""
    s = np.linspace(0., 1., 13)[:, None]
    w = np.linspace(-1., 1., 65)[None, :]
    scallops = np.sin(8 * np.pi * w) ** 2
    # Let the near lobe rest along the glaze. The spine carries the
    # notch above it, then rolls away from the plate on the far side.
    fork = 10.2 + 15.66 * abs(w) ** 1.42 - 6.7 * w ** 10 + 2.54 * w
    stretch = s * (1. - .041 * scallops)
    x = -49.5 - stretch * fork
    y = 3. + w * 6.6 + stretch * (18.1 * w - 4.1)
    z = 19.7 + s * (1.25 + 4.35 * w - 2.55 * w ** 2) + .48 * np.sin(8.7 * w)
    z += 1.74 * np.sin(np.pi * s) * np.cos(3.2 * w)
    fan(plate, "Forked tail", x, y, z)
    for side, name in ((1, "Dorsal fin"), (-1, "Pelvic fin")):
        x = -3. + (18.7 + 4.3 * s) * w - 9.8 * s + .24 * side
        y = side * (26.5 - 4.6 * w ** 2 + (16.6 + 4.7 * w - 8.5 * w ** 2 - .78 * scallops) * s)
        z = 18.1 + 1.3 * w + 1.18 * np.sin(6.3 * w) * s
        z += s * (3.54 - 3.13 * w ** 2 if side > 0 else -5.63 + 1.84 * w ** 2)
        fan(plate, name, x, y, z)
    # Sweep the trailing edge along the fin, independent of its width.
    reach = s * (1. - .211 * w ** 2 + .081 * w - .052 * scallops)
    breadth = w * (1.72 + 4.51 * s)
    x = 33.1 - 18.31 * reach + .58 * breadth
    y = -13.76 - 12.84 * reach - .81 * breadth
    z = np.array([[skin(i * .001, j * .001) * 1000 for i, j in zip(u, v, strict=True)]
                  for u, v in zip(x, y, strict=True)])
    fan(plate, "Pectoral fin", x, y, z + .4 * np.sin(2.6 * s) + .13)
