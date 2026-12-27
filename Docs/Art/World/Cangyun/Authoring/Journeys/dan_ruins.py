"""Chapters 312–313. The road ends between a broken furnace and the survivors."""

from math import sin, cos, pi, tau
from random import Random

import bpy
from mathutils import Vector

from civilian import person
from company import attendant, gaze_at
from craft import column, hall, stone_lamp, roof
from forest_landing import pine_stand
from garden import tree, fringe, valley
from geometry import light, Model, weather
from gratitude import CHEN, ZHOU, PAVEMENT as H, END, gratitude
from inspections import examine
from lettering import lettering
from mountains import watershed, mesa, distant_grove
from movement import clip, joint
from replay_camera import dolly, moves
from sanctuary import broken_wall
from stonework import boulder


REST = (0, 0, 0)


def ascent(m, p, rng):
    """The centre of each stair was worn smooth. Leave individual risers
    at the two sides, beyond the measured passage for the visitor."""
    valley(m, p, -64, 76, rng, floor="earth", rise=6.7, width=57, apron=5.47)
    for j, (a, b) in enumerate(p.bands(-54, -11, 0.877)):
        z, end = p.elevation(a), p.elevation(b)
        x, y = p.centre(a), p.centre(b)
        width = 3.047
        m.slab(
            "old",
            [(x - width, a, z), (x + width, a, z), (y + width, b, end), (y - width, b, end)],
            z - 0.304,
            bevel=0.009,
        )
        for side in (-1, 1):
            point = x + side * width
            limit = y + side * width
            far = side * rng.uniform(0.7, 1.137)
            corners = [(point, a, end), (point + far, a, end), (limit + far, b, end), (limit, b, end)]
            if side < 0:
                corners.reverse()
            m.slab("shingle", corners, z - 0.511, bevel=0.028)
            if j % 5 == 3:
                zmid = p.elevation(a + 0.168)
                size = 0.133 if j % 7 in (0, 2) else rng.uniform(0.527, 1.03)
                m.lathe(
                    "shale",
                    (point + 0.437 * side, a + 0.168, zmid - 0.09),
                    [(0.199, 0), (0.209, 0.21), (0.125, 0.26), (0.112, 0.262 + size), (0.14, 0.293 + size)],
                    sides=8,
                )
                if size < 0.25:
                    boulder(m, "grey", (point + 0.471 * side, a + 0.466, zmid + 0.151), (0.24, 0.37, 0.157), rng)
            for k in range(4):
                t = rng.uniform(0.03, 0.98)
                xx = (1 - t) * point + t * limit + side * rng.uniform(0.917, 1.983)
                boulder(
                    m,
                    rng.choice(("shale", "moss", "cinder")),
                    (xx, a + t * (b - a), end - 0.113),
                    (rng.uniform(0.431, 1.16), 0.501, rng.uniform(0.317, 0.71)),
                    rng,
                    sides=6,
                )
    fringe(m, p, -48, -12, rng, left=1.937, right=2.627, density=1.27)


def fallen_beam(m, start, tip, radius, rng):
    a, b = Vector(start), Vector(tip)
    axis = (b - a).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    m.pole("emberwood", a, b, radius, radius * 0.916, sides=12)
    for t in (0.071, 0.12, 0.857):
        root = a.lerp(b, t)
        m.pole("iron", root, root + axis * 0.069, radius * 1.057, sides=12)
    for i in range(17):
        rad = tau * i / 17
        p = b + radius * rng.uniform(0.1, 0.74) * (u * cos(rad) + v * sin(rad))
        m.pole("elm", p - axis * 0.076, p + axis * rng.uniform(0.075, 0.911), radius * 0.159, 0.006, sides=5)


