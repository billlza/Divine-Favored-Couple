"""Chapters 308–310. Follow the same watercourse and cultivated terraces
as the earlier visit. This time the focus is on the wind through the trees.
"""

from math import sin, cos, tau
from random import Random

import bpy
from mathutils import Vector

from blossom import flower
from company import attendant, gaze_at
from craft import hall, stone_lamp
from forest_landing import pine_stand
from garden import valley, fringe, tree
from geometry import Model
from herbalists import headwater, medicine_beds, valley_floor
from inspections import examine
from mountains import watershed, mesa
from movement import FPS, joint, clip, bind
from piper import CHEN, QIONG, FLOOR, END, BREAK, gust, flautist
from replay_camera import dolly, moves
from spectral_host import CENTRE, ranks, cutting_edge
from stonework import boulder
from wind_cut import NAME, swordsman
from surfaces import PALETTE

ZERO = (0, 0, 0)


def close_bough(m, rng):
    """A green calyx and folded leaves shelter smaller unopened buds.
    The blossom and its pollen briefly follow the motion of the branch."""
    base = Vector((5.043, -29.334, 5.161))
    m.cable(
        "bark",
        [(5.981, -29.156, 3.296), (5.83, -28.971, 4.539), (5.357, -29.154, 4.776), base],
        0.183,
        sides=14,
        end_radius=0.064,
    )
    for i in range(4):
        fork = Model(f"Spring | bud cluster {i}")
        angle = i * 0.67
        path = [
            base
            + Vector(
                (
                    -u * 0.117,
                    0.143 * sin(angle + 0.66 * u) - 0.143 * sin(angle) + 0.169 * (i - 1) * u / 13,
                    0.032 * u + 0.087 * sin(angle + u * 0.55) - 0.087 * sin(angle) + 0.326 * (i - 1) * u / 13,
                )
            )
            for u in range(14)
        ]
        fork.cable("bark", path, 0.029, sides=11, end_radius=0.0063)
        for j in range(4, 14):
            a = 3.931 * j + i
            direction = Vector((0.273 * cos(a * 3), cos(a), sin(a))).normalized()
            point = path[j]
            root = point + direction * rng.uniform(0.053, 0.089)
            fork.pole("reed", point, root, 0.0051, 0.0036, sides=7)
            if (i + j) % 3:
                flower(fork, root, direction, rng.uniform(0.043, 0.063), rng, True)
            else:
                fork.put(
                    "willow",
                    root,
                    direction,
                    [(0.004, -0.01), (0.016, 0.014), (0.021, 0.03), (0.011, 0.042)],
                    sides=11,
                )
                fork.put(
                    "pinkSilk",
                    root,
                    direction,
                    [(0.016, 0.021), (0.024, 0.037), (0.021, 0.049), (0.008, 0.062)],
                    sides=14,
                )
                fork.put("pinkSnow", root, direction, [(0.012, 0.054), (0.010, 0.061), (0.003, 0.066)], sides=9)
            # A folded blade with a raised central vein on either side.
            for s in (-1, 1):
                lateral = Vector((-0.791, 0.227 * s, s * 0.447)).normalized()
                axis = (0.573 * direction + lateral).normalized()
                width = axis.cross(direction).normalized()
                prior = None
                for k in range(12):
                    t = k / 11
                    pos = (
                        point.lerp(root, 0.31)
                        + axis * (0.171 * t)
                        + direction * (0.037 * sin(t * 3.14159) + 0.017 * t * t)
                    )
                    w = 0.0017 + 0.031 * sin(t * 3.14159)
                    row = [
                        fork.point(pos + width * w * q + direction * (0.0061 * (1 - abs(q)))) for q in (-1, 0, 1)
                    ]
                    if prior:
                        fork.band("willow" if s > 0 else "spruce", prior, row, smooth=True)
                    prior = row
        keys = []
        for tick in range(1 + round(FPS * END)):
            t = tick / FPS
            w = gust(t - i * 0.041)
            keys.append(
                (t, ZERO, (0.027 * sin(2.4 * t + i) + w * 0.097, 0.019 * cos(3.61 * t + i) + w * 0.079, -0.13 * w))
            )
        # A joint already bends this branch. Do not apply the distant
        # canopy displacement again to its calyx and individual leaf edges.
        fork.keys = [("twig_" + key if PALETTE[key].finish == "foliage" else key) for key in fork.keys]
        bind(fork.build(), joint(f"Spring | gust {i}", base, keys))


