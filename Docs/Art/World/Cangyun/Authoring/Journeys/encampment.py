"""Chapter 1044. The array wakes the watch. Nobody enters the camp."""

from math import cos, sin, tau, pi, exp
from mathutils import Vector, Quaternion
from company import attendant, gaze_at
from craft import column, lantern, standard
from felines import world
from forest_landing import pine_stand
from garden import blades
from geometry import Model, light, weather
from inspections import examine
from mountains import watershed
from movement import joint, clip, gather, bind
from sanctuary import whirlpool
from stonework import blade, ring_seal, boulder
from thermal import brazier
from travellers import approach

STILL = (0, 0, 0)
LENGTH = 15.5
GUARDS = ((-4.871, -2.107, 0.671), (4.911, -2.047, 0.924), (-4.717, 2.791, 1.091), (5.799, 7.67, 1.253))


def tent(m, centre, size, *, command=False, shade="moonFlax"):
    """Stitched strips over hoops, with separate folded flaps and guy ropes."""
    x, d, z = centre
    r = size
    crest = 1.316 * r
    for s in (-1, 1):
        m.pole("cedar", (x, d + s * 0.879 * r, z), (x, d + s * 0.879 * r, z + crest), 0.038 * r, sides=9)
        last = None
        for j in range(33):
            t = j / 32
            v = 2 * t - 1
            row = []
            for i in range(17):
                u = i / 16
                out = r * (0.98 * u**0.89 + 0.021 * sin(pi * u) * cos(6 * tau * t))
                h = crest * (1 - u * 0.956) - r * 0.061 * sin(pi * u) - r * 0.061 * sin(pi * t) ** 2
                row.append(m.mapped((x + s * out, d + v * r, z + h), u * r * 4, t * r * 4))
            if last:
                key = "ink" if j in (1, 9, 17, 25, 32) else shade
                m.band(key, last, row, smooth=True)
            last = row
        for j in range(5):
            y = d + (-1 + 0.5 * j) * r
            anchor = (x + s * 1.277 * r, y + 0.071 * r, z + 0.137)
            m.pole("cedar", (anchor[0], anchor[1], z - 0.06), anchor, 0.034, sides=7)
            m.cable(
                "hemp",
                [(x + s * 0.303 * r, y, z + 0.913 * r), (x + s * 0.838 * r, y, z + 0.439 * r), anchor],
                0.0117,
                sides=5,
            )
            m.pole("hemp", (x + s * 0.967 * r, y, z + 0.094 * r), anchor, 0.012, sides=5)
        prev = None
        y = d - r + 0.027
        for j in range(33):
            t = j / 32
            row = []
            for i in range(13):
                u = i / 12
                left = 0.161 * (1 - cos(pi * t)) + 0.161 * sin(pi * t) ** 2
                right = 0.012 + 0.943 * t
                a = max(0.003, min(left, right - 0.014)) if command else 0.13 * t
                width = a + (right - a) * u
                ripple = 0.037 * sin(21 * u + 3 * t) * sin(pi * t)
                row.append(
                    m.mapped(
                        (x + s * r * width, y + r * ripple, z + crest * (1 - 0.981 * t)), u * r * 1.49, t * r * 2.39
                    )
                )
            if prev:
                m.band("brocade" if j == 31 else shade, prev, row, smooth=True)
            prev = row
        m.cable(
            "hemp",
            [
                (x, d - r, z + crest),
                (x + 0.293 * s * r, d - r, z + 0.819 * r),
                (x + 0.818 * s * r, d - r, z + 0.231 * r),
                (x + 0.989 * s * r, d - r, z + 0.036 * r),
            ],
            0.018,
            sides=6,
        )
    m.pole("cedar", (x, d - 1.121 * r, z + crest), (x, d + 1.121 * r, z + crest), 0.039 * r, sides=11)
    m.face(
        shade,
        *(
            m.point(p)
            for p in ((x - r * 0.97, d + r, z + 0.01), (x, d + r, z + crest), (x + r * 0.97, d + r, z + 0.01))
        ),
    )
    m.box("redFelt" if command else "hemp", (x, d, z + 0.022), (1.817 * r, 1.981 * r, 0.039))
    if command:
        for s in (-1, 1):
            lantern(m, (x + 1.17 * s, d - r - 0.139, z + 2.11), 0.891, shade="lamp", illuminated=True)
            standard(m, x + s * (r + 0.974), d - r - 0.379, z, s, height=6.317, span=1.26)
        m.panel("cedar", (x, d + 0.16, z + 0.731), (2.446, 1.33, 0.147), spacing=0.217)
        m.box("linen", (x, d + 0.069, z + 0.813), (1.794, 1.027, 0.012))
        for s in (-1, 1):
            for v in (-1, 1):
                m.pole(
                    "cedar",
                    (x + 0.921 * s, d + 0.44 * v, z),
                    (x + 0.986 * s, d + 0.481 * v, z + 0.703),
                    0.069,
                    sides=8,
                )
                m.cushion("ink", (x + 0.847 * s, d + 0.446 * v, z + 0.844), (0.049, 0.083, 0.03))
            for v in range(3):
                m.pole(
                    "scroll",
                    (x + 1.024 * s, d - 0.313, z + 0.834 + v * 0.061),
                    (x + 1.021 * s, d + 0.497, z + 0.834 + v * 0.061),
                    0.033,
                    sides=13,
                )
        lantern(m, (x, d, z + 2.54), 1.41, shade="lamp", illuminated=True)


