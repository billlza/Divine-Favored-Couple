"""Small bunches of greens. Moist leaf blades cup towards their central ribs."""

import math

import numpy as np
from surface_image import glaze
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_platter import LEVEL, skin
from wanqing_pottery import base
from workshop import tube

HERB = "Leaf blade"
SIZE = 512


def finish():
    u, v = centre_grid(SIZE, SIZE)
    rng = np.random.default_rng(339)
    spots = field(rng, u, v, 11, 17)
    fibre = field(rng, u, v, 176, 184)
    span = abs(np.sin(math.tau * v))
    axis = np.exp(-((span / .088) ** 2))
    side = np.sin((u - .151 * span - .084 * span ** 2) * 7 * math.pi + .85 * spots + .13 * fibre)
    vein = np.exp(-((side / .19) ** 2)) * smooth((.95 - span) * 4)
    pigment = np.array((.153, .319, .059)) + (.067 * fibre + .103 * spots)[..., None]
    pigment += smooth(1. - u)[..., None] * (.154, .109, .056)
    pigment += (axis + .45 * vein)[..., None] * (.18, .18, .069)
    return glaze(HERB, np.clip(pigment, 0, 1), .313 + .072 * fibre + .027 * spots,
                 height=.18 * spots + .46 * axis + .33 * vein + .135 * fibre, repeat=False)


def sprig(plate, angle, rng, flare):
    """Lay the stem in the jus, lifting just the two wavy edges away from the porcelain."""
    t = np.linspace(0, 1, 18)[:, None]
    phi = math.tau * np.arange(16) / 16
    radial = rng.uniform(.048, .051) + rng.uniform(.018, .024) * t
    breadth = .00037 + .006 * np.sin(math.pi * t) ** .62 * (.68 + .36 * t)
    wave = np.sin(31 * t + angle) + .47 * np.cos(54 * t)
    side = np.sin(phi) * breadth * (1. + .113 * wave)
    arc = angle + flare * (.52 + t) + .047 * np.sin(t * math.pi)
    x = radial * np.cos(arc) - side * np.sin(arc)
    y = radial * np.sin(arc) + side * np.cos(arc)
    cup = (.00151 + .00061 * wave) * np.sin(phi) ** 2 * np.sin(math.pi * t) ** 1.68
    reach = .0043 * t ** 4 * rng.uniform(.15, 1.) + .00061 * (1 + np.sin(15 * t)) * t
    z = np.maximum(base(x, y) + .00059, LEVEL + .00026) + reach + cup
    z -= np.cos(phi) * (.00029 + .000165 * np.cos(phi) ** 6)
    skin("Fresh leaves", np.stack((x, y, z), axis=2), HERB, plate, (t[:, 0], np.linspace(0, 1, 17)))
    mid = np.column_stack((x[:, 8], y[:, 8], z[:, 8]))
    tube("Leaf rib", mid, np.linspace(.00064, .00011, len(mid)).tolist(), "Tender stem", plate, 6, guide=(0, 0, 1))


def serve(plate, angles, seed):
    rng = np.random.default_rng(seed)
    for angle in angles:
        for offset in (-.148, -.045, .091, .169):
            sprig(plate, angle, rng, offset)
