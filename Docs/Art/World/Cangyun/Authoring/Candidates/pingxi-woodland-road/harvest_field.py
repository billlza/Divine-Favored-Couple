"""Curved grain, bank flowers and coppice rails for the lower fields."""

import math
import random
from itertools import pairwise

from harvest_mesh import Mesh


def seed_heads(seed):
    """A staggered row. The top of each panicle bows away from the stem."""
    rng = random.Random(seed)
    m = Mesh()
    for i in range(6):
        for j in range(5):
            x, y = (i - 2.5) * 0.156 + rng.uniform(-0.049, 0.049), (j - 2) * 0.176 + rng.uniform(-0.049, 0.049)
            a = rng.uniform(0.0, math.tau)
            u, v = math.cos(a), math.sin(a)
            h = rng.uniform(0.565, 0.949)
            lean = rng.uniform(0.03, 0.12)
            m.pole("grass", (x, y, -0.22), (x + lean * u, y + lean * v, h), 0.013, 0.007, 3, pins=(1.0, 0.31))
            for k in range(4):
                t = 0.16 + 0.157 * k
                angle = a + 2.39 * k
                dx, dy = math.cos(angle), math.sin(angle)
                run = rng.uniform(0.16, 0.245)
                ox, oy = x + lean * t * u, y + lean * t * v
                base = m.point((ox, oy, h * t), 1.0 - 0.69 * t)
                ex, ey = ox + run * 0.46 * dx, oy + run * 0.46 * dy
                left = m.point((ex - 0.021 * dy, ey + 0.021 * dx, h * t + 0.117), 0.61 - 0.11 * k)
                right = m.point((ex + 0.021 * dy, ey - 0.021 * dx, h * t + 0.117), 0.61 - 0.11 * k)
                tip = m.point((ox + run * dx, oy + run * dy, h * t + rng.uniform(0.08, 0.23)), 0.14)
                m.face("grass", base, right, left)
                m.face("grass", left, right, tip)
            # A drooping grain head follows an arc, narrowing toward the unripe end.
            length = rng.uniform(0.145, 0.261)
            bend = rng.uniform(1.23, 2.33)
            last = None
            for k, r in enumerate((0.008, 0.023, 0.027, 0.022, 0.006)):
                t = k / 4
                reach = length * (1.0 - math.cos(bend * t)) / bend
                cx, cy, cz = x + (lean + reach) * u, y + (lean + reach) * v, h + length * math.sin(bend * t) / bend
                ring = []
                for lobe in range(5):
                    a = -math.tau * lobe / 5
                    w = r * math.cos(a)
                    d = r * math.sin(a) * math.cos(bend * t)
                    dz = -r * math.sin(a) * math.sin(bend * t)
                    ring.append(m.point((cx - w * v + d * u, cy + w * u + d * v, cz + dz), 0.31 * (1.0 - t)))
                if last:
                    m.smooth.extend(range(len(m.faces), len(m.faces) + 5))
                    m.join("grain", last, ring)
                    for j in (0, 2):
                        sign = 1 if j else -1
                        tip = (
                            cx + 0.049 * u + 0.024 * sign * v,
                            cy + 0.049 * v - 0.024 * sign * u,
                            cz + 0.041 * math.cos(bend * t),
                        )
                        m.face("grain", ring[j], ring[j + 1], m.point(tip, 0.26 * (1.0 - t)))
                last = ring

    return m.finish(f"Ripening grain {seed}")


def flowers():
    rng = random.Random(421)
    m = Mesh()
    for _ in range(18):
        x = rng.uniform(-0.225, 0.225)
        y = rng.uniform(-0.255, 0.255)
        h = rng.uniform(0.16, 0.42)
        a = rng.uniform(0.0, math.tau)
        p = x + 0.049 * math.cos(a), y + 0.049 * math.sin(a), h
        m.pole("grass", (x, y, -0.104), p, 0.006, 0.003, 3, pins=(1.0, 0.29))
        for j in range(5):
            b = a + math.tau * j / 5
            u, v = math.cos(b), math.sin(b)
            q = (p[0] + 0.024 * u, p[1] + 0.024 * v, h + 0.015)
            stem = m.point(p, 0.29)
            left = m.point((q[0] - 0.012 * v, q[1] + 0.012 * u, q[2]), 0.29)
            end = m.point((p[0] + 0.035 * u, p[1] + 0.035 * v, h + 0.007), 0.29)
            right = m.point((q[0] + 0.012 * v, q[1] - 0.012 * u, q[2]), 0.29)
            m.face("linen", stem, right, end, left)
    return m.finish("White bank flowers")


