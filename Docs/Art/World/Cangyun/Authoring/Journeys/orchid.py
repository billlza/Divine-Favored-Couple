"""The leaf cluster stays in the grip until the root tips reach the tray."""

from math import cos, sin, tau

from garment import smooth
from geometry import Model
from mathutils import Quaternion, Vector
from movement import FPS, bind, joint

END = 20
DATES = tuple(frame / FPS for frame in range(1 + FPS * END))
ZERO = (0, 0, 0)
UP = Vector((0, 0, 1))
NURSERY = Vector((4.731, -8.471, 5.637))
ANGLE = -0.767
CATCH = Vector((-0.169, -0.493, 1.171))
PLACE = Vector((-0.579, -0.357, 1.141))
START = 2 + 13 / FPS
LEAVE = 2 + 23 / FPS
LAND = 6 + 11 / FPS
DEPTH = 0.406


def lift(t):
    pull = smooth(START, LEAVE, t)
    over = smooth(3.671, 5.847, t)
    lower = smooth(5.231, LAND, t)
    lag = 0.031 * smooth(LEAVE, 3.149, t) * (1 - smooth(3.149, 3.66, t))
    return CATCH.lerp(PLACE, over) + UP * (0.297 * pull * (1 - lower) - lag)


def bench(parent):
    m = Model("Herb bed | rim and carrying tray")
    for i, point in enumerate((CATCH, PLACE)):
        x, y, _ = point
        bottom = 0.693
        for sign in (-1, 1):
            for s in (-1, 1):
                m.pole(
                    "cedar",
                    (x + 0.111 * sign, y + 0.099 * s, -0.027),
                    (x + 0.093 * sign, y + 0.091 * s, bottom),
                    0.029,
                    0.023,
                    sides=8,
                )
        m.box("elm", (x, y, bottom - 0.027), (0.371, 0.341, 0.054))
        m.box("ebony", (x, y, 0.271), (0.274, 0.227, 0.034))
        if i == 0:
            m.lathe(
                "kilnClay",
                (x, y, bottom),
                [
                    (0.091, 0),
                    (0.117, 0.044),
                    (0.147, 0.221),
                    (0.154, 0.236),
                    (0.153, 0.249),
                    (0.139, 0.254),
                    (0.131, 0.232),
                    (0.106, 0.057),
                ],
                sides=48,
            )
            m.cushion("earth", (x, y, bottom + 0.209), (0.139, 0.139, 0.046), loops=8, sides=48)
            for r, h in ((0.147, 0.218), (0.119, 0.055), (0.111, 0.043)):
                m.hoop("sandFlax", (x, y, bottom + h), r, 0.0037, sides=37)
        else:
            h = PLACE.z - DEPTH
            m.lathe("cedar", (x, y, h), [(0.143, bottom - h), (0.163, -0.011), (0.161, 0)], sides=41)
            m.hoop("bronze", (x, y, h + 0.006), 0.155, 0.008, sides=41)
    obj = m.build()
    obj.location = NURSERY
    bind(obj, parent)


def roots(m, rng):
    m.lathe(
        "sandFlax",
        ZERO,
        [(0.009, -0.261), (0.017, -0.252), (0.024, -0.241), (0.027, -0.216), (0.023, -0.198)],
        sides=21,
        irregular=0.089,
    )
    for k in range(13):
        a = tau * k / 13
        base = Vector((cos(a), sin(a), 0))
        m.cable(
            "sprigVein" if k % 3 else "reed",
            [
                base * r + UP * h
                for r, h in ((0.021, -0.179), (0.027, -0.211), (0.025, -0.231), (0.023, -0.239), (0.013, -0.249))
            ],
            0.0039,
            end_radius=0.00071,
            sides=5,
        )
    for i in range(27):
        theta = tau * i / 27
        along = Vector((cos(theta), sin(theta), 0))
        across = UP.cross(along)
        h = DEPTH - 0.00057 if i in (0, 9, 18) else rng.uniform(0.337, 0.398)
        reach = rng.uniform(0.034, 0.083)
        path = []
        for j in range(17):
            u = j / 16
            pos = (0.013 + reach * u) * along + 0.011 * sin(11 * u + theta) * across
            pos.z = -0.229 - (h - 0.229) * u
            path.append(pos)
        m.cable("wheat" if i % 3 else "sandFlax", path, 0.00291, end_radius=0.00043, sides=6)
        for j in (4, 7, 14):
            p = path[j]
            m.cable(
                "wheat",
                [p, p + across * 0.0097 - UP * 0.017, p + across * 0.0117 + along * 0.009 - UP * 0.017],
                0.001,
                end_radius=0.00029,
                sides=4,
            )