def pit(m, x, y, z, rng):
    m.lathe("coal", (x, y, z), [(0.55, -0.01), (0.63, 0.021), (0.56, 0.046)], sides=23)
    for j in range(15):
        a = tau * j / 15
        boulder(
            m,
            "rock",
            (x + 0.61 * cos(a), y + 0.61 * sin(a), z + 0.083),
            (0.179, 0.173, rng.uniform(0.13, 0.26)),
            rng,
            sides=7,
        )
    for i in range(13):
        a = tau * i / 13
        m.pole(
            "bark",
            (x + 0.451 * cos(a), y + 0.451 * sin(a), z + 0.079),
            (x + 0.12 * sin(a), y - 0.12 * cos(a), z + 0.203 + 0.137 * sin(a)),
            0.063,
            0.041,
            sides=8,
        )
    brazier(m, x, y, z + 0.091, rng)
    light("Watch | embers", (x, y, z + 0.767), 5.33, color=(1.73, 0.57, 0.094))
    weather(m, "embers", ((x - 0.56, x + 0.34), (y - 0.46, y + 0.46), (z + 1.24, z + 4.1)), 151, 0.023, rng)


def provisions(m, p, rng):
    """Gear laid out behind the fire pits. The messenger's track down the
    far side of the avenue stays open over its entire length."""
    from mountains import mesa

    for side in (-1, 1):
        for j in range(14):
            x = side * rng.uniform(27, 39)
            d = -54 + j * 8.2
            if side < 0 and -7 < d < 9:
                x -= 18
            mesa(m, (x, d, rng.uniform(9, 23)), (7.443, 9.173, 28.7), rng, key="shale", resolution=23)
        for i in range(7):
            x = side * (6.714 + 0.23 * sin(i * 1.37))
            y = -36.197 + 8.139 * i
            z = p.elevation(y) - 0.037
            if (side < 0 and -10 < y < 7) or (side > 0 and 5 < y < 14):
                continue
            m.box("cedar", (x, y, z + 0.274), (1.041, 0.717, 0.547))
            for j in range(8):
                m.box("elm", (x + 0.126 * (j - 3.5), y, z + 0.566), (0.119, 0.747, 0.047))
            for s in (-1, 1):
                m.box("iron", (x + s * 0.427, y, z + 0.311), (0.041, 0.74, 0.629))
                m.box("iron", (x + s * 0.427, y, z + 0.617), (0.051, 0.751, 0.059))
            for j in range(3):
                d = y + (-0.161, 0.161, 0)[j]
                h = z + (0.817 if j < 2 else 1.086)
                m.pole("moonFlax" if j == 1 else "hemp", (x - 0.43, d, h), (x + 0.43, d, h), 0.157, sides=17)
                for s in (-1, 1):
                    m.pole("ebony", (x + 0.23 * s, d, h), (x + 0.23 * s + 0.023, d, h), 0.161, sides=17)
            for j in range(3):
                u = x - 0.14 * j * side
                d = y + 1.12 + 0.447 * j
                r = 0.24 - 0.034 * j
                m.lathe(
                    "elm",
                    (u, d, z),
                    [(r * 0.74, 0), (r, 0.427), (r * 0.97, 0.461), (r * 0.87, 0.457), (r * 0.79, 0.067)],
                    sides=17,
                )
                for a in (0.133, 0.389):
                    m.hoop("iron", (u, d, z + a), r * (0.77 + 0.5 * a), 0.011, sides=15)
                m.cable(
                    "ink",
                    [(u + r * cos(a), d, z + 0.436 + r * sin(a)) for a in [pi * k / 11 for k in range(12)]],
                    0.012,
                )
    for side in (-1, 1):
        x, d = side * 5.431, 18.197
        z = p.elevation(d)
        for s in (-1, 1):
            m.pole("cedar", (x, d + s * 1.31, z), (x, d + s * 1.31, z + 1.639), 0.092, sides=11)
            m.box("elm", (x, d + 1.31 * s, z + 0.097), (0.781, 0.217, 0.161))
        for h in (0.34, 1.27):
            m.pole("elm", (x, d - 1.36, z + h), (x, d + 1.36, z + h), 0.061, sides=9)
        for j in range(7):
            blade(
                m,
                (x - 0.116 * side, d - 1.103 + 0.361 * j, z + 1.347),
                (-0.16 * side, 0, -1),
                scale=1.117,
                yaw=pi / 2,
            )
    for k in range(613):
        d = rng.uniform(-49, 27)
        side = rng.choice((-1, 1))
        x = p.edge(d, side) + side * rng.uniform(0.267, 1.481)
        if side == 1 and d > 3 and x > 3.17:
            continue
        r = rng.uniform(0.021, 0.106)
        boulder(m, "shale", (x, d, p.elevation(d) + 0.002), (r, 0.691 * r, 0.579 * r), rng, sides=6)


