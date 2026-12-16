"""A compressed-perspective wetland visible from the opening desk, built in world space."""

import math
import random

import numpy as np
from surface_image import chart, glaze
from wanqing_lacquer import centre_grid, field, smooth
from workshop import Blocks, ellipsoid, empty, material, mesh

WATER = -.436
WALL = 19.42
SKY = 42.
LANTERNS = (-19.3, -14.05, -9.21, -5.22, -1.34, 3.66, 8.48, 14.6)


def sky_colours(width=2048, height=768):
    """New evening sky. The thin amber bands recede behind a lower, colder front."""
    rng = np.random.default_rng(16539)
    u, v = centre_grid(width, height)
    bend = v - .012 * np.sin(28 * u) + .023 * field(rng, u, v, 13, 9) + .006 * field(rng, u, v, 58, 52)
    cloud = sum(blur * field(rng, u, bend, columns, rows) for blur, columns, rows in (
        (.49, 9, 14), (.336, 18, 23), (.19, 43, 49), (.109, 92, 114), (.064, 164, 235), (.034, 470, 398)
    ))
    haze = 1 - smooth((v - .17) * 1.91)
    glow = np.exp(-((u - .466) / .126) ** 2 - ((bend - .31) / .064) ** 2)
    thin = field(rng, u, bend, 71, 112) + field(rng, u, bend, 162, 189) * .61
    band = smooth(.28 + 1.06 * thin - .73 * cloud)
    base = np.array((.059, .107, .181)) + haze[:, :, None] * (.339, .396, .461)
    base = base + (.214 * cloud + .022 * thin)[:, :, None]
    light = glow * (.32 + .68 * band)
    return np.clip(base + light[:, :, None] * (.574, .234, -.061), .025, 1.)


def horizon(parent):
    glaze("Monsoon dusk", sky_colours(), 1., repeat=False, emit=1.13)
    verts, faces, coords = [], [], []
    for j in range(181):
        u = j / 180
        a = (u - .5) * 3.68
        for i, h in enumerate((-6.4, 28.5)):
            verts.append((SKY * math.sin(a), SKY * math.cos(a), h))
            coords.append((u, i))
        if j:
            n = j * 2
            faces.append((n - 2, n, n + 1, n - 1))
    chart(mesh("Storm ceiling", verts, faces, "Monsoon dusk", parent, smooth=True), coords, "Azimuth")
    water = mesh("Wetland", [(-38, 2, WATER), (38, 2, WATER), (38, WALL + .25, WATER), (-38, WALL + .25, WATER)],
                 [(0, 1, 2, 3)], "Pond glass", parent)
    chart(water, ((0, 0), (1, 0), (1, 1), (0, 1)), "Lake")
    empty("PondDatum", (0, (2 + WALL) * .5, WATER - .004), parent)


def skyline(blocks, rng):
    for row, y in enumerate((32., 24.8)):
        x = -23.4
        while x < 19:
            floors = rng.choice((5, 7, 8, 9, 10) if row == 0 else (4, 5, 6, 7, 8))
            n = rng.randint(4, 7)
            w = n * .429
            x += w * .5
            h = floors * .396
            tone = "Distant blue" if row == 0 else rng.choice(("West facade", "East facade"))
            front = y + rng.uniform(-1.24, 1.27)
            blocks.brick((x, front + .83, h / 2), (w, 1.66, h), tone)
            blocks.brick((x, front + .795, h), (w + .146, 1.79, .09), "Parapets")
            roof = rng.choice((.23, .14, -.22))
            blocks.brick((x + roof, front + .59, h + .132), (.732, .61, .236), tone)
            if rng.random() < .5:
                blocks.brick((x + roof, front + .49, h + .35), (.048, .065, .332), "Parapets")
            if row:
                for sign in (-1, 1):
                    blocks.brick((x + sign * (w / 2 - .038), front - .048, h * .49), (.081, .143, h * .994), "Parapets")
            for j in range(2, floors):
                z = (j + .45) * .396
                if row:
                    blocks.brick((x, front - .032, z - .179), (w + .045, .098, .026), "Parapets")
                for i in range(n):
                    light = rng.random()
                    pane = rng.choice(("Apartment gold", "Evening linen", "Television blue")) if light < .211 else "Dark panes"
                    a = x + (i + .5) * .429 - w / 2
                    size = rng.choice((.125, .196, .246))
                    blocks.brick((a, front - .01, z), (size, .023, .161), pane)
                    if light < .211:
                        blocks.brick((a + size * .11, front - .028, z), (.016, .015, .166), tone)
            x += w * .5 + rng.uniform(.066, 1.284)