def petals(m, box, count, rng):
    """One phase pair per falling blossom, including the notch of the
    petal and its curled edge. Keep the individual flecks centimetre sized.
    """
    for i in range(count):
        at = Vector(tuple(rng.uniform(lo, hi) for lo, hi in box))
        size = rng.uniform(0.009, 0.021)
        u, v = rng.random(), rng.random()
        spine = Vector((cos(tau * v), sin(tau * v), rng.uniform(-1, 1))).normalized()
        across = spine.orthogonal().normalized()
        normal = spine.cross(across)

        def point(x, y, z):
            return m.mapped(at + size * (x * spine + y * across + z * normal), u, v)

        middle = point(0.243, 0, -0.081)
        row = []
        for j in range(12):
            a = tau * j / 12
            width = 0.68 + 0.28 * cos(a)
            pos = point(cos(a) - (0.273 if j == 0 else 0), width * sin(a), 0.109 + 0.17 * abs(sin(a)))
            row.append(pos)
        for k, val in enumerate(row):
            m.smooth.append(len(m.faces))
            m.face("petals", middle, row[k - 1], val)


def flowers_underfoot(m, p, rng):
    # The valley used to have isolated trees on a bare slope. Anchor small
    # trees and rock gardens below the orchards on both sides of the road.
    from garden import blades

    for s in (-1, 1):
        for i in range(39):
            y = -16.91 + 0.741 * i + rng.uniform(-0.24, 0.31)
            x = s * rng.uniform(6.79, 10.433)
            if s == -1 and -7 < y < 2:
                x -= 1.83
            z = p.elevation(y)
            rock = rng.uniform(0.189, 0.673)
            boulder(m, "moss", (x, y, z - 0.177), (rock * 1.31, rock, rock * 0.93), rng, sides=7)
            for j in range(4):
                dx, dy = rng.uniform(-0.781, 0.791), rng.uniform(-0.491, 0.453)
                blades(
                    m,
                    (x + dx, y + dy, z - 0.227),
                    rng.uniform(0.462, 0.912),
                    rng,
                    stems=9,
                    keys=("willow", "reed", "spruce"),
                )
        for i in range(8):
            x = s * (9.231 + 0.613 * sin(3.712 * i))
            y = -18.31 + 3.24 * i
            if s == -1 and -19 < y < 1:
                x -= 4.317
            z = p.elevation(y)
            tree(m, (x, y, z - 0.157), rng.uniform(2.376, 3.871), rng, species="peach", full=False)
        for k in range(130):
            y = rng.uniform(-40, 7.21)
            x = p.edge(y, s) + s * rng.uniform(0.471, 2.79)
            boulder(m, "moss", (x, y, p.elevation(y) - 0.037), (0.094, 0.087, 0.071), rng, sides=5)
        for y in (-7.73, 1.91):
            stone_lamp(m, 7.231 * s, y, p.elevation(y) - 0.031, 0.876, lit=True)


def valley_wall(m, p, rng):
    valley_floor(m, p, -64, 61, rng, apron=4.941, marks=(QIONG, CHEN))
    valley(m, p, -64, 69, rng, apron=8.61, rise=9.1, width=54)
    m.panel("fern", (0, 26.16, 1.873), (28.84, 36.31, 0.386), spacing=1.317)
    for s in (-1, 1):
        for j in range(13):
            y = -52 + 4.197 * j
            x = p.edge(y, s) + s * rng.uniform(4.91, 8.17)
            if y > -17:
                x += s * (7.61 if s < 0 else 4.11)
            z = p.elevation(y)
            boulder(m, "moss", (x, y, z - 0.77), (1.76, 2.77, 1.636), rng)
            if j in (2, 6, 9):
                stone_lamp(m, p.edge(y, s) + s * 1.317, y, z - 0.047, 0.81, lit=False)
            if s == 1 and abs(y + 30) < 3.31:
                continue
            tree(
                m,
                (x, y, z - 0.473),
                rng.uniform(4.873, 7.731),
                rng,
                species="peach" if j % 3 or y > -23 else "pine",
                full=j in (3, 8),
            )
        for j in range(9):
            y = rng.uniform(-39.7, 51)
            x = s * rng.uniform(18.717, 26.31)
            pine_stand(m, (x, y, p.elevation(y) - 1.673), rng.uniform(6.462, 12.14), rng, 2)
        for j in range(3):
            hall(m, (s * 17.67, 11.26 + j * 13.741, 2.069), 9.17, 7.369, 4.611, timber="elm")
            tree(
                m,
                (s * (12.814 + sin(j)), 2.213 + 14.541 * j, FLOOR - 0.091),
                7.171,
                rng,
                species="peach",
                full=False,
            )
    fringe(m, p, -45, -12, rng, left=0.261, right=1.321, density=2.17)
    fringe(m, p, -9, 7, rng, left=2.817, right=4.453, density=1.58)
    fringe(m, p, 8, 38, rng, left=0.373, right=0.96, density=2.74)
    for i in range(13):
        x = 5.61 + (i % 2) * rng.uniform(-5.7, 8.4)
        y = rng.uniform(66, 79)
        mesa(m, (x, y, rng.uniform(17, 25)), (8, 9, 37), rng, key="shale", resolution=27)
    headwater(m, rng)
    hall(m, (-9.873, 51.27, 2.146), 15.31, 9.367, 6.817, gate=True)
    medicine_beds(m, rng, attended=False)
    close_bough(m, rng)
    flowers_underfoot(m, p, Random("Lingxi | roots"))
    petals(m, ((-12, 12), (-38, 42), (2.81, 13.61)), 1407, rng)
    # The wind drives two more streamers out of the orchard on the first note.
    for i, side in enumerate((-1, 1)):
        cloud = Model(f"Spring | torn blossoms {i}")
        petals(cloud, ((-8, 7), (-3.71 + 4 * i, 2.54 + 4 * i), (4.18, 8.99)), 463, rng)
        keys = [
            (0, ZERO, ZERO),
            (1.917 + i * 0.317, ZERO, ZERO),
            (5.617, (-4.123, 4.317, 1.91), (0, 0.19, 0.673)),
            (9.126, (side * 3.17, 6.416, 3.883), (0, 0.27, 1.76)),
            (END, (side * 7.3, 9.411, 1.381), (0, -0.1, 2.511)),
        ]
        bind(
            cloud.build(),
            joint(
                f"Spring | air {i}",
                (0, -3 + 4 * i, 6.44),
                keys,
                appearance=(2.17 + i * 0.451, 3.34 + i * 0.417, 8.427, 11.21),
            ),
        )


