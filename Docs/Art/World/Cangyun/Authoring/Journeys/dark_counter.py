"""The clock reads from the side where the visitor stands (+X).
A small radius catches a rim along the phone, even in the dark room."""

from math import cos, pi, sin

from geometry import light


def slab(m, key, x, y, z, a, b, radius, h):
    # a, b are half extents. Round the four corners in plan; leave a
    # separate lapped ring along the glass for the grazing reflection.
    last = None
    for offset, depth in ((0.00053, 0), (0, h * 0.21), (0, h * 0.79), (0.00053, h)):
        ring = []
        for i, (u, v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(9):
                t = (i + j / 8) * pi * 0.5
                ring.append(
                    m.point(
                        (
                            x + u * (a - radius) + (radius - offset) * cos(t),
                            y + v * (b - radius) + (radius - offset) * sin(t),
                            z + depth,
                        )
                    )
                )
        if last:
            m.band(key, last + [last[0]], ring + [ring[0]], smooth=True)
        else:
            m.face(key, *reversed(ring))
        last = ring
    m.face(key, *last)


def phone(m, x, y, z):
    slab(m, "blackSteel", x, y, z, 0.082, 0.041, 0.0091, 0.0091)
    slab(m, "ink", x, y, z + 0.0091, 0.0807, 0.0397, 0.0083, 0.00091)
    slab(m, "porcelain", x, y, z + 0.01001, 0.0787, 0.0377, 0.0077, 0.00084)
    for t in (-0.033, -0.011):
        m.box("silver", (x + t, y + 0.0413, z + 0.0047), (0.016, 0.001, 0.0037))
    m.box("silver", (x + 0.006, y - 0.0413, z + 0.0047), (0.021, 0.001, 0.0037))
    m.box("ink", (x + 0.0823, y, z + 0.0043), (0.0008, 0.0081, 0.0031))
    for side in (-1, 1):
        for i in range(5):
            a = y + side * (0.015 + 0.0031 * i)
            m.pole("ink", (x + 0.081, a, z + 0.0043), (x + 0.08241, a, z + 0.0043), 0.00091, sides=8)
    glass = z + 0.01085
    slab(m, "ink", x - 0.071, y, glass, 0.0027, 0.0097, 0.00237, 0.00063)
    m.pole(
        "blackSteel",
        (x - 0.071, y - 0.005, glass + 0.00062),
        (x - 0.071, y - 0.005, glass + 0.00083),
        0.00183,
        sides=16,
    )
    m.pole(
        "cobalt",
        (x - 0.071, y - 0.005, glass + 0.00083),
        (x - 0.071, y - 0.005, glass + 0.00097),
        0.00127,
        sides=16,
    )
    m.box("oyster", (x - 0.071, y + 0.0021, glass + 0.00081), (0.00061, 0.0073, 0.00029))
    m.box("oyster", (x + 0.074, y, glass + 0.00021), (0.0011, 0.026, 0.00029))
    # Looking along -X, +Y is to the right on screen. Use one continuous
    # strand for each rounded zero and two arcs for the three.
    h = glass + 0.00091
    for k, v in enumerate((-0.024, -0.009, 0.009, 0.024)):
        if k == 1:
            for side in (-1, 1):
                arc = []
                for j in range(25):
                    a = pi * j / 24
                    arc.append(
                        (x - 0.019 + side * 0.00471 + 0.00471 * cos(a), y + v - 0.00037 + 0.00483 * sin(a), h)
                    )
                arc.extend([(x - 0.019 + side * 0.00471 - 0.0044, y + v - 0.00371, h)])
                m.cable("strikeCold", arc, 0.00074, sides=7)
            m.pole(
                "strikeCold",
                (x - 0.00957, y + v - 0.00039, h),
                (x - 0.00993, y + v - 0.00383, h),
                0.00074,
                sides=7,
            )
        else:
            arc = []
            for side in (1, -1):
                for j in range(17):
                    a = (j / 16 - 0.5) * pi
                    arc.append(
                        (x - 0.019 + side * (0.0048 + 0.0046 * cos(a)), y + v + side * 0.0046 * sin(a), h)
                    )
            m.cable("strikeCold", arc, 0.00071, closed=True, sides=7)
    for side in (-1, 1):
        m.cushion(
            "strikeCold", (x - 0.019 + side * 0.0033, y, h), (0.00104, 0.00104, 0.00057), loops=5, sides=11
        )
    # Reception bars, battery, and a very dim reflected arc along the
    # lower glass. Leave the wall switch and the desk lamp unlit.
    for i in range(4):
        m.box(
            "enamel",
            (x - 0.066 - i * 0.00043, y - 0.031 + 0.00177 * i, h),
            (0.0017 + i * 0.00087, 0.0011, 0.00071),
        )
    m.box("enamel", (x - 0.067, y + 0.026, h), (0.0031, 0.0087, 0.00071))
    m.box("enamel", (x - 0.067, y + 0.031, h), (0.0011, 0.001, 0.00071))
    for s in (-1, 1):
        m.cable(
            "teal",
            [(x + 0.031 + 0.013 * sin(t * pi / 34), y + 0.035 * (t / 17 - 1), h - 0.0001) for t in range(35)]
            if s < 0
            else [
                (x + 0.042 + 0.007 * cos(t * pi / 17), y + 0.035 * (t / 17 - 1), h - 0.0001) for t in range(35)
            ],
            0.00051,
            sides=6,
        )
    light("Clock spill", (x, y, glass + 0.17), 0.013, color=(0.317, 0.547, 0.877), landmark=True)


def shelf(m, x, y, z):
    for h in (0.041, 0.537, 1.057, 1.521, 2.037, 2.511):
        m.box("walnut", (x, y, z + h), (0.447, 3.371, 0.039))
    for k in range(5):
        m.box("ebony", (x, y + 0.831 * (k - 2), z + 1.261), (0.437, 0.039, 2.477))
    for r, h in enumerate((0.062, 0.558, 1.078, 1.542, 2.058)):
        for i in range(4):
            d = y + 0.831 * (i - 1.5)
            if (r + i) % 4 == 1:
                for j in range(2):
                    m.box("linen", (x + 0.013, d, z + h + 0.083 + 0.17 * j), (0.377, 0.687, 0.163))
                    m.box("ebony", (x + 0.207, d, z + h + 0.083 + 0.17 * j), (0.011, 0.117, 0.033))
                continue
            for j in range(10 - (i + 2 * r) % 4):
                height = 0.21 + 0.107 * abs(sin(3 * r + i + 0.61 * j))
                b = d - 0.337 + j * 0.067
                key = ("ink", "walnut", "hemp", "teal", "ebony", "wornFloor")[(r * 7 + i * 3 + j) % 6]
                m.box(key, (x + 0.043, b, z + h + 0.5 * height), (0.273, 0.061, height))
                for fraction in (0.117, 0.819):
                    m.box("linen", (x + 0.181, b, z + h + height * fraction), (0.003, 0.057, 0.009))
                m.box("hemp", (x + 0.181, b, z + h + height * 0.63), (0.003, 0.021, 0.061))


def objects(m, x, y, z):
    # Bottle, lidded jar, mug with handle, scattered keys and a charging lead.
    for a, b, s, key in (
        (-0.73, -1.1, 1.0, "enamel"),
        (-0.617, -0.91, 0.81, "blueglass"),
        (-0.731, -0.73, 0.53, "porcelain"),
    ):
        m.put(
            key,
            (x + a, y + b, z),
            (0, 0, 1),
            [(0.049 * s, 0), (0.051 * s, 0.117 * s), (0.023 * s, 0.179 * s), (0.024 * s, 0.211 * s)],
            sides=23,
        )
        m.pole("iron", (x + a, y + b, z + 0.211 * s), (x + a, y + b, z + 0.233 * s), 0.026 * s, sides=17)
    a, b = x + 0.317, y + 0.31
    m.put(
        "powder",
        (a, b, z),
        (0, 0, 1),
        [(0.039, 0), (0.047, 0.013), (0.051, 0.127), (0.049, 0.133), (0.045, 0.132), (0.042, 0.016)],
        sides=33,
    )
    m.pole("broth", (a, b, z + 0.091), (a, b, z + 0.097), 0.043, sides=27)
    m.rim("powder", (a, b + 0.047, z + 0.073), 0.033, 0.0061, angle=pi / 2, width=1.173, sides=27)
    m.hoop("silver", (x + 0.219, y - 0.129, z + 0.003), 0.019, 0.00147, sides=37)
    for i, a in enumerate((0.317, 1.713)):
        u = x + 0.219 + 0.048 * cos(a)
        v = y - 0.129 + 0.048 * sin(a)
        m.box("silver", (u, v, z + 0.003 + 0.001 * i), (0.061, 0.009, 0.0027), a)
        m.box("ink", (u - 0.021 * cos(a), v - 0.021 * sin(a), z + 0.004 + 0.001 * i), (0.019, 0.023, 0.004), a)
    cord = [
        (x - 0.431 + 0.28 * cos(t * 0.77), y + 0.033 + 0.151 * sin(t * 0.77) + 0.006 * t, z + 0.0033)
        for t in range(31)
    ]
    m.cable("ink", cord, 0.0031, sides=7)
    for p in (cord[0], cord[-1]):
        m.box("enamel", p, (0.021, 0.013, 0.0063))
        m.box("silver", (p[0] - 0.013, p[1], p[2]), (0.009, 0.009, 0.0037))
