"""Bronze tripod, cooling trial and the fixed objects on the low table."""

from math import cos, sin, tau
from geometry import Model, light
from danyun import FLOOR
from stonework import boulder
from sanctuary import cauldron
from furnace_study import bowl, powder

TABLE = FLOOR + 0.537
DESK = (-1.177, 22.694)


def jars(m, x, y, z, r, cover):
    m.lathe(
        "celadon",
        (x, y, z),
        [
            (w * r, h * r)
            for w, h in (
                (0.7, 0),
                (0.667, 0.11),
                (0.928, 0.467),
                (1, 0.864),
                (0.997, 1.32),
                (0.897, 1.467),
                (0.544, 1.737),
                (0.533, 2.067),
                (0.614, 2.103),
                (0.624, 2.191),
                (0.49, 2.191),
                (0.47, 1.77),
                (0.811, 1.312),
                (0.677, 0.31),
            )
        ],
        sides=28,
    )
    for h, k in ((0.47, 0.96), (1.26, 1.001), (1.34, 1.0), (2.14, 0.627)):
        m.hoop("porcelain", (x, y, z + r * h), r * k, 0.027 * r, sides=24)
    if cover:
        m.lathe(
            "elm",
            (x, y, z + r * 2.184),
            [
                (r * 0.434, -r * 0.177),
                (r * 0.479, 0),
                (r * 0.743, r * 0.103),
                (r * 0.751, r * 0.214),
                (r * 0.641, r * 0.266),
            ],
            sides=22,
        )
        m.hoop("bronze", (x, y, z + r * 2.299), r * 0.731, r * 0.046, sides=24)


def ashes(m, x, y, z, r, rng):
    cauldron(m, x, y, z, r)
    for j in range(36):
        a = tau * j / 36
        u = x + 0.931 * r * cos(a)
        v = y + 0.931 * r * sin(a)
        m.cushion(
            "gold" if j % 6 == 0 else "verdigris",
            (u, v, z + 1.021 * r),
            (0.041 * r, 0.055 * r, 0.084 * r if j % 3 == 0 else 0.043 * r),
            yaw=a,
            sides=8,
        )
    # An inset iron brazier and uneven clinker at the bottom, no contents
    # moving through the pot. A few remaining coals show between the feet.
    m.lathe(
        "iron",
        (x, y, z),
        [
            (w * r, h * r)
            for w, h in (
                (0.781, -0.023),
                (0.771, 0.036),
                (0.831, 0.081),
                (0.786, 0.116),
                (0.716, 0.137),
                (0.684, 0.066),
            )
        ],
        sides=36,
    )
    for i in range(157):
        a = tau * i / 157
        k = rng.uniform(0.067, 0.711)
        size = rng.uniform(0.041, 0.107) * r
        boulder(
            m,
            "cinder" if i % 3 else "amberglass",
            (x + r * k * cos(a), y + r * k * sin(a), z + 0.121 * r),
            (size, size * 0.73, size * 1.41),
            rng,
            sides=6,
        )
    m.hoop("bronze", (x, y, z + 0.099 * r), 0.811 * r, 0.026 * r, sides=32)
    for i in range(11):
        a = tau * i / 11
        pos = (x + 0.661 * r * cos(a), y + 0.661 * r * sin(a), z + 0.141 * r)
        for k in range(4):
            h = r * rng.uniform(0.117, 0.27)
            start = len(m.points)
            m.cable(
                "flame",
                [
                    (pos[0] + 0.027 * j * sin(i + k), pos[1] + 0.026 * j * cos(k), pos[2] + h * j * 0.5)
                    for j in range(3)
                ],
                0.041 * r,
                sides=6,
                end_radius=0.0031 * r,
            )
            # At zero the vertex stays rooted in the ash bed. Bound the
            # displacement by the actual height of this tongue.
            for j in range(start, len(m.points)):
                t = max(0.0, min(1.0, (m.points[j][2] - pos[2]) / h))
                m.chart[j] = (t * (1.71 * h) ** 0.5, i * 3.147 + k * 0.661)


