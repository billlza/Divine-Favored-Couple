"""A viaduct gives a continuous sightline from a flight of oncoming
spiders to the agency officers. The unfinished building marks the exit."""

from math import cos, pi, sin
from random import Random

from canal_city import offices
from earthworks import tower_crane
from garden import blades, tree
from geometry import Model, light, track
from overpass import car, cone, guard, mast
from terraces import dais
from tide_spider import Hunter, still
from tide_voices import DECK

STREET = 2.217
LEVEL = 6.05
HUNTERS = (
    Hunter("Tide | first", (-12.317, 18.417, STREET)),
    Hunter("Tide | second", (-17.531, 24.717, STREET), 7),
)


def barricade(m, x, d, z, s):
    # Bolts on two separate plates, not a floating hazard stripe.
    m.box("concrete", (x, d, z + 0.217), (0.531, 2.131, 0.431))
    m.box("cement", (x, d, z + 0.631), (0.317, 2.131, 0.413))
    for side in (-1, 1):
        for i in range(8):
            v = d + 0.251 * (i - 3.5)
            m.box("sodium" if i % 2 == s else "ink", (x + side * 0.167, v, z + 0.639), (0.023, 0.241, 0.213))
            for h in (0.591, 0.687):
                m.pole(
                    "blackSteel", (x + side * 0.167, v, z + h), (x + side * 0.191, v, z + h), 0.017, sides=7
                )


def islands(m, p):
    start, centre, last = p.islands.values()
    x, y = dais(m, start, LEVEL, DECK, key="asphalt", curb="concrete")
    car(m, (x + 0.313, y, DECK), 0.083, "cobalt", lit=True)
    for i in range(4):
        cone(m, x - 1.53, y + 1.37 * (i - 1.5), DECK)
    x, y = dais(m, centre, LEVEL, DECK, key="wet", curb="concrete")
    car(m, (x + 0.391, y + 4.047, DECK), -0.113, "ink", lit=True)
    for i in range(2):
        barricade(m, x + 1.911, y - 1.317 + 2.197 * i, DECK, i)
    for i in range(3):
        cone(m, x - 1.871, y - 4.817 + i * 0.883, DECK)
    m.box("iron", (x - 0.37, y - 5.417, DECK + 0.213), (1.231, 0.427, 0.417))
    for j in range(3):
        m.box("vinyl", (x - 0.37 + (j - 1) * 0.371, y - 5.417, DECK + 0.497), (0.347, 0.413, 0.157))
        m.box("blackSteel", (x - 0.37 + (j - 1) * 0.371, y - 5.197, DECK + 0.443), (0.117, 0.043, 0.099))
    x, y = dais(m, last, LEVEL, DECK, key="asphalt", curb="concrete")
    for i in range(3):
        barricade(m, x - 1.517, y + 2.317 * (i - 1), DECK, i % 2)
    car(m, (x + 0.331, y, DECK), pi + 0.091, "spruceCar")


def viaduct(p, rng):
    m = Model("Tide | return lane")
    track(
        m,
        p,
        -58,
        94,
        keys=("asphalt", "asphalt", "asphalt", "wet"),
        columns=6,
        span=2.113,
        split=0.005,
        bevel=0.003,
        bed="concrete",
        rng=rng,
    )
    for s in (-1, 1):
        knots = sorted(set(p.d) | set(range(-57, 94, 2)))
        guard(m, p, s, knots)
        for d in (-52, -36, -17, 1, 26, 43, 61, 79):
            x = p.edge(d, s) + s * 0.73
            mast(m, x, d, p.elevation(d) - 0.16, s, lit=(s * d) % 5 != 1)
        for d in (-35, -26, -15, -1, 12, 27, 39, 51, 61):
            x = p.edge(d, s)
            h = p.elevation(d)
            m.box("concrete", (x * 0.43, d, h * 0.5 - 0.61), (1.011, 1.117, h + 0.317))
            m.box("concrete", (x * 0.431, d, h - 0.943), (abs(x) * 0.847, 1.531, 0.697))
        for d in range(-19, 47, 5):
            m.box("pale", (s * 1.747, d, LEVEL + 0.001), (0.117, 1.71, 0.003))
    islands(m, p)
    # Inspection light faces the shoulder. The headlamps are below the
    # actors' chins, so let the raised panel carry the cheek and forehead.
    x, d = 2.397, 15.113
    m.put(
        "iron",
        (x, d, DECK),
        (0, 0, 1),
        [(0.143, 0.001), (0.137, 0.097), (0.039, 0.19), (0.027, 2.971)],
        sides=13,
    )
    m.box("blackSteel", (x + 0.517, d, DECK + 2.947), (1.097, 0.113, 0.11))
    m.box("iron", (x + 1.071, d, DECK + 2.831), (0.537, 0.347, 0.217))
    m.box("lamp", (x + 1.071, d, DECK + 2.713), (0.473, 0.319, 0.041))
    light(
        "Route inspection", (x + 1.071, d - 0.21, DECK + 2.57), 3.83, color=(1.0, 0.793, 0.59), landmark=True
    )
    light("Reflected sky", (6.917, 13.113, DECK + 1.971), 1.813, color=(0.347, 0.631, 1.0))
    m.build()


