"""A continuous court between two mountain passes. The inner avenue
terminates at Zhenwu's bronze ceiling and jade tiled hall. A single open
track joins the gate, the formation and the elders' seats."""

from math import pi, sin
from random import Random

from mathutils import Vector

from cliff_pines import cliff_pine
from company import attendant, gaze_at
from craft import column, hall, lantern, roof, screen, standard, stone_lamp
from crowd import standing
from garden import blades, tree, valley
from gate_lions import guardian
from geometry import Model, light, track
from lettering import lettering
from mountains import watershed, wooded_peak
from orders import rails
from stonework import boulder, ring_seal
from yaochi_seeds import FLOOR
from zhenwu_fight import ALTAR, CHEN


def banks(p, rng):
    watershed(
        rng, centre=(0, 31), base=-17.0, radii=(183, 279, 457), heights=(93, 167, 249), rows=31, columns=351
    )
    m = Model("Zhenwu | far highlands")
    for x, y, w, h in (
        (-61, -49, 47, 73),
        (-71, 43, 44, 137),
        (-61, 107, 39, 71),
        (61, 47, 33, 81),
        (63, -37, 34, 81),
        (147, 103, 63, 171),
        (97, 163, 51, 87),
        (-17, 247, 57, 83),
        (117, -91, 53, 107),
        (-93, 181, 41, 121),
        (-63, -131, 57, 77),
        (33, -171, 53, 117),
    ):
        wooded_peak(m, (x, y, 13.7 + 0.617 * h), (w, w, h * 1.31), h * 0.117, rng, 23, resolution=21)
    m.build()
    m = Model("Zhenwu | wall of pines")
    valley(m, p, -101, 193, rng, apron=3.731, width=73.0, rise=7.13)
    for s in (-1, 1):
        for j, y in enumerate(
            (-83, -73, -61, -37, -31, -21, -14, -5, 36, 51, 57, 62, 87, 93, 101, 147, 156, 163, 171)
        ):
            rise = p.elevation(y)
            x = p.edge(y, s) + s * (5.31 + 1.31 * sin(j * 1.713))
            if y in (-14, -5, 36):
                x += 11.73 * s
            boulder(m, "moss", (x, y, rise - 0.613), (1.913, 2.117, 1.57), rng)
            height = rng.uniform(5.91, 10.71)
            if j in (2, 5, 9, 16):
                tree(m, (x, y, rise - 0.417), height, rng, full=j == 16, fine=j == 2)
            else:
                cliff_pine(m, Vector((x, y, rise - 0.417)), s, height, rng)
        for a, b in ((-83, -58), (-39, -31), (41, 61), (83, 93), (149, 177)):
            for j in range(17):
                y = rng.uniform(a, b)
                x = p.edge(y, s) + s * rng.uniform(0.73, 1.917)
                z = p.elevation(y)
                boulder(m, "wet" if j % 5 else "moss", (x, y, z - 0.173), (0.37, 0.471, 0.37), rng, sides=7)
                blades(m, (x, y, z + 0.021), 0.53, rng, stems=9)
    m.build()


