"""A moonlit path above a gorge. The knoll fits the actual sole heights."""

from math import cos, sin

import bpy
import numpy as np
from cliff_pines import cliff_pine, ledges
from craft import hall, stone_lamp
from garden import blades
from geometry import Model, light, track
from hill_tracks import edges, ramble, spur, wear
from mathutils import Vector
from moon_marks import Z
from mountains import watershed, wooded_peak
from pine_sprig import needles
from stonework import boulder, cliff_path
from summit_range import grass
from summit_spurs import fold, timberline


def notch(x, y, height, tier):
    """Cut a saddle along the eastern sightline. Nearby crags can still
    frame the moon, including during the approach up the other side."""
    u, v, h = fold(x, y, height, tier)
    east = np.clip((u - 19.0) / 24.0, 0.0, 1.0)
    opening = east * np.exp(-(((v - 0.089 * u) / np.maximum(23.0, 0.484 * u)) ** 2))
    horizon = 4.0 + u * (0.087 + 0.059 * tier) + 0.083 * (v - 0.167 * u)
    return u, v, h - opening * np.maximum(0.0, h - horizon)


def landing(m, p, rng):
    # Leave room for the forward toe and for a low camera looking under
    # the rim. Bed lines continue down the whole face of the crag.
    previous = None
    for j in range(97):
        v = j / 96
        d = -7.91 + 17.037 * v
        x0 = p.edge(d, 1) + 0.419
        lip = 6.731 + 0.371 * sin(d * 0.873) + 0.291 * cos(d * 2.13) + 0.113 * sin(d * 5.131)
        row = []
        for i in range(45):
            t = i / 44
            x = x0 + (lip - x0) * t
            margin = max(0.0, min(1.0, (x - 4.871) * 0.873))
            taper = min(1.0, max(0.0, (abs(d) - 2.47) * 0.37))
            crumple = max(margin, taper)
            z = Z + crumple * (
                0.079 * sin(5.1 * x + d * 1.83) - 0.031 * cos(3.81 * d) + rng.uniform(-0.019, 0.019)
            )
            z -= 0.103 * max(0.0, 1.0 - t / 0.157)
            y = d + 0.29 * (v**13 - (1.0 - v) ** 13) * sin(2.93 * x)
            vertex = m.point((x, y, z))
            row.append(vertex)
            m.paint[vertex] = wear(x, y, 0.103 + 0.61 * crumple)
        for k, drop in enumerate((0.127, 0.291, 0.474, 0.747, 1.71, 2.37, 3.561, 6.213, 11.17, 31.0)):
            row.append(m.point((lip + 0.113 * sin(2.13 * d + 0.31 * k) - 0.081 * drop, d, z - drop)))
        if previous:
            m.band("earth", previous[:45], row[:45], smooth=True)
            m.band("moss", previous[44:48], row[44:48], smooth=True)
            m.band("ridge", previous[47:], row[47:])
        previous = row
    for j in range(33):
        d = -7.47 + 0.51 * j
        x = 6.427 + 0.37 * sin(d * 0.873)
        h = rng.uniform(1.371, 6.317)
        boulder(m, "ridge", (x, d, Z - h - 0.181), (1.217, 1.351, h), rng, sides=8)
        if abs(d) > 4 and j % 3:
            boulder(m, "moss", (x - 0.731, d, Z - 0.171), (0.883, 0.621, 0.731), rng, sides=9)
    for s, y in ((-1, -8.09), (1, 9.13)):
        for j in range(9):
            x = 2.91 + j * 0.417
            if x < p.edge(y, 1) + 0.417:
                continue
            boulder(m, "shale", (x, y, Z - 4.41), (0.891, 1.117, 4.691), rng, sides=9)
            if j in (3, 5):
                cliff_pine(m, Vector((x, y, Z - 0.391)), 1, rng.uniform(3.1, 5.9), rng, verge=True)
    stone_lamp(m, 5.143, -1.913, Z - 0.063, 0.817)
    for j in range(533):
        x = rng.uniform(2.681, 6.071)
        d = rng.uniform(-7.7, 8.17)
        if abs(d - 0.58) < 1.823 and x < 4.991:
            continue
        size = 0.333 + 0.67 * min(1.0, abs(x - 3.971)) + 0.13 * sin(d)
        grass(m, x, d, Z - 0.069 if abs(d) > 3.1 else Z - 0.017, size, rng, 13, leaf="reed")
        if j % 13 == 0:
            boulder(m, "moss", (x, d, Z - 0.124), (0.234, 0.343, 0.161), rng, sides=7)
    for i in range(4):
        point = Vector((5.91, 6.117 + i * 0.531, Z - 0.673))
        cliff_pine(m, point, 1, 1.17 + i * 0.473, rng, verge=True)