def tent_ground(m, p, rng):
    last = None
    for y in [a for a, _ in p.bands(-61, 65, 0.442)] + [65]:
        row = []
        for i in range(-53, 54):
            x = 0.333 * i + 0.00029 * i**3
            offset = max(0, abs(x) - 15)
            h = p.elevation(y)
            h += min(1.0, offset / 4.671) * (
                2.061 * sin(x * 0.417 + y * 0.15) + 1.37 * sin(y * 0.57) + 0.027 * offset
            )
            if abs(x) < 3.53:
                h += 0.007 * sin(x * 7 + 0.67 * y) + 0.0031 * sin(x * 15 - y)
            line = x - p.centre(y) - 0.16 * sin(y * 0.71)
            rut = exp(-16 * (abs(line) - 0.81) ** 2)
            h -= 0.017 * exp(-2 * line * line) + 0.021 * rut
            idx = m.point((x, y, h))
            shoulder = 2.163 + 0.14 * sin(y * 6.9 + x) - abs(line)
            if shoulder > 0:
                tint = 0.107 + 0.019 * sin(17.1 * x + y) + 0.013 * cos(2.931 * y) - 0.062 * rut
                coverage = min(1, shoulder / 0.62) * (0.561 + 0.171 * rut + 0.059 * cos(y + 7 * x))
                m.paint[idx] = (tint, 0.63 * tint, 0.376 * tint, coverage)
            row.append(idx)
        if last:
            m.band("earth", last, row, smooth=True)
        last = row
    for s in (-1, 1):
        for i in range(401):
            y = rng.uniform(-47, 39)
            x = s * rng.uniform(3.977, 16)
            if (3.14 < x < 5.14 and y > 4) or any((x - u) ** 2 + (y - v) ** 2 < 0.73 for u, v, _ in GUARDS):
                continue
            blades(m, (x, y, p.elevation(y) - 0.033), rng.uniform(0.14, 0.71), rng, stems=8)
        for i in range(14):
            x = s * rng.uniform(13.87, 21.1)
            y = -48 + 7.93 * i
            if s < 0 and -7.12 < y < 13.479:
                x -= 14.5
            pine_stand(m, (x, y, p.elevation(y) - 2.131), rng.uniform(7.71, 15.37), rng, 3)
        for j in range(22):
            y = -42.117 + 4.018 * j
            x = s * rng.uniform(14.37, 24)
            if s < 0 and -4.1 < y < 7.94:
                x -= 12.964
            boulder(m, "basalt", (x, y, p.elevation(y)), (2.063, 3.077, rng.uniform(1.46, 3.71)), rng, sides=13)
        for i in range(10):
            d = -39.176 + i * 7.37
            x = s * 9.541
            if (s == 1 and abs(d - 11.1) < 4.1) or (s < 0 and -3.2 < d < 8):
                continue
            tent(
                m,
                (x, d, p.elevation(d) - 0.036),
                1.84 + 0.352 * sin(i * 0.78),
                shade="sandFlax" if i % 2 else "moonFlax",
            )
            lantern(
                m, (x - s * 1.46, d - 2.137, p.elevation(d) + 1.713), 0.79, shade="lamp", illuminated=(i % 2 == 1)
            )
            m.pole(
                "cedar",
                (x - s * 1.46, d - 2.137, p.elevation(d) - 0.41),
                (x - s * 1.46, d - 2.137, p.elevation(d) + 2.171),
                0.043,
                sides=8,
            )
        for y in (-34.6, -18.91, -7.27, 2.71, 15.871, 26.271):
            x = s * (5.871 + 0.37 * sin(0.37 * y))
            if s < 0 and 1 < y < 4:
                continue
            standard(m, x, y, p.elevation(y), s, cloth="banner", height=4.27, span=0.974)
    tent(m, (-0.671, 35.717, p.elevation(26)), 5.267, command=True)
    for x, y in ((-4.8, -13.77), (-4.74, 6.71), (6.17, 11.34), (-4.43, 23.77)):
        pit(m, x, y, p.elevation(y), rng)


