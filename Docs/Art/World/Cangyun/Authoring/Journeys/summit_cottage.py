"""A single weathered flag and the unfurnished, partially open hut.
There are no household props, camp equipment or extra huts in this set.
"""

from math import cos, pi, sin

from geometry import Model
from summit_airframe import GROUND as G

W, E = -3.841, 6.411
FRONT, BACK = 8.971, 19.187
RIDGE = (FRONT + BACK) / 2
EAVE = G + 3.571
HEIGHT = 1.931
RUN = 6.319


def thatch(x, distance, side):
    u = distance / RUN
    dip = 0.19 * sin(pi * u)
    return (
        x,
        RIDGE + side * distance,
        EAVE + HEIGHT * (1 - u) - dip + 0.107 * sin(0.74 * x + u) - 0.036 * cos(3.71 * x),
    )


def sheaves(m, s, rng):
    """Tie the sheaves into staggered horizontal courses. Pitched strands
    and a second ragged apron break up the silhouette at the eaves.
    """
    for j in range(9):
        d = RUN * j / 9
        for i in range(47):
            x = W - 0.741 + i * 0.257 + (j % 2) * 0.079
            width = 0.132 + rng.uniform(0.009, 0.041)
            depth = rng.uniform(0.853, 1.07)
            thick = rng.uniform(0.087, 0.157)
            sort = rng.choice(("dryRush", "wornRush", "straw"))
            last = None
            for k in range(6):
                u = k / 5
                row = []
                for slot in range(7):
                    t = (slot - 3) / 3
                    xx = x + t * width * (0.87 + 0.27 * u) + 0.017 * sin(8 * u + 3 * i)
                    reach = d + depth * u + 0.047 * u * sin(slot * 11.31 + i)
                    a, b, c = thatch(xx, reach, s)
                    c += thick * (0.76 + 0.37 * u) * (1 - 0.287 * t * t) + 0.019 * cos(slot * 37.3 - i)
                    row.append(m.point((a, b, c)))
                if last:
                    m.band(sort, *((last, row) if s > 0 else (row, last)), smooth=True)
                last = row
            for k in range(3):
                xx = x + (k - 1) * 0.093
                length = depth + rng.uniform(-0.057, 0.151)
                path = []
                for u in (0.0, 0.33, 0.77, 1.0):
                    a, b, c = thatch(xx + 0.029 * u, d + length * u, s)
                    path.append((a, b, c + thick + 0.021 * u))
                m.cable("sandFlax" if k == 0 else "wornRush", path, 0.009, end_radius=0.0023, sides=4)
    for i in range(693):
        x = rng.uniform(W - 0.77, E + 0.847)
        span = rng.uniform(0.193, 0.549)
        tip = rng.uniform(-0.103, 0.103)
        path = []
        for u in (0.0, 0.317, 0.617, 1.0):
            a, b, c = thatch(x + tip * u, RUN - 0.151 + span * u, s)
            path.append((a, b, c + 0.133 - 0.209 * u * u))
        m.cable(
            rng.choice(("dryRush", "wornRush", "sandFlax")),
            path,
            0.009,
            end_radius=rng.uniform(0.002, 0.0041),
            sides=4,
        )


def rafters(m, rng):
    m.pole("bark", (W - 0.911, RIDGE, G + 5.28), (E + 0.991, RIDGE, G + 5.28), 0.191, 0.141, sides=14)
    for i in range(19):
        x = W + i * (E - W) / 18
        for side in (-1, 1):
            m.cable(
                "bark",
                [(a, b, c - 0.081) for a, b, c in (thatch(x, RUN * j / 8, side) for j in range(9))],
                0.068,
                end_radius=0.047,
                sides=8,
            )
    for s in (-1, 1):
        # Exposed underside. Holes between two roof courses still see
        # the reed bedding instead of open sky.
        last = None
        for i in range(12):
            row = [m.point(thatch(W - 0.749 + j * 0.316, RUN * i / 11, s)) for j in range(38)]
            if last:
                m.band("dryRush", *((last, row) if s < 0 else (row, last)))
            last = row
        for k in (1, 3, 6, 9):
            path = []
            for i in range(29):
                x = W - 0.667 + (E - W + 1.31) * i / 28
                a, b, c = thatch(x, RUN * k / 11, s)
                path.append((a, b, c - 0.137))
            m.cable("cedar", path, 0.071, sides=9)
        sheaves(m, s, rng)
    for i in range(27):
        x = W - 0.611 + i * 0.448
        a, _, c = thatch(x, 0, 1)
        m.cushion("straw", (a, RIDGE, c + 0.081), (0.391, 0.319, 0.184), sides=11, loops=7)
        m.rim("sandFlax", (a, RIDGE, c + 0.143), 0.286, 0.023, angle=pi / 2, sides=18, width=0.573)


