"""A gallery of sealed orders opens onto a garden with the inner vision."""

from math import cos, pi, sin, tau

from breath_dragon import CENTRE, END, coil
from breath_items import circulation, order
from breath_screen import LEVEL, soffit, terrace
from craft import column, hall, lantern, roof, screen, stone_lamp
from garden import blades, tree
from geometry import Model, track
from inspections import examine
from mountains import watershed, wooded_peak
from movement import clip
from replay_camera import dolly, moves
from stonework import boulder, ring_seal


def library(m, rng):
    """Deep pigeonholes. Closed bundles, horizontal scrolls and empty
    slots change both spacing and contour along the wall behind the order.
    """
    m.box("ebony", (6.733, -14.37, LEVEL + 1.731), (0.117, 14.7, 3.841))
    for tier in range(6):
        z = LEVEL + 0.31 + 0.56 * tier
        m.box("cedar", (6.437, -14.37, z), (0.611, 14.73, 0.081))
        for bay in range(14):
            d = -21.17 + 1.047 * bay
            if tier == 0:
                m.box("elm", (6.37, d - 0.501, LEVEL + 1.717), (0.731, 0.059, 3.63))
            if rng.random() < 0.123:
                continue
            if rng.random() < 0.53:
                for j in range(rng.randint(2, 5)):
                    x, y = 6.327 + rng.uniform(-0.051, 0.03), d + rng.uniform(-0.071, 0.083)
                    axle = z + 0.09 + j * 0.096
                    m.box("chartStock", (x, y, axle), (0.374, 0.61, 0.081))
                    m.box(
                        rng.choice(("mulberry", "plum", "celadon")),
                        (x, y, axle + 0.041),
                        (0.391, 0.637, 0.014),
                    )
                    for s in (-1, 1):
                        m.box("ebony", (x - 0.194, y + 0.179 * s, axle), (0.019, 0.017, 0.093))
            else:
                for j in range(5):
                    y = d + (j - 2) * 0.171
                    x = 6.117 + rng.uniform(-0.16, 0.031)
                    m.put("chartStock", (x, y, z + 0.131), (1, 0, 0), [(0.081, 0), (0.081, 0.493)], sides=17)
                    m.pole("bronze", (x - 0.041, y, z + 0.131), (x, y, z + 0.131), 0.029, sides=9)
                    m.put("cerise", (x, y, z + 0.131), (1, 0, 0), [(0.084, 0.059), (0.084, 0.086)], sides=16)


def gallery(rng):
    m = Model("Gallery | order library")
    m.box("brick", (4.871, -14.37, LEVEL - 0.263), (6.17, 17.117, 0.513))
    m.box("brick", (-3.813, -14.37, LEVEL - 0.263), (4.017, 17.117, 0.513))
    for x in (-3.57, 6.931):
        for j in range(5):
            d = -22.171 + 3.921 * j
            column(m, x, d, LEVEL - 0.041, 4.231, 0.191, timber="elm")
            if j < 4:
                if x < 0:
                    screen(m, x, d + 1.971, LEVEL + 0.281, 3.791, 0.067, 3.21, angle=pi / 2, key="cedar")
                    m.box("grey", (x, d + 1.971, LEVEL + 0.111), (0.53, 3.92, 0.411))
                hook = x - 0.713 * (1 if x > 0 else -1)
                m.pole("bronze", (hook, d + 1.73, LEVEL + 3.23), (hook, d + 1.73, LEVEL + 4.157), 0.021)
                lantern(m, (hook, d + 1.73, LEVEL + 3.037), 0.849, "lamp", illuminated=True, fringe="teal")
        m.box("elm", (x, -14.37, LEVEL + 4.061), (0.37, 16.37, 0.371))
    for j in range(13):
        m.box("ebony", (1.61, -22.119 + 1.307 * j, LEVEL + 4.29), (11.413, 0.243, 0.273))
    roof(m, (1.61, -14.37, LEVEL + 4.431), 13.71, 18.93, 2.67, colour="celadon")
    soffit(m)
    library(m, rng)
    m.build()


def court(m, rng):
    m.box("grey", (5.317, 21.81, LEVEL - 0.391), (7, 13.7, 0.779))
    for j in range(8):
        a = tau * j / 8
        # The opening on the west side remains clear of lanterns and columns.
        if j in (3, 4, 5):
            continue
        x, y = 5.067 + 3.931 * cos(a), 21.81 + 3.931 * sin(a)
        column(m, x, y, LEVEL - 0.141, 3.637, 0.123, timber="cedar")
        m.box("grey", (x, y, LEVEL - 0.33), (1.617, 1.577, 0.637))
        if j % 2 == 0:
            m.pole("bronze", (x - 0.37, y, LEVEL + 2.801), (x - 0.37, y, LEVEL + 3.627), 0.017)
            lantern(m, (x - 0.37, y, LEVEL + 2.583), 0.891, "redlamp", illuminated=True)
    m.lathe(
        "slag",
        (CENTRE.x, CENTRE.y, LEVEL),
        [(2.79, -0.071), (2.82, 0.097), (2.431, 0.181), (2.371, 0.261)],
        sides=91,
    )
    for r in (1.617, 1.991, 2.173):
        m.hoop("bronze", (CENTRE.x, CENTRE.y, LEVEL + 0.263), r, 0.023, sides=89)
    ring_seal(m, (CENTRE.x, CENTRE.y, LEVEL + 0.269), 1.537, key="ormolu", count=21)
    for i in range(26):
        y = rng.uniform(13, 31)
        x = rng.uniform(-11.7, -4.951)
        boulder(m, "moss", (x, y, LEVEL - 0.1), (0.74, 0.681, 0.84), rng, sides=9)
        for _ in range(7):
            blades(
                m,
                (x + 0.7 * rng.uniform(-1, 1), y + rng.uniform(-0.7, 0.7), LEVEL - 0.081),
                rng.uniform(0.311, 0.931),
                rng,
            )


