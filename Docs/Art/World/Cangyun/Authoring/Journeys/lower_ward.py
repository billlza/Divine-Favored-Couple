"""The lower ward wraps the long street around a through-inn.
The same stepped gables and kiln roofs continue in the eastern ward.
"""

from math import cos, pi, sin
from random import Random

from avenue import pagoda
from craft import column, lantern, roof, screen
from crowd import standing
from garden import tree
from geometry import Model, light
from inn_hall import hall, sign
from kitchen import greens, woven
from mountains import watershed
from private_inquiry import awning
from wine_court import Z


def ground(m, y0, y1, rng):
    # A continuous bed under small cut stones so a player crossing an arris
    # still has a supporting surface; the packing gap is only 4 mm.
    while y0 < y1:
        y = min(y0 + 1.13, y1)
        for j in range(-7, 7):
            x0 = j * 1.171
            x1 = x0 + 1.167
            m.slab(
                rng.choice(("shale", "pale", "grey", "quartz")),
                [(x0, y0, Z), (x1, y0, Z), (x1, y - 0.004, Z), (x0, y - 0.004, Z)],
                Z - 0.141,
                bevel=0.0067,
            )
        y0 = y


def paving(p, rng):
    m = Model("Ward | paved road")
    m.panel("jet", (0, 0, Z - 0.341), (155, 217, 0.651), spacing=3.417)
    for a, b in ((p.d[0] - 13, -32.6), (-4.77, p.d[-1] + 13)):
        ground(m, a, b, rng)
    for s in (-1, 1):
        for y in range(-76, 81, 2):
            if -34 <= y <= -4:
                continue
            x = s * 6.113
            m.box("brick", (x, y, Z + 0.057), (0.371, 1.983, 0.139))
            for j in range(7):
                m.box("iron", (x - 0.37 * s, y - 0.81 + 0.27 * j, Z + 0.007), (0.371, 0.081, 0.013))
    m.build()


def district(seed, *, east=False):
    rng = Random(seed)
    watershed(
        rng, base=-27, radii=(123, 217, 341), heights=(63, 127, 216), columns=253, rows=29, terrain="spires"
    )
    m = Model("Ward | rampart and side streets")
    for s in (-1, 1):
        m.box("brick", (s * 67, 0, Z + 4.711), (4.337, 171, 9.617))
        m.box("brick", (0, 83 * s, Z + 4.311), (141, 6.171, 8.817))
        for i in range(37):
            m.box("brick", ((i - 18) * 3.731, 80 * s, Z + 9.413), (2.73, 0.713, 1.773))
        for i in range(7):
            x = 21 * (i - 3)
            m.box("wornWall", (x, 83 * s, Z + 10.78), (9.411, 6.71, 4.43))
            roof(m, (x, 83 * s, Z + 12.411), 12.31, 8.313, 2.11, pitch=1.13)
        for x in (19, 32, 47, 59):
            for j in range(17):
                y = -73 + j * 9 + rng.uniform(-0.77, 0.77)
                if rng.random() < 0.17:
                    continue
                h = rng.uniform(5, 15.17)
                w = rng.uniform(7.71, 11.37)
                m.box(
                    rng.choice(("putty", "wornWall", "brick", "paperWall")),
                    (x * s, y, Z + 0.5 * h - 0.17),
                    (w, 8.317, h + 0.171),
                )
                for k in (-1, 1):
                    off = x * s + k * w * 0.5
                    m.box("ebony", (off, y, Z + h - 0.31), (0.417, 8.93, 0.27))
                    for t in range(-2, 3):
                        m.box("walnut", (off, y + t * 1.617, Z + h - 1.57), (0.113, 0.793, 1.471))
                # A looser pitch in the second and third row of buildings.
                x0 = x * s
                for u in (-1, 1):
                    for k in range(4):
                        q = Z + h + 0.27 + k * 0.417
                        m.box("tile", (x0, y + u * (3.91 - k), q), (w + 1.113, 2.013, 0.451))
                m.pole(
                    "tile",
                    (x0 - w * 0.5 - 0.71, y, Z + h + 1.91),
                    (x0 + w * 0.5 + 0.71, y, Z + h + 1.91),
                    0.271,
                    sides=8,
                )
        pagoda(m, s * 23.41, 36.31 * s + (17 if east else 0), 5 if s == 1 else 4, Z, rng)
    m.build()


