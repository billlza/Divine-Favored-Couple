"""A stone gallery follows the upper path. The declining approach
reaches almost to the water at the far end of the ravine.
"""

from math import cos, sin, tau
from random import Random

from cliff_pines import ledges, roots
from geometry import Model, light, track, weather
from hill_tracks import edges, ramble
from mountains import watershed, wooded_peak
from ravine_geology import outcrops
from sight_marks import Z
from stonework import boulder, cliff_path
from summit_spurs import fold, timberline


def newel(m, x, y, z, scale, lit):
    m.box("wet", (x, y, z - 0.013), (0.53 * scale, 0.53 * scale, 0.31))
    m.pole("pale", (x, y, z + 0.131), (x, y, z + 0.89 * scale), 0.213 * scale, 0.141 * scale, sides=8)
    m.hoop("bronze", (x, y, z + 0.71 * scale), 0.159 * scale, 0.023 * scale, sides=18)
    v = z + 0.87 * scale
    m.box("wet", (x, y, v), (0.49 * scale, 0.49 * scale, 0.11 * scale))
    if lit:
        m.pole(
            "paperLight", (x, y, v + 0.057 * scale), (x, y, v + 0.511 * scale), 0.19 * scale, 0.19 * scale, sides=8
        )
        for k in range(8):
            a = tau * k / 8
            u, w = x + 0.19 * scale * cos(a), y + 0.19 * scale * sin(a)
            m.pole("bronze", (u, w, v + 0.03 * scale), (u, w, v + 0.513 * scale), 0.017 * scale, sides=6)
        m.pole(
            "blackSteel",
            (x, y, v + 0.513 * scale),
            (x, y, v + 0.671 * scale),
            0.37 * scale,
            0.127 * scale,
            sides=8,
        )
        light("Gallery | eaves", (x, y, v + 0.313 * scale), 2.41 * scale, color=(1.0, 0.731, 0.41))
    v += 0.661 * scale if lit else 0.057 * scale
    m.cushion("jade", (x, y, v + 0.077 * scale), (0.091 * scale, 0.091 * scale, 0.13 * scale), sides=13, loops=9)


def balusters(m, marks):
    for j, (x, y, z) in enumerate(marks):
        newel(m, x, y, z, 1.0, j % 2 == 0)
        if not j:
            continue
        u, d, h = marks[j - 1]
        for f, r, key in ((0.26, 0.077, "wet"), (0.717, 0.079, "pale"), (0.819, 0.019, "bronze")):
            m.pole(key, (u, d, h + f), (x, y, z + f), r, sides=8)
        for k in range(1, 6):
            t = k / 6
            a, b, c = u + (x - u) * t, d + (y - d) * t, h + (z - h) * t
            m.pole("pale", (a, b, c + 0.27), (a, b, c + 0.71), 0.051, 0.039, sides=8)
            m.cushion("wet", (a, b, c + 0.471), (0.079, 0.079, 0.097), sides=8, loops=5)


def covered_walk(m, p, start, end):
    def roof(t, k):
        d = start + (end - start) * t
        x = (p.edge(d, -1) + p.edge(d, 1)) * 0.5
        h = 4.71 - 1.43 * abs(k) + 0.613 * k * k + 0.291 * (abs(2 * t - 1) ** 7)
        return x + k * 3.67, d, p.elevation(d) + h

    for side in (-1, 1):
        for j in range(7):
            t = j / 6
            x, d, v = roof(t, side * 0.747)
            z = p.elevation(d)
            m.box("wet", (x, d, z - 0.071), (0.69, 0.69, 0.47))
            m.pole("iron", (x, d, z + 0.097), (x, d, v), 0.171, 0.147, sides=14)
            for h in (0.217, 0.349, 2.83, 3.19):
                m.hoop("bronze", (x, d, z + h), 0.17, 0.027, sides=19)
            for i in range(3):
                m.box(
                    "bronze" if i == 1 else "iron",
                    (x, d, z + 3.361 + i * 0.147),
                    (0.71 + i * 0.347, 0.38 + i * 0.149, 0.153),
                )
            if side == 1:
                m.pole("iron", roof(t, -1), roof(t, 1), 0.119, sides=8)
            if j % 2 == 0:
                u, w = roof(t, side * 0.61)[:2]
                m.pole("bronze", (u, w, z + 2.877), (u, w, v), 0.013, sides=6)
                m.cushion("paperLight", (u, w, z + 2.811), (0.141, 0.141, 0.217), sides=16, loops=13)
                m.hoop("bronze", (u, w, z + 2.681), 0.109, 0.019, sides=17)
                light("Gallery | hanging lamp", (u, w, z + 2.513), 3.13, color=(1.0, 0.681, 0.311))
        previous = None
        for i in range(111):
            t = i / 110
            crest = 0.037 if i % 2 else -0.011
            row = []
            for a in range(21):
                x, d, h = roof(t, side * a / 20)
                row.append(m.mapped((x, d, h + crest), a / 8, t * 13.0))
            if previous:
                m.band("wet", previous, row)
            previous = row
            if i % 5 == 0:
                m.cable("iron", [roof(t, side * a / 20) for a in range(21)], 0.061, sides=8)
        m.cable("bronze", [roof(i / 110, side) for i in range(111)], 0.091, sides=9)
    m.cable("blackSteel", [roof(i / 110, 0.0) for i in range(111)], 0.137, sides=9)


