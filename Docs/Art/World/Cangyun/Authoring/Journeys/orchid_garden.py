"""Two spaces for two distinct moments. Architectural details and the
orchard are staging choices, not claims about their relative geography.
"""

from math import tau

from craft import column, hall, lantern, moon_gate, roof, stone_lamp
from garden import blades, fringe, tree, valley
from geometry import Model, light, track
from herbalists import valley_floor
from mountains import watershed
from stonework import boulder

SOIL = 5.64
COURT = 6.1


def low_wall(m, x, a, b, z, h):
    mid = (a + b) / 2
    m.box("putty", (x, mid, z + h / 2), (0.317, b - a, h))
    for dh, size, key in ((0.091, 0.219, "brick"), (h - 0.09, 0.18, "cedar"), (h + 0.063, 0.167, "tile")):
        m.box(key, (x, mid, z + dh), (0.531, b - a, size))


def lattice(m, x, d, z, span, height, pitch):
    # A square frame with clipped 45-degree bars. Light reaches the walk
    # through the actual holes on both sides of the opening.
    for k in (-1, 1):
        m.box("cedar", (x, d + k * span / 2, z), (0.137, 0.13, height + 0.17))
        m.box("cedar", (x, d, z + k * height / 2), (0.137, span, 0.111))
    count = int((span + height) / (2 * pitch))
    for i in range(-count, count + 1):
        delta = pitch * i
        low = max(-span / 2, -height / 2 - delta)
        high = min(span / 2, height / 2 - delta)
        if high - low < 0.04:
            continue
        for sign in (-1, 1):
            m.pole(
                "elm",
                (x, d + low, z + sign * (low + delta)),
                (x, d + high, z + sign * (high + delta)),
                0.0247,
                sides=5,
            )
    m.rim("bronze", (x, d, z), min(span, height) * 0.329, 0.039, angle=tau / 4, sides=30)


def court(p, rng):
    base = Model("Mountain orchard | soil and terraces")
    valley(base, p, p.d[0], p.d[-1], rng, width=77.18, rise=8.41, apron=12.77)
    valley_floor(base, p, p.d[0], -18, rng, apron=1.81)
    base.box("earth", (0, -8.5, SOIL - 0.38), (23.37, 19.0, 0.76))
    track(
        base,
        p,
        1,
        19,
        keys=("shale", "grey", "limestone"),
        apron=1.47,
        span=0.718,
        columns=5,
        bed="shale",
        rng=rng,
    )
    base.box("grey", (1.713, 31.75, COURT - 0.471), (23.391, 25.5, 0.942))
    track(base, p, 44.5, 67, span=1.16, columns=4, apron=1.49, bed="rock", rng=rng)
    base.build()

    plants = Model("Mountain orchard | ridge and meadow")
    fringe(plants, p, -57, -23, rng, density=3.771, scale=0.617)
    fringe(plants, p, 47, 67, rng, density=3.74, scale=0.731)
    for side in (-1, 1):
        for i in range(17):
            y = -54.1 + 7.1 * i + rng.uniform(-1.81, 1.71)
            near = y < -21 or y > 48
            x = p.edge(y, side) + (rng.uniform(2.73, 6.11) if near else 15.73) * side
            z = p.elevation(y) - 0.469
            boulder(plants, "moss", (x, y, z), (1.863, 1.37, 0.771), rng)
            tree(
                plants,
                (x, y, z + 0.51),
                rng.uniform(3.7, 7.177),
                rng,
                species="plum" if rng.random() < 0.28 else "pine",
                full=False,
            )
    plants.build()
    watershed(rng, centre=(0, 8), base=-7.14, radii=(81, 142, 212), heights=(37, 88, 149))

    m = Model("Mountain orchard | herbal beds")
    for i in range(8):
        y = -15.864 + i * 1.807
        x = -6.417
        m.box("brick", (x, y, SOIL + 0.151), (4.727, 1.291, 0.302))
        m.box("earth", (x, y, SOIL + 0.313), (4.591, 1.189, 0.047))
        for s in (-1, 1):
            m.box("cedar", (x, y + s * 0.617, SOIL + 0.33), (4.723, 0.081, 0.137))
        for j in range(12):
            u = x + 0.37 * (j - 5.5)
            h = rng.uniform(0.19, 0.46)
            for v in (-0.31, 0, 0.31):
                blades(m, (u, y + v, SOIL + 0.321), h, rng, stems=9, flower="pollen" if i % 3 == 0 else None)
    for x, y, h in [(6.14, -16.21, 6.57), (7.81, -4.396, 4.731), (-4.671, -0.733, 4.217)]:
        tree(m, (x, y, SOIL - 0.067), h, rng, species="plum", full=False)
    hall(m, (8.147, -9.31, SOIL), 4.597, 6.437, 3.5, lit=True)
    low_wall(m, -10.147, -18, 1, SOIL, 2.64)
    low_wall(m, 11.01, -18, 1, SOIL, 2.64)
    moon_gate(m, (0.014, 1, SOIL - 0.061), 2.51, width=22, lit=True)
    m.build()

    m = Model("Connecting gallery | open lattice")
    moon_gate(m, (-2.117, 11, SOIL - 0.071), 2.62, width=22)
    for s in (-1, 1):
        x = -1.013 + s * 4.97
        for i in range(3):
            d = 1.013 + 3.322 * i
            column(m, x, d, SOIL, 4.41, 0.17, timber="cedar")
            lattice(m, x, d + 1.661, SOIL + 2.09, 3.07, 2.547, 0.39)
        low_wall(m, x, 1, 11, SOIL, 0.707)
        stone_lamp(m, -1.471 + s * 3.717, 14.271, p.elevation(14.271), 1.14)
    roof(m, (-1.013, 6, SOIL + 4.371), 11.151, 10.11, 1.63)
    m.build()


def chamber():
    m = Model("Cultivation | recessed gallery")
    x0, y0 = 1.713, 31.75
    for side in (-1, 1):
        x = x0 + side * 10.231
        for j in range(5):
            y = y0 + (j - 2) * 5.117
            column(m, x, y, COURT, 7.71, 0.31, timber="ebony")
            lattice(m, x, y, COURT + 3.463, 4.773, 4.369, 0.473)
            lantern(m, (x - side, y, COURT + 4.91), 1.06, illuminated=True)
        low_wall(m, x + 0.147 * side, 19.19, 44.337, COURT, 1.177)
    for j in range(3):
        r = 4.211 + 0.691 * j
        m.hoop("bronze", (5.317, 31.047, COURT + 0.008), r, 0.011, sides=91)
    roof(m, (x0, y0, COURT + 7.77), 23.141, 25.751, 4.1, colour="tile", frame="ebony")
    m.build()
    light("Orchid | morning", (3.61, -9.41, 8.661), 3.91, color=(1.074, 0.913, 0.681), landmark=True)
    light("Cultivation | cold caustic", (5.417, 30.14, 9.461), 7.71, color=(0.731, 0.891, 1.171), landmark=True)
