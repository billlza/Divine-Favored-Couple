"""Ceramic waste, drying racks and roofless kilns in the old yards."""

from math import sin, cos, tau
from mathutils import Vector

from craft import roof
from garden import blades
from geometry import Model
from kiln_vault import FLOOR, FIRED
from stonework import boulder


def saggar(m, x, y, z, rng, *, fraction=1, scale=1):
    """A refractory box protects the vessel inside it during firing."""
    n = 26
    arc = int(fraction * n)
    start = rng.uniform(0, tau)
    profile = (
        (0.017, 0),
        (0.166, 0),
        (0.174, 0.021),
        (0.155, 0.103),
        (0.172, 0.136),
        (0.175, 0.163),
        (0.158, 0.167),
        (0.145, 0.139),
        (0.129, 0.033),
        (0.013, 0.033),
    )
    key = rng.choice(FIRED)
    rows = []
    for r, h in profile:
        ring = []
        for i in range(arc + (fraction < 1)):
            a = start + tau * i / n
            rad = (r + 0.0017 * sin(5 * a + 13 * h)) * scale
            ring.append(m.point((x + rad * cos(a), y + rad * sin(a), z + scale * h)))
        rows.append(ring)
    for i in range(len(rows)):
        if fraction < 1:
            m.band(key, rows[i - 1], rows[i])
        else:
            m.join(key, rows[i - 1], rows[i])
    if fraction < 1:
        for end in (0, -1):
            edge = [row[end] for row in rows]
            m.face("kilnClay", *(edge if end == 0 else edge[::-1]))


def shelves(m, rng):
    # Paired timber sheds and the remains of one open drying rack.
    for side in (-1, 1):
        x = side * 9.771
        z = FLOOR
        y = 8.721 + side * 2.341
        m.panel("brick", (x, y, z - 0.167), (5.71, 5.87, 0.35), spacing=0.4)
        for k in (-1, 1):
            for j in (-1, 1):
                m.pole(
                    "elm",
                    (x + 2.213 * j, y + 2.368 * k, z),
                    (x + 2.213 * j, y + 2.368 * k, z + 3.566),
                    0.128,
                    sides=12,
                )
                m.pole(
                    "ebony",
                    (x + 2.213 * j, y + 2.368 * k, z + 2.671),
                    (x + 1.43 * j, y + 2.368 * k, z + 3.488),
                    0.061,
                )
            m.box("walnut", (x, y + 2.368 * k, z + 3.381), (5.427, 0.164, 0.261))
        for i in range(12):
            v = y + 2.267 - i * 0.411
            m.box("cedar", (x + 2.313 * side, v, z + 1.637), (0.084, 0.399, 3.21))
        roof(m, (x, y, z + 3.521), 6.279, 6.632, 1.231, colour="tile", frame="elm", accent="iron")
        for u in (-1, 1):
            post = x + 1.98 * u
            m.box("ebony", (post, y, z + 1.129), (0.124, 0.62, 2.171))
        for j in range(4):
            h = z + 0.43 + j * 0.518
            m.box("cedar", (x, y, h), (4.277, 0.651, 0.087))
            for k in range(8):
                if rng.random() < 0.28:
                    continue
                a = x - 1.657 + 0.478 * k
                if j == 1:
                    saggar(m, a, y, h + 0.044, rng, scale=1.11)
                else:
                    m.lathe(
                        rng.choice(("kilnClay", "celadon", "ceramic")),
                        (a, y, h + 0.044),
                        [
                            (0.079, 0),
                            (0.104, 0.015),
                            (0.107, 0.076),
                            (0.157, 0.183),
                            (0.149, 0.217),
                            (0.071, 0.284),
                            (0.077, 0.33),
                            (0.082, 0.34),
                            (0.061, 0.34),
                            (0.057, 0.313),
                            (0.061, 0.296),
                        ],
                        sides=20,
                    )
    for j in range(26):
        u = -(2.891 + (j % 4) * 0.471 + 0.328 * sin(j))
        y = 6.271 + (j // 4) * 0.511 + rng.uniform(-0.097, 0.096)
        stop = rng.randint(1, 6)
        for i in range(stop):
            saggar(
                m,
                u + i * 0.019,
                y,
                FLOOR + 0.167 * i,
                rng,
                fraction=rng.uniform(0.34, 0.91) if i == stop - 1 else 1,
            )
    for i in range(36):
        d = rng.uniform(-7, 11)
        x = rng.choice((-1, 1)) * rng.uniform(6.61, 7.11)
        blades(m, (x, d, FLOOR - 0.043), rng.uniform(0.286, 0.539), rng)


def sherds(m, x, y, z, rng, count):
    """Curved, thick pieces of fired glaze instead of texture decals."""
    for _ in range(count):
        a = rng.uniform(0, tau)
        centre = Vector((x + rng.uniform(-0.72, 0.81), y + rng.uniform(-1.391, 1.291), z + 0.016))
        along = Vector((cos(a), sin(a), 0)) * rng.uniform(0.051, 0.17)
        high = Vector((0, 0, 1))
        across = Vector((-sin(a), cos(a), 0)) * rng.uniform(0.018, 0.063)
        rows = [[], []]
        for j in range(7):
            t = j / 3 - 1
            p = centre + along * t + high * (t * t * 0.027)
            for k in range(2):
                rows[k].append(m.point(p + across * ((2 * k - 1) * rng.uniform(0.43, 1.13))))
        m.band(rng.choice(("celadon", "ceramic", "pale", "kilnBrick")), rows[0], rows[1])
        rim = rows[0] + rows[1][::-1]
        bottom = [m.point(Vector(m.points[v]) - high * 0.013) for v in rim]
        m.join("kilnClay", bottom, rim)
        m.band("kilnClay", bottom[7:][::-1], bottom[:7])


def salvage(rng):
    m = Model("Kiln | workshops and fragments")
    shelves(m, rng)
    for s in (-1, 1):
        for x, d in ((3.81, -5.649), (4.779, 11.846), (6.137, 14.38)):
            sherds(m, s * x, d, FLOOR, rng, 21)
        for i in range(38):
            x = s * rng.uniform(3.04, 4.87)
            y = rng.uniform(12.374, 16.37)
            boulder(m, rng.choice(FIRED), (x, y, FLOOR - 0.066), (0.237, 0.173, rng.uniform(0.12, 0.34)), rng)
    x, y = 3.721, 14.741
    # The shovel shaft lies on a lower heap of broken earth.
    handle = Vector((0.37, 0.611, 1.171)).normalized()
    p = Vector((x, y, FLOOR + 0.086))
    m.pole("elm", p + 0.211 * handle, p + 1.37 * handle, 0.021, sides=16)
    lateral = handle.cross(Vector((0, 0, 1))).normalized()
    for s in (-1, 1):
        m.pole("iron", p + 1.211 * handle, p + 1.367 * handle + s * 0.083 * lateral, 0.012, sides=12)
    m.pole("ebony", p + 1.367 * handle - 0.091 * lateral, p + 1.367 * handle + 0.091 * lateral, 0.016, sides=13)
    path = []
    for t, w in ((-0.101, 0.041), (-0.033, 0.126), (0.17, 0.132), (0.217, 0.083), (0.26, 0.029)):
        row = [
            m.point(p + handle * t + lateral * w * j / 5 + handle.cross(lateral) * 0.029 * (j / 5) ** 2)
            for j in range(-5, 6)
        ]
        if path:
            m.band("iron", path, row, smooth=True)
        path = row
    m.pole("iron", p + 0.097 * handle, p + 0.371 * handle, 0.028, 0.022, sides=14)
    m.build()
