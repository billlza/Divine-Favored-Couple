"""A family meal seen in recollection. Serving sizes are in metres."""

from math import cos, sin, tau

from geometry import light
from kitchen import greens, hearth, mushroom
from provisions import caddy
from stonework import boulder


def dish(m, origin, rng, *, scale=1, food=True):
    x, y, z = origin
    m.lathe(
        "ceramic",
        origin,
        [
            (a * scale, h * scale)
            for a, h in (
                (0.047, 0),
                (0.047, 0.013),
                (0.054, 0.016),
                (0.096, 0.059),
                (0.103, 0.093),
                (0.099, 0.093),
                (0.086, 0.06),
                (0.043, 0.023),
            )
        ],
        sides=32,
    )
    m.hoop(
        "porcelain", (x, y, z + 0.089 * scale), 0.102 * scale, 0.003 * scale, sides=32
    )
    if not food:
        return
    m.cushion(
        "oldLinen",
        (x, y, z + 0.082 * scale),
        (0.093 * scale, 0.093 * scale, 0.038 * scale),
        sides=24,
        loops=9,
    )
    for j in range(101):
        a = j * 2.399
        r = 0.091 * (j / 101) ** 0.5
        h = 0.084 + 0.034 * (1 - (r / 0.091) ** 2) ** 0.5
        m.cushion(
            "white" if j % 3 else "creamShell",
            (x + r * scale * cos(a), y + r * scale * sin(a), z + h * scale),
            (0.0031 * scale, 0.0061 * scale, 0.0024 * scale),
            sides=6,
            loops=3,
            yaw=rng.random() * tau,
        )


def table(m, x, y, z, rng):
    # Three places at a round table, one smaller seat.
    top = z + 0.786
    m.lathe(
        "walnut",
        (x, y, z),
        [
            (0.181, 0),
            (0.211, 0.021),
            (0.213, 0.061),
            (0.087, 0.129),
            (0.084, 0.573),
            (0.122, 0.624),
            (0.141, 0.681),
            (0.611, 0.697),
            (0.677, 0.721),
            (0.677, 0.781),
            (0.674, 0.786),
        ],
        sides=56,
    )
    m.hoop("bronze", (x, y, top - 0.021), 0.676, 0.004, sides=63)
    for i in range(3):
        a = tau * i / 3 - 0.27
        u, v = cos(a), sin(a)
        b = x + 1.016 * u
        c = y + 1.016 * v
        height = 0.367 if i == 1 else 0.481
        m.lathe(
            "elm",
            (b, c, z + height - 0.04),
            [(0.186, 0), (0.197, 0.031), (0.187, 0.047)],
            sides=24,
        )
        for j in range(3):
            dx, dy = cos(a + j * tau / 3), sin(a + j * tau / 3)
            m.pole(
                "walnut",
                (b + 0.177 * dx, c + 0.177 * dy, z),
                (b + 0.12 * dx, c + 0.12 * dy, z + height - 0.036),
                0.021,
                0.024,
                sides=10,
            )
        dish(m, (x + 0.501 * u, y + 0.501 * v, top), rng, scale=0.84 if i == 1 else 1)
        for j in (-1, 1):
            d = 0.146 + j * 0.011
            m.pole(
                "culm",
                (x + 0.326 * u - v * d, y + 0.326 * v + u * d, top + 0.004),
                (x + 0.611 * u - v * d, y + 0.611 * v + u * d, top + 0.006),
                0.0038,
                0.0061,
                sides=12,
            )
    m.lathe(
        "celadon",
        (x, y, top),
        [
            (0.121, 0),
            (0.12, 0.007),
            (0.221, 0.021),
            (0.239, 0.033),
            (0.228, 0.034),
            (0.171, 0.021),
        ],
        sides=56,
    )
    for i in range(37):
        a = i * 2.399
        r = rng.uniform(0, 0.198)
        m.cushion(
            rng.choice(("broth", "sienna", "ochre", "spruce", "reed")),
            (x + r * cos(a), y + r * sin(a), top + 0.049 + 0.029 * (1 - r / 0.191)),
            (0.043, 0.023, 0.019),
            sides=9,
            yaw=a,
        )
    light(
        "Inn | candle spill",
        (x - 0.291, y - 0.61, top + 0.667),
        2.841,
        color=(1, 0.659, 0.353),
    )