def foundation(p, rng):
    m = Model("Zhenwu | approach and inner avenue")
    for a, b, width in ((-97, -11, 6), (-11, 41, 14), (41, 187, 8)):
        track(
            m,
            p,
            a,
            b,
            keys=("stoneWalk", "grey", "pale", "stoneSteps"),
            rng=rng,
            span=1.137,
            columns=width,
            bed="basalt",
            apron=0.831,
            split=0.009,
        )
    for s in (-1, 1):
        for lo, hi in ((-81, -56), (-37, -16), (39, 62), (82, 101), (145, 171)):
            rails(m, p, lo, hi, s)
        for y in (
            -85.0,
            -77.0,
            -63.0,
            -35.0,
            -25.0,
            -17.0,
            -7.0,
            1.0,
            29.0,
            41.0,
            55.0,
            63.0,
            81.0,
            99.0,
            151.0,
            163.0,
            177.0,
        ):
            x = p.edge(y, s) + s * 1.17
            z = p.elevation(y)
            m.box("basalt", (x, y, z - 0.47), (1.171, 1.117, 1.13))
            stone_lamp(m, x, y, z + 0.071, 1.171)
            if -52 < y < 92:
                standard(m, x + s * 0.913, y + 0.717, z - 0.313, s, cloth="mistSilk", height=6.317, span=1.371)
    (platform,) = p.islands.values()
    x = (platform.left + platform.right) * 0.5
    y = (platform.near + platform.far) * 0.5
    m.panel(
        "stoneWalk",
        (x, y, FLOOR - 0.063),
        (platform.right - platform.left, platform.far - platform.near, 0.126),
        spacing=0.313,
    )
    for s in (-1, 1):
        m.box("bronze", (x + s * 4.431, y, FLOOR + 0.0037), (0.037, 17.97, 0.007))
        m.box("bronze", (x, y + s * 8.97, FLOOR + 0.0037), (8.91, 0.037, 0.007))
        for j in range(29):
            m.box("gold", (x + s * 4.37, y + j * 0.613 - 8.58, FLOOR + 0.0037), (0.17, 0.021, 0.0071))
    ring_seal(m, (ALTAR.x, ALTAR.y, FLOOR + 0.013), 3.271, key="bronze", count=23)
    m.build()


def passage(m, y, z, w, d, rise, word):
    # A mortised underside between two layers of open galleries.
    for sign in (-1, 1):
        j = sign * w * 0.491
        for k in range(4):
            x = sign * (w * 0.27 + k * 0.81)
            for q in (-1, 1):
                column(m, x, y + q * d * 0.423, z, rise, 0.27, "ebony", "bronze", "grey")
        for i in range(7):
            along = y - d * 0.43 + i * d * 0.86 / 6
            x = sign * w * 0.447
            column(m, x, along, z, rise, 0.191, "lacquer", "gold", "grey")
            if i in (1, 5):
                lantern(m, (x - 0.53 * sign, along, z + rise - 1.531), 1.37, "redlamp", illuminated=True)
        for h in (0.731, 1.03, 4.17, rise - 0.47):
            m.box("cedar", (j, y, z + h), (0.217, d, 0.217))
    for q in (-1, 1):
        for h in (rise - 0.17, rise - 0.53, rise - 0.73):
            m.box("ebony", (0, y + q * d * 0.437, z + h), (w, 0.37, 0.19))
        for j in range(47):
            x = w * (j / 46 - 0.5)
            m.box(
                "bronze" if j % 3 == 1 else "lacquer",
                (x, y + q * d * 0.437, z + rise - 0.357),
                (0.131, 0.413, 0.57),
            )
    for i in range(17):
        m.box("cedar", (0, y - d * 0.447 + i * d * 0.894 / 16, z + rise + 0.093), (w, 0.171, 0.231))
    m.box("jet", (0, y - d * 0.437 - 0.267, z + rise - 1.03), (4.31, 0.17, 1.73))
    for f in (-1, 1):
        m.box("bronze", (f * 2.115, y - d * 0.437 - 0.353, z + rise - 1.03), (0.073, 0.091, 1.73))
        m.box("bronze", (0, y - d * 0.437 - 0.353, z + rise - 1.03 + 0.813 * f), (4.31, 0.091, 0.071))
    lettering(m, word, (0, y - d * 0.437 - 0.381, z + rise - 1.031), 1.173)
    roof(m, (0, y, z + rise + 0.417), w + 3.313, d + 2.731, 3.47, colour="celadon", pitch=0.31)
    hall(m, (0, y, z + rise + 2.97), w * 0.71, d * 0.61, 3.317, timber="ebony", roof_key="celadon", lit=True)


