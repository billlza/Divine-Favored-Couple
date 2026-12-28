"""Undergrowth rooted in the irregular ledge and scree in the bends."""

from math import cos, sin, sqrt
from random import Random

from garden import blades, tree
from geometry import Model
from mathutils import Vector
from stonework import boulder

VIEWS = ((-44, -32), (-27, -9), (11, 22), (32, 54))


def banks(p):
    # Keep this random stream independent of the rock and the costumes.
    rng = Random("Taishan.terraces")
    scrub = Model("West path | river grass and exposed roots")
    gravel = Model("West path | angular talus")
    for side in (-1, 1):
        for a, b in p.bands(p.d[0], p.d[-1], 0.43):
            y = rng.uniform(a, b)
            if -6.5 < y < 5.7:
                continue
            track = p.edge(y, side)
            ledge = -26.6 < y < -11 or 10 < y < 21
            if side > 0 and ledge:
                continue
            clump = 0.5 + 0.5 * cos(0.77 * y + side + 0.63 * sin(2.47 * y))
            for _ in range(1 + round(2.7 * clump)):
                x = track + side * rng.uniform(0.274, 0.564)
                d = y + rng.uniform(-0.103, 0.103)
                h = min(abs(x - track) * 0.92, rng.uniform(0.113, 0.716) * (0.61 + clump))
                blades(
                    scrub,
                    (x, d, p.elevation(d) - 0.034),
                    h,
                    rng,
                    stems=8,
                    keys=("reed", "spruce", "willow", "spruce"),
                    flower="wheat" if rng.random() < 0.134 else None,
                )
            if side < 0 and rng.random() < 0.371:
                x = track - 0.733
                boulder(
                    gravel,
                    rng.choice(("moss", "rock", "shale")),
                    (x, y, p.elevation(y) - 0.17),
                    (0.42, 0.38, rng.uniform(0.31, 0.93)),
                    rng,
                    sides=8,
                )
            for _ in range(4):
                x = track + side * rng.uniform(-0.939, 0.36)
                d = y + rng.uniform(-0.173, 0.174)
                r = rng.uniform(0.021, 0.151)
                boulder(
                    gravel,
                    rng.choice(("shale", "rock", "coal", "moss")),
                    (x, d, p.elevation(d) - 0.01),
                    (r, 0.681 * r, 0.331 * r),
                    rng,
                    sides=5,
                )
    gravel.build()
    scrub.build()

    wood = Model("West path | hanging boughs")
    for side in (-1, 1):
        for a, b in p.bands(p.d[0], p.d[-1], 5.91):
            y = rng.uniform(a, b)
            if abs(y) < 8 or (side == 1 and any(lo < y < hi for lo, hi in VIEWS)):
                continue
            if rng.random() < 0.46:
                continue
            height = rng.uniform(3.3, 6.74)
            center = Vector((p.edge(y, side) + 0.53 * side, y, p.elevation(y) - 0.023))
            # Rake the crown away from the path without moving the roots.
            start = len(wood.points)
            tree(wood, center, height, rng, full=False)
            for i in range(start, len(wood.points)):
                x, d, z = wood.points[i]
                rise = max(0, z - center.z)
                across = (x - center.x) * side
                # The toe of a root stays within the shelf. Lower boughs
                # rise vertically before opening out above head height.
                x += side * rise * 0.231
                length = max(0, 1.047 - (1.137 * rise + center.z - p.elevation(d) - 2.13) * 0.617)
                spread = min(1, length)
                offset = p.edge(d, side) * side + 0.409 - x * side
                curl = 0.5 * (offset + sqrt(offset * offset + 0.052))
                x += side * curl * spread
                z += min(1.07, rise / 2.5) * (0.619 + 0.347 * max(0, -across))
                wood.points[i] = (x, d, z)
    wood.build()
