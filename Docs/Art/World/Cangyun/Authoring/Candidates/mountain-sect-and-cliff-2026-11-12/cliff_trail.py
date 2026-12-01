"""The eroded brink, footpath stones and cliff-edge vegetation of Jiange."""

import math
import random

import numpy as np
from mathutils import Vector

from architecture import flagstone, rail
from landscape import ground_at, noise, rock_mass, smooth, stone_fragments, surface
from vegetation import WoodlandPatch, broadleaf_cover, grasses, woodland_sites


def ledge_rim(y):
    return -11.9 + .91 * np.sin(.083 * y) + .64 * np.sin(.29 * y + .4) + .43 * np.sin(.63 * y - .7)


def ledge_profile(x, y):
    """Three irregular benches meet at the path's supporting shoulder."""
    offset = x - ledge_rim(y)
    faults = 2.1 * noise(y, x * .68, 9.4, 684) + .43 * np.sin(.34 * y)
    toe = smooth(-28, -13, offset + faults * 2.2)
    face = smooth(-14.4, -5.15, offset + faults * 1.22)
    brim = smooth(-6.0, .10, offset + .41 * faults)
    return .39 * toe + .365 * face + .245 * brim


def footway(ground, path_x, collection, materials):
    rng = random.Random(3277)
    y = -47.0
    while y < 83.9:
        center = float(path_x(y))
        # Stones cluster on the shadier, wetter lower reach of the path.
        density = .36 + .50 * (1 - float(smooth(5, 25, y)))
        density *= .75 + .25 * float(smooth(-.61, .38, noise(center, y, 6.4, 609)))
        for _ in range(2 if rng.random() < .45 else 1):
            if rng.random() > density:
                continue
            x = center + rng.uniform(-.85, .85)
            yy = y + rng.uniform(-.27, .28)
            tile = flagstone("Path flagstone", (x, yy, ground_at(ground, x, yy) - .013),
                             (rng.uniform(.30, 1.05), rng.uniform(.32, .91), rng.uniform(.10, .18)),
                             collection, rng.choice(materials["flagstones"]), rng)
            tile.rotation_euler.z = rng.uniform(-.36, .36)
        y += rng.uniform(.44, 1.21)
    for y in (-14.7, -11.2, -7.5, -3.26, .89, 5.5, 9.8):
        center = float(path_x(y))
        join = rng.uniform(-.27, .28)
        edges = (-rng.uniform(1.03, 1.23), join, rng.uniform(1.05, 1.24))
        for a, b in zip(edges, edges[1:]):
            x = center + (a + b) * .5
            tile = flagstone("Path flagstone • hewn step", (x, y, ground_at(ground, x, y) + .025),
                             (b - a - .034, rng.uniform(.54, .78), .216), collection,
                             rng.choice(materials["flagstones"]), rng)
            tile.rotation_euler.z = rng.uniform(-.11, .11)
    gravel = []
    for _ in range(1380):
        y = rng.triangular(-33, 77, 6)
        side = rng.choice((-1, 1))
        margin = rng.uniform(.61, 2.06)
        x = float(path_x(y)) + side * margin
        size = rng.triangular(.031, .256, .061) * (.54 if margin < 1.05 else 1)
        gravel.append((x, y, ground_at(ground, x, y) - size * .12, size))
    stone_fragments("Angular gravel trodden into the footpath", gravel, collection,
                    [materials["stone"], materials["ledge"], materials["flagstones"][2]], rng)


def cliff_brink(ground, rock, paths, plants, materials):
    rng = random.Random(467)
    for index, (y, width, depth, height) in enumerate((
            (-25, 4.3, 5.5, 14), (-18, 3.1, 3.3, 9), (-12.8, 5.1, 4.1, 15),
            (-5.1, 2.5, 4.4, 10), (.6, 4.4, 3.2, 13), (10.3, 3.4, 4.3, 14),
            (18.2, 5.7, 5.6, 18), (30.5, 4.0, 4.7, 13), (43.4, 5.2, 5.6, 17),
            (55.2, 4.8, 5.6, 15), (67.4, 4.9, 3.8, 12))):
        x = float(ledge_rim(y)) - rng.uniform(1.65, 2.9)
        z = ground_at(ground, x, y)
        rock_mass(f"Fractured shoulder of the ledge {index + 1}", rock, materials["cliff"],
                  (x, y, z - .64 * height), (width, depth, height),
                  rng.uniform(-.53, .41), rng, layers=23, sides=24)
    for a, b in ((-50, -11), (-10.9, 30), (30.25, 66)):
        coords = []
        for y in np.linspace(a, b, math.ceil((b - a) / 1.94) + 1):
            x = float(ledge_rim(y) + 2.42 + .30 * math.sin(.143 * y))
            coords.append((x, float(y), ground_at(ground, x, y)))
        rail("Cliff edge railing", coords, paths, materials["oldwood"], thickness=.071)

    leaf_sites, blades, stones = [], [], []
    for i in range(1600):
        y = rng.triangular(-49, 73, 4.5)
        x = float(ledge_rim(y)) + rng.uniform(-2.15, 2.75)
        hit, normal, _, _ = ground.ray_cast(Vector((x, y, 35)), Vector((0, 0, -1)), 180)
        if hit is None or normal.z < .32:
            continue
        scale = rng.uniform(.28, .97)
        stones.append((x, y, hit.z - .025, rng.uniform(.06, .34)))
        if i % 3:
            leaf_sites.append((x, y, hit.z - .019, scale))
        else:
            blades.append((x, y, hit.z - .028, scale))
    leaf = surface("Ochre leaves on the cliff fringe", (.146, .108, .034), .79)
    broadleaf_cover("Tufts of green and bronze on the brink", leaf_sites, plants,
                    [materials["pine1"], materials["pine2"], leaf], 435)
    grasses("Dry blades between the ledge stones", blades, plants, [leaf, materials["pine2"]], 107)
    stone_fragments("Chips weathered from the ledge outcrops", stones, rock,
                    [materials["ledge"], materials["stone"]], rng)


def wayside_plants(ground, path_x, caves, collection, materials):
    patches = tuple(WoodlandPatch((x, y), radii, count, (.30, .92)) for x, y, radii, count in (
        (-7.2, -5.4, (1.12, 2.48), 90), (1.2, -3.4, (1.77, 2.95), 97),
        (-7.44, 7.2, (1.51, 3.51), 150), (4.33, 12.2, (1.67, 4.47), 98),
        (-6.9, 18.3, (1.61, 3.42), 102), (6.9, 29.8, (1.37, 3.28), 94),
        (-5.6, 39.4, (1.78, 3.56), 94), (4.7, 50.3, (1.03, 2.41), 59),
        (6.44, 59.8, (1.86, 2.59), 72),
    ))
    sites = ((x, y, ground_at(ground, x, y) - .025, scale)
             for x, y, scale, _ in woodland_sites(patches, 1244)
             if abs(x - path_x(y)) > 1.38
             and not any(abs(y - cave.y) < cave.radius + .48 and x > 3.10 for cave in caves))
    rust = surface("Autumn scrub", (.101, .035, .017), .77)
    broadleaf_cover("Broad leaves in the sheltered road shoulders", sites, collection,
                    [materials["pine0"], materials["pine1"], materials["pine2"], rust], 307)
