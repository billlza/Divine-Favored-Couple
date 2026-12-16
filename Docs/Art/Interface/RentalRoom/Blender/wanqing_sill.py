"""Small household textiles and a living pothos on the low left corner of the desk."""

import math
import random

import numpy as np
from mathutils import Vector
from surface_image import chart, glaze
from wanqing_lacquer import centre_grid, field
from wanqing_lamp import spun
from wanqing_room import LEVEL
from workshop import ellipsoid, empty, lathe, material, mesh, tube

POT = (-1.209, .13)


def leaves():
    rng = np.random.default_rng(39867)
    u, v = centre_grid(512, 512)
    x = u * 2 - 1
    slope = v - .29 * np.abs(x) + .045 * x * x
    vein = np.exp(-(np.sin(6 * math.pi * slope) / .132) ** 2) * (1 - np.abs(x))
    spine = np.exp(-(x / .024) ** 2)
    fibres = .076 * np.cos(101 * math.pi * slope + 1.6 * np.cos(14 * u))
    noise = .62 * field(rng, u, v, 6, 4) + .38 * field(rng, u, v, 38, 28)
    dust = field(rng, u, v, 169, 173)
    colour = np.array((.257, .346, .134)) * (.85 + .46 * noise + .069 * dust + fibres)[:, :, None]
    colour += (.35 * spine + .26 * vein + .078 * np.abs(x) + .32 * np.maximum(0, noise + .079))[:, :, None] * (.84, .71, .48)
    glaze("Pothos", colour, .329 + .061 * noise, height=.21 * vein + .73 * spine + .124 * dust + .27 * noise, repeat=False)


def foliage(root, rng, stems):
    verts, coords, faces = [], [], []
    for origin, direction, length in stems:
        # The petiole and midrib form the fold of the two halves of each heart-shaped leaf.
        w = length * rng.uniform(.292, .416)
        arc = rng.uniform(-.15, .19)
        normal = Vector((.51, -.81, rng.uniform(.1, .72)))
        axis = direction.normalized()
        across = normal.cross(axis).normalized()
        toward = axis.cross(across)
        for j in range(15):
            v = j / 14
            breadth = .007 + math.sin(math.pi * v ** .702) ** .738 * (1.08 - .225 * v)
            for i in range(13):
                u = i / 12
                x = 2 * u - 1
                drop = v - .269 * x ** 2 * math.sin(math.pi * v) ** .73 * (1 - v) ** 3
                depth = .051 * math.sin(math.pi * v) - .199 * (x * breadth) ** 2 + arc * v * v
                point = origin + w * (x * breadth + .083 * math.sin(math.tau * v)) * across
                point += length * (drop * axis + depth * toward)
                coords.append((u, v))
                k = len(verts)
                verts.append(tuple(point))
                if i and j:
                    faces.append((k - 14, k - 1, k, k - 13))
    obj = mesh("Heart leaves", verts, faces, "Pothos", root, smooth=True)
    chart(obj, coords, "Midrib")
    obj.modifiers.new("Thin blades", "SOLIDIFY").thickness = .00032