def family_kitchen(m, x, y, z, rng):
    hearth(m, x, y, z, rng)
    x += 0.087
    y -= 1.873
    m.panel("elm", (x, y, z + 0.681), (1.173, 1.739, 0.097), spacing=0.061)
    for s in (-1, 1):
        for k in (-1, 1):
            m.box(
                "cedar",
                (x + 0.461 * s, y + 0.731 * k, z + 0.317),
                (0.073, 0.071, 0.634),
            )
    z += 0.731
    for i in range(3):
        caddy(m, (x + 0.336, y - 0.361 + 0.444 * i, z), rng)
    dish(m, (x - 0.336, y + 0.441, z), rng, food=False)
    m.lathe(
        "broth",
        (x - 0.336, y + 0.441, z + 0.071),
        [(0.087, 0), (0.091, 0.004)],
        sides=26,
    )
    for i in range(74):
        a = i * 2.399
        r = rng.uniform(0.013, 0.084)
        m.cushion(
            "vermillion" if i % 3 else "creamShell",
            (x - 0.336 + r * cos(a), y + 0.441 + r * sin(a), z + 0.076),
            (0.003, 0.006, 0.0031),
            sides=5,
            loops=3,
            yaw=a,
        )
    # Cooked chicken, the broken clay shell and a folded leaf beneath.
    origin = x - 0.133, y - 0.137, z + 0.037
    m.cushion("jade", origin, (0.283, 0.317, 0.034), sides=21)
    m.cushion(
        "sienna",
        (x - 0.131, y - 0.131, z + 0.131),
        (0.137, 0.191, 0.107),
        sides=25,
        loops=11,
    )
    for s in (-1, 1):
        m.cushion(
            "sienna",
            (x - 0.136 + s * 0.107, y - 0.209, z + 0.129),
            (0.071, 0.141, 0.073),
            sides=19,
            loops=10,
            yaw=s * 0.33,
        )
        m.pole(
            "creamShell",
            (x - 0.132 + s * 0.086, y - 0.29, z + 0.124),
            (x - 0.131 + s * 0.054, y - 0.384, z + 0.107),
            0.017,
            0.014,
            sides=13,
        )
    # Charred streaks lie on the same ellipsoid as the crisp skin.
    for i in range(163):
        u = rng.uniform(-0.83, 0.63)
        a = rng.uniform(0.341, 2.7)
        r = (1 - u * u) ** 0.5
        q = (
            x - 0.131 + 0.137 * r * cos(a),
            y - 0.131 + 0.191 * u,
            z + 0.131 + 0.107 * r * sin(a),
        )
        size = rng.uniform(0.0011, 0.0056)
        m.cushion(
            "broth" if i % 3 else "ochre", q, (size, 0.0023, 0.0027), loops=3, sides=6
        )
    for i in range(13):
        u = -0.71 + 0.122 * i
        r = (1 - u * u) ** 0.5
        a = rng.uniform(0.33, 2.21)
        m.cable(
            "broth",
            [
                (
                    x - 0.131 + 0.137 * r * cos(a + 0.09 * k),
                    y - 0.131 + u * 0.191,
                    z + 0.131 + 0.107 * r * sin(a + 0.09 * k),
                )
                for k in range(7)
            ],
            0.00193,
            end_radius=0.00073,
            sides=5,
        )
    for i in range(4):
        origin = (x - 0.193 + i * 0.083, y + 0.271, z + 0.052)
        m.cable(
            "vermillion",
            [
                origin,
                (origin[0] - 0.061, origin[1] + 0.011, origin[2] - 0.034),
                (origin[0] - 0.11, origin[1] + 0.083, origin[2] - 0.037),
            ],
            0.012,
            end_radius=0.003,
        )
        m.pole(
            "reed",
            origin,
            (origin[0] + 0.027, origin[1] + 0.014, origin[2] + 0.013),
            0.0033,
        )
    for j in range(14):
        a = j * tau / 14
        boulder(
            m,
            "kilnClay",
            (x - 0.141 + 0.221 * cos(a), y - 0.09 + 0.287 * sin(a), z + 0.033),
            (0.061, 0.041, rng.uniform(0.029, 0.087)),
            rng,
            sides=8,
        )
    greens(m, (x - 0.13, y - 0.639, z + 0.003), rng, 9)
    for j in range(4):
        mushroom(
            m,
            (x + 0.18 + 0.13 * rng.random(), y - 0.691 + 0.121 * rng.random(), z),
            rng.uniform(0.63, 0.93),
        )
