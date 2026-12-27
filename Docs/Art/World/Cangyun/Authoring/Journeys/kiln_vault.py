"""Exposed barrel vault in a cut bank. The plug is only partly excavated."""

from math import pi, sin, cos, sqrt
from geometry import Model, light
from mathutils import Euler, Vector
from stonework import boulder
from garden import blades, tuft, tree
from broadcast import BASE

FLOOR = BASE.z
THROAT = 19.027
RISE = 1.471
INNER = 2.111
OUTER = 2.997
FIRED = ("kilnClay", "kilnBrick", "cinder", "kilnClay", "kilnBrick", "kilnSmoke")


def voussoir(m, key, x, y, z, a, b, r, h, depth):
    """A wedge is thick enough to see both its intrados and the back course."""

    def pt(d, t, u):
        return m.point((x + u * cos(t), y + d, z + u * sin(t)))

    courses = []
    for d in (0, depth):
        courses.append([pt(d, t, u) for t, u in ((a, r), (a, h), (b, h), (b, r))])
    front, back = courses
    m.face(key, *front)
    m.face(key, *reversed(back))
    m.join(key, back, front)


def vault(m, rng):
    height = FLOOR + RISE
    for j in range(16):
        depth = 0.647 if j < 3 else 0.884
        d = THROAT + min(j, 3) * 0.647 + max(0, j - 3) * 0.884
        for k in range(31):
            a = k * pi / 31
            # The first row is fire-stained in the middle of the arch.
            key = rng.choice(FIRED) if j < 3 else rng.choice(("kilnSmoke", "coal", "cinder"))
            if j == 0 and 11 <= k <= 19:
                key = rng.choice(("kilnSmoke", "cinder"))
            voussoir(
                m,
                key,
                0,
                d + rng.uniform(-0.017, 0.021),
                height,
                a + 0.0013,
                a + pi / 31 - 0.0013,
                INNER + rng.uniform(-0.029, 0.014),
                INNER + 0.367,
                depth + 0.016,
            )
        for s in (-1, 1):
            for row in range(8):
                m.box(
                    rng.choice(FIRED) if j < 3 else "kilnSmoke",
                    (s * (INNER + 0.171), d + depth / 2 + 0.011, FLOOR + (row + 0.5) * RISE / 8),
                    (0.342, depth - 0.005, RISE / 8 - 0.006),
                )
    for row in range(2):
        n = 38 + row * 7
        for i in range(n):
            r = INNER + 0.364 + row * 0.264
            voussoir(
                m,
                rng.choice(FIRED),
                0,
                THROAT - 0.097 - 0.046 * row + rng.uniform(-0.022, 0.014),
                height,
                i * pi / n + 0.001,
                (i + 1) * pi / n - 0.001,
                r,
                r + 0.257,
                1.048,
            )
    for s in (-1, 1):
        for row in range(9):
            m.box(
                rng.choice(FIRED),
                (s * (INNER + 0.628), THROAT + 0.284, FLOOR + (row + 0.5) * RISE / 9),
                (0.512, 0.821, RISE / 9 - 0.007),
            )
    m.panel("kilnSmoke", (0, 25.3, FLOOR - 0.317), (6.24, 18.4, 0.615), spacing=0.394)
    m.box("coal", (0, 32.152, FLOOR + 2.67), (6.01, 0.621, 5.48))
    for i in range(76):
        d = rng.uniform(21.281, 30.037)
        s = rng.choice((-1, 1))
        boulder(m, "kilnSmoke", (s * rng.uniform(1.41, 2.37), d, FLOOR), (0.434, 0.517, 0.31), rng)
    # The cameras cannot reveal a painted black backdrop through the break.
    for y, w in ((18.633, 3.673), (21.718, 4.27), (25.173, 1.781)):
        light(
            "Old kiln | bounce",
            (-0.681, y, FLOOR + 1.471),
            w,
            color=(1.17, 0.598, 0.303) if y < 20 else (0.483, 0.352, 0.292),
        )
    light(
        "Old kiln | broken opening",
        (1.811, 16.317, FLOOR + 3.417),
        7.11,
        color=(1.149, 0.673, 0.461),
        landmark=True,
    )