def crown(blocks, rng, x, y, z, radius):
    """Overlapping gaps and sprays of leaves break the crowns, even in the far silhouette."""
    for i in range(9):
        dx = rng.uniform(-.52, .52)
        cx, cy = x + dx * radius, y + rng.uniform(-.32, .32)
        cz = z + radius * (.3 - .99 * dx ** 2 + rng.uniform(-.277, .217))
        r = radius * rng.uniform(.26, .67)
        name = rng.choice(("Poplar dusk", "Backlit copse", "Canopy"))
        rim = []
        for j in range(17):
            t = j * math.tau / 17
            extent = rng.uniform(.78, 1.13) * r
            xx = cx + extent * math.cos(t)
            zz = cz + extent * math.sin(t)
            rim.append((xx, cy, zz))
        for a, b in zip(rim, rim[1:] + rim[:1], strict=True):
            blocks.card(((cx, cy - .09, cz), a, b), name)
            dx, dy = rng.uniform(.019, .073), rng.uniform(.029, .077)
            xx, yy, zz = a
            blocks.card(((xx - dx, yy, zz), (xx + dx, yy, zz - dy), (xx + .55 * dx, yy, zz + dy)), name)


def banks(blocks, rng, root):
    blocks.brick((0, WALL + 2.65, -.34), (60, 5.34, .626), "Embankment")
    blocks.brick((0, WALL, -.07), (60, .14, .121), "Parapets")
    for j in range(66):
        x = rng.uniform(-25., 19.)
        y = rng.uniform(20.1, 23.4)
        z = rng.uniform(.76, 1.91)
        blocks.brick((x, y, z * .5), (.106, .12, z), "Branches")
        crown(blocks, rng, x, y, z, rng.uniform(.56, .94))
    for j in range(57):
        crown(blocks, rng, .69 * j - 22, rng.uniform(19.98, 20.41), .221, rng.uniform(.29, .69))
    for i, x in enumerate(LANTERNS):
        h = 1.183 + .058 * math.sin(i)
        y = WALL + .36
        blocks.brick((x, y, h / 2), (.043, .054, h), "Branches")
        ellipsoid("Lamp globe", (x, y, h), (.067, .067, .071), "Path lamps", root, 16, 9)
        blocks.brick((x, y, h + .079), (.204, .183, .041), "Branches")
        empty(f"WetlandLight{i}", (x, y, h), root)


def reeds(blocks, rng):
    """A fringe under the window and a few near seed-heads for parallax against the far shore."""
    for centre, y0, elevation in ((-4.17, 5.34, .80), (-2.16, 3.64, .255), (1.83, 4.31, .406), (-.26, 4.72, -.237)):
        for _ in range(156):
            x = centre + rng.uniform(-1.34, 1.34)
            y = y0 + rng.uniform(-.53, .61)
            h = elevation + rng.uniform(-.4, .835) - abs(x - centre) * .36
            bend = rng.uniform(-.323, .172)
            w = rng.uniform(.004, .0141)
            tint = rng.choice(("Backlit copse", "Poplar dusk", "Reed olive"))
            z = WATER
            last = (x - w, y, z), (x + w, y, z)
            for i in range(1, 7):
                f = i / 6
                a, b = x + f * f * bend, z + (h - z) * f
                r = w * (1.02 - .97 * f)
                edge = (a - r, y, b), (a + r, y, b)
                blocks.card((*last, edge[1], edge[0]), tint)
                last = edge
            if rng.random() > .17:
                continue
            for j in range(32):
                f = rng.random()
                ax, az = x + bend * (1 + f * .47), h + .16 * f
                offset = rng.uniform(.011, .045) * (1.35 - f)
                direction = rng.choice((-1, 1))
                blocks.card(((ax, y, az - .019), (ax + direction * offset, y, az + .031),
                             (ax, y, az + .008)), "Reed bloom")


def park():
    parent = empty("WetlandPark")
    material("Pond glass", (.082, .137, .161), .15, .28)
    for name, rgb in (
        ("Distant blue", (.115, .172, .211)), ("West facade", (.069, .112, .153)),
        ("East facade", (.091, .145, .199)), ("Parapets", (.069, .094, .124)),
        ("Dark panes", (.047, .078, .113)), ("Poplar dusk", (.034, .053, .067)),
        ("Branches", (.019, .027, .041)), ("Embankment", (.046, .073, .087)),
        ("Backlit copse", (.026, .047, .058)), ("Canopy", (.054, .085, .091)),
        ("Reed olive", (.037, .046, .035)), ("Reed bloom", (.099, .082, .058)),
    ):
        material(name, rgb, .81, emission=.805)
    material("Path lamps", (1., .313, .087), .34, emission=4.31)
    material("Apartment gold", (1., .53, .209), .62, emission=1.37)
    material("Evening linen", (.918, .726, .559), .73, emission=.95)
    material("Television blue", (.284, .568, .841), .49, emission=.657)
    horizon(parent)
    blocks = Blocks()
    rng = random.Random(18195)
    skyline(blocks, rng)
    banks(blocks, rng, parent)
    reeds(blocks, rng)
    blocks.build(parent)
    return parent