def gallery(m, p):
    # The rafter feet and each glazed tile are sampled on the same
    # sloping roof. The raised eaves stay above the walking corridor.
    for start, end in ((-43.31, -28.31), (15.71, 34.71)):
        covered_walk(m, p, start, end)


def platform(rng):
    pad = Model("Overlook | witness stand")
    pad.panel("wornFloor", (7.313, 0.0, Z - 0.219), (10.841, 14.217, 0.438), spacing=0.337)
    pad.build()
    m = Model("Overlook | foot of the column")
    m.box("shale", (7.371, 0.0, Z - 13.537), (11.041, 14.631, 26.553))
    for j in range(17):
        a = tau * j / 17
        x = 7.233 + 5.13 * cos(a)
        if x > 3.137:
            boulder(m, "ridge", (x, 6.947 * sin(a), Z - 14.57), (2.73, 2.13, 13.93), rng, lean=0.131)
    for side in (-1, 1):
        balusters(m, [(2.913 + j * 2.337, side * 6.713, Z) for j in range(5)])
        for j in range(8):
            m.box("bronze", (2.913 + j * 1.143, side * 5.937, Z + 0.00091), (1.119, 0.041, 0.003))
    balusters(m, [(12.263, 2.137 * j, Z) for j in range(-3, 4)])
    m.build()
    light("Gallery | rim", (5.631, 0.793, Z + 2.413), 3.17, color=(1.0, 0.677, 0.413), landmark=True)
    light("Gallery | reflected sky", (3.391, -0.017, Z + 2.071), 2.171, color=(0.83, 0.891, 1.0), landmark=True)
    light("Gallery | under eave", (4.711, -2.971, Z + 2.137), 2.71, color=(1.0, 0.713, 0.501), landmark=True)


def ravine(p):
    rng = Random("Pines above the cold pool")
    hills = watershed(
        rng,
        base=-37.0,
        centre=(0.971, 3.3),
        radii=(83.0, 151.0, 216.0),
        heights=(73.0, 116.0, 163.0),
        terrain="gorge",
        columns=361,
        rows=41,
        sculpt=fold,
    )
    timberline(hills)
    m = Model("Overlook | shores")
    for side in (-1, 1):
        for j in range(13):
            d = -69.13 + 12.1 * j + rng.uniform(-2.0, 3.0)
            x = side * rng.uniform(23.0, 52.0)
            h = rng.uniform(18.0, 47.0) + 7.73 * cos(d * 0.051)
            point, face = len(m.points), len(m.faces)
            if j % 3 == 2:
                ledges(m, x, d, h, 6.737, 9.371, rng)
            else:
                wooded_peak(m, (x, d, h), (7.33, 11.31, h + 31.0), 3.713, rng, 7, resolution=41)
            outcrops(m, x, d, h, side, point, face)
        for j in range(19):
            d = -51.71 + 6.413 * j
            if (side > 0 and -11.17 < d < 9.91) or -47.0 < d < -27.0 or 13.0 < d < 38.0:
                continue
            roots(m, p.edge(d, side) + side * 1.377, d, p.elevation(d), side, rng.uniform(2.1, 5.4), rng)
        for j in range(37):
            d = -61.13 + 3.79 * j
            x = p.edge(d, side) + side * rng.uniform(7.0, 21.0)
            boulder(
                m, rng.choice(("ridge", "rock", "moss")), (x, d, 9.13), (2.37, 2.13, rng.uniform(1.31, 4.77)), rng
            )
    # The unbroken plane is shared by the water and reflected scene.
    last = None
    for j in range(-53, 54):
        row = []
        for i in range(-39, 40):
            x, d = i * 2.319, j * 2.273
            row.append(m.mapped((x, d, 10.713), x, d))
        if last is not None:
            m.band("pond", last, row, smooth=True)
        last = row
    weather(m, "stars", ((-23.0, 19.0), (-47.0, 53.0), (11.0, 46.0)), 417, 0.019, rng)
    m.build()


def overlook(p, rng):
    m = Model("Overlook | stone steps")
    for a, b in ((-54.0, -43.31), (34.71, 71.0)):
        ramble(m, p, a, b, 1.317)
        edges(p, a + 0.41, b - 0.41, sparse=True)
    track(
        m,
        p,
        -43.31,
        34.71,
        keys=("wet", "wornFloor", "wornFloor", "pale"),
        span=0.691,
        columns=6,
        apron=0.619,
        bed="shale",
        rng=rng,
    )
    cliff_path(m, p, -54.0, 71.0, rng, apron=1.423, depth=51.0)
    gallery(m, p)
    for s in (-1, 1):
        for a, b in ((-51.71, -45.17), (-26.73, -9.91), (8.71, 14.31), (38.73, 52.71), (58.0, 69.91)):
            n = round((b - a) / 2.417)
            marks = [a + (b - a) * k / n for k in range(n + 1)]
            balusters(m, [(p.edge(d, s) + s * 0.517, d, p.elevation(d)) for d in marks])
    for d in (-6.731, -3.367, 0.013, 3.391, 6.747):
        newel(m, p.edge(d, -1) - 0.471, d, p.elevation(d), 1.21, True)
    m.build()
    platform(rng)
    ravine(p)