def brick_plug(m, rng):
    """Missing courses describe an asymmetric breach, shedding bricks at the foot."""
    dy = THROAT + 0.486
    # Retain the upper bond. The opening is cut through the right half
    # of the plugged entrance, leaving a waist-high mound in front.
    widths = (0, 0, 0, 0.112, 0.423, 0.787, 1.014, 1.187, 1.246, 1.163, 0.978, 0.821, 0.612, 0.346, 0.1)
    for i in range(21):
        h = 0.173 * (i + 0.5)
        half = sqrt(max(0, INNER**2 - max(0, h - RISE) ** 2))
        opening = widths[i] if i < len(widths) else 0
        for j in range(-8, 9):
            x = 0.358 * (j + 0.5 * (i % 2))
            if abs(x) > 0.037 + half:
                continue
            u = x - 0.363 - 0.12 * sin(1.37 * i)
            if abs(u) < opening:
                continue
            chipped = abs(u) < opening + 0.411 and i < len(widths)
            key = rng.choice(FIRED)
            a = rng.uniform(-0.217, 0.261) if chipped else 0.004 * sin(i * j)
            m.box(key, (x, dy + rng.uniform(-0.067, 0.082), FLOOR + h), (0.345, 0.536, 0.164), a)
            if chipped:
                boulder(
                    m,
                    key,
                    (x - 0.146 * (1 if u > 0 else -1), dy - 0.126, FLOOR + h),
                    (0.117, 0.173, 0.079),
                    rng,
                    sides=7,
                )
    for i in range(253):
        u = rng.uniform(-3.537, 3.407)
        d = rng.uniform(15.68, 19.617)
        radius = 0.057 + 0.193 * rng.random() ** 2
        lift = max(0, 1 - abs(u - 0.271) / 2.17 - abs(d - 18.643) / 2.017)
        h = FLOOR - 0.016 + 0.659 * lift
        if i % 7 == 0:
            first = len(m.points)
            tilt = Euler((rng.uniform(-0.41, 0.41), rng.uniform(-0.36, 0.311), rng.uniform(0, pi))).to_matrix()
            m.box(rng.choice(FIRED), (0, 0, 0), (0.342, 0.334, 0.172))
            for k in range(first, len(m.points)):
                m.points[k] = tuple(Vector((u, d, h + 0.074)) + tilt @ Vector(m.points[k]))
        else:
            boulder(m, rng.choice(FIRED), (u, d, h), (radius, radius * 0.951, radius * 0.626), rng)
    for j in range(9):
        boulder(
            m,
            "kilnBank",
            (rng.uniform(-0.97, 1.32), rng.uniform(18.211, 19.181), FLOOR - 0.071),
            (0.987, 1.217, 0.51),
            rng,
            sides=17,
        )


def brow(x):
    """A bank eroded by several drainage channels, rounded over onto the turf."""
    return (
        FLOOR
        + 5.427
        + 1.511 * abs(sin(0.249 * x + 0.21))
        + 0.737 * cos(0.523 * x - 0.717)
        + 0.27 * sin(1.31 * x)
        + 0.11 * cos(3.941 * x)
    )


