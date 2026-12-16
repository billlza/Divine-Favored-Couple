"""Bare earth beneath the leaky roof. The film of water, its mark and the gravel share one level survey."""

import numpy as np
from wanqing_lacquer import centre_grid, field
from wanqing_trail import hollows

HALF_WIDTH = 2.19
FLOOR = .006
WATER = .003
DROP = (-.546, .786)
# The finite reflecting plane is slightly larger than the four damp hollows.
EXTENT = (-1.08, 1.433, -.122, 1.244)
BASINS = (
    (-.619, .831, .298, .183, -.144), (-.486, .891, .166, .147, .47),
    (-.784, .722, .136, .083, -.68), (-.479, .695, .115, .059, .28),
    (-.214, .31, .289, .123, .086), (.14, .16, .149, .09, -.469),
    (1.025, .277, .279, .177, .223), (.875, .192, .132, .121, .1),
)
FILM = "Roof seep"


def depth(x, y):
    return .014 * hollows(np.asarray(x), np.asarray(y), BASINS)


def survey():
    """Concentrate triangles at the lip where the level water meets the clay."""
    x0, x1, y0, y1 = EXTENT
    x = np.r_[-HALF_WIDTH, np.linspace(x0, x1, 164), HALF_WIDTH]
    y = np.r_[-2.25, np.linspace(y0, y1, 90), 2.25]
    x, y = np.meshgrid(x, y)
    z = FLOOR - depth(x, y)
    if np.any(z[[1, -2], :] < FLOOR) or np.any(z[:, [1, -2]] < FLOOR):
        raise ValueError("The drip pool reaches beyond the cut earth")
    i = np.arange(x.size).reshape(x.shape)[:-1, :-1].ravel()
    stride = x.shape[1]
    cells = i[:, None] + (0, 1, stride + 1, stride)
    return np.column_stack((x.ravel(), y.ravel(), z.ravel())), cells


def silt():
    """Silt gathers in the shallows. The central pool stays calm until a drop hits."""
    rng = np.random.default_rng(793)
    u, v = centre_grid(768, 384)
    x0, x1, y0, y1 = EXTENT
    x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0)
    height = depth(x, y) + WATER - FLOOR
    wet = np.clip(height / .010, 0., 1.)
    grit = .17 * field(rng, u, v, 386, 209) + .18 * field(rng, u, v, 111, 51)
    sediment = np.array((.315, .245, .169)) * (1. + grit[:, :, None])
    centre = np.array((.166, .212, .226)) * (1. + .41 * grit[:, :, None])
    edge = np.exp(-np.square((height - .00073) / .00108))
    pigment = sediment + (centre - sediment) * wet[:, :, None] + edge[:, :, None] * (.054, .079, .093)
    relief = .65 * edge + grit * (1. - .87 * wet)
    roughness = .33 + .084 * grit - .195 * wet
    return pigment, roughness, relief


def ground(root):
    from surface_image import chart, glaze
    from workshop import GRAIN_UV, MAT, empty, mesh

    vertices, faces = survey()
    soil = mesh("Damp earth", vertices, faces, "Rain soil", root, smooth=True)
    chart(soil, vertices[:, :2] / MAT["Rain soil"]["uv_meters"] + (.11, .23), name=GRAIN_UV)
    x0, x1, y0, y1 = EXTENT
    pigment, roughness, relief = silt()
    glaze(FILM, pigment, roughness, height=relief, repeat=False)
    corners = [(x0, y0, WATER), (x1, y0, WATER), (x1, y1, WATER), (x0, y1, WATER)]
    film = mesh("DripPool", corners, [(0, 1, 2, 3)], FILM, root)
    chart(film, [(0, 0), (1, 0), (1, 1), (0, 1)], name="Shore")
    empty("RainStrike", (*DROP, WATER), film)