def plant():
    rng = random.Random(2113)
    leaves()
    material("Vine", (.078, .091, .028), .633)
    material("Humus", (.027, .016, .009), .93)
    root = empty("PothosPot", (*POT, LEVEL))
    lathe("Drip saucer", (0, 0, 0), [(.0001, .001), (.057, 0), (.072, .008), (.073, .014),
                                     (.07, .016), (.065, .013), (.057, .006), (.0001, .006)], "Leather brown", root, 64)
    spun("Vine planter", (0, 0, .006), [(.043, 0), (.047, .003), (.062, .112), (.066, .117), (.065, .121),
                                        (.061, .122), (.059, .108)], "Old ivory", root, count=64)
    lathe("Rim band", (0, 0, .006), [(.061, .104), (.063, .105), (.063, .108), (.061, .109)], "Blue enamel", root)
    ellipsoid("Dark soil", (0, 0, .105), (.06, .06, .013), "Humus", root, 42, 12)
    # The upright vine runs up a coir support. A few loose ties follow its actual nodes.
    tube("Coir pole", [(-.023, .013, .108), (-.023, .102, .615)], .0094, "Leather brown", root, 16)
    for i in range(12):
        angle = i * math.tau / 12
        r = rng.uniform(.021, .043)
        ellipsoid("Bark chip", (r * math.cos(angle), r * math.sin(angle), .115), (.009, .006, .003), "Leather brown", root, 10, 5)
    sprigs = []
    for k, nodes in enumerate((20, 15, 12)):
        chain = []
        for j in range(nodes):
            t = j / (nodes - 1)
            if k == 0:
                base = Vector((-.013 + .029 * math.sin(11 * t), .099 * t, .11 + t * .569))
            elif k == 1:
                base = Vector((.051 * t, .024 * math.sin(9 * t), .11 + t * .355))
            else:
                base = Vector((.028 * math.sin(t * 5), -.258 * t, .114 + .141 * math.sin(t * math.pi) - .251 * t * t))
            chain.append(base)
            if k == 0 and j in (4, 10, 16):
                pole = Vector((-.023, .013 + .089 * (base.z - .108) / .507, base.z))
                length = max(.017, abs(pole.x - base.x) / 2 + .011)
                tie = []
                for i in range(25):
                    a = math.tau * i / 24
                    tie.append((pole + base) * .5 + Vector((length * math.cos(a), .018 * math.sin(a), 0)))
                tube("Coir tie", tie, .00133, "Flax seam", root, 6, guide=(0, 0, 1))
            if not j:
                continue
            angle = 2.4 * j + k
            side = Vector((math.cos(angle), .72 * math.sin(angle), .326))
            origin = base + side * rng.uniform(.034, .077)
            tube("Petiole", [base, (base + origin) * .5 + Vector((0, 0, .008)), origin],
                 [.00175, .00138, .00112], "Vine", root, 6, guide=(0, 0, 1))
            direction = side + Vector((.103, -.061, rng.uniform(-1.98, -.795)))
            sprigs.append((origin, direction, rng.uniform(.063, .109)))
        tube("Climbing stem", chain, [.0043 - j * .00255 / (nodes - 1) for j in range(nodes)],
             "Vine", root, 10, guide=(1, 0, 0))
    foliage(root, rng, sprigs)


def runner(stand, level):
    """A worn linen square, with real holes in the scalloped crochet trim."""
    u, v = centre_grid(512, 512)
    thread = np.sin(262 * math.pi * u) * np.cos(242 * math.pi * v)
    grain = field(np.random.default_rng(1921), u, v, 23, 27)
    colour = np.array((.672, .568, .408)) * (1 + .083 * thread + .145 * grain)[:, :, None]
    glaze("Crochet", colour, .81, height=.251 * thread + .27 * grain)

    def drape(x, along):
        edge = math.sin(26 * x + 1.73)
        length = max(0., -along - .262)
        arc = .018 * math.pi / 2
        t = min(1., length / arc)
        fold = t * (.0025 * math.sin(93 * x) + .00136 * edge)
        y = along + length - .018 * math.sin(math.pi / 2 * t) + fold
        z = level + .00145 + .0011 * (1.12 + math.cos(121 * x)) * math.exp(-((along + .25) / .03) ** 2)
        z -= .018 * (1 - math.cos(math.pi / 2 * t)) + max(0, length - arc)
        return x, y, z

    verts, faces, uv = [], [], []
    for j in range(41):
        y = -.254 + .458 * j / 40
        for i in range(121):
            x = -.335 + .67 * i / 120
            k = len(verts)
            verts.append(drape(x, y))
            uv.append((x / .161, y / .152))
            if i and j:
                faces.append((k - 122, k - 121, k, k - 1))
    base = chart(mesh("Crocheted runner", verts, faces, "Crochet", stand, smooth=True), uv)
    base.modifiers.new("Hem thickness", "SOLIDIFY").thickness = .00132
    verts, faces, uv = [], [], []
    for j in range(41):
        for i in range(241):
            x = -.335 + .67 * i / 240
            scallop = .5 + .5 * math.cos(20 * math.tau * x / .67)
            length = .032 + .012 * scallop + .043 * math.exp(-((x + .269) / .041) ** 2)
            f = j / 40
            p = drape(x, -.254 - f * length)
            k = len(verts)
            verts.append(p)
            uv.append((x / .161, p[2] / .152))
            if not i or not j:
                continue
            holes = abs(i % 6 - 3) + .575 * abs(j % 10 - 5) < 2.6
            if holes and 2 < j < 39:
                continue
            faces.append((k - 242, k - 1, k, k - 241))
    hem = chart(mesh("Eyelet lace", verts, faces, "Crochet", stand, smooth=True), uv)
    hem.modifiers.new("Cotton threads", "SOLIDIFY").thickness = .00079
