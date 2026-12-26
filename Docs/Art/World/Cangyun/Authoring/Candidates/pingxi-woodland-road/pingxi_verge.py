"""The understory of the elm wood and the damp strip below the cottage eaves."""

import math
import random
from collections import defaultdict

import numpy as np
from build_valley import prism
from landscape import ground_at, mesh_object, stone_fragments
from mathutils import Vector
from pingxi_foliage import clearance, standing
from pingxi_layout import OLD_TREES, STATIONS, road
from pingxi_pools import POOLS


def shingle(collection, floor, m):
    """Build loose fans of gravel where runoff meets the edge of the walking strip."""
    rng = random.Random(206383)
    sites, cells = [], defaultdict(list)
    # Even the widest chip fits in a disc of radius 1.28 times its size.
    # One cell spans two such discs, so only eight neighbours are relevant.
    step = .165
    for _ in range(102):
        y = rng.uniform(-7.2, 10.9) if rng.random() < .8 else rng.uniform(11., 29.)
        side = rng.choice((-1, 1))
        offset = rng.uniform(.098, .382)
        for _ in range(rng.randint(6, 22)):
            v = y + rng.gauss(0., .29)
            edge = road(v)[int(side > 0)]
            size = .011 + .049 * rng.random() ** 2
            radius = size * 1.28
            margin = offset + rng.gauss(0., .109)
            if not .024 + 1.03 * radius < margin < .465:
                continue
            u = edge + side * margin
            if clearance(u, v) < radius:
                continue
            if any(math.hypot((u - p.x) / (p.width + radius), (v - p.y) / (p.length + radius)) < 1.56 for p in POOLS):
                continue
            i, j = math.floor(u / step), math.floor(v / step)
            nearby = (item for a in range(i - 1, i + 2) for b in range(j - 1, j + 2) for item in cells.get((a, b), ()))
            if any(math.hypot(u - a, v - b) < radius + r for a, b, r in nearby):
                continue
            cells[i, j].append((u, v, radius))
            z = ground_at(floor, u, v) - rng.uniform(.325, .485) * size
            sites.append((u, v, z, size))
    obj = stone_fragments("Gravel banks above the ruts", sites, collection, [m["stone"], m["tile"]], rng)
    obj["gravel_count"] = len(sites)


def tufts(collection, ground, m):
    rng = random.Random(191144)
    turf, herbs, gravel = [], [], []

    def patch(x, y, radius, count, height):
        for _ in range(count):
            angle = rng.uniform(0, math.tau)
            r = radius * math.sqrt(rng.random())
            u, v = x + r * math.cos(angle), y + r * math.sin(angle)
            left, right, _ = road(v)
            clearance = max(left - u, u - right, STATIONS[0, 0] - v, v - STATIONS[-1, 0])
            if clearance < .135:
                continue
            z = ground_at(ground, u, v)
            size = min(.86 * clearance, height * rng.uniform(.53, 1.21))
            if rng.random() < .24:
                herbs.append((u, v, z - .015, size))
            else:
                turf.append((u, v, z - .014, size))
            if rng.random() < .14:
                gravel.append((u, v, z - .024, rng.uniform(.055, .173)))

    for x, y, *_ in OLD_TREES:
        for angle in np.linspace(0, math.tau, 14, endpoint=False):
            patch(x + math.cos(angle), y + math.sin(angle), .56, 12, .49)
    for _ in range(64):
        y = rng.uniform(-8.8, 39.5)
        sign = rng.choice((-1, 1))
        x = road(y)[int(sign > 0)] + sign * rng.uniform(.24, .65)
        patch(x, y, .46, 8, .247 if y > 6 else .383)
    for _ in range(40):
        patch(rng.uniform(-9.7, 8.8), rng.uniform(-13.1, -9.7), .87, 8, rng.uniform(.295, .72))
    standing("Fine meadow clumps at the roots", turf, collection, m["herbs"], 2911, broad=False)
    standing("Broad leaves under the drip line", herbs, collection, m["herbs"], 1269, broad=True)
    stone_fragments("Basalt chips cast aside in tending the lane", gravel, collection, [m["stone"]], rng)


def ivies(collection, m, centreline, radii, seed):
    """Creepers climb the same trunk centreline as the old elms, branching on the warm side."""
    rng = random.Random(seed)
    verts, faces, slots = [], [], []
    for j in range(7):
        high = rng.uniform(.11, .49)
        path = []
        for t in np.linspace(.014, high, 27).tolist():
            theta = -2.8 + .49 * j + 4.19 * t + .13 * math.sin(t * 31 + j)
            n = t * (len(centreline) - 1)
            i = int(n)
            centre = centreline[i].lerp(centreline[i + 1], n - i)
            r = radii[i] + (radii[i + 1] - radii[i]) * (n - i)
            outward = Vector((math.cos(theta), math.sin(theta), 0))
            root = centre + outward * (r + .013)
            path.append(root)
            sideways = Vector((-outward.y, outward.x, 0))
            for side in (-1, 1):
                direction = (outward * .61 + side * sideways + Vector((0, 0, rng.uniform(-1.42, .11)))).normalized()
                scale = rng.uniform(.048, .103)
                stub = root + direction * scale * .31
                tip = stub + direction * scale - Vector((0, 0, .017))
                rail = direction.cross(outward).normalized() * scale * .395
                a = len(verts)
                for u, w in ((0, .03), (.18, .94), (.44, 1), (.56, .53), (.68, .57), (1, .03)):
                    mid = stub.lerp(tip, u) + outward * math.sin(u * math.pi) * .016
                    verts.extend(tuple(mid + rail * k * w + outward * abs(k) * .006) for k in (-1, 0, 1))
                index = rng.randrange(1, 4)
                for row in range(5):
                    b = a + 3 * row
                    faces.extend(((b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)))
                    slots.extend((index, index))
                prism(verts, faces, slots, (root, stub), (.0021, .0015), 4, 0)
        prism(verts, faces, slots, path, np.linspace(.009, .002, len(path)).tolist(), 6, 0)
    plant = mesh_object("Ivy on the old elm", verts, faces, collection, m["bark"], "ivy")
    for shade in m["leaves"][:3]:
        plant.data.materials.append(shade)
    plant.data.polygons.foreach_set("material_index", slots)
    plant.data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
