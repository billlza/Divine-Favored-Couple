"""Old kiln, chapter 181. Descend from the hills to the live broadcast."""

from math import cos, sin, tau
from random import Random

from broadcast import BASE, END, STILL, presenter
from craft import roof
from garden import blades, tree, tuft
from geometry import Model, light, track
from inspections import examine
from kiln_vault import FLOOR, firing_chamber
from kiln_yard import salvage
from mountains import watershed, distant_grove
from movement import clip
from stonework import boulder


def terraces(m, p, rng):
    """Banks meet each grade break. Keep the two workshops on level ground."""
    for s in (-1, 1):
        previous = None
        for j in range(89):
            y = -47 + j * 0.754
            bank = p.edge(y, s)
            h = p.elevation(y) - 0.079
            gradient = max(0, min(1, (-y - 3) / 11))
            row = []
            for i in range(38):
                a = i / 37
                run = 46.4 * a
                reach = (1.423 + 2.31 * gradient) * sin(0.279 * y + 0.161 * i) + 1.431 * cos(0.361 * y - 0.281 * i)
                rough = (1 + cos(0.28 * y - 0.423 * i)) * 0.561 + rng.uniform(-0.33, 0.39)
                u = bank + s * (run + 0.682 + rng.uniform(-0.27, 0.27) * min(1, run))
                z = h + min(1, max(0, (run - 0.91 - 8.31 * (1 - gradient)) / 9)) * (reach + rough + 1.27)
                z += max(0, a - 0.421) * (14.361 + 6.96 * sin(0.086 * y + 0.03 * i) + 2.93 * cos(0.93 * i))
                row.append(m.point((u, y + 0.131 * sin(i * 0.416), z)))
            if previous:
                a, b = (previous, row) if s == 1 else (row, previous)
                m.band("fern", a, b, smooth=True)
            previous = row
            if j % 5 == 0:
                x, _, top = m.points[row[17]]
                tree(m, (x, y, top - 0.437), rng.uniform(4.71, 9.794), rng, species="pine", full=False)
                distant_grove(m, m.points[row[26]], rng.uniform(7.718, 12.634), rng, 5)
            if y > -8:
                continue
            for l in range(3):
                d = y + rng.uniform(-0.593, 0.571)
                u = p.edge(d, s) + s * rng.uniform(0.817, 3.719)
                h = p.elevation(d)
                r = rng.uniform(0.071, 0.539)
                boulder(
                    m, rng.choice(("moss", "kilnBank", "shale")), (u, d, h - 0.11), (r, r * 0.831, r * 0.69), rng
                )
                blades(m, (u, d, h - 0.048), rng.uniform(0.22, 0.371), rng, stems=10)
            if j % 6 == 0:
                u = bank + s * (5.471 + rng.uniform(-0.341, 0.941))
                tree(
                    m, (u, y, h - 0.731), rng.uniform(5.331, 8.46), rng, species="willow" if j % 12 == 0 else "pine"
                )
                tuft(m, (u, y, h + 0.23), (1.471, 1.218, 0.991), rng, density=29)
    # Beyond the yard, former kiln stacks and cracked roofs establish
    # the scale of the slope and remain visible on the return walk.
    for i in range(-4, 5):
        x = i * 9.431
        y = 31.617 + rng.uniform(-3.1, 3.1)
        z = FLOOR + 5.461
        if i % 2 == 0:
            h = rng.uniform(7.21, 19.31)
            m.lathe(
                "brick",
                (x, y, z - 2.71),
                [
                    (1.423, 0),
                    (1.39, 2.691),
                    (0.84, h - 0.699),
                    (0.987, h - 0.582),
                    (0.981, h),
                    (0.771, h),
                    (0.742, h - 2.31),
                ],
                sides=29,
            )
            for j in range(6):
                m.hoop("iron", (x, y, z + 0.27 + j * (h - 4.21) / 5), 1.396 - 0.47 * j / 5, 0.061, sides=28)
        else:
            m.box("brick", (x, y, z + 1.081), (8.761, 8.4, 5.597))
            roof(m, (x, y, z + 3.913), 10.194, 9.334, 2.141, colour="tile", accent="iron", frame="elm")
        distant_grove(m, (x, y - 2.316, z + 0.881), 6.147, rng, 5)
    for i in range(-7, 8):
        x = i * 6.01
        h = rng.uniform(4.4, 7.431)
        y = -52.691 + rng.uniform(-2.3, 2.3)
        boulder(m, "moss", (x, y, -0.079), (6.181, 6.417, h), rng, sides=19)
        distant_grove(m, (x, y, h - 0.791), 7.417, rng, 6)