def grounds(p, rng):
    watershed(rng, base=-34, radii=(97, 171, 291), heights=(67.7, 141.7, 210.3), terrain="spires", window=136)
    m = Model("Terrace | red galleries against the high passes")
    for side in (-1, 1):
        for i in range(7):
            x = rng.uniform(24, 61) * side
            y = -63 + 20.71 * i
            h = rng.uniform(15.71, 37.31)
            wooded_peak(m, (x, y, h), (11, 9.71, h + 37.3), 5.13, rng, 17, resolution=28)
    for y in (-22.171, 5.83, 33.83):
        m.box("shale", (0, y, LEVEL - 0.911), (31.7, 28.013, 1.497))
        m.box("ridge", (0, y, LEVEL - 16.371), (30.71, 28, 29.91))
        for s in (-1, 1):
            x = s * 12.71
            hall(m, (x, y, LEVEL), 6.1, 15.717, 4.736, timber="elm", roof_key="celadon", lit=True)
    for i, y in enumerate((-48, -42, -31, -27, -3, 4, 11, 16, 26, 31, 39, 46, 56)):
        x = p.edge(y, -1) - 0.811
        z = p.elevation(y) - 0.071
        stone_lamp(m, x, y, z, 0.811, lit=True)
        if i % 2:
            tree(m, (-7.97, y, LEVEL - 0.53), 5.831, rng, species="maple" if y < 12 else "pine", full=True)
    for a, b in p.bands(p.d[0], p.d[-1], 2.751):
        for s in (-1, 1):
            x = p.edge(a, s) + 1.317 * s
            d = (a + b) / 2
            if d < -36 or d > 47:
                stem = p.elevation(a)
                boulder(m, "shale", (x, d, stem - 12.41), (3.21, 3.11, 11.973), rng, sides=14, lean=0.093)
                boulder(m, "moss", (x, d, stem - 1.17), (1.351, 1.617, 1.37), rng, sides=11)
    track(
        m,
        p,
        p.d[0],
        p.d[-1],
        keys=("quartz", "shingle", "pale", "grey"),
        columns=4,
        span=0.947,
        apron=1.119,
        bed="shale",
        rng=rng,
    )
    court(m, rng)
    terrace(m)
    m.build()
    gallery(rng)


def studies():
    examine("tablet", (2.881, -14.443, 10.971), (4.17, -14.37, 10.943), 57.17)
    examine("spirit", (1.13, 20.043, 11.741), (5.017, 21.837, 11.147), 41.371)
    examine("meridian", (1.133, 23.013, 12.917), (5.071, 21.81, 11.03), 49.417)
    dolly(
        "tablet",
        moves(
            (0, (1.617, -15.377, 11.63), (4.68, -14.37, 10.947), 47.17),
            (2.27, (1.911, -14.673, 11.11), (4.47, -14.37, 10.911), 46.731),
            (3.571, (2.347, -14.641, 11.01), (4.047, -14.383, 10.983), 48.313),
            (5.371, (2.761, -14.211, 10.973), (4.17, -14.37, 10.973), 50.87),
            (7, (2.317, -13.913, 10.969), (4.17, -14.371, 10.957), 47.411),
        ),
        span=(0, 7),
    )
    dolly(
        "spirit",
        moves(
            (0, (1.53, 20.31, 11.371), (5.073, 21.871, 11.157), 44.171),
            (7, (1.53, 20.31, 11.371), (5.073, 21.871, 11.157), 44.171),
            (9.173, (2.641, 22.461, 12.117), (4.873, 22.47, 11.8), 41.31),
            (10.617, (3.473, 23.341, 11.974), (4.837, 22.567, 11.903), 36.971),
            (12.31, (2.847, 23.147, 11.637), (4.611, 22.413, 11.63), 40.331),
            (14.671, (1.731, 22.881, 11.317), (4.837, 21.91, 11.09), 43.117),
            (16.311, (1.017, 22.991, 12.733), (5.073, 21.737, 11.11), 48.137),
            (19, (1.131, 23.771, 13.641), (5.03, 21.713, 11.087), 45.17),
            turn=True,
        ),
        span=(7, END),
    )


def dragon_breath(p, rng):
    clip(END, (4.91, 3.47, 11.1), 36, still=12.375)
    grounds(p, rng)
    order()
    coil()
    circulation()
    studies()
