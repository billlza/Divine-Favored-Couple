"""The masons' pair outside the original office. Curl ridges, the lion
paws and the ball are modelled in the same local space as the carved block.
The plinth ornaments and poses are staging choices for the street."""

from math import sin, cos, tau, pi
from geometry import Model
from felines import rigid


def curl(m, root, r, turn):
    x, y, z = root
    points = []
    for j in range(19):
        t = j / 18
        a = t * 2.08 * pi * turn
        points.append(
            (x + 0.894 * r * cos(a) * (1 - 0.73 * t), y - 0.621 * r * t, z + 0.83 * r * sin(a) * (1 - 0.73 * t))
        )
    m.cable("quartz", points, 0.27 * r, end_radius=0.143 * r, sides=6)


def mask(m, x, y, z, k, direction):
    def at(a, b, c):
        return (x + k * a, y + k * b, z + k * c)

    def mass(key, c, s):
        m.cushion(key, at(*c), tuple(k * d for d in s), sides=19, loops=11)

    mass("shingle", (0, 0, 0), (0.459, 0.38, 0.38))
    mass("stone", (0, -0.277, -0.021), (0.207, 0.193, 0.185))
    mass("coal", (0, -0.469, -0.059), (0.16, 0.104, 0.078))
    mass("charcoal", (0, -0.374, -0.219), (0.229, 0.106, 0.116))
    mass("shingle", (0, -0.347, -0.309), (0.229, 0.138, 0.094))
    mass("stone", (0, -0.429, -0.246), (0.134, 0.067, 0.047))
    for s in (-1, 1):
        mass("quartz", (0.391 * s, 0.021, 0.246), (0.139, 0.114, 0.131))
        mass("coal", (0.389 * s, -0.081, 0.247), (0.079, 0.041, 0.078))
        mass("shingle", (0.11 * s, -0.415, -0.134), (0.169, 0.119, 0.089))
        mass("ink", (0.087 * s, -0.566, -0.059), (0.036, 0.017, 0.021))
        mass("coal", (0.176 * s, -0.341, 0.076), (0.134, 0.077, 0.12))
        mass("quartz", (0.164 * s, -0.388, 0.08), (0.093, 0.066, 0.084))
        mass("obsidian", (0.153 * s + 0.017 * direction, -0.446, 0.068), (0.051, 0.019, 0.051))
        mass("stone", (0.139 * s, -0.464, 0.089), (0.013, 0.009, 0.014))
        m.cable(
            "stone",
            [
                at(a * s, b, c)
                for a, b, c in [
                    (0.017, -0.396, 0.146),
                    (0.103, -0.418, 0.189),
                    (0.217, -0.361, 0.21),
                    (0.301, -0.307, 0.173),
                    (0.349, -0.263, 0.113),
                    (0.33, -0.309, 0.084),
                ]
            ],
            0.053 * k,
            end_radius=0.019 * k,
            sides=8,
        )
        m.pole(
            "quartz", at(0.172 * s, -0.467, -0.157), at(0.159 * s, -0.476, -0.27), 0.034 * k, 0.009 * k, sides=12
        )
        for j in range(4):
            m.cable(
                "pale",
                [
                    at((0.073 + 0.037 * j) * s, -0.517, -0.141),
                    at((0.261 + 0.016 * j) * s, -0.417, -0.129 - 0.014 * j),
                    at((0.341 + 0.02 * j) * s, -0.336, -0.083 - 0.034 * j),
                ],
                0.011 * k,
                end_radius=0.004 * k,
                sides=6,
            )
    for row in range(3):
        count = (13, 11, 8)[row]
        for i in range(count):
            a = pi * (0.95 - 1.9 * i / (count - 1))
            r = (0.43, 0.401, 0.291)[row]
            h = 0.021 + 0.151 * row + 0.239 * cos(a)
            u = r * sin(a)
            v = 0.086 - 0.321 * cos(a) + 0.034 * row
            size = 0.117 if row < 2 else 0.131
            mass("shingle", (u, v, h), (size, 1.07 * size, size))
            curl(m, at(u, v - 0.094, h), size * k, -1 if u < 0 else 1)
    for j in range(9):
        t = (j - 4) / 4
        m.cable(
            "stone",
            [
                at(0.173 * t, -0.337, -0.284),
                at(0.16 * t, -0.436, -0.381),
                at(0.18 * t, -0.424, -0.486 + 0.041 * abs(t)),
                at(0.16 * t, -0.38, -0.573 + 0.117 * abs(t)),
            ],
            0.036 * k,
            end_radius=0.017 * k,
            sides=8,
        )