def hurdle():
    m = Mesh()
    for i in range(6):
        y = (i - 2.5) * 0.345
        x = 0.024 if i % 2 else -0.024
        m.pole("beam", (x, y, -0.267), (-x, y + 0.027, 0.581 + 0.064 * math.cos(i * 3.0)), 0.031, 0.018, 5)
    for j in range(4):
        z = 0.197 + j * 0.087
        points = [(0.032 * (-1) ** (i + j), i * 0.345, z + 0.012 * math.sin(i + j)) for i in (-2, -1, 0, 1, 2)]
        for a, b in pairwise(points):
            m.pole("cane" if j % 2 else "bamboo", a, b, 0.021, sides=5)
    for z in (0.151, 0.492):
        m.pole("timber", (0, -0.92, z), (0, 0.92, z + 0.023), 0.031, sides=6)
    return m.finish("Woven field hurdle")


def scarecrow():
    m = Mesh()
    m.pole("beam", (0, 0, -0.269), (0, 0, 1.91), 0.049, 0.035)
    m.pole("timber", (-0.87, 0, 1.37), (0.86, 0, 1.51), 0.037, 0.019)
    m.lathe(
        "hemp", (0, 0, 1.47), [(0.061, 0), (0.148, 0.101), (0.139, 0.24), (0.089, 0.298)], sides=14, irregular=0.113
    )
    m.lathe(
        "bamboo", (0, 0, 1.67), [(0.36, 0), (0.36, 0.022), (0.161, 0.143), (0.041, 0.188)], sides=19, irregular=0.05
    )
    m.hoop("straw", (0, 0, 1.67), 0.355, 0.016, sides=19)
    rng = random.Random(721)
    for j in range(52):
        angle = j * math.tau / 52
        x, y = math.cos(angle), math.sin(angle)
        m.pole(
            "cane" if j % 5 else "chaff",
            (0.05 * x, 0.05 * y, 1.844),
            (0.385 * x, 0.385 * y, 1.655 + rng.uniform(-0.023, 0.015)),
            0.006,
            0.012,
            3,
        )
    # An old tunic tied at the waist. Uneven lower panels expose the bundle underneath.
    last = None
    for r, h in (
        (0.289, 0.69),
        (0.235, 0.884),
        (0.153, 1.077),
        (0.183, 1.21),
        (0.249, 1.356),
        (0.181, 1.428),
        (0.102, 1.51),
    ):
        row = []
        for j in range(24):
            a = j * math.tau / 24
            w = r * (1.0 + 0.133 * math.cos(7 * a + 0.6 * h))
            z = h + (rng.uniform(-0.128, 0.111) if last is None else 0.019 * math.sin(a * 4.0))
            row.append(m.point((w * math.cos(a), 0.87 * w * math.sin(a), z)))
        if last:
            for j in range(24):
                key = "hemp" if j in (15, 16) and h == 0.884 else "indigo"
                m.face(key, last[j - 1], last[j], row[j], row[j - 1])
        last = row
    for i in range(3):
        m.hoop("cane", (0, 0, 1.065 + 0.016 * i), 0.175, 0.013, oval=0.9)
    for i in range(21):
        a = i * math.tau / 21
        m.pole(
            "straw",
            (0.12 * math.cos(a), 0.12 * math.sin(a), 1.088),
            (0.194 * math.cos(a), 0.194 * math.sin(a), rng.uniform(0.39, 0.76)),
            0.009,
            0.013,
            3,
        )
    for sign in (-1, 1):
        last = None
        for j in range(7):
            row = []
            t = j / 6
            for k in range(13):
                a = k * math.tau / 13
                r = (0.14 + 0.047 * t) * (1.0 + 0.107 * math.cos(5 * a + 2.3 * t))
                u = 0.1 + (0.48 + 0.053 * sign) * t + (rng.uniform(-0.066, 0.023) if j == 6 else 0.0)
                # Sleeves hang below the pole. Irregular openings show cut straw.
                row.append(
                    m.point((sign * u, r * 0.68 * math.sin(a), 1.362 + 0.074 * sign * t - 0.083 * t + r * math.cos(a)))
                )
            if last:
                m.join("hemp" if (j == 5 and sign < 0) else "indigo", last, row)
            last = row
        for _ in range(17):
            m.pole(
                "straw" if rng.random() > 0.4 else "chaff",
                (0.402 * sign, 0, 1.339 + 0.043 * sign),
                (
                    rng.uniform(0.64, 0.91) * sign,
                    rng.uniform(-0.102, 0.102),
                    1.316 + 0.063 * sign + rng.uniform(-0.13, 0.128),
                ),
                0.018,
                0.008,
                4,
            )
    return m.finish("Coat guarding the crop")