def alert(m, x, d, z, rng):
    """The warning travels outward. No intruder is placed in the pass."""
    whirlpool(m, (x, d, z + 8.473), 7.146, 8.471, "flow")
    m.rim("verdigris", (x, d - 0.517, z + 8.473), 7.441, 0.354, width=1.139, sides=137)
    m.rim("silver", (x, d - 0.791, z + 8.473), 7.117, 0.081, width=1.169, sides=127)
    for s in (-1, 1):
        column(m, x + 8.1 * s, d, z, 12.14, 0.791, timber="midnight", metal="gold", stone="jet")
    first = len(m.points)
    ring_seal(m, (x, d - 1.217, z + 8.472), 8.97, key="warningWire", count=19, vertical=True)
    for k in range(first, len(m.points)):
        m.chart[k] = (0.003, 0.5)
    for j in range(27):
        a = j * tau / 27
        # Swords rise out of the canopy over the whole watch.
        u = x + 11.413 * cos(a)
        v = d - 4.881 + 12.33 * sin(a)
        h = z + 8.61 + 1.31 * sin(3.0 * a)
        root = (u, v, h)
        blade(m, root, (-0.077 * cos(a), -0.077 * sin(a), -1), scale=1.94, guard="bronze")
        first = len(m.points)
        m.hoop("warningWire", root, 0.323, 0.031, sides=21)
        for k in range(first, len(m.points)):
            m.chart[k] = (0.041 * j, 0.7)
        previous = len(m.points)
        b = (j + 1) * tau / 27
        end = (x + 11.413 * cos(b), d - 4.881 + 12.33 * sin(b), z + 8.61 + 1.31 * sin(3 * b))
        m.cable("warningWire", [Vector(root).lerp(Vector(end), i / 12) for i in range(13)], 0.018, sides=6)
        for k in range(previous, len(m.points)):
            m.chart[k] = (0.041 * (j + (k - previous) / max(1, len(m.points) - previous)), 0.1)
    # A second group crosses the tents. Only the warning light reaches
    # the ground, not a blade or an invisible combat hit.
    for j in range(9):
        a = 0.789 * j
        root = (5.779 * cos(a), -16.341 + 4.141 * j, z + 7.171 + 0.719 * sin(2.1 * a))
        blade(m, root, (0.046, 0.171, -1), scale=1.633, guard="silver")
        first = len(m.points)
        m.hoop("warningWire", root, 0.363, 0.037, sides=26)
        for k in range(first, len(m.points)):
            m.chart[k] = (0.103 * j, 0.37)
    light("Pass | cold spill", (x + 5.473, d - 1.073, z + 4.113), 21.37, color=(0.411, 0.581, 1.516), landmark=True)
    light("Camp | cold spill", (0.714, 2.11, z + 6.41), 9.673, color=(0.471, 1.041, 1.283))