def ball(m, x, y, z):
    m.cushion("shingle", (x, y, z), (0.197, 0.197, 0.197), sides=26, loops=19)
    for j in range(6):
        m.rim("pale", (x, y, z), 0.203, 0.009, sides=34, angle=pi * j / 6)
    for i in range(7):
        t = pi * (i + 1) / 8
        m.hoop("quartz", (x, y, z + 0.198 * cos(t)), 0.205 * sin(t), 0.007, sides=33)
    m.cushion("stone", (x, y - 0.194, z), (0.081, 0.029, 0.081), sides=17)
    curl(m, (x, y - 0.214, z), 0.073, 1)


def guardian(x, y, z, side):
    """Handed pair. The raised inner forepaw rests on the ball or cub."""
    m = Model(f"Carved guardian {side}")
    m.box("coal", (0, 0, 0.064), (1.741, 2.061, 0.133))
    for w, d, h, t, key in (
        (1.633, 1.934, 0.141, 0.11, "pale"),
        (1.523, 1.727, 0.417, 0.412, "grey"),
        (1.641, 1.921, 0.641, 0.129, "quartz"),
        (1.577, 1.887, 0.727, 0.076, "pale"),
    ):
        m.box(key, (0, 0, h), (w, d, t))
    for j in range(7):
        u = (j - 3) * 0.21
        m.rim("shingle", (u, -0.879, 0.407), 0.091, 0.024, sides=19)
        curl(m, (u, -0.897, 0.407), 0.067, 1)
    m.cushion("shingle", (0, 0.117, 1.301), (0.484, 0.627, 0.671), sides=31, loops=21)
    m.cushion("stone", (0, -0.129, 1.636), (0.437, 0.371, 0.538), sides=24, loops=14)
    m.hoop("coal", (0, -0.123, 1.689), 0.439, 0.054, sides=41, oval=0.91)
    for j in range(14):
        a = tau * j / 14
        m.cushion("pale", (0.456 * sin(a), -0.123 - 0.41 * cos(a), 1.691), (0.061, 0.052, 0.059), sides=11, loops=7)
    m.rim("coal", (0, -0.617, 1.468), 0.157, 0.021, sides=33)
    for s in (-1, 1):
        m.cushion("stone", (0.361 * s, 0.319, 1.074), (0.244, 0.452, 0.369), sides=22, loops=13)
        m.cushion("shingle", (0.381 * s, 0.117, 0.864), (0.201, 0.361, 0.104), sides=21)
        for i in range(4):
            u = s * (0.223 + 0.103 * i)
            m.cushion("quartz", (u, -0.093, 0.844), (0.047, 0.171, 0.067))
        lifted = -side == s
        base = 1.206 if lifted else 0.901
        m.cable(
            "stone",
            [
                (0.34 * s, 0.116, 1.663),
                (0.371 * s, -0.237, 1.392),
                (0.321 * s, -0.497, base + 0.134),
                (0.323 * s, -0.57, base),
            ],
            0.164,
            end_radius=0.137,
            sides=13,
        )
        m.cushion("shingle", (0.341 * s, -0.586, base), (0.179, 0.201, 0.121), sides=19, loops=11)
        for i in range(4):
            u = (0.219 + 0.079 * i) * s
            m.cushion("quartz", (u, -0.741, base - 0.041), (0.049, 0.117, 0.071), sides=12)
            m.pole("coal", (u, -0.821, base - 0.037), (u, -0.883, base - 0.091), 0.024, 0.006, sides=7)
        if lifted:
            if side > 0:
                ball(m, 0.319 * s, -0.589, 0.961)
            else:
                m.cushion("pale", (0.321 * s, -0.546, 0.917), (0.167, 0.241, 0.14), sides=19)
                mask(m, 0.369 * s, -0.739, 0.933, 0.271, 1)
    mask(m, 0, -0.176, 2.041, 1.0, -side)
    path = []
    for i in range(37):
        t = i / 36
        a = 8.63 * t
        path.append(
            (
                side * (0.371 + 0.188 * sin(3.9 * t) + 0.107 * sin(a)),
                0.636 + 0.211 * sin(pi * t),
                0.934 + 0.819 * t + 0.11 * sin(a),
            )
        )
    m.cable("pale", path, 0.11, end_radius=0.063, sides=11)
    m.cushion("stone", path[-1], (0.137, 0.161, 0.181), sides=17)
    rigid(m, (x, y, z), -0.146 * side, 1)