def arch(m, p, rng):
    """Only the right-hand side of the lintel is still above the road."""
    y = -24.314
    x = p.centre(y)
    z = p.elevation(y)
    for side in (-1, 1):
        xx = x + side * 4.176
        m.box("moss", (xx, y, z - 0.037), (1.999, 2.567, 0.793))
        column(m, xx, y, z + 0.293, 6.587 if side > 0 else 2.23, 0.339, timber="emberwood")
        m.pole("bronze", (xx, y, z + 0.858), (xx, y, z + 0.979), 0.398, sides=18)
    fallen_beam(m, (x + 5.317, y, z + 6.386), (x - 0.756, y, z + 5.346), 0.334, rng)
    fallen_beam(m, (x - 4.141, y, z + 2.638), (x - 8.218, y - 3.119, z - 0.416), 0.276, rng)
    for i in range(4):
        m.box("charcoal", (x + 3.491 - 0.568 * i, y, z + 6.491 - 0.098 * i), (0.179, 2.068, 0.232), 0.05 * i)
    m.box("lacquer", (x + 3.989, y - 0.537, z + 3.758), (1.419, 0.172, 3.241))
    for side in (-1, 1):
        m.box("bronze", (x + 3.989 + 0.634 * side, y - 0.647, z + 3.758), (0.039, 0.051, 3.121))
        m.box("bronze", (x + 3.989, y - 0.647, z + 3.758 + 1.527 * side), (1.341, 0.051, 0.042))
    lettering(m, "丹宗", (x + 3.989, y - 0.699, z + 3.776), 1.017, vertical=True)
    for i in range(24):
        scale = 0.163 + 0.017 * (i % 7)
        boulder(
            m,
            "shale",
            (x + 4.09 + i * 0.11, y - 1.17 + sin(i) * 0.677, z - 0.133),
            (scale * 1.271, scale, scale * 1.233),
            rng,
        )


def tripod(m, x, y, r, rng):
    """A darkened casting over a coal bed, with two bands of chasing and
    old hanging rings. Leave bright alloy only where a hand would touch it."""
    from yaochi_brazier import ashes

    first = len(m.points)
    ashes(m, x, y, H, r, rng)
    for j in range(first, len(m.points)):
        u, v, h = m.points[j]
        z = (h - H) / r
        if z < 0.22:
            continue
        oxide = 0.5 + 0.26 * sin(7.17 * u + 3.744 * v + 8.53 * z) + 0.21 * cos(4.7 * u - 6.27 * v - 5.31 * z)
        tint = (0.039 + 0.061 * oxide, 0.031 + 0.086 * oxide, 0.023 + 0.087 * oxide)
        m.paint[j] = (*tint, 0.79 + 0.114 * sin(u * 17.11 + v * 4.61))

    def at(a, s, z):
        return (x + r * s * cos(a), y + r * s * sin(a), H + r * z)

    for k in range(12):
        a = k * tau / 12
        for side in (-1, 1):
            m.cable(
                "bronze",
                [
                    at(a + side * (0.063 + 0.119 * cos(pi * t / 10)), 0.934 + 0.03 * t / 10, 0.716 + 0.161 * t / 10)
                    for t in range(11)
                ],
                0.0067 * r,
                sides=6,
            )
        if k % 3 == 0:
            m.pole("verdigris", at(a, 0.861, 1.087), at(a, 1.041, 1.087), 0.13 * r, 0.096 * r, sides=19)
            m.pole("bronze", at(a, 1.034, 1.087), at(a, 1.117, 1.087), 0.057 * r, 0.037 * r, sides=15)
            m.rim("iron", at(a, 1.079, 0.927), 0.172 * r, 0.022 * r, sides=36, angle=a + pi / 2)
    for z, s in ((0.371, 0.815), (0.493, 0.872), (0.695, 0.92), (0.861, 0.937), (1.33, 0.894)):
        m.hoop("bronze", (x, y, H + z * r), s * r, 0.0097 * r, sides=53)


