"""The two furnace mouths share one coordinate system with the plume.

Only the later, failed batch contains residue. The volumetric material
uses a closed, stationary proxy, with the lower face at the open rim.
"""

from math import cos, pi, sin, tau
from random import Random

from bronze_stove import LIP, SEAT, SEED_BED, burner, cover
from felines import rigid
from geometry import Model

SCALE = 1.45
LIP_HEIGHT = 1.117
CENTRE = LIP_HEIGHT - LIP * SCALE
SLAB = CENTRE - 0.129 * SCALE


def pedestal(x, y, ground):
    m = Model("Apothecary | soapstone and brass")
    x += 0.17
    top = ground + SLAB
    def panel(key, z, width, depth, height, bevel):
        corners = [(x + width * u, y + depth * v, z)
                   for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m.slab(key, corners, z - height, bevel=bevel)

    panel("shale", ground + 0.117, 0.627, 0.291, 0.117, 0.023)
    panel("bronze", top - 0.073, 0.699, 0.321, 0.041, 0.011)
    panel("shale", top, 0.717, 0.343, 0.073, 0.015)
    for s in (-1, 1):
        for side in (-1, 1):
            base = (x + 0.513 * s, y + side * 0.193, ground)
            m.lathe("ebony", base, [(0.093, 0.114), (0.103, 0.147), (0.073, 0.179),
                                    (0.061, SLAB - 0.169), (0.097, SLAB - 0.111)], sides=31)
            for k in (0.129, 0.151, SLAB - 0.139):
                m.hoop("gold", (*base[:2], ground + k), 0.091 if k < 0.2 else 0.081, 0.007, sides=39)
        m.box("ebony", (x, y + s * 0.217, top - 0.179), (1.113, 0.081, 0.139))
        for j in range(15):
            line = []
            for k in range(41):
                a = tau * k / 40
                line.append((x + 0.057 * (j - 7) + 0.041 * cos(a), y + 0.258 * s,
                             top - 0.181 + 0.041 * sin(2 * a) * (1 - 0.31 * cos(a))))
            m.cable("bronze", line, 0.00371, sides=7)
    m.build()


def residue(x, y, z):
    """A puckered crust threaded with broken stalks and curled leaves.
    The mass stays below the rim while its colour darkens over time.
    """
    rng = Random("Scorched mash")
    m = Model("Apothecary | charred mash")

    def bed(u, a):
        radius = u * (0.086 + 0.0037*cos(5*a + 0.71) + 0.0031*sin(9*a))
        crest = (1 - u*u) * (0.019 + 0.0037*sin(4*a + 11*u)*u + 0.0031*sin(19*u + 7*a))
        return x + radius*cos(a), y + radius*sin(a), z + crest

    centre = m.point((x, y, z + 0.017))
    previous = []
    for j in range(1, 24):
        ring = []
        for i in range(91):
            a = tau * i / 91
            px, py, pz = bed(j / 23, a)
            point = m.point((px, py, pz + rng.uniform(-0.0037, 0.0031)))
            ring.append(point)
        if previous:
            m.band("herbMash", ring + ring[:1], previous + previous[:1])
        else:
            for i, point in enumerate(ring):
                m.face("herbMash", centre, ring[i-1], point)
        previous = ring
    bottom = m.point((x, y, z - 0.009))
    for i, point in enumerate(previous):
        m.face("herbMash", bottom, point, previous[i-1])

    for j in range(119):
        px, py, pz = bed(0.891 * rng.random() ** 0.5, tau * rng.random())
        a = tau*rng.random()
        length = rng.uniform(0.009, 0.031)
        width = rng.uniform(0.0017, 0.0063)
        tilt = rng.uniform(0.003, 0.011)
        spine, left, right = [], [], []
        for i in range(9):
            u = i / 8
            run = length * (u - 0.5)
            swing = a + 0.41*sin(3.31*u)
            h = pz - 0.0013 + tilt * sin(2.41*u) + 0.0017*cos(7.73*u)
            p = (px + run*cos(swing), py + run*sin(swing), h)
            spine.append(p)
            if j % 4 == 0:
                continue
            feather = width * (0.071 + sin(pi*u)**0.73)
            for side, row in ((-1, left), (1, right)):
                dx = -side * feather * sin(swing)
                dy = side * feather * cos(swing)
                roll = feather*(0.77 + 0.33*sin(6.73*u + side*j))
                row.append(m.point((p[0]+dx, p[1]+dy, h + roll)))
        if j % 4:
            ridge = [m.point(p) for p in spine]
            m.band("herbMash", left, ridge)
            m.band("herbMash", ridge, right)
        m.cable("brokenStem", spine, 0.00131, sides=6, end_radius=0.00033)
    m.build()


def furnace(x, y, ground, *, scorched=False):
    pedestal(x, y, ground)
    z = ground + CENTRE
    # The last curl at each foot descends below its gold stud.
    # Seat the whole casting on three bronze shoes, clear of the stone.
    vessel = burner()
    for j in range(3):
        a = 0.153 + j * tau / 3
        vessel.lathe("bronze", (0.117 * cos(a), 0.117 * sin(a), 0),
                     [(0.021, -0.129), (0.023, -0.127), (0.023, -0.121), (0.019, -0.115)], sides=31)
    rigid(vessel, (x, y, z), 0, SCALE)
    rigid(cover(), (x + 0.613, y + 0.071, ground + SLAB - SEAT * SCALE), 0.437, SCALE)
    if scorched:
        residue(x, y, z + SEED_BED * SCALE + 0.007)
    m = Model("Apothecary | rising column")
    height = 1.317 if scorched else 0.831
    width = 0.777 if scorched else 0.567
    m.box("acridSmoke" if scorched else "taihua", (x, y, ground + LIP_HEIGHT + height / 2),
          (width, width, height))
    m.build()