def sentry(tag, xyz, yaw, start, rng):
    """Separate sole contacts, rising pelvis, tilting head and anchored
    hem. The opening pose lets both feet lie across the rush mat."""
    x, d, z = xyz
    keys = [
        (0, 0.377, 0),
        (start, 0.377, 0),
        (start + 0.167, 0.351, 0.226),
        (start + 0.419, 0.623, 0.291),
        (start + 0.717, 1.037, 0.043),
        (start + 0.931, 0.971, -0.036),
        (start + 1.141, 1, 0),
        (LENGTH, 1, 0),
    ]
    hem = gather(tag + " | unfolding robe", xyz, [(t, u) for t, u, _ in keys])
    axis = Vector((cos(yaw), sin(yaw), 0))
    root = joint(
        tag + " | rise",
        (x, d, z + 0.979),
        [(t, (0, 0, 0.979 * (u - 1)), Quaternion(axis, angle).to_euler()) for t, u, angle in keys],
    )
    neck = joint(
        tag + " | woken",
        (x, d, z + 1.431),
        [
            (0, STILL, (0.161, 0.073, 0.051)),
            (start, STILL, (0.161, 0.073, 0.051)),
            (start + 0.173, STILL, (-0.137, -0.171, 0.441)),
            (start + 1.37, STILL, (0.011, -0.37, -0.173)),
            (start + 2.49, STILL, (0.143, -0.171, 0.631)),
            (start + 4.21, STILL, (-0.041, -0.267, -0.539)),
            (LENGTH, STILL, (0.141, -0.11, 0.14)),
        ],
        parent=root,
    )
    feet = {}
    wrists = {}
    for s in (-1, 1):
        sole = world(xyz, yaw, 1, (s * 0.107, -0.052 + 0.046 * s, 0.057))
        crossed = world((0, 0, 0), yaw, 1, (-0.13 * s, -0.23 + 0.056 * s, 0.074 + 0.053 * s))
        feet[s] = joint(
            f"{tag} | sole {s:+}",
            sole,
            [
                (0, crossed, (0, 0, -s * 1.324)),
                (start, crossed, (0, 0, -s * 1.324)),
                (start + 0.19, crossed * 0.78, (0, 0, -s * 0.713)),
                (start + 0.427, (0, 0, 0.003), STILL),
                (start + 0.713, STILL, STILL),
                (LENGTH, STILL, STILL),
            ],
        )
        elbow = world(xyz, yaw, 1, (0.265 * s, -0.077, 1.101))
        wrists[s] = joint(
            f"{tag} | cuff {s:+}",
            elbow,
            [
                (0, STILL, (-0.19, 0.037, 0.031)),
                (start, STILL, (-0.19, 0.037, 0.031)),
                (start + 0.471, STILL, (-0.04, 0.31 * s, 0.214 * s)),
                (start + 0.91, STILL, (0.13, 0.036, 0.313 * s)),
                (start + 1.81, STILL, (-0.311, 0.117, -0.079 * s)),
                (LENGTH, STILL, (-0.16, 0.11, -0.16 * s)),
            ],
            parent=root,
        )
    attendant(
        tag,
        xyz,
        yaw,
        rng,
        role="porter",
        height=1.69,
        coat="indigo",
        trim="brocade",
        together=True,
        waist=root,
        hem=hem,
        neck=neck,
        feet=feet,
        wrists=wrists,
    )