def trail(p, rng):
    m = Model("Pass | approach and fitted treads")
    for a, b in ((-51, -31), (-18, 36), (49, 72)):
        ramble(m, p, a, b, 0.817)
    for a, b in ((-31, -18), (36, 49)):
        track(m, p, a, b, keys=("quartz", "shale", "pale", "shale"), span=0.56, apron=0.673, bed="ridge", rng=rng)
    edges(p, -50.91, -7.91)
    edges(p, -7.91, 9.13, signs=(-1,))
    edges(p, 9.13, 71.87)
    cliff_path(m, p, -51, 72, rng, apron=1.57, depth=57.0)
    m.build()
    m = Model("Pass | knoll")
    landing(m, p, rng)
    m.build()
    m = Model("Pass | shoulder pines")
    for side in (-1, 1):
        for j in range(34):
            d = -49 + j * 3.513 + rng.uniform(-0.41, 0.41)
            if -10 < d < 18 and side > 0 or abs(d + 30) < 3.73 and side > 0:
                continue
            x = p.edge(d, side) + side * rng.uniform(2.381, 3.293)
            z = p.elevation(d)
            boulder(m, rng.choice(("rock", "moss")), (x, d, z - 1.317), (1.973, 2.413, 1.439), rng, sides=7)
            h = rng.uniform(3.14, 7.11)
            cliff_pine(m, Vector((x, d, z - 0.34)), side, h, rng, verge=True)
            for k in range(12):
                y = d + k * 0.19
                at = p.edge(y, side) + side * rng.uniform(0.41, 1.431)
                blades(m, (at, y, p.elevation(y) - 0.177), rng.uniform(0.467, 1.19), rng, stems=9)
    for side, d in (
        (-1, -44.0),
        (1, -36.0),
        (-1, -26.0),
        (1, -22.7),
        (-1, -12.1),
        (1, 23.0),
        (-1, 31.0),
        (1, 37.0),
        (-1, 41.0),
        (-1, 48.0),
        (1, 53.0),
        (1, 58.0),
        (-1, 63.0),
        (1, 68.0),
    ):
        x = p.edge(d, side) + side * 0.531
        stone_lamp(m, x, d, p.elevation(d) - 0.067, 0.814)
    m.build()
    return needles(p, rng)


def heights(rng):
    land = watershed(
        rng, base=-26.1, radii=(83.0, 163.0, 237.0), heights=(67.0, 97.0, 179.0), terrain="forest", sculpt=notch
    )
    timberline(land)
    m = Model("Gorge | ledges below the col")
    for j in range(29):
        x = (1 if j % 2 else -1) * rng.uniform(21.0, 61.0)
        d = -59.0 + j * 4.971 + rng.uniform(-3.0, 3.0)
        if x > 0 and abs(d - 2.0) < 14.0:
            continue
        h = rng.uniform(9.0, 51.0)
        if j % 3 == 2:
            ledges(m, x, d, h, 7.13, 7.37, rng)
        else:
            wooded_peak(
                m, (x, d, h), (rng.uniform(4.0, 8.0), 8.61, h + 41.0), rng.uniform(3.0, 7.0), rng, 9, resolution=37
            )
    # Distant warm windows gradually appear across the return path.
    for i, (x, d, z) in enumerate(
        (
            (24.0, -31.0, 14.33),
            (29.71, 17.0, 12.74),
            (21.37, 48.271, 18.71),
            (21.37, 61.11, 21.73),
            (-17.771, 56.413, 15.183),
            (-24.37, 27.11, 23.13),
        )
    ):
        spur(m, (x, d, z), 6.17, rng, top="shale")
        hall(m, (x, d, z), 7.71, 4.17, 3.614, roof_key="celadon" if i % 2 else "tile", lit=True, aged=True)
        for side in (-1, 1):
            stone_lamp(m, x + side * 3.31, d - 3.19, z, 0.87)
    m.build()


def ridge(p, rng):
    bpy.context.scene["mist_bank"] = [27.783, 53.613, 7.31, 0.0131]
    heights(rng)
    sprig = trail(p, rng)
    # Bounce from the pale landing under the two faces. These are fill
    # lights only, the directional shadow still follows the moon itself.
    light("Moon | face return", (2.517, 0.593, Z + 2.817), 2.37, color=(0.637, 0.781, 1.0), landmark=True)
    light("Moon | lichen", (5.179, 0.97, Z + 0.617), 0.831, color=(0.379, 0.553, 0.763), landmark=True)
    light("Moon | face in air", (19.491, 0.517, Z + 8.437), 7.31, color=(0.417, 0.793, 1.0), landmark=True)
    light("Needles | rim", sprig + Vector((-0.57, -0.137, 0.747)), 0.79, color=(0.391, 0.637, 0.773))
    return sprig