def onlookers(rng):
    for i, (x, y, role) in enumerate(
        (
            (-5.721, 10.19, "dyer"),
            (-8.593, 15.91, "porter"),
            (5.73, 12.419, "mender"),
            (5.69, 18.496, "dyer"),
            (5.193, -3.512, "porter"),
            (4.984, -1.971, "dyer"),
            (-5.231, 4.891, "porter"),
        )
    ):
        target = CHEN if x > 0 else QIONG
        yaw = gaze_at(x, y, target)
        h = 1.714 + 0.081 * sin(3.71 * i)
        z = 2.064 if y > 9 else FLOOR - 0.005
        origin = Vector((x, y, z))
        axis = Vector((cos(yaw), sin(yaw), 0))
        pivot = origin + Vector((0.013 * sin(yaw), -0.013 * cos(yaw), 1.438 * h / 1.69))

        def pose(t, amount, turn):
            return (t, ZERO, (axis.x * amount, axis.y * amount, turn))

        delay = i * 0.073
        keys = [
            pose(0, 0.051, 0.183 * sin(i)),
            pose(2 + delay, 0.017, 0.121),
            pose(4.713 + delay, -0.437, -0.117),
            pose(7.353 + delay, 0.079, -0.09),
            pose(BREAK + delay, -0.487, -0.117),
            pose(9.283 + delay, -0.714, 0.089),
            pose(12.34 + delay, -0.359, 0.181),
            pose(END, 0.093, -0.219),
        ]
        neck = joint(f"Valley | look up {i}", pivot, keys)
        attendant(
            f"Valley | visitor {i}",
            origin,
            yaw,
            rng,
            neck=neck,
            role=role,
            height=h,
            coat=("oldLinen", "fadedIndigo", "sectSilk", "moonFlax")[i % 4],
            trim="deepBand",
            plain=True,
            together=i in (1, 4, 6),
        )


def stage():
    flautist()
    swordsman()
    normal = cutting_edge(bpy.context.scene.objects[NAME + " | sword"])
    ranks(normal)


def lens():
    examine("buds", (2.417, -30.284, 5.518), (3.861, -29.229, 5.542), 24.17)
    opening = (2.907, 2.167, 3.589), (3.724, 4.097, 3.483), 29.315
    examine("flute", *opening)
    examine("breach", (-1.441, 20.187, 3.293), (1.13, 14.541, 11.713), 65.741)
    dolly(
        "flute",
        moves(
            (0, *opening),
            (2.436, (2.959, 2.724, 3.717), (3.812, 4.002, 3.572), 23.74),
            (6.521, (-1.183, -3.811, 3.347), (-3.904, -3.573, 3.513), 31.36),
            (7.559, (-2.628, -5.201, 3.267), (-3.713, -3.617, 3.721), 49.119),
            (8.58, (-4.623, -6.02, 3.18), (-2.972, -2, 4.461), 68.145),
            (9.741, (-5.431, -5.414, 3.86), (1.873, 11.157, 12.291), 59.33),
            (12.37, (-6.021, -1.631, 5.47), (0.737, 9.073, 9.591), 57.431),
            (END, (-5.143, 1.331, 3.881), (-3.814, -3.467, 3.331), 28.041),
        ),
    )


def lingxi_storm(p, rng):
    clip(END, CENTRE, 35.871, still=6.125)
    bpy.context.scene["mist_bank"] = [7.36, 36.471, 6.133, 0.0178]
    watershed(rng, base=-7.3, heights=(56.3, 108.21, 156.31), radii=(86.4, 147.67, 247.13))
    m = Model("Lingxi | the wind changes")
    valley_wall(m, p, rng)
    m.build()
    stage()
    onlookers(rng)
    lens()
