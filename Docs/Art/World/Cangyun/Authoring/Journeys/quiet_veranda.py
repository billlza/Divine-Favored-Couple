"""A continuous timber walk with a projecting private bay over water."""

from math import pi, sin

from craft import column, hall, lantern, roof, stone_lamp
from garden import blades, tree
from geometry import Model, track
from herbalists import valley_floor
from mathutils import Vector
from mountains import watershed, wooded_peak
from quiet_cast import Z
from quiet_flowers import vine
from quiet_pond import LEVEL
from reed_grove import bamboo
from stonework import boulder


def landing(m):
    # Two shallow steps in the deck follow the soles, each board
    # taking its entire load. No overlap with the visitor's path.
    for i in range(26):
        y = 1.125 + 0.421 * i
        level = Z + (0.00177 if y < 6.51 else 0.00571)
        m.box("elm" if i % 3 else "cedar", (4.181, y, level - 0.083), (2.628, 0.419, 0.166))


def rail(m, a, b):
    start, end = Vector(a), Vector(b)
    for h in (0.121, 0.234, 0.827):
        up = Vector((0, 0, h))
        m.pole("cedar", start + up, end + up, 0.046 if h < 0.4 else 0.061, sides=10)
    for p in (start, end):
        m.pole("ebony", p + Vector((0, 0, -0.197)), p + Vector((0, 0, 0.911)), 0.071, sides=9)
        m.cushion("bronze", p + Vector((0, 0, 0.931)), (0.084, 0.084, 0.071), sides=10, loops=5)
    # Diagonal lattice wraps around the bends instead of clipping through
    # the deck where the width changes.
    for i in range(5):
        x = start.lerp(end, i / 5) + Vector((0, 0, 0.263))
        y = start.lerp(end, (i + 1) / 5) + Vector((0, 0, 0.263))
        for lo, hi in ((x, y), (y, x)):
            m.pole("elm", lo, hi + Vector((0, 0, 0.513)), 0.016, sides=6)


def veranda(p, rng):
    m = Model("Veranda | raised landing")
    landing(m)
    m.build()
    m = Model("Veranda | pegged decking")
    track(m, p, -52, -21, rng=rng, apron=0.391, bed="rock")
    track(m, p, 41, 67, rng=rng, apron=0.391, bed="rock")
    track(
        m,
        p,
        -21,
        41,
        rng=rng,
        span=0.317,
        keys=("elm", "cedar", "elm"),
        columns=1,
        apron=0.88,
        split=0.008,
        base=0.177,
        bed="ebony",
        bevel=0.0047,
    )
    # Bridge the narrow seam between the varying width of the main
    # walk and the start of the bay. The threshold itself stays flat.
    m.box("cedar", (2.73, 6.38, Z - 0.09), (0.51, 11.21, 0.147))
    for s in (-1, 1):
        for lo, hi in p.bands(-21, 41, 2.711):
            if s > 0 and hi > 1.0 and lo < 12.31:
                continue
            a = (p.edge(lo, s) + s * 0.731, lo, Z)
            b = (p.edge(hi, s) + s * 0.731, hi, Z)
            rail(m, a, b)
            m.pole("bark", (a[0], lo, LEVEL - 2.341), (a[0], lo, Z - 0.097), 0.135, sides=10)
    for y in (1.027, 3.917, 6.413, 9.17, 11.827):
        m.box("ebony", (4.13, y, Z - 0.233), (2.743, 0.101, 0.193))
        for x in (3.013, 5.34):
            m.pole("bark", (x, y, LEVEL - 2.271), (x, y, Z - 0.181), 0.163, sides=11)
    for a, b in zip((1.0, 3.71, 6.61, 9.31), (3.71, 6.61, 9.31, 11.827)):
        rail(m, (5.38, a, Z), (5.38, b, Z))
    for y in (1.01, 11.827):
        rail(m, (2.807, y, Z), (5.38, y, Z))
    m.build()

    m = Model("Veranda | beams and rafters")
    for y in (-10.77, 17.11):
        for d in (y - 1.973, y + 1.973):
            for s in (-1, 1):
                x = s * 2.617
                column(m, x, d, Z, 3.861, radius=0.146, timber="elm")
                lantern(m, (s * 2.19, d, 9.294), 0.61, frame="ebony")
        roof(m, (0, y, Z + 3.86), 7.041, 6.413, 1.173, colour="celadon")
    # Keep the sight line between the two speakers open. Carry both
    # vine stems and lanterns on the crossbeams at the same stations.
    frames = (1.211, 3.134, 9.317, 11.612)
    for d in frames:
        for x in (-2.61, 5.28):
            column(m, x, d, Z, 4.319, radius=0.149, timber="elm")
    for x in (-2.61, 5.28):
        m.box("ebony", (x, 6.43, Z + 4.261), (0.146, 12.677, 0.21))
    for d in frames:
        m.box("elm", (1.37, d, Z + 4.111), (8.43, 0.217, 0.217))
        for x in (-2.11, 4.773):
            lantern(m, (x, d, Z + 3.313), 0.87, shade="lamp", frame="ebony")
    # Narrow strips of sun fall between the lattices onto the oak boards.
    for i in range(22):
        m.box("cedar", (-2.717 + i * 0.392, 6.43, Z + 4.399), (0.167, 12.117, 0.166))
    for j in range(16):
        m.box("cedar", (1.37, 0.391 + j * 0.807, Z + 4.536), (8.613, 0.116, 0.123))
    m.build()

    m = Model("Veranda | lavender canopies")
    for x in (-2.61, 5.28):
        for y in frames:
            vine(m, x, y, Z + 3.78, rng)
    for d in (-12.743, -8.797, 15.137, 19.083):
        for x in (-2.617, 2.617):
            vine(m, x, d, Z + 3.71, rng, inner=True)
    m.build()