def bundle(parent, rng):
    label = "Spirit orchid"
    root = joint(label + " | lift", NURSERY + CATCH, [(t, lift(t) - CATCH, ZERO) for t in DATES], parent=parent)
    m = Model(label + " | exposed root")
    m.put(
        "jadeLine",
        (0, 0, 0),
        UP,
        [(0.027, -0.223), (0.021, -0.153), (0.0145, -0.099), (0.0145, 0.049), (0.011, 0.068), (0.002, 0.11)],
        sides=24,
    )
    # A fistful of folded, narrow blades. Do not widen their joined
    # bases inside the fingers or above the hand's release path.
    for k in range(9):
        angle = tau * k / 9
        m.cable(
            "sprigVein",
            [
                (r * cos(angle), r * sin(angle), z)
                for r, z in (
                    (0.023, -0.167),
                    (0.013, -0.091),
                    (0.013, 0.039),
                    (0.007, 0.087),
                    (0.005, 0.113 + 0.007 * sin(k)),
                )
            ],
            0.00131,
            end_radius=0.0004,
            sides=5,
        )
    roots(m, rng)
    leaf_root = NURSERY + CATCH
    obj = m.build()
    obj.location = leaf_root
    bind(obj, root)
    for i in range(9):
        fold(label, i, root, leaf_root, rng)


def fold(label, i, root, origin, rng):
    angle = tau * i / 9
    along = Vector((cos(angle), sin(angle), 0))
    across = UP.cross(along)
    pivot = origin + 0.023 * along - (0.144 + 0.01 * cos(3.17 * i)) * UP
    # The short blades are on the side gathered against the forearm.
    cuff = max(0.0, along.dot(Vector((-0.373, 0.928, 0))))
    span = rng.uniform(0.199, 0.234) * (1 - 0.601 * cuff**6)
    m = Model(f"{label} | blade {i}")
    last = None
    vein, rows = [], []
    for j in range(25):
        u = j / 24
        mid = span * (
            along * (u - 0.061 * u * u) + across * (0.037 * sin(6.49 * u)) + UP * (0.484 * u - 0.378 * u * u)
        )
        w = 0.0287 * (0.039 + sin(u * tau / 2) ** 0.73) * (1 + 0.093 * sin(8.11 * u + angle))
        row = []
        for k in range(-3, 4):
            f = k / 3
            v = mid + w * (f * across + UP * (0.311 * f * f + 0.113 * f * sin(7.1 * u + angle)))
            v += UP * (0.0031 * sin(4.417 * u + i) + 0.0017 * f * sin(18 * u + angle))
            row.append(m.point(v))
            depth = 0.761 + 0.174 * cos(i) + 0.191 * u - 0.113 * abs(f) + 0.071 * sin(17 * u + f)
            m.paint[row[-1]] = (0.061 * depth + 0.039 * u, 0.33 * depth, 0.14 * depth, 0.891)
        rows.append([Vector(m.points[q]) for q in row])
        if last:
            m.band("jadeLine" if i % 3 else "sprigVein", last, row, smooth=True)
        last = row
        vein.append(rows[-1][3] + UP * 0.00037)
    m.cable("pollenStem", vein, 0.00083, sides=5, end_radius=0.00017)
    for k in (0, 6):
        m.cable("celadonLeaf", [row[k] for row in rows], 0.00051, end_radius=0.00016, sides=4)
        sign = -1 if k == 0 else 1
        for j in range(2, 19, 3):
            arc = [rows[j + s][3 + sign * s] + UP * 0.00031 for s in range(4)]
            m.cable("sprigVein", arc, 0.00037, end_radius=0.00013, sides=4)
    if i % 3 == 0:
        for j in (7, 11, 16):
            bead = rows[j][1 + (i + j) % 4] + UP * 0.00067
            m.cushion("pearlGlaze", bead, (0.00167, 0.00153, 0.00174), loops=5, sides=7)
    blade = m.build()
    blade.location = pivot
    since = LEAVE + 0.021 * (i % 4)
    keys = []
    for t in DATES:
        pull = smooth(2.561, LEAVE, t) * (1 - smooth(LEAVE, 3.411, t))
        hide = smooth(since, since + 0.678, t)
        settle = smooth(since + 0.601, since + 1.231, t)
        # Fold away from the pulling wrist as it passes the elbow.
        give = 0.891 * cuff**4 * smooth(START, LEAVE, t) * (1 - hide)
        tilt = 0.157 * pull + give + 1.651 * hide - 0.143 * settle
        keys.append((t, ZERO, Quaternion(across, tilt).to_euler()))
    bind(blade, joint(f"{label} | shield {i}", pivot, keys, parent=root))
