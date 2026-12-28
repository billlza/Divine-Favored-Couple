"""Roof crowns, apartment balconies and silhouettes on the two banks."""

from math import cos, sin, tau


def round_tower(m, x, y, r, h, rng):
    floors = round(h / 3.37)
    columns = 51
    phase = rng.randrange(40)
    row = []
    for j in range(3):
        t = j * 0.5
        last = row
        row = []
        for k in range(columns + 1):
            a = tau * k / columns
            width = r * (1.0 - 0.137 * t)
            p = x + width * cos(a), y + width * sin(a), t * h
            row.append(m.mapped(p, phase + k, 1.0 - t * floors))
        if last:
            m.band("windowBay", last, row, smooth=True)
    for k in range(0, floors + 1, 2):
        radius = r * (1.0 - 0.137 * k / floors)
        m.hoop("silver" if k != floors - 1 else "sodium", (x, y, k * h / floors), radius, 0.079, sides=columns)
    for j in range(17):
        a = tau * j / 17
        m.pole(
            "cement",
            (x + r * cos(a), y + r * sin(a), 0.0),
            (x + 0.863 * r * cos(a), y + 0.863 * r * sin(a), h),
            0.137,
            sides=6,
        )
    m.lathe(
        "cement",
        (x, y, h),
        [
            (0.859 * r, -0.37),
            (0.937 * r, 0.31),
            (0.937 * r, 1.47),
            (0.731 * r, 2.071),
            (0.519 * r, 2.347),
            (0.519 * r, 5.13),
        ],
        sides=51,
    )
    for z in (0.381, 1.137, 2.157):
        m.hoop("sodium", (x, y, h + z), r * (0.939 if z < 2.0 else 0.731), 0.087, sides=57)
    m.pole("iron", (x, y, h + 5.13), (x, y, h + 19.31), 0.417, 0.133, sides=11)
    m.cushion("airSignal", (x, y, h + 19.47), (0.391, 0.39, 0.53), sides=11)


def balconies(m, x, y, w, d, h):
    floors = max(6, round(h / 3.713))
    for s in (-1, 1):
        u = x + s * (w * 0.5 + 0.417)
        m.box("cement", (u, y, h * 0.5), (0.931, 0.817, h))
        for k in range(1, floors):
            z = h * k / floors
            m.box("concrete", (u, y, z), (1.297, d + 0.313, 0.23))
            m.box("slateGlass", (u + s * 0.577, y, z + 0.561), (0.113, d + 0.331, 0.861))
            m.box("silver", (u + s * 0.577, y, z + 1.039), (0.137, d + 0.391, 0.103))
            if k % 4 == 1:
                m.box("sodium", (u + s * 0.61, y, z - 0.139), (0.137, 0.891 * d, 0.121))
        for d0 in (-0.43, -0.21, 0.21, 0.43):
            m.box("concrete", (u, y + d0 * d, h * 0.471), (1.21, 0.137, 0.941 * h))


def duplex(m, x, y, w, d, h, office, rng):
    office(m, x, y, w, d, h * 0.673, rng, trim=False)
    for i, (scale, sink, light) in enumerate(
        ((0.857, 0.739, "blueglass"), (0.69, 0.83, "sodium"), (0.479, 1.0, "slateGlass"))
    ):
        lo = (0.673, 0.739, 0.83)[i] * h
        hi = sink * h
        c = x + 0.5 * (1.0 - scale) * w
        m.box("slateGlass", (c, y, (lo + hi) * 0.5), (w * scale, d * scale, hi - lo))
        for q in range(8):
            a = lo + (hi - lo) * q / 8
            m.box(light if q == 0 else "concrete", (c, y, a), (w * scale + 0.27, d * scale + 0.27, 0.179))
        for j in range(7):
            v = y + scale * d * (j / 6 - 0.5)
            for side in (-1, 1):
                u = c + 0.5 * side * w * scale
                m.box("iron", (u, v, (lo + hi) * 0.5), (0.23, 0.21, hi - lo))
    m.box("cement", (x + w * 0.26, y, h + 0.31), (w * 0.507, d * 0.53, 0.671))
    m.cushion("airSignal", (x + w * 0.26, y, h + 1.17), (0.331, 0.331, 0.61), sides=9)


def crown(m, x, y, w, d, h, rng):
    # Several crowns begin close to the upper floor and narrow in tiers.
    level = h + 0.373
    angle = rng.choice((-1, 1)) * 0.073
    rib = rng.choice(("blueglass", "sodium", "silver", "amberglass"))
    for j in range(4):
        span = 0.77 - 0.113 * j
        a = angle * j
        m.box("cement", (x, y, level + 1.327), (w * span, d * span, 2.73), a)
        m.box(rib, (x, y, level + 2.713), (w * span + 0.173, d * span + 0.137, 0.237), a)
        level += 2.83
    for s in (-1, 1):
        m.pole("silver", (x, y + s * d * 0.13, level - 0.31), (x, y + s * d * 0.13, level + 3.17), 0.147, 0.097)
        m.cushion("airSignal", (x, y + s * d * 0.13, level + 3.217), (0.31, 0.31, 0.319), sides=9)


def upper_garden(m, x, y, h, office, rng):
    for s in (-1, 1):
        u = x + s * 11.31
        office(m, u, y, 12.171, 21.93, h, rng)
        for k in range(2):
            w = y + (2 * k - 1) * 11.09
            m.box("silver", (u, w, h * 0.5), (1.117, 0.317, h))
            m.box("sodium", (u, w + s * 0.171, h * 0.5), (0.177, 0.163, h))
    for z in (h * 0.441, h * 0.667, h - 7.31):
        m.box("concrete", (x, y, z), (17.31, 9.17, 5.31))
        m.box("slateGlass", (x, y, z + 0.31), (17.31, 9.271, 3.731))
        for s in (-1, 1):
            m.box("sodium", (x, y + 4.717 * s, z + 1.931), (17.317, 0.17, 0.17))
            for k in range(13):
                m.box("cement", (x - 8.317 + 1.37 * k, y + 4.717 * s, z), (0.23, 0.37, 5.713))
    m.box("cement", (x, y, h + 1.57), (37.73, 24.17, 3.717))
    m.box("iron", (x, y, h + 3.63), (36.91, 23.73, 0.517))
    for j in range(11):
        for s in (-1, 1):
            m.cushion("airSignal", (x - 17.0 + j * 3.4, y + s * 11.7, h + 4.037), (0.219, 0.217, 0.281), sides=9)
    for side in (-1, 1):
        d = y + side * 8.31
        m.pole("silver", (x + side * 4.73, d, h - 17.0), (x - side * 4.73, d, h + 0.5), 0.473, sides=12)
