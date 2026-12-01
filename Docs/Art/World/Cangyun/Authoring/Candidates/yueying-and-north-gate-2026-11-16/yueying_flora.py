"""Willow foliage and reeds that grow from the pond margin."""

import math
import random

from mathutils import Vector

from landscape import mesh_object, stone_fragments, surface
from build_valley import prism
from vegetation import WoodlandPatch, broadleaf_cover, grasses, woodland_sites


def willow(x, y, z, collection, materials):
    rng = random.Random(787)
    vertices, faces, shades = [], [], []
    up = Vector((0, 0, 1))
    root = Vector((x, y, z))
    spine = [root + Vector(p) for p in ((0, 0, -.18), (.21, .09, 1.7), (.98, .41, 3.2),
                                       (2.47, .76, 4.84), (4.33, 1.25, 6.3), (5.85, 1.8, 6.86))]
    prism(vertices, faces, shades, spine, [.49, .43, .36, .28, .22, .09], 16, 0, 1.4)
    for branch in range(24):
        origin = spine[2 + branch % 3]
        azimuth = rng.uniform(-1.4, 1.8)
        along = Vector((math.cos(azimuth), math.sin(azimuth), 0))
        reach = rng.uniform(.97, 2.70)
        elbow = origin + along * reach * .54 + up * rng.uniform(.28, .91)
        tip = origin + along * reach + up * rng.uniform(.15, 1.36)
        prism(vertices, faces, shades, [origin, elbow, tip], [.093, .059, .021], 7, 0, azimuth)
        for strand in range(rng.randrange(5, 10)):
            start = elbow.lerp(tip, (strand + 1) / 10) + Vector((rng.uniform(-.17, .21), rng.uniform(-.32, .31), 0))
            drop = rng.uniform(1.77, 3.64)
            sway = Vector((rng.uniform(-.57, .25), rng.uniform(-.35, .49), 0))
            middle = start + sway * .36 - up * drop * .43
            end = start + sway - up * drop
            prism(vertices, faces, shades, [start, middle, end], [.014, .008, .0023], 5, 0)
            for leaf in range(18):
                t = (leaf + rng.uniform(.11, .79)) / 18
                pos = start.lerp(middle, t * 2) if t < .50 else middle.lerp(end, (t - .50) * 2)
                a = leaf * 2.39 + azimuth + rng.uniform(-.22, .22)
                wing = Vector((math.cos(a), math.sin(a), 0))
                across = wing.cross(up)
                length = rng.uniform(.18, .44) * (1 - .25 * t)
                ridge = pos + wing * length * .40 - up * length * .40
                tip_leaf = pos + wing * length * .50 - up * length
                offset = len(vertices)
                vertices.extend(tuple(p) for p in (pos, ridge + across * length * .098, tip_leaf,
                                                     ridge - across * length * .098, ridge + up * length * .036))
                faces.extend(tuple(offset + i for i in face) for face in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)))
                shades.extend([rng.randrange(1, 4)] * 4)
    tree = mesh_object("Willow with pendulous leaf sprays", vertices, faces, collection, materials["bark"], "bank_willow")
    for color in ((.035, .084, .030), (.072, .149, .041), (.139, .192, .059)):
        tree.data.materials.append(surface("Willow leaf", color, .68))
    tree.data.polygons.foreach_set("material_index", shades)
    tree.data.polygons.foreach_set("use_smooth", [color == 0 for color in shades])


def bank_cover(ground, collection, materials):
    patches = tuple(WoodlandPatch((x, y), radii, count, (.58, 1.44)) for x, y, radii, count in (
        (-5.4, -20.89, (1.60, 2.18), 94), (5.72, -20.79, (1.76, 2.36), 97),
        (-11.9, -19.34, (2.79, 2.31), 118), (11.4, -19.42, (2.68, 2.37), 98),
        (-12.27, 3.16, (2.57, 2.47), 123), (9.33, 5.57, (2.42, 2.17), 108),
        (17.12, -.32, (3.91, 3.18), 137), (23.79, 2.84, (3.38, 4.12), 112),
    ))
    rng = random.Random(1986)
    leafy, reeds, fragments = [], [], []
    for x, y, scale, _ in woodland_sites(patches, 5572):
        hit, normal, _, _ = ground.ray_cast(Vector((x, y, 20)), Vector((0, 0, -1)), 40)
        if hit is None or not -.13 < hit.z < 2.44 or normal.z < .39:
            continue
        patch = (x, y, hit.z - .023, scale)
        if abs(x - 16.8) > 3.16 or abs(y + .25) > 3.08:
            (leafy if rng.random() < .54 else reeds).append(patch)
        if rng.random() < .42:
            fragments.append((x, y, hit.z - .017, rng.uniform(.091, .328)))
    ochre = surface("Dry reed tips", (.22, .177, .073), .72)
    broadleaf_cover("Glossy herbs at the bank", leafy, collection, [materials["pine1"], materials["pine2"]], 442)
    grasses("Reed beds at the waterline", reeds, collection, [materials["pine2"], ochre], 197)
    stone_fragments("Wet gravel mixed with the bank reeds", fragments, collection,
                    [materials["ledge"], materials["stone"]], rng)