def shophouse(m, s, y, h, rng):
    x = s * rng.uniform(9.871, 11.377)
    d = 9.131
    face = x - s * 3.113
    m.box("elm", (x, y, Z + 0.037), (6.91, d - 0.147, 0.147))
    m.box(rng.choice(("paperWall", "wornWall", "putty")), (x + 0.531 * s, y, Z + h / 2), (5.23, d - 0.537, h))
    m.box("brick", (x, y, Z + 0.437), (5.411, d - 0.373, 0.83))
    for j in range(4):
        q = y + (j - 1.5) * 2.913
        m.box("walnut", (face, q, Z + 0.5 * h), (0.193, 0.223, h))
        if j != 3:
            for a in (0.967, h - 2.117):
                screen(m, face + s * 0.317, q + 1.457, Z + a, 2.713, 0.071, 1.817, pi / 2, "elm")
                m.box("ebony", (face + s * 0.411, q + 1.457, Z + a + 0.931), (0.091, 2.773, 1.983))
    for a in (0.843, 2.84, h - 2.217, h - 0.271):
        m.box("cedar", (face, y, Z + a), (0.247, d - 0.113, 0.143))
    awning_y = face - s * 0.713
    for j in (-1, 1):
        q = y + j * 4.071
        column(m, awning_y, q, Z, 3.613, 0.119, "walnut")
        m.pole("ebony", (face, q, Z + 3.131), (awning_y - 0.29 * s, q, Z + 3.713), 0.081)
        m.pole("elm", (awning_y, q, Z + 3.471), (awning_y - 1.131 * s, q, Z + 3.471), 0.039)
        lantern(
            m,
            (awning_y - 0.93 * s, q, Z + 3.147),
            0.831,
            rng.choice(("lamp", "redlamp")),
            illuminated=j > 0,
            fitted=True,
        )
    m.box("tile", (face - 0.37 * s, y, Z + 3.511), (2.671, d + 0.141, 0.137))
    for j in range(27):
        q = y - 4.371 + 0.337 * j
        m.pole("tile", (face + 0.971 * s, q, Z + 3.713), (face - 1.73 * s, q, Z + 3.437), 0.081, sides=6)
    roof(m, (x, y, Z + h), 7.773, d + 0.17, 2.13, colour="tile", pitch=0.691)


def counter(m, x, y, rng, kind):
    m.box("elm", (x, y, Z + 0.831), (0.813, 3.613, 0.067))
    for s in (-1, 1):
        for side in (-1, 1):
            m.box("walnut", (x + 0.313 * s, y + 1.691 * side, Z + 0.413), (0.093, 0.093, 0.821))
        m.box("ebony", (x + s * 0.317, y, Z + 0.731), (0.071, 3.497, 0.113))
    for j in range(4):
        q = y + (j - 1.5) * 0.817
        if kind == "布":
            for k in range(4):
                a = Z + 0.937 + 0.143 * k
                m.pole(
                    rng.choice(("sandFlax", "plumGauze", "fadedIndigo", "sectSilk")),
                    (x - 0.311, q, a),
                    (x + 0.311, q, a),
                    0.071,
                    sides=19,
                )
                m.pole("culm", (x - 0.337, q, a), (x + 0.337, q, a), 0.027, sides=9)
        else:
            pos = (x, q, Z + 0.8645)
            woven(m, pos, 0.299, 0.179)
            if j % 2:
                greens(m, (x, q, Z + 0.981), rng, 11)
            else:
                for i in range(23):
                    a = i * 2.399
                    r = 0.229 * (i / 23) ** 0.5
                    m.cushion(
                        ("ochre", "sienna", "reed", "spruce")[j % 4],
                        (x + r * cos(a), q + r * sin(a), Z + 1.107 - 0.131 * (i / 23)),
                        (0.063, 0.063, 0.071),
                        loops=4,
                        sides=7,
                    )


def lower_ward(p, rng):
    district("Street | south")
    paving(p, rng)
    hall(p, rng)
    m = Model("Ward | market stalls")
    people = Model("Ward | bystanders")
    for s in (-1, 1):
        for j, y in enumerate((-69, -58, -47, -37, -0.117, 11, 22, 35, 46, 57, 69)):
            if j in (3, 4) and s > 0:
                continue
            if j == 7 and s < 0:
                awning(m, -7.81, y, Z, s, rng)
                sign(m, -5.613, y - 1.73, Z + 2.411, "药", 1.113)
            else:
                shophouse(m, s, y, rng.uniform(6.211, 9.717), rng)
            if j in (2, 5, 7, 9) and not (s > 0 and j == 5):
                kind = ("米", "布", "茶", "药")[j % 4]
                x = s * (5.271 if j not in (2, 7) or s < 0 else 6.43)
                counter(m, x, y, rng, kind)
                if j != 7 or s > 0:
                    sign(m, x, y + 1.057, Z + 2.69, kind, 1.037)
            if j in (0, 1, 6, 8, 10):
                tree(
                    m,
                    (s * 5.713, y - 0.917, Z - 0.17),
                    rng.uniform(4.071, 6.37),
                    rng,
                    species="willow" if j % 2 else "peach",
                    full=False,
                )
            if j not in (3, 4, 5):
                for k in range(2):
                    d = y + rng.uniform(-1.713, 1.713) + 1.17 * k
                    x = p.edge(d, s) + s * (0.977 + 0.817 * k)
                    if abs(x) > 4.87:
                        continue
                    standing(people, (x, d, Z), -s * 1.41 + rng.uniform(-0.53, 0.53), rng, hairpin=k == 0)
    for x, y in ((-4.113, 12.413), (-4.471, 13.517), (-3.757, 17.717), (-3.93, 18.713), (5.713, 9.113)):
        standing(people, (x, y, Z), rng.uniform(0.31, 1.73) if x < 0 else -1.237, rng, middle=True)
    light("Ward | lantern wash", (4.717, 13.311, Z + 3.071), 4.31, color=(1.131, 0.891, 0.613), landmark=True)
    light("Ward | sky spill", (4.31, 15.91, Z + 2.573), 4.371, color=(0.671, 0.831, 1.411), landmark=True)
    m.build()
    people.build()