def wreckage(m, rng):
    # The opposite portico is down across the flagstones. The collapsed
    # rafters follow the slope from the last remaining upright to the
    # road. Only the nearest line of tiles is still in its original order.
    for i in range(3):
        y = 16.41 + 2.213 * i
        column(m, 8.31, y, H, 2.117 + 0.521 * i, 0.173, timber="emberwood")
        fallen_beam(m, (8.31, y, H + 2.071 + 0.521 * i), (4.163 + 0.274 * i, y - 0.37 * i, H + 0.215), 0.171, rng)
    for i in range(16):
        y = 16.11 + 0.302 * i
        height = 1.119 + 0.026 * i
        for j in range(5):
            z = 0.41 + 0.539 * j
            x = 5.11 + 0.671 * j
            a = Vector((x, y, H + z * height - 0.321))
            b = Vector((x + 0.717, y + 0.064, H + (z + 0.561) * height - 0.32))
            if i == 2 or (j == 4 and i > 6) or rng.random() > 0.814:
                continue
            m.pole("tile", a, b, 0.139, 0.128, sides=9)
            m.pole("shale", a, a + (b - a) * 0.071, 0.149, 0.142, sides=11)
    for i in range(112):
        x = rng.uniform(3.214, 8.316)
        y = rng.uniform(14.13, 22.317)
        r = rng.uniform(0.067, 0.241)
        m.box(
            rng.choice(("charcoal", "tile", "coal", "emberwood")),
            (x, y, H + 0.4 * r),
            (2 * r, 1.417 * r, r),
            rng.uniform(-1.4, 1.39),
        )
    # Carry broken roof tile and spalls partway up the far terrace,
    # but leave a clean rectangle for the ceremony and returning pupils.
    for i in range(6):
        x = 3.876 + i * 1.277
        fallen_beam(m, (x, 36.331 + i * 0.137, H + 0.214), (x + 0.16, 40.721, H + 0.411 + i * 0.274), 0.194, rng)
    for x, y in ((6.11, 27.23), (-5.711, 35.453), (-7.171, 12.313), (7.41, 11.188)):
        for i in range(9):
            a = tau * i / 9
            h = rng.uniform(0.591, 3.511)
            end = Vector((x + 1.21 * cos(a), y + 0.87 * sin(a), H + h))
            m.pole("charcoal", (x + 0.137 * cos(a), y + 0.243 * sin(a), H), end, 0.117, 0.037, sides=8)
            m.pole("emberwood", end, end + Vector((0.436 * cos(a), 0.214 * sin(a), 0.31)), 0.034, 0.004, sides=5)