def wing(m, x, y, z, side, bays, height):
    """An inward-facing gallery, with open bays between deep posts.
    Give the underside of the roof the same camber as its upper face."""
    depth = bays * 2.371
    centre = x + 0.337 * side
    for k in range(bays + 1):
        row = y - depth * 0.5 + k * 2.371
        for s in (-1, 1):
            axis = x + s * 3.137
            m.pole("ebony", (axis, row, z), (axis, row, z + height), 0.231, 0.171, sides=10)
            for h in (0.213, 0.33, height - 0.31, height - 0.113):
                m.pole("bronze", (axis, row, z + h), (axis, row, z + h + 0.071), 0.251, sides=9)
        m.box("elm", (x, row, z + height), (8.37, 0.27, 0.41))
    for j in range(bays):
        row = y - depth * 0.5 + (j + 0.5) * 2.371
        axis = x + 3.117 * side
        m.box("putty", (axis, row, z + height * 0.5), (0.171, 2.237, height))
        if j % 2:
            m.box("amberglass", (axis - 0.071 * side, row, z + height * 0.57), (0.131, 1.937, height * 0.57))
            for i in range(9):
                m.box(
                    "cedar",
                    (axis - 0.137 * side, row - 0.871 + 0.213 * i, z + height * 0.57),
                    (0.131, 0.091, height * 0.61),
                )
        else:
            axis = x - 3.117 * side
            m.box("lacquer", (axis, row, z + 0.971), (0.113, 2.37, 0.131))
            for i in range(11):
                m.box("ebony", (axis, row - 1.0 + i * 0.2, z + 0.47), (0.087, 0.071, 0.93))
    for sign in (-1, 1):
        last = None
        for j in range(2 * bays + 3):
            v = j / (2 * bays + 2)
            k = 2 * v - 1
            row = y + k * (depth * 0.5 + 1.27)
            points = []
            for i in range(9):
                u = i / 8
                tx = centre + sign * u * 5.491
                ty = row + 0.47 * k * u
                tz = z + height + 0.283 + (1.0 - u) ** 1.73 * 2.717 + 0.973 * k**6 * u**1.71
                points.append((tx, ty, tz))
            ridge = [m.point(pt) for pt in points]
            if last:
                m.band("celadon", *((ridge, last) if sign < 0 else (last, ridge)), smooth=True)
            last = ridge
            m.cable("bronze" if j in (0, 2 * bays + 2) else "celadon", points, 0.097, sides=5)
        at = x + sign * 4.173
        m.box("lacquer", (at, y, z + height - 0.171), (0.371, depth + 1.71, 0.49))
    for s in (-1, 1):
        m.pole(
            "bronze",
            (x - 3.171 * side, y + s * depth * 0.5, z + height),
            (x - 3.171 * side, y + s * depth * 0.5, z + height - 1.17),
            0.047,
            sides=7,
        )
        m.cushion(
            "redlamp",
            (x - 3.171 * side, y + s * depth * 0.5, z + height - 1.17),
            (0.37, 0.37, 0.531),
            sides=10,
            loops=7,
        )


def palace(p, rng):
    m = Model("Zhenwu | palace and outer gates")
    passage(m, -46, 9.31, 17.71, 9.31, 9.117, "真武")
    passage(m, 72.51, 21.317, 19.71, 7.13, 9.117, "剑道")
    for s in (-1, 1):
        x = s * 5.973 - 0.571
        z = p.elevation(-52.17)
        m.box("basalt", (x, -52.17, z - 0.417), (3.317, 2.97, 1.11))
        guardian(x, -52.17, z + 0.137, s)
        for y in (-47, 73):
            h = p.elevation(y)
            m.box("putty", (s * 15.7, y, h + 1.17), (17.73, 1.17, 3.71))
            roof(m, (s * 15.7, y, h + 3.13), 17.97, 2.131, 0.73, colour="celadon", pitch=0.43)
        for j, y in enumerate((-1.13, 16.731, 33.171, 89.731, 123.11)):
            x = s * (22.417 if y < 53 else 18.73)
            z = p.elevation(y)
            m.box("brick", (x, y, z - 0.613), (14.73, 13.97, 2.313))
            if j == 1:
                hall(m, (x, y, z + 0.61), 13.31, 12.71, 6.117, timber="ebony", roof_key="celadon", lit=True)
            else:
                wing(m, x, y, z + 0.57, s, 5 if j < 3 else 4, 5.73 if j == 0 else 4.73)
    m.build()
    m = Model("Zhenwu | bronze vault")
    y, z = 122.0, 23.17
    roof(m, (0, y, z + 13.13), 28.17, 33.137, 7.43, colour="celadon", pitch=0.341)
    roof(m, (0, y, z + 15.317), 21.317, 27.13, 5.937, colour="celadon", pitch=0.341)
    for s in (-1, 1):
        for i in range(9):
            d = 108.0 + 3.51 * i
            for x in (5.917, 10.731):
                column(m, x * s, d, z, 13.137, 0.37, "lacquer", "bronze", "grey")
            if i < 8:
                screen(m, 11.117 * s, d + 1.71, z, 3.71, 0.17, 9.117, pi / 2, "ebony")
                m.box("amberglass", (11.31 * s, d + 1.71, z + 4.53), (0.171, 3.53, 9.117))
            if i % 2:
                lantern(m, (5.11 * s, d, z + 7.317), 1.73, "redlamp", illuminated=True)
                m.pole("gold", (5.11 * s, d, z + 7.717), (5.11 * s, d, z + 12.31), 0.047, sides=7)
            m.box("ebony", (0, d, z + 12.73), (24.713, 0.67, 0.917))
        for j in range(11):
            h = 8.731 + 0.347 * j
            m.box("bronze" if j % 3 == 1 else "cedar", (9.17 * s, y, z + h), (0.317, 31.0, 0.37))
        m.box("jet", (9.17 * s, y, z - 0.131), (9.71, 31.73, 0.37))
    for j in range(37):
        x = -10.37 + 0.577 * j
        m.box("lacquer", (x, y, z + 13.17), (0.431, 32.13, 0.13))
        for i in range(9):
            m.box("gold", (x, y - 13.17 + 3.171 * i, z + 13.077), (0.193, 0.93, 0.061))
    m.build()