def shelves(p, rng):
    watershed(rng, base=-8.411, radii=(63.0, 114.0, 211.0), heights=(31.0, 61.0, 123.0))
    m = Model("Veranda | banks and bed")
    # Land rises into an embankment around three sides of the water.
    m.box("poolGlass", (0, 9, LEVEL - 1.813), (123, 90, 0.311))
    for a, b in ((-52, -21), (41, 67)):
        valley_floor(m, p, a, b, rng, apron=53.0)
    for x in (-33, 33):
        m.box("moss", (x, 9, LEVEL - 0.073), (37, 67, 0.396))
    m.build()

    m = Model("Veranda | island pines and the far bank")
    for s in (-1, 1):
        for k in range(8):
            d = -38 + 12.57 * k
            x = s * rng.uniform(28.3, 54.1)
            h = rng.uniform(8.0, 21.0)
            wooded_peak(m, (x, d, h), (8.311, 9.31, h + 1.0), 3.71, rng, 3)
        for k in range(34):
            y = -22.14 + 1.937 * k
            x = s * (14.71 + 0.917 * sin(y * 0.371) + 0.611 * sin(0.817 * y))
            boulder(
                m,
                rng.choice(("ridge", "rock", "moss")),
                (x, y, LEVEL - 0.811),
                (2.43, 2.57, rng.uniform(1.239, 2.41)),
                rng,
            )
            if k % 4 == 1:
                tree(
                    m,
                    (s * 17.61, y, LEVEL - 0.21),
                    rng.uniform(5.1, 9.77),
                    rng,
                    species="pine",
                    full=False,
                    fine=True,
                )
            if k % 2:
                for j in range(4):
                    blades(m, (x - s * 2.281, y + 0.311 * j, LEVEL - 0.041), rng.uniform(0.39, 1.531), rng)
    m.build()
    m = Model("Veranda | pavilions across the water")
    for x, y, span in ((19.67, -7.71, 8.131), (-18.417, 6.133, 7.31), (21.513, 26.817, 11.713)):
        hall(m, (x, y, LEVEL + 0.139), span, 6.041, 4.31, timber="elm", roof_key="celadon")
    m.build()

    m = Model("Veranda | bamboo and garden lights")
    for s in (-1, 1):
        for a, b in ((-51, -21.314), (41.47, 66.7)):
            for i in range(25):
                y = a + (b - a) * i / 24
                x = p.edge(y, s)
                z = p.elevation(y)
                if i % 9 == 6:
                    stone_lamp(m, x + 1.181 * s, y, z, 0.71, lit=False)
                if i % 3 == 0:
                    tree(
                        m,
                        (x + s * rng.uniform(4.79, 12.1), y, z - 0.49),
                        rng.uniform(4.31, 8.17),
                        rng,
                        species="pine",
                        full=False,
                    )
                else:
                    bamboo(
                        m,
                        (x + rng.uniform(2.311, 5.971) * s, y, z - 0.211),
                        rng.uniform(3.41, 7.93),
                        rng,
                        fine=False,
                        facing=rng.uniform(0, pi),
                    )
                for j in range(4):
                    blades(
                        m,
                        (x + s * (0.817 + j * 0.43), y + 0.137 * j, z - 0.017),
                        rng.uniform(0.169, 0.741),
                        rng,
                        stems=11,
                    )
    m.build()