def bench(m, x, y, z, w, d, h, rng):
    for s in (-1, 1):
        a = x + s * (w * 0.5 - 0.08)
        m.box("ebony", (a, y, z + h - 0.107), (0.071, d - 0.16, 0.171))
        for k in (-1, 1):
            b = y + k * (d * 0.5 - 0.092)
            m.lathe(
                "elm",
                (a, b, z),
                [
                    (0.06, 0),
                    (0.063, 0.035),
                    (0.038, 0.089),
                    (0.031, h - 0.221),
                    (0.043, h - 0.177),
                    (0.039, h - 0.141),
                    (0.058, h - 0.074),
                    (0.057, h),
                ],
                sides=12,
            )
            m.hoop("bronze", (a, b, z + h - 0.173), 0.045, 0.006, sides=16)
            m.hoop("bronze", (a, b, z + 0.038), 0.056, 0.006, sides=16)
            m.pole("ebony", (a, b, z + h - 0.233), (a - 0.193 * s, b, z + h - 0.051), 0.026, sides=7)
        m.box("elm", (x, y + s * (d * 0.5 - 0.091), z + h - 0.069), (w - 0.16, 0.061, 0.051))
        for j in range(6):
            m.cushion(
                "bronze",
                (x + (w - 0.24) * (j / 5 - 0.5), y + s * (d * 0.5 - 0.061), z + h - 0.063),
                (0.012, 0.011, 0.012),
                sides=8,
            )
    for j in range(5):
        m.box(
            rng.choice(("cedar", "elm", "elm")),
            (x, y + d * (j / 5 - 0.4), z + h - 0.017),
            (w, d / 5 - 0.003, 0.034),
        )
    for s in (-1, 1):
        m.box("ebony", (x + w * s / 2, y, z + h - 0.041), (0.039, d, 0.084))


def tablet(m, x, y, z, rng):
    bowl(m, (x, y, z), 1.567, foot=True)
    for row in range(3):
        for j in range(4):
            u = x + (j - 1.5) * 0.027 + rng.uniform(-0.003, 0.003)
            v = y + (row - 1) * 0.027 + rng.uniform(-0.003, 0.003)
            r = 0.01147
            m.cushion("cinder", (u, v, z + 0.0081 + r), (0.0116, 0.01161, r), sides=16, loops=11)
    bowl(m, (x + 0.274, y + 0.113, z), 1.294)
    powder(m, (x + 0.274, y + 0.113, z), rng, 1.294)
    m.cable(
        "bronze",
        [(x - 0.217, y + 0.131, z + 0.014), (x - 0.371, y - 0.104, z + 0.014), (x - 0.396, y - 0.131, z + 0.019)],
        0.009,
        sides=9,
        end_radius=0.014,
    )
    m.cushion("porcelain", (x - 0.219, y + 0.139, z + 0.018), (0.024, 0.043, 0.014), yaw=0.633, sides=14)


def workshop(rng):
    m = Model("Yaochi | a trial already completed")
    x, y = DESK
    bench(m, x, y, FLOOR, 1.619, 0.669, 0.537, rng)
    tablet(m, x - 0.063, y - 0.089, TABLE, rng)
    for j in range(5):
        jars(
            m,
            x + (0.556 if j % 2 else -0.567) + 0.016 * sin(3 * j),
            y + 0.157 * (j // 2 - 1),
            TABLE,
            0.056 + 0.003 * j,
            j != 0,
        )
    for i in range(7):
        u = x + 0.37 + 0.053 * sin(8.421 * i)
        v = y - 0.096 + 0.051 * cos(i)
        m.cable(
            "elm",
            [(u, v, TABLE + 0.009), (u + 0.081, v - 0.057, TABLE + 0.021), (u + 0.139, v - 0.061, TABLE + 0.012)],
            0.0043,
            sides=5,
        )
        for s in (-1, 1):
            m.cushion("reed", (u + 0.053, v - 0.039, TABLE + 0.027), (0.011, 0.036, 0.008), sides=8, yaw=0.811 * s)
    ashes(m, 0.65, 23.327, FLOOR, 0.69, rng)
    light("Yaochi | residual heat", (0.18, 22.82, FLOOR + 0.484), 3.61, color=(1, 0.354, 0.076), landmark=True)
    for j in range(3):
        jars(m, 2.617 + 0.453 * cos(3.17 * j), 22.317 + 0.642 * j, FLOOR, 0.233 + 0.029 * j, j != 1)
    # Inspectable shelf from the corridor side, close to the second prompt.
    bench(m, 2.877, 0.613, FLOOR, 0.911, 2.77, 0.887, rng)
    for j in range(6):
        jars(
            m,
            2.717 + 0.284 * (j % 2),
            -0.498 + 0.273 * (j // 2),
            FLOOR + 0.887,
            0.093 + 0.014 * cos(j),
            bool(j % 2),
        )
    ashes(m, 2.956, 1.084, FLOOR + 0.887, 0.327, rng)
    bowl(m, (2.634, 0.693, FLOOR + 0.887), 2.034, foot=True)
    light("Shelf | reflected bronze", (2.336, 0.429, FLOOR + 1.729), 2.797, color=(1, 0.471, 0.151))
    for j in range(5):
        jars(
            m,
            -2.811 + 0.093 * sin(j * 7.881),
            -22.361 + j * 0.611,
            FLOOR,
            0.174 + 0.044 * cos(3.731 * j),
            j % 3 == 1,
        )
    m.build()
