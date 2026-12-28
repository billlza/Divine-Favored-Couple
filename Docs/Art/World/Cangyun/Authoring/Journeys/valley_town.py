"""Three-dimensional valley with a gap in the north ridge. The upper
lookout sees down the road between the last outcrops into a modern town.
"""

from math import sin
from random import Random

import numpy as np
from avenue import office
from geometry import Model
from mountains import watershed
from summit_spurs import fold, pine, timberline

BOTTOM = -19.77


def wind_gap(x, y, z, layer):
    a, b, c = fold(x, y, z, layer)
    if layer >= 2:
        return a, b, c
    mouth = np.exp(-(((x - 0.07 * y - 4.0) / (91.7 if not layer else 73.1)) ** 4))
    cut = np.clip((y - 61.0) / 37.0, 0.0, 1.0) * mouth
    return a, b, c - (np.maximum(c - BOTTOM + 2.0, 0.0) + 0.37) * cut


def overpass(m):
    """A raised road crosses the access lane in front of the lower roofs."""

    def centre(d):
        return 91.1 + 4.71 * sin(d * 0.063) + 1.317 * sin(0.173 * d)

    for i in range(133):
        a = -106.0 + 1.61 * i
        b = a + 1.61
        y = centre(a)
        v = centre(b)
        h = BOTTOM + 5.137 + 0.413 * sin(a * 0.041)
        poly = [(a, y - 3.73, h), (b, v - 3.73, h), (b, v + 3.73, h), (a, y + 3.73, h)]
        m.slab("concrete", poly, h - 1.13, bevel=0.117)
        for s in (-1, 1):
            m.pole("cement", (a, y + s * 3.44, h + 0.29), (b, v + s * 3.44, h + 0.29), 0.237, sides=6)
            if i % 4 == 2:
                m.pole("bronze", (a, y + s * 0.183, h + 0.017), (b, v + s * 0.183, h + 0.017), 0.107, sides=5)
        if i % 11 == 4:
            m.pole("concrete", (a, y, BOTTOM - 0.317), (a, y, h - 0.79), 0.671, sides=9)
            m.pole("iron", (a, y + 3.47, h + 0.319), (a, y + 3.47, h + 5.631), 0.073, sides=6)
            m.box("lamp", (a, y + 3.141, h + 5.613), (0.817, 1.113, 0.217))


def dwellings(m, x, y, w, rng):
    levels = rng.randint(2, 5)
    d = 12.371
    h = levels * 3.17
    wall = rng.choice(("concrete", "cement", "wornWall", "stoneSteps"))
    m.box(wall, (x, y, BOTTOM + h * 0.5 - 0.05), (w, d, h + 0.1))
    for side in (-1, 1):
        for j in range(levels):
            for k in range(5):
                u = x + w * (k - 2) * 0.183
                line = y + side * (d / 2 + 0.03)
                colour = rng.choice(("night", "slateGlass", "night", "blueglass", "amberglass"))
                m.box(colour, (u, line, BOTTOM + 1.71 + j * 3.17), (1.61, 0.171, 1.89))
        layers = []
        for k in range(6):
            t = k / 5
            row = [
                m.point(
                    (
                        x + (w * 0.5 + 0.49) * s,
                        y + side * (d / 2 + 0.613) * t,
                        BOTTOM + h + 3.117 * (1 - t) + 0.77 * t * t,
                    )
                )
                for s in (-1, 1)
            ]
            if k:
                m.band("tile" if side > 0 else "walnut", layers, row)
            layers = row
        gable = x + 0.5 * side * w
        m.face(
            wall,
            m.point((gable, y - 0.5 * side * d, BOTTOM + h)),
            m.point((gable, y + 0.5 * side * d, BOTTOM + h)),
            m.point((gable, y, BOTTOM + h + 3.117)),
        )
        m.box("tile", (x + side * 0.311 * w, y + 0.317 * d, BOTTOM + h + 2.613), (0.91, 0.93, 3.91))


def trees(m, rng):
    # Poplar-lined streets and windswept stands on the slope below the rail.
    for j in range(99):
        x = -93.0 + 1.93 * j
        d = 112.637 + rng.uniform(0.11, 2.79)
        if -5.11 < x < 0.3:
            continue
        pine(m, (x, d, BOTTOM), rng.uniform(3.71, 7.41), rng)
    for j in range(131):
        x = rng.uniform(-53.0, 58.0)
        y = rng.uniform(74.1, 85.31)
        if -5.11 < x < 0.3:
            continue
        pine(m, (x, y, BOTTOM), rng.uniform(9.71, 21.41) * (1.0 - 0.43 * abs(x) / 60.0), rng)


def township():
    rng = Random("Valley beyond the pass")
    ridges = watershed(
        rng,
        centre=(1.0, -7.0),
        base=-24.37,
        radii=(104.7, 171.3, 261.1, 403.0),
        heights=(67.0, 126.0, 151.0, 214.0),
        terrain="gorge",
        columns=423,
        rows=43,
        sculpt=wind_gap,
    )
    timberline(ridges)
    m = Model("Valley | outskirts")
    overpass(m)
    m.box("earth", (0, 0, BOTTOM - 0.307), (303.0, 431.0, 0.613))
    for i in range(4):
        d = 106.31 + 24.17 * i
        for j in range(-4, 5):
            x = 19.61 * j + 6.0
            w = rng.uniform(9.71, 15.73)
            depth = rng.uniform(12.97, 19.31)
            levels = rng.randint(3, 6 + 2 * i)
            if not i and j % 3 == 1:
                continue
            if i == 0 or (i < 3 and rng.random() < 0.4):
                dwellings(m, x, d, w, rng)
            else:
                office(m, x, d, BOTTOM - 0.091, w, depth, levels, rng)
    m.box("asphalt", (0, 118.43, BOTTOM - 0.049), (197.11, 5.91, 0.126))
    m.box("asphalt", (-3.61, 152.21, BOTTOM - 0.057), (3.13, 121.97, 0.147))
    for i in range(47):
        x = -82.71 + i * 3.473
        m.box("wheat", (x, 118.43, BOTTOM + 0.017), (1.541, 0.21, 0.019))
        if i % 2:
            continue
        s = 1 if i % 4 else -1
        m.pole(
            "iron", (x, 118.43 + s * 3.13, BOTTOM), (x, 118.43 + s * 3.13, BOTTOM + 4.63), 0.091, 0.047, sides=6
        )
        m.box("amberglass", (x, 118.43 + s * 3.01, BOTTOM + 4.69), (0.63, 0.811, 0.213))
    m.build()
    m = Model("Valley | stands on the lower slope")
    trees(m, Random("Lower stands"))
    m.build()