def strata(m, rng):
    # The first row disappears inside the springing of the arch. Outside the
    # jambs the same surface descends below grade. Irregular contours mask
    # the seam between a cutting and the older soil above the vault.
    xs = sorted(
        {0.167 * i for i in range(-173, 174)}
        | {s * x for s in (-1, 1) for x in (2.191, 2.316, 2.41, 2.48, 2.52, 2.57, 2.65, 2.733)}
    )
    last = []
    for j in range(51):
        t = min(1, j / 36)
        run = max(0, (j - 36) / 14)
        row = []
        for x in xs:
            opening = sqrt(max(0, 2.682**2 - x * x))
            low = FLOOR + RISE + opening - 0.097 if abs(x) < 2.611 else FLOOR - 0.37
            arch = brow(x)
            h = low + (arch - low) * t
            free = min(1, max(0, (abs(x) - 2.69) / 3.971))
            u = x + free * (0.083 * sin(h * 3.67 + 0.716 * x) + 0.33 * cos(0.61 * h + 0.526 * x))
            # Catch earth in the shallow furrows. A second, much finer
            # scale breaks up the hard edge of the deposits.
            a = sin(1.571 * x + 0.19 * h) + 0.27 * cos(3.857 * x + 0.91 * h) + 0.171 * sin(7.11 * x - 1.713 * h)
            seam = (0.167 + 0.261 * free) * abs(a) ** 0.77
            gravel = (
                0.042 * sin(x * 8.817 + 1.571 * h) + 0.031 * cos(3.127 * x - 7.341 * h) + rng.uniform(-0.039, 0.039)
            )
            retreat = 1.516 * t * t + 2.381 * t**8 + 13.911 * run
            d = (
                THROAT
                + 0.037
                + seam
                + gravel
                + retreat
                + free * (-1.616 + 0.761 * sin(0.717 * x) + 0.561 * cos(0.237 * x))
            )
            d += free * (0.219 * sin(1.47 * h + 0.163 * x) + 0.071 * sin(6.713 * h + 0.491 * x))
            h += 0.396 * sin(run * 4.513) + 0.119 * cos(0.67 * x + 5 * run) * run + gravel
            row.append(m.point((u, d, h)))
        if last:
            m.band("kilnLoess" if j < 33 else "kilnMarl" if j < 37 else "fern", last, row, smooth=True)
        last = row
    for i in range(95):
        x = rng.uniform(-23, 23)
        z = brow(x)
        d = THROAT + 3.814 + (1.5 if abs(x) < 3 else 0.31)
        boulder(m, "moss", (x, d, z - 0.24), (1.237, 1.674, rng.uniform(0.421, 0.81)), rng, sides=14)
        tuft(m, (x, d, z + 0.139), (0.913, 1.031, 0.727), rng, density=14, fine=True)
        if i % 6 == 0:
            tree(m, (x, d + 0.49, z - 0.771), rng.uniform(2.613, 5.137), rng, full=False)
        for k in range(4):
            blades(m, (x + rng.uniform(-0.51, 0.51), d - 0.813, z - 0.029), rng.uniform(0.279, 0.78), rng, stems=8)
        if abs(x) > 3.16:
            for j in range(4):
                a = x + rng.uniform(-0.47, 0.413)
                r = rng.uniform(0.228, 0.814)
                boulder(
                    m,
                    "kilnBank" if j < 3 else "moss",
                    (a, 18.351 + rng.uniform(-1.37, 0.271), FLOOR - 0.1),
                    (r * 0.871, r * 1.237, r * 0.873),
                    rng,
                )
            for j in range(7):
                y = rng.uniform(16.47, 18.49)
                blades(
                    m, (x + rng.uniform(-0.47, 0.413), y, FLOOR - 0.047), rng.uniform(0.191, 0.714), rng, stems=9
                )


def cut_bank(m, rng):
    """Continuous eroded crown above the vault, without a wall across the opening."""
    ridge = FLOOR + RISE
    strata(m, rng)
    for i in range(47):
        # Vines and fine roots over the rim, with irregular clumps of leaves.
        a = rng.uniform(0.141, pi - 0.137)
        x = (OUTER - 0.037) * cos(a)
        z = ridge + (OUTER - 0.037) * sin(a)
        y = THROAT - 0.181
        q = rng.uniform(0.27, 1.511)
        line = []
        for k in range(12):
            v = k / 11
            line.append(
                (
                    x - 0.324 * v * cos(a) + 0.028 * sin(1.331 * k),
                    y + 0.407 * (1 - v) ** 9 - 0.008 * sin(0.713 * k),
                    z - q * v,
                )
            )
        m.cable("bark", line, rng.uniform(0.004, 0.013), end_radius=0.001, sides=5)
        if i % 3 == 0:
            for j in (1, 3, 5, 7):
                tuft(m, line[j], (0.137, 0.081, 0.177), rng, density=5)
    for i in range(74):
        x = rng.uniform(-10, 11)
        r = rng.uniform(0.24, 1.61)
        if abs(x) < 3.91:
            continue
        boulder(m, "moss", (x, 18.711, FLOOR + 0.113), (r, r, r * 0.913), rng)


def firing_chamber(rng):
    stone = Model("Kiln | masonry arch and fire passage")
    vault(stone, rng)
    brick_plug(stone, rng)
    stone.build()
    bank = Model("Kiln | cut bank and roots")
    cut_bank(bank, rng)
    bank.build()