def congregation(rng):
    # Keep the casting circle open. Angled ranks and clasped hands repeat
    # the lines behind the two independently posed foreground disciples.
    for i, (x, y) in enumerate(((3.131, 5.631), (4.417, 5.331), (8.413, 5.317), (9.93, 6.17), (10.437, 8.41))):
        yaw = gaze_at(x, y, (6.417, 12.317))
        attendant(
            f"Defender {i}",
            (x, y, FLOOR),
            yaw,
            rng,
            role="porter",
            coat="indigo" if i % 2 else "frostBrocade",
            trim="silver",
            together=True,
            ranked=True,
            lean=0.0,
            height=1.69,
        )
    for i, (x, y) in enumerate(
        ((3.171, 10.171), (2.917, 11.731), (3.117, 14.731), (2.917, 16.117), (3.171, 19.97))
    ):
        yaw = gaze_at(x, y, CHEN)
        attendant(
            f"Onlooker {i}",
            (x, y, FLOOR),
            yaw,
            rng,
            role="porter",
            coat="moonFlax" if i % 2 else "indigo",
            trim="silver",
            together=True,
            ranked=True,
            height=1.69,
            tint="brocade" if i % 2 else "linen",
        )
    m = Model("Zhenwu | steps of the grandstands")
    for side in (-1, 1):
        for j in range(3):
            x = side * (13.97 + 1.17 * j) + 1.13
            z = FLOOR + 0.53 * j
            m.box("grey", (x, 13.17, z - 0.917), (1.19, 23.71, 1.834))
            for i in range(13):
                d = 3.71 + i * 1.57 + (j % 2) * 0.31
                standing(
                    m,
                    (x, d, z),
                    gaze_at(x, d, ALTAR),
                    rng,
                    coat=rng.choice(("indigo", "moonFlax", "linen")),
                    trim="teal",
                    middle=j == 0 and i % 5 == 1,
                )
    m.build()


def forecourt(p, rng):
    banks(p, rng)
    foundation(p, rng)
    palace(p, rng)
    congregation(Random("Zhenwu | disciples"))
    for j, (x, y, z) in enumerate(
        (
            (2.71, 8.17, 17.317),
            (5.131, 14.31, 18.37),
            (8.731, 15.317, 18.731),
            (-1.137, -48.0, 14.17),
            (2.713, 71.71, 26.17),
            (0.0, 110.17, 31.117),
            (0.0, 130.31, 29.71),
        )
    ):
        light(
            f"Zhenwu | light {j}",
            (x, y, z),
            2.317 if j < 3 else 4.731,
            color=(0.571, 0.731, 1.0) if j < 3 else (1.0, 0.657, 0.317),
            landmark=j < 3,
        )