def broken_tiles(m, p, rng):
    """Stagger hand-laid brick joints without opening holes underfoot."""
    y0 = -9.0
    count = 0
    while y0 < 15.67:
        y1 = y0 + rng.uniform(0.296, 0.451)
        left = p.edge(y0, -1) - rng.uniform(0.41, 0.663)
        right = p.edge(y0, 1) + rng.uniform(0.41, 0.663)
        lip = p.edge(y1, -1) - rng.uniform(0.41, 0.663)
        limit = p.edge(y1, 1) + rng.uniform(0.41, 0.663)
        edge = [0]
        if count % 2:
            edge.append(0.064)
        while edge[-1] < 0.72:
            edge.append(edge[-1] + rng.uniform(0.117, 0.193))
        if edge[-1] < 0.83:
            edge.append((1 + edge[-1]) * 0.5)
        edge.append(1.0)
        for a, b in zip(edge, edge[1:]):
            corners = []
            for u, d, l, r in (
                (a, y0, left, right),
                (b, y0, left, right),
                (b, y1, lip, limit),
                (a, y1, lip, limit),
            ):
                corners.append((l + u * (r - l), d, FLOOR - rng.uniform(0, 0.0027)))
            key = rng.choice(
                (
                    "kilnClay",
                    "kilnBrick",
                    "kilnClay",
                    "kilnClay",
                    "kilnBank",
                    "cinder" if rng.random() < 0.1 else "kilnBank",
                )
            )
            m.slab(key, corners, FLOOR - 0.179, bevel=0.0087)
        y0 = y1
        count += 1
    # The patch beside the cart road has sat higher since the bank washed away.
    for j in range(6):
        for i in range(5):
            x = 3.136 + 0.437 * i
            y = 2.76 + 0.324 * j
            m.slab(
                rng.choice(("kilnBank", "kilnLoess", "kilnBank")),
                [(x, y, FLOOR), (x + 0.436, y, FLOOR), (x + 0.436, y + 0.323, FLOOR), (x, y + 0.323, FLOOR)],
                FLOOR - 0.087,
                bevel=0.004,
            )


def field_edge(m, rng, s):
    for j in range(33):
        y = -7.731 + rng.uniform(0, 22.61)
        x = s * rng.uniform(5.852, 7.119)
        r = rng.uniform(0.19, 0.793)
        boulder(
            m,
            rng.choice(("kilnBank", "kilnClay", "moss")),
            (x, y, FLOOR - r * 0.197),
            (r, r * 1.173, r * 0.731),
            rng,
            sides=13,
        )
        if j % 2 == 0:
            tuft(m, (x, y, FLOOR + 0.087), (0.512, 0.631, 0.546), rng, density=12, fine=True)
        for k in range(5):
            x = s * rng.uniform(5.573, 7.179)
            blades(m, (x, y + rng.uniform(-0.887, 0.799), FLOOR - 0.033), rng.uniform(0.211, 0.654), rng, stems=9)
    for k in range(41):
        y = rng.uniform(-8, 15)
        x = s * rng.uniform(2.79, 3.043)
        if k % 3 == 0:
            blades(m, (x, y, FLOOR - 0.021), rng.uniform(0.17, 0.363), rng, stems=7)
        for j in range(3):
            r = rng.uniform(0.011, 0.075)
            boulder(
                m,
                rng.choice(("kilnClay", "kilnLoess", "moss")),
                (x + rng.uniform(-0.11, 0.31), y + rng.uniform(-0.32, 0.37), FLOOR - 0.007),
                (r, r * 0.817, 0.461 * r),
                rng,
                sides=6,
            )
    for i in range(8):
        x = s * (12.481 + 0.719 * sin(4 * i))
        y = -9.33 + 3.314 * i
        boulder(
            m,
            "moss",
            (x, y, FLOOR - 0.316),
            (rng.uniform(1.391, 3.191), 2.19, rng.uniform(0.91, 2.79)),
            rng,
            sides=14,
        )
        tuft(m, (x, y, FLOOR + 0.811), (1.61, 2.69, 1.511), rng, density=29)


