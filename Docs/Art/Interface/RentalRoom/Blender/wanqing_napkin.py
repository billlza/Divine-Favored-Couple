"""A single square of linen, folded in half twice. Both plies use the unfolded yarn coordinates."""

import math

import numpy as np
from wanqing_hemp import Hemp, swatch
from wanqing_lacquer import centre_grid, smooth

CLOTH = Hemp(1024, (214, 212), (.621, .537, .396), 42811, 0.)
MARGIN = .009


def linen():
    u, v = centre_grid(CLOTH.size, CLOTH.size)
    colour, height, roughness = swatch(CLOTH, u.astype(np.float32), v.astype(np.float32))
    a, b = np.minimum(u, 1 - u), np.minimum(v, 1 - v)
    edge = np.minimum(a, b)
    hem = smooth((.026 - edge) / .006)
    border = smooth((.056 - edge) / .004) * smooth((edge - .031) / .004)
    # Narrow blue picks and a row of small diamonds set in undyed flax.
    diamond = abs(((np.maximum(a, b) * 41) % 1) - .5) + abs((edge - .045) * 36)
    mark = smooth((.376 - diamond) * 9)
    fine = np.exp(-((edge - .063) / .0021) ** 2) + np.exp(-((edge - .021) / .0024) ** 2)
    dye = np.clip(border * (1 - .87 * mark) + .9 * fine, 0, 1)
    colour *= 1 - dye[..., None] * (.902, .672, .421)
    height += .15 * hem + .17 * border * mark - .23 * fine
    return np.clip(1.055 * colour ** (1 / 2.4) - .055, 0, 1), height, roughness


def crease(radius):
    """Place extra loops at the two stitched edges and the round back of the fold."""
    run = .15 - math.pi * radius / 2
    straight = np.r_[0, .0013, .0031, .005, .0075, np.linspace(.0095, run, 31)]
    angle = np.r_[np.zeros(len(straight)), np.arange(1, 10) * math.pi / 10, np.full(len(straight), math.pi)]
    along = np.r_[straight, np.full(9, run), straight[::-1]]
    s = np.r_[straight, run + angle[len(straight):-len(straight)] * radius, .3 - straight[::-1]]
    return s / .3, along - run / 2, angle


def fold():
    """Bend the second turn about an axis outside both layers of the first one."""
    first, second = .00104, .00219
    u, left, a = (column[None, :] for column in crease(first))
    v, bottom, b = (row[:, None] for row in crease(second))
    uv = np.stack(np.broadcast_arrays(u, v), axis=-1)
    hem = smooth(1. - np.minimum(uv, 1 - uv).min(axis=-1) / .021)
    sheets = []
    for side in (1, -1):
        r = first - side * (.000637 + .000178 * hem)
        x = left + r * np.sin(a)
        z = -r * np.cos(a)
        y = bottom + (second - z) * np.sin(b)
        z = first + second - (second - z) * np.cos(b)
        # Keep a soft, irregular corner. Only the upper layers lift away from the board.
        x += .0031 * u + .0053 * (1 - v) + .00124 * np.sin(61 * y + 3.5 * u)
        y += .0044 * v - .012 * u * v ** 4 + .00166 * np.sin(89 * x + 2.5 * v)
        lift = smooth(z / .0077)
        z += lift * (.00164 + .00082 * np.cos(157 * x + 47 * y) + .00091 * np.sin(123 * y + 14 * x))
        z += .009 * np.exp(-((x + .077) ** 2 + (y + .076) ** 2) / .00054) * lift * lift
        sheets.append(np.stack((x, y, z), axis=-1))
    vertices = np.asarray(sheets).reshape(-1, 3)
    vertices[:, 2] += .000135 - vertices[:, 2].min()
    return vertices, uv


def lay(meal):
    from surface_image import glaze
    from workshop import mesh

    colour, relief, roughness = linen()
    material = glaze("Drawn linen", colour, roughness, height=relief, repeat=False)
    vertices, uv = fold()
    rows, columns, _ = uv.shape
    count = rows * columns
    index = np.arange(count).reshape(rows, columns)
    front = np.stack((index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]), axis=2).reshape(-1, 4)
    outline = np.r_[index[0, :-1], index[:-1, -1], index[-1, :0:-1], index[:0:-1, 0]]
    after = np.roll(outline, -1)
    hem = np.column_stack([outline, outline + count, after + count, after])
    panels = np.vstack([front, count + front[:, ::-1], hem])
    obj = mesh("Square napkin", vertices, panels.tolist(), material, meal, (.395, -.193, 0), smooth=True)
    obj.rotation_euler.z = -.133
    faces = MARGIN + (1 - 2 * MARGIN) * uv.reshape(-1, 2)
    loops = faces[panels % count]
    # Turn the weave over the cut edge. Use the chart's margin for the thickness.
    delta = faces[after] - faces[outline]
    across = delta[:, ::-1] * (1., -1.) / np.linalg.norm(delta, axis=1)[:, None]
    loops[-len(hem):, 1:3] += .004 * across[:, None, :]
    chart = obj.data.uv_layers.new(name="Flax")
    chart.uv.foreach_set("vector", loops.astype(np.float32).ravel())
    return obj