def courtyard(m, rng):
    # On the broad terrace use a single receiving plane below the actors,
    # and separate splintered tiles and gutters to either side.
    m.panel("old", (0, 16, H - 0.36), (31.92, 54, 0.72), spacing=0.581)
    m.panel("brick", (0, 16, H - 2.667), (31.492, 53.91, 4.482), spacing=2.041)
    for side in (-1, 1):
        for j in range(19):
            y = -10.168 + j * 2.869
            x = side * rng.uniform(11.341, 13.916)
            h = rng.uniform(0.049, 0.547)
            m.box(
                "shale", (x, y, H + h * 0.5 - 0.043), (rng.uniform(1.1, 3.6), 2.343, h), rng.uniform(-0.141, 0.141)
            )
            if j in (1, 6, 12, 17):
                broken_wall(m, (side * 13.714, y, H + 0.029), 10, 5 + j % 4, rng, heading=pi * 0.47)
            for i in range(13):
                a = x + side * rng.uniform(-2.07, 1.581)
                b = y + rng.uniform(-1.169, 1.927)
                r = rng.uniform(0.061, 0.962)
                boulder(
                    m,
                    rng.choice(("rock", "moss", "cinder", "slag")),
                    (a, b, H + r * 0.053),
                    (r * 1.57, r * 0.941, r * 0.771),
                    rng,
                    sides=7,
                )
        for j in range(7):
            h = 6.41 - rng.random() * 5.76
            y = -6.719 + 6.921 * j
            x = side * (9.138 + 0.211 * sin(j))
            column(m, x, y, H - 0.027, h, 0.292, timber="emberwood")
            if h > 3:
                fallen_beam(m, (x, y, H + h - 0.253), (x + side * 1.643, y - 3.412, H + 0.83), 0.162, rng)
        for j in range(115):
            x = side * rng.uniform(2.947, 8.317)
            y = rng.uniform(-10, 42)
            if 16 < y < 30 and side == -1:
                continue
            r = rng.uniform(0.037, 0.278)
            m.box(
                rng.choice(("kilnSmoke", "shale", "brick", "cinder")),
                (x, y, H + r * 0.041),
                (1.367 * r, 0.793 * r, 0.241 * r),
                rng.random() * pi,
            )
    # Torn strips of paving, their individual joints interrupted by radiant cracks.
    for side in (-1, 1):
        for k in range(19):
            y = -9.371 + 2.793 * k
            x = side * (3.061 + 1.247 * sin(k * 1.761))
            if side < 0 and 17 < y < 30:
                continue
            pos = Vector((x, y, H + 0.002))
            for j in range(rng.randint(3, 7)):
                end = pos + Vector((side * rng.uniform(0.087, 0.614), rng.uniform(-0.373, 0.64), 0))
                m.pole("coal", pos, end, 0.012 - 0.0011 * j, 0.007, sides=4)
                pos = end
    broken_wall(m, (-7.917, 40.817, H + 0.17), 17, 6, rng)
    broken_wall(m, (9.517, 41.16, H + 0.16), 16, 7, rng)
    for s in (-1, 1):
        for j in range(2):
            column(m, s * (2.571 + j * 3.94), 41, H, 7.94 if s > 0 else 3.931, 0.367, timber="cedar")
    roof(m, (5.817, 42.17, H + 7.74), 13.634, 8.374, 4.116, colour="tile")
    fallen_beam(m, (-12.71, 39.74, H + 0.237), (-2.37, 41, H + 3.91), 0.391, rng)
    # The furnace at the entrance survived. Others have split, leaving
    # broken clay and ash in the coals.
    casting = Random("Danzong | castings")
    tripod(m, -5.513, -3.613, 2.051, casting)
    tripod(m, 6.461, 9.11, 1.391, casting)
    wreckage(m, casting)
    for i, (x, y) in enumerate(
        [(-5.223, -3.569), (6.523, 9.181), (8.951, 36.311), (-7.771, 12.121), (-11.11, 31.17)]
    ):
        for _ in range(23):
            u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
            r = rng.uniform(0.079, 0.293)
            boulder(m, "charcoal", (x + u, y + v, H + 0.021), (1.1 * r, 0.873 * r, 0.57 * r), rng, sides=6)
            if rng.random() < 0.271:
                m.pole("lamp", (x + u, y + v, H + 0.134), (x + u + 0.103, y + v, H + 0.16), 0.024, 0.012, sides=5)
        weather(
            m, "embers", ((x - 0.593, x + 0.535), (y - 0.493, y + 0.463), (H + 0.083, H + 1.369)), 37, 0.031, rng
        )
        light(
            f"Cold fire {i}", (x, y, H + 0.661), 4.011 if i < 2 else 2.027, color=(1, 0.317, 0.101), landmark=i == 0
        )
    for i in range(6):
        x = (-1 if i % 2 else 1) * (5.84 if i == 2 else 3.211)
        stone_lamp(m, x, -9.056 + (i // 2) * 11.061, H, 0.911, lit=i in (1, 4))


def remains(m, rng):
    """Labels, pulls, the drawers left ajar and an unstoppered jar share
    the same local cabinet frame. Each foot rests on the plank beneath."""
    pivot = Vector((4.392, 4.751, H))
    turn = 0.13
    right = Vector((cos(turn), sin(turn), 0))
    along = Vector((-sin(turn), cos(turn), 0))

    def at(x, y, z):
        return pivot + x * right + y * along + Vector((0, 0, z))

    def timber(key, x, y, z, w, d, h):
        m.box(key, at(x, y, z), (w, d, h), turn)

    timber("cedar", 0, 0, 0.476, 2.781, 0.917, 0.862)
    timber("elm", 0, 0, 0.925, 2.862, 1.018, 0.042)
    timber("lacquer", 0, 0, 0.901, 2.816, 0.976, 0.019)
    timber("charcoal", 0, -0.469, 0.46, 2.693, 0.022, 0.827)
    for side in (-1, 1):
        timber("lacquer", side * 1.371, -0.451, 0.454, 0.066, 0.143, 0.896)
        for j in (-1, 1):
            timber("ebony", side * 1.29, j * 0.338, 0.043, 0.138, 0.193, 0.085)
    for row in range(3):
        for col in range(6):
            x, z = (col - 2.5) * 0.443, 0.191 + row * 0.271
            length = rng.choice((0.0, 0.003, 0.067, 0.227, 0.009))
            y = -0.512 - length
            if length > 0.025:
                timber("cedar", x, y + 0.153, z - 0.101, 0.39, 0.283, 0.023)
                for side in (-1, 1):
                    timber("elm", x + side * 0.196, y + 0.176, z, 0.017, 0.346, 0.21)
                for j in range(9):
                    u, v = x + 0.136 * sin(6.14 * j + row), y + 0.046 + (j % 3) * 0.061
                    m.cushion(
                        "cinder" if row == 1 else "sandFlax",
                        at(u, v, z - 0.048 + 0.025 * sin(7.41 * j)),
                        (0.045, 0.034, 0.037),
                        loops=5,
                        sides=8,
                    )
            timber("elm", x, y, z, 0.419, 0.058, 0.245)
            timber("lacquer", x, y - 0.033, z, 0.392, 0.016, 0.207)
            timber("sandFlax", x - 0.081, y - 0.043, z, 0.15, 0.007, 0.104)
            lettering(
                m,
                ("天", "地", "元")[2 - row] + ("一", "二", "三", "四", "五", "六")[col],
                at(x - 0.081, y - 0.048, z),
                0.055,
                key="ink",
                yaw=turn,
            )
            m.pole(
                "bronze",
                at(x + 0.071, y - 0.04, z + 0.026),
                at(x + 0.071, y - 0.086, z + 0.026),
                0.021,
                0.016,
                sides=12,
            )
            m.rim("bronze", at(x + 0.071, y - 0.08, z - 0.021), 0.049, 0.0064, sides=19, angle=turn)
    for i, (x, y, key, s, open_jar) in enumerate(
        (
            (-1.178, 0.007, "porcelain", 0.831, False),
            (-0.777, 0.089, "enamel", 0.517, True),
            (-0.131, -0.123, "porcelain", 0.761, False),
            (0.343, -0.157, "enamel", 0.538, False),
            (0.836, 0.114, "verdigris", 0.912, False),
            (1.114, -0.146, "porcelain", 0.634, False),
        )
    ):
        foot = at(x, y, 0.946)
        profile = (
            (0.126, 0),
            (0.135, 0.021),
            (0.13, 0.044),
            (0.166, 0.079),
            (0.19, 0.129),
            (0.197, 0.203),
            (0.19, 0.267),
            (0.164, 0.317),
            (0.128, 0.357),
            (0.093, 0.391),
            (0.089, 0.442),
            (0.11, 0.452),
            (0.108, 0.476),
            (0.074, 0.476),
            (0.071, 0.398),
        )
        m.lathe(key, foot, [(r * s, z * s) for r, z in profile], sides=28)
        for z, r in ((0.023, 0.134), (0.349, 0.135), (0.451, 0.108)):
            m.hoop("bronze", foot + Vector((0, 0, z * s)), r * s, 0.0051, sides=24)
        if not open_jar:
            m.lathe(
                "elm",
                foot,
                [(0.069 * s, 0.398 * s), (0.098 * s, 0.484 * s), (0.097 * s, 0.51 * s), (0.069 * s, 0.521 * s)],
                sides=19,
            )
        if i in (0, 2, 4):
            for j in range(3):
                m.hoop("warmred", foot + Vector((0, 0, (0.404 + 0.011 * j) * s)), 0.094 * s, 0.006, sides=26)
            for j in (-1, 1):
                cord = [
                    at(x + j * w * s, y + d * s, z * s)
                    for w, d, z in (
                        (0, -0.094, 0.432),
                        (0.021, -0.123, 0.416),
                        (0.046, -0.171, 0.35),
                        (0.062, -0.202, 0.296),
                        (0.048, -0.219, 0.236),
                    )
                ]
                m.cable("warmred", cord, 0.0071, sides=7, end_radius=0.003)
                m.cushion("bronze", cord[-1], (0.009, 0.009, 0.014), sides=9)
    for i in range(41):
        r = rng.uniform(0.016, 0.027)
        m.cushion(
            "cinnabar",
            (3.986 + rng.gauss(0, 0.311), 3.413 + rng.gauss(0, 0.189), H + r),
            (r, r, r),
            sides=8,
            loops=5,
        )


def range_line(m, p, rng):
    for side in (-1, 1):
        for i in range(24):
            y = i * 5.237 - 59.398
            x = side * rng.uniform(18.16, 35.73)
            h = p.elevation(y) + rng.uniform(-1.73, 4.91)
            mesa(m, (x, y, h - 8.9), (5.8, 7.7, 11.71), rng, key="ridge", resolution=12)
            if i % 4 == 1:
                hall(m, (x, y, h + 2.357), 10.02, 8.341, 5.117, timber="cedar", aged=True)
            else:
                pine_stand(m, (x, y, h + 1.641), rng.uniform(5, 10), rng, 4)
        for j in range(13):
            y = -46 + j * 3.153
            tree(
                m,
                (p.edge(y, side) + side * rng.uniform(5.3, 9.43), y, p.elevation(y) - 0.634),
                rng.uniform(5.21, 9.61),
                rng,
                full=j % 5 == 1,
            )


def crags(m):
    # Windward crags and tree colonies interrupt the open saddle behind
    # the damaged hall as the observer comes up the terraces.
    rng = Random("Danzong | pine ridge")
    for k in range(18):
        x = -59 + 7.417 * k
        y = 77.12 + 15.31 * cos(0.419 * k) + rng.uniform(-6, 8)
        z = 22.1 + 12.45 * abs(sin(k * 0.617)) + rng.uniform(-5, 7)
        r = rng.uniform(7.83, 13.261)
        mesa(m, (x, y, z), (r, r * 0.91, z + 11), rng, resolution=30)
        distant_grove(m, (x, y, z), rng.uniform(4.16, 6.44), rng, 5)
        for i in range(3):
            u = x + (i - 1) * 3.717
            v = y - r * 0.639
            h = z * (0.66 + 0.173 * sin(i + 3.64 * k))
            mesa(m, (u, v, h), (r * 0.53, r * 0.51, h + 8), rng, resolution=14)
            if i != 1:
                distant_grove(m, (u, v, h), 2.96, rng, 3)


def survivors(rng):
    # Leave space around the seated pair. At the third kowtow the people at
    # the front lower their heads, only then do the others follow their gaze.
    marks = (
        (-7.639, 18.517, "dyer", 1.58, "sectSilk", False),
        (-6.991, 20.124, "porter", 1.793, "fadedIndigo", True),
        (-7.552, 21.747, "mender", 1.603, "oldLinen", True),
        (-6.866, 22.839, "porter", 1.756, "sectSilk", False),
        (-7.829, 23.864, "dyer", 1.655, "keeperSilk", False),
        (-6.711, 25.117, "mender", 1.673, "moonFlax", True),
        (-7.283, 25.982, "porter", 1.822, "oldLinen", True),
        (-6.938, 27.027, "porter", 1.726, "fadedIndigo", False),
        (-7.913, 27.461, "dyer", 1.656, "keeperSilk", True),
    )
    salvaged = Model("Danzong | rescued satchels")
    for i, (x, y, role, height, coat, clasp) in enumerate(marks):
        pivot = Vector((x, y, H - 0.005))
        yaw = gaze_at(x, y, ZHOU) + 0.109 * sin(4.316 * i)
        seated = i in (1, 2)
        if seated:
            pivot.z = H + 0.096
            salvaged.cushion("hemp", (x, y, H + 0.048), (0.472, 0.481, 0.061), sides=19, loops=8)
        h = (1.447 - 0.416 * seated) * height / 1.69

        def nod(t, pitch, turn):
            return (t, REST, (pitch * cos(yaw), pitch * sin(yaw), turn))

        delay = (0.241 * i) % 1.113
        dip = 0.271 if clasp else 0.183
        head = joint(
            f"Survivor {i} | reverence",
            pivot + Vector((0.013 * sin(yaw), -0.013 * cos(yaw), h)),
            [
                nod(0, 0.049, 0.131 * sin(y)),
                nod(1.76 + delay, 0.147, 0.074),
                nod(3.19 + delay, 0.244, -0.073),
                nod(5.53 + delay, 0.161, 0.031),
                nod(7.116 + delay, dip, -0.09),
                nod(8.193 + delay, dip + 0.18, 0.04),
                nod(10.941 + delay, 0.041, 0.148 * sin(y)),
                nod(END, 0.097, 0.091 * sin(y)),
            ],
        )
        attendant(
            f"Danzong | survivor {i}",
            pivot,
            yaw,
            rng,
            role=role,
            height=height,
            coat=coat,
            trim=("deepBand", "teal", "ink", "sandFlax")[i % 4],
            belt="deepBand",
            plain=True,
            together=clasp,
            gesture="salute" if clasp and i not in (1, 2) else None,
            seated=seated,
            neck=head,
            topknot=i not in (0, 2, 6),
        )
    for x, y, a in ((-6.413, 20.146, 0.32), (-6.796, 21.721, -0.37), (-6.721, 26.413, 0.53)):
        salvaged.cushion("sandFlax", (x, y, H + 0.129), (0.267, 0.153, 0.143), loops=8, sides=19, yaw=a)
        for side in (-1, 1):
            salvaged.cable(
                "deepBand",
                [
                    (
                        x + side * 0.11 * cos(a) - 0.138 * sin(a) * sin(tau * j / 21),
                        y + side * 0.11 * sin(a) + 0.138 * cos(a) * sin(tau * j / 21),
                        H + 0.131 + 0.136 * cos(tau * j / 21),
                    )
                    for j in range(21)
                ],
                0.011,
                closed=True,
            )
        salvaged.pole("hemp", (x, y, H + 0.231), (x - 0.026, y, H + 0.334), 0.019, 0.079, sides=13)
        salvaged.hoop("teal", (x - 0.012, y, H + 0.274), 0.046, 0.009, sides=15)
    salvaged.build()
    for i, (x, y) in enumerate(((5.493, 3.184), (6.384, 15.373), (5.517, 16.81), (-5.74, 29.74), (-6.716, 30.49))):
        mark = Vector((x, y, H))
        glance = joint(
            f"Pupil {i} | glance",
            mark + Vector((0, -0.013, 1.444)),
            [
                (0, REST, (0.041, 0, 0.051)),
                (3.412 + i * 0.211, REST, (0.216, 0, -0.119)),
                (9.617 + i * 0.271, REST, (0.139, 0, 0.127)),
                (END, REST, (0.031, 0, 0.031)),
            ],
        )
        attendant(
            f"Danzong | pupil {i}",
            mark,
            gaze_at(x, y, ZHOU),
            rng,
            role="dyer" if i in (1, 3) else "porter",
            height=(1.76, 1.639, 1.713, 1.667, 1.754)[i],
            plain=True,
            coat="sandFlax" if i % 2 else "sectSilk",
            trim="linen",
            together=i in (0, 4),
            neck=glance,
        )
    head = joint(
        "Chen | hear Zhou",
        CHEN + Vector((0, 0, 1.437)),
        [
            (0, REST, (0.064, 0, 0)),
            (1.967, REST, (-0.113, 0, 0.093)),
            (3.677, REST, (-0.481, 0, 0.031)),
            (5.247, REST, (-0.311, 0, 0.019)),
            (7.614, REST, (-0.467, 0, -0.023)),
            (9.971, REST, (-0.234, 0, 0.137)),
            (11.761, REST, (0.04, 0, -0.048)),
            (END, REST, (0.071, 0, -0.31)),
        ],
    )
    person(
        "Chen | Danzong",
        CHEN,
        gaze_at(CHEN.x, CHEN.y, ZHOU),
        Random("Chen at the gate"),
        coat="charcoal",
        trim="silver",
        role="porter",
        eased=True,
        hood=True,
        neck=head,
    )


def dan_ruins(p, rng):
    clip(END, (-3.33, 23.51, H + 0.918), 11.13, still=END)
    bpy.context.scene["mist_bank"] = [28.314, 45.731, 4.116, 0.039]
    watershed(rng, base=-8.43, heights=(44, 86, 171), radii=(89, 162, 276), columns=477, rows=41)
    mountain = Model("Danzong | shoulder of the mountain")
    range_line(mountain, p, rng)
    ascent(mountain, p, rng)
    crags(mountain)
    mountain.build()
    temple = Model("Danzong | broken gate and furnace court")
    arch(temple, p, rng)
    courtyard(temple, rng)
    remains(temple, rng)
    temple.build()
    gratitude()
    survivors(rng)
    examine("trail", (1.388, -29.614, 8.739), (2.133, -23.617, 10.527), 51.731)
    examine("ashes", (2.447, 1.557, H + 1.463), (4.461, 4.382, H + 0.713), 34.911)
    examine("thanks", (-0.877, 21.414, H + 1.811), (-4.411, 23.931, H + 0.781), 32.417)
    dolly(
        "thanks",
        moves(
            (0, (-0.877, 21.414, H + 1.811), (-4.411, 23.931, H + 0.781), 32.417),
            (1.33, (-0.981, 22.168, H + 1.437), (-4.351, 24.139, H + 0.815), 33.17),
            (2.31, (-1.091, 23.719, H + 0.967), (-4.417, 24.117, H + 0.748), 33.84),
            (3.471, (-1.533, 24.036, H + 0.634), (-4.331, 24.213, H + 0.433), 34.16),
            (4.59, (-1.988, 24.797, H + 1.114), (-4.233, 24.713, H + 0.611), 36.73),
            (5.57, (-2.469, 24.996, H + 0.617), (-4.247, 24.571, H + 0.407), 36.92),
            (6.64, (-2.705, 24.391, H + 0.881), (-4.293, 24.779, H + 0.577), 42.42),
            (7.99, (-3.876, 22.878, H + 0.452), (-4.357, 24.427, H + 0.306), 37.641),
            (8.59, (-4.034, 22.821, H + 0.36), (-4.371, 24.313, H + 0.253), 36.18),
            (9.671, (-3.883, 22.872, H + 0.816), (-4.388, 24.791, H + 0.769), 39.041),
            (11.961, (-3.312, 22.719, H + 1.719), (-4.321, 24.831, H + 1.321), 42.136),
            (13.37, (-2.716, 23.941, H + 1.648), (-5.088, 24.726, H + 1.241), 44.136),
            (END, (-1.931, 25.597, H + 1.773), (-6.817, 23.751, H + 1.081), 34.317),
        ),
    )