def road(p, rng):
    m = Model("Kiln | spoil heaps along the cart road")
    watershed(
        rng,
        centre=(0, -7),
        base=-15,
        radii=(79, 151, 239),
        heights=(54, 82, 126),
        terrain="forest",
        columns=317,
        rows=31,
    )
    m.box("earth", (0, 3.14, -0.91), (127, 130, 2.01))
    terraces(m, p, rng)
    track(
        m,
        p,
        -47,
        -9,
        keys=("kilnDust", "kilnDust", "earth", "kilnDust"),
        span=2.331,
        columns=3,
        base=0.52,
        apron=1.781,
        split=0.0019,
        bevel=0.004,
        bed="earth",
        rng=rng,
    )
    m.panel("kilnDust", (0, 5.891, FLOOR - 0.39), (37.2, 29.793, 0.755), spacing=0.691)
    broken_tiles(m, p, rng)
    for s in (-1, 1):
        field_edge(m, rng, s)
        last = None
        for i in range(19):
            y = -39 + i * 1.49
            x = p.edge(y, s) + s * 0.669
            z = p.elevation(y)
            m.pole("elm", (x, y, z - 0.27), (x + s * 0.081, y, z + 0.417), 0.054, 0.036, sides=9)
            if last is not None:
                a, b, h = last
                m.cable(
                    "hemp",
                    [(a, b, h), ((x + a) * 0.5, (y + b) * 0.5, (z + h) * 0.5 + 0.076), (x, y, z + 0.371)],
                    0.0134,
                )
            last = x, y, z + 0.371
    for j in range(7):
        x = -9.179
        y = -2.161
        a = j * tau / 7
        boulder(m, "kilnBank", (x + cos(a) * 1.641, y + sin(a) * 1.613, FLOOR + 0.613), (1.546, 1.271, 1.317), rng)
    tree(m, (-9.381, -1.317, FLOOR - 0.291), 12.921, rng, species="willow", full=True, fine=True)
    m.build()


def blood_kiln(p, rng):
    clip(END, (BASE.x, BASE.y, FLOOR + 1.199), 5.431, still=STILL)
    road(p, rng)
    firing_chamber(Random("kiln.excavation"))
    salvage(Random("kiln.yard"))
    presenter(Random("kiln.host"))
    light(
        "Broadcast | face return", (3.514, 1.817, FLOOR + 2.249), 2.811, color=(1.033, 0.871, 0.766), landmark=True
    )
    light("Broadcast | ambient", (5.618, 4.56, FLOOR + 2.371), 4.082, color=(0.61, 0.741, 1.1))
    examine("approach", (-2.031, -19.074, 4.871), (-1.827, -15.856, 4.769), 21.9)
    examine("camera", (4.463, 2.797, 3.057), (4.6028, 2.5117, 2.994), 18.9)
    examine("mouth", (-1.01, 13.151, FLOOR + 1.496), (0.247, 19.77, FLOOR + 2.046), 47.2)