def opposite_bank(m):
    # A divided bypass. Keep both running lanes free for the entire
    # twenty-second take, including the toe reach at mid-stride.
    m.box("asphalt", (-18.137, 8.31, STREET - 0.37), (17.31, 171.0, 0.74))
    m.box("cement", (-26.93, 8.31, STREET - 0.071), (0.437, 171.0, 0.471))
    # Lamps bolted to the underside of the parapet rake across the legs.
    # A staggered pair is kept in the lighting buffer during the long pan.
    for i, d in enumerate((-5.37, 2.317, 9.317, 16.937, 24.17, 33.31)):
        m.box("iron", (-9.17, d, 5.631), (1.137, 0.513, 0.137))
        m.box("vinyl", (-9.631, d, 5.571), (0.413, 0.687, 0.271))
        m.box("strikeCold", (-9.853, d, 5.537), (0.053, 0.517, 0.131))
        light("Lane inspection", (-10.117, d, 5.371), 11.31, color=(0.47, 0.717, 1.0), landmark=i in (2, 3))
    crossbar = 18.131
    for x in (-26.817, -9.431):
        m.pole("iron", (x, crossbar, STREET), (x, crossbar, 7.713), 0.091, sides=9)
    m.pole("iron", (-26.817, crossbar, 7.717), (-9.431, crossbar, 7.717), 0.119, sides=11)
    for x in (-16.813, -16.013):
        m.pole("iron", (x, crossbar, 7.717), (x, crossbar, 7.313), 0.021, sides=7)
    m.box("iron", (-16.413, crossbar, 7.261), (1.39, 0.537, 0.189))
    m.box("sodium", (-16.413, crossbar, 7.151), (1.27, 0.397, 0.053))
    light("Bypass sodium", (-16.413, crossbar, 6.937), 18.17, color=(1.0, 0.613, 0.27), landmark=True)
    for x in (-15.031, -20.217, -24.913):
        for i in range(34):
            m.box("pale", (x, -73.417 + 5 * i, STREET + 0.0007), (0.113, 1.717, 0.0017))
    for i in range(12):
        mast(m, -26.731, -69.1 + 14 * i, STREET, -1, lit=i % 4 != 1)
    for i in range(4):
        car(
            m,
            (-22.717, -15.31 + 13.73 * i, STREET),
            pi + 0.091 * sin(i * 2.39),
            ("ink", "wine", "cobalt", "oyster")[i],
            lit=i == 2,
        )
    # The distant forms wait outside the two active corridors.
    rng = Random("Tide | shoulder")
    for x, d, n in ((-12.31, 23.613, 8), (-17.371, 32.71, 9), (-12.37, -9.71, 11), (-17.61, -10.73, 9)):
        for j in range(n):
            v = d + (-1 if d < 0 else 1) * (j * 4.617 + 0.41 * cos(j * 3.57))
            u = x + 0.61 * sin(j * 7.1)
            still(m, (u, v, STREET), rng.uniform(0.51, 0.983), rng.uniform(-0.41, 0.41))


def blocks(p):
    m = Model("Tide | service road")
    opposite_bank(m)
    m.box("asphalt", (0, 11, -0.527), (314, 281, 1.05))
    m.box("wet", (18.537, 7.137, 0.691), (17.317, 187, 1.37))
    for i in range(21):
        x = 13.171 + 6.417 * (i % 2)
        d = -74.17 + 8.117 * i
        car(m, (x, d, 1.376), pi * (i % 2), ("cobalt", "spruceCar", "ink", "oyster")[i % 4], lit=i % 5 == 1)
    m.build()
    m = Model("Tide | city edge")
    rng = Random("Tide | unlit windows")
    for s in (-1, 1):
        for j in range(10):
            d = -73.117 + 19.971 * j
            x = s * (39.0 + 2.7 * cos(j * 3.173))
            if s == 1 and 39 < d < 81:
                continue
            offices(m, x, d, 16.713, 16.131, rng.uniform(17.0, 63.13), rng)
            offices(m, x + s * 23.93, d + 5.31, 20.113, 17.117, rng.uniform(31.0, 73.0), rng, trim=False)
        for i in range(31):
            d = -51.371 + 4.637 * i
            x = s * (29.217 + 0.137 * sin(d))
            m.box("concrete", (x, d, 0.833), (2.371, 4.673, 1.721))
            tree(
                m,
                (x, d, 1.637),
                2.717 + 0.83 * cos(d * 1.73),
                rng,
                full=False,
                species="maple" if i % 3 == 1 else "pine",
            )
            blades(m, (x - 0.73 * s, d, 1.671), 0.437, rng, stems=19)
    for x in (-21, 8, 31):
        offices(m, x, 121.0, 23.37, 17.713, 37.0 + 0.37 * x, rng)
        offices(m, x, -97.0, 21.71, 18.131, 47.0 - 0.317 * x, rng)
    m.build()
    m = Model("Tide | crane beyond the junction")
    tower_crane(m, 37.13, 57.91, 0.0, -0.471, rng)
    for j in range(5):
        h = j * 3.317
        m.box("concrete", (46.0, 67.0, h), (11.0, 19.0, 0.287))
        for s in (-1, 1):
            for i in range(5):
                m.box("concrete", (46.0 + 4.37 * s, 59.73 + i * 3.631, h + 1.67), (0.431, 0.431, 3.347))
    m.build()