def hurdle(m, a, b, rng, *, tall=False):
    x, d = a
    dx, dy = b[0] - x, b[1] - d
    width = abs(dx) + abs(dy)
    count = round(width / 0.183)
    for i in range(count):
        u = (i + 0.5) / count
        xx, dd = x + dx * u, d + dy * u
        h = thatch(xx, abs(dd - RIDGE), 1)[2] - G - 0.107 if tall else 3.472
        damage = rng.uniform(0.19, 0.47) if i % 6 == 0 else rng.uniform(0.017, 0.119)
        lo = G - 0.039 + (damage if i % 5 == 0 else 0)
        span = h - damage - (lo - G)
        key = rng.choice(("cedar", "elm", "bark", "ebony"))
        m.box(
            key,
            (xx, dd, lo + span / 2),
            (width / count * 0.961, 0.077, span),
            (pi / 2 if dy else 0) + rng.uniform(-0.049, 0.051),
        )
        if i % 3 == 1:
            m.pole("culm", (xx, dd, G - 0.01), (xx - 0.057, dd + 0.017, G + h), 0.053, 0.031, sides=7)
    for side in (-1, 1):
        sx, sd = side * 0.049 * dy / width, side * 0.049 * dx / width
        for height in (0.471, 1.693, 2.997):
            m.pole(
                "bark",
                (x + sx, d + sd, G + height),
                (x + dx + sx, d + dy + sd, G + height + 0.063),
                0.051,
                sides=8,
            )


def cottage(rng):
    m = Model("Hut | post and tie")
    for x in (W, E):
        for j in range(5):
            d = FRONT + (BACK - FRONT) * j / 4
            h = thatch(x, abs(d - RIDGE), 1)[2]
            m.pole("bark", (x, d, G - 0.19), (x, d, h - 0.066), 0.131, 0.101, sides=13)
            if j:
                hurdle(m, (x, d - (BACK - FRONT) / 4), (x, d), rng, tall=True)
    for d, ends in ((FRONT, ((W, -2.117), (5.421, E))), (BACK, ((W, -1.817), (2.393, E)))):
        for a, b in ends:
            hurdle(m, (a, d), (b, d), rng)
        for x in (ends[0][1], 2.617, ends[1][0]):
            if d == BACK and x == 2.617:
                continue
            m.pole("bark", (x, d, G - 0.181), (x, d, G + 3.783), 0.169, 0.121, sides=13)
            for i in range(5):
                m.hoop("sandFlax", (x, d, G + 3.057 + 0.031 * i), 0.139, 0.017, sides=17)
        for h in (3.217, 3.453, 3.633):
            m.pole("bark", (W - 0.213, d, G + h), (E + 0.213, d, G + h + 0.019), 0.111, 0.094, sides=13)
    m.build()
    m = Model("Hut | woven roof and rafters")
    rafters(m, rng)
    m.build()


def single_flag():
    m = Model("Summit | flagpole and cord")
    x, d = -4.13, 3.131
    m.pole("cedar", (x, d, G - 0.23), (x, d, G + 5.614), 0.071, 0.043, sides=13)
    m.cushion("bronze", (x, d, G + 5.641), (0.067, 0.067, 0.099), sides=17)
    m.cable(
        "sandFlax",
        [
            (x, d - 0.097, G + 1.14),
            (x, d - 0.111, G + 5.437),
            (x, d, G + 5.491),
            (x, d + 0.097, G + 5.437),
            (x, d + 0.087, G + 1.143),
        ],
        0.009,
        sides=6,
    )
    for i in range(8):
        m.hoop("hemp", (x, d, G + 1.131 + 0.027 * i), 0.093, 0.014, sides=14)
    m.build()
    m = Model("Summit | one weathered flag")
    prior = None
    for i in range(41):
        u = i / 40
        row = []
        for j in range(25):
            v = j / 24
            reach = u * (2.367 - 0.221 * sin(v * pi) ** 4)
            wave = u * (0.187 * sin(8.41 * u + 2.91 * v) + 0.081 * sin(16.13 * u - 4.71 * v))
            z = G + 5.462 - 1.321 * v + 0.091 * sin(8 * u + v) * u - 0.27 * u
            pt = m.mapped((x - 0.047 - reach, d + wave, z), u, v)
            if j in (0, 1, 23, 24) or i in (0, 1, 39, 40):
                m.paint[pt] = (0.691, 0.473, 0.179, 0.91)
            row.append(pt)
        if prior:
            m.band("tornBlue", prior, row, smooth=True)
        prior = row
    m.build()