def runner(rng, z):
    xyz = (4.573, 5.57, z)
    mark = (3.473, 28.191, z)
    arrival = 11.727
    body, feet, yaw = approach("Report", xyz, mark, 5.173, arrival, 24, heave=0.073, lift=0.231)
    target = gaze_at(mark[0], mark[1], (1.37, 29.71))
    turn = (target - yaw + pi) % tau - pi
    plant = joint(
        "Report | turn to the commander",
        mark,
        [
            (0, STILL, STILL),
            (arrival - 0.27, STILL, STILL),
            (arrival + 0.233, STILL, (0, 0, 0.641 * turn)),
            (arrival + 0.616, STILL, (0, 0, turn)),
            (LENGTH, STILL, (0, 0, turn)),
        ],
    )
    bind(body, plant)
    for sole in feet.values():
        bind(sole, plant)
    waist = joint(
        "Report | bow",
        world(xyz, yaw, 1, (0, 0, 0.961)),
        [
            (0, STILL, (-0.151, 0, 0)),
            (5.113, STILL, (-0.151, 0, 0)),
            (5.89, STILL, (-0.293, 0.016, 0)),
            (11.413, STILL, (-0.241, 0, 0.016)),
            (11.961, STILL, (-0.107, 0.016, 0.047)),
            (12.613, STILL, (-0.591, -0.016, 0)),
            (13.431, STILL, (-0.357, -0.013, 0)),
            (14.41, STILL, (-0.174, 0.021, 0)),
            (LENGTH, STILL, (-0.117, 0.003, 0)),
        ],
        parent=body,
    )
    neck = joint(
        "Report | across the camp",
        world(xyz, yaw, 1, (0, 0, 1.483)),
        [
            (0, STILL, (0.017, -0.071, 0.11)),
            (1.46, STILL, (0.113, 0.071, 0.941)),
            (4.331, STILL, (0.143, -0.017, 0.031)),
            (10.917, STILL, (0.13, -0.161, 0.241)),
            (12.556, STILL, (-0.18, 0.079, 0.123)),
            (LENGTH, STILL, (-0.036, 0.119, 0.137)),
        ],
        parent=waist,
    )
    wrists = {}
    for s in (-1, 1):
        elbow = world(xyz, yaw, 1, (s * 0.265, -0.077, 1.101))
        keys = [(0, STILL, STILL), (5.024, STILL, STILL)]
        for i in range(25):
            keys.append(
                (5.173 + i * (arrival - 5.173) / 24, STILL, (1.163 + 0.467 * s * (-1) ** i, 0.061 * s, 0.117 * s))
            )
        keys.extend(
            [
                (12.171, STILL, (1.397, 0.341 * s, 0.07 * s)),
                (12.641, STILL, (1.617, -0.316 * s, -0.297 * s)),
                (LENGTH, STILL, (1.483, -0.241 * s, -0.16 * s)),
            ]
        )
        wrists[s] = joint(f"Report | arm {s:+}", elbow, keys, parent=waist)
    for part in attendant(
        "Messenger",
        xyz,
        yaw,
        rng,
        role="porter",
        height=1.69,
        coat="teal",
        trim="hemp",
        together=False,
        neck=neck,
        feet=feet,
        waist=waist,
        wrists=wrists,
    ):
        if not part.parent:
            bind(part, body)


def night_camp(p, rng):
    clip(LENGTH, (0.31, 10.31, 3.47), 30.7, still=13.42)
    watershed(rng, base=-4.147, radii=(62.3, 137.14, 251.7), heights=(54, 102, 191), surface="basalt", window=0.217)
    m = Model("Camp | midnight watch")
    tent_ground(m, p, rng)
    provisions(m, p, rng)
    z = p.elevation(10)
    alert(m, -16.14, 3.614, z, rng)
    weather(m, "stars", ((-29, 37), (-43, 39), (2.43, 17.37)), 587, 0.021, rng)
    for i, (x, d, start) in enumerate(GUARDS):
        h = z + 0.057
        m.lathe("hemp", (x, d, z), [(0.629, 0.006), (0.66, 0.031), (0.641, 0.056)], sides=31)
        for k in range(7):
            m.hoop("tanned", (x, d, z + 0.054), 0.093 + k * 0.089, 0.007, sides=23)
        sentry(f"Guard {i}", (x, d, h), gaze_at(x, d, (-0.71, d - 6.191)), start, rng)
    m.build()
    runner(rng, z)
    pivot = (1.37, 29.71, z)
    neck = joint(
        "Coalition | the report",
        (1.37, 29.71, z + 1.471),
        [
            (0, STILL, STILL),
            (10.33, STILL, (0, 0.126, 0.317)),
            (11.913, STILL, (-0.037, -0.061, 0.083)),
            (13.147, STILL, (0.174, 0.11, -0.133)),
            (13.671, STILL, (-0.114, 0.037, 0.009)),
            (14.316, STILL, (0.083, 0.121, 0.041)),
            (LENGTH, STILL, (0.03, 0.11, 0.11)),
        ],
    )
    attendant(
        "Chen | camp",
        pivot,
        gaze_at(pivot[0], pivot[1], (3.473, 28.191)),
        rng,
        role="porter",
        neck=neck,
        ranked=True,
        coat="indigo",
        trim="brocade",
        height=1.792,
        together=True,
    )
    light("Camp | tent light", (0.47, 29.71, z + 2.817), 4.361, color=(1.427, 0.616, 0.221), landmark=True)
    examine("signal", (-2.741, -4.361, z + 1.511), (-4.814, -2.13, z + 0.956), 43.76)
    examine("report", (0.471, 25.017, z + 1.621), (2.421, 29.039, z + 0.983), 36.73)
