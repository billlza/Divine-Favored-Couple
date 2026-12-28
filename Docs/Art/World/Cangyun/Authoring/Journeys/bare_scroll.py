"""A split stone arcade. One polished, unlettered slip on a velvet bed.
The reflected light reaches the two practitioners a few seconds apart.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from craft import column, lantern, stone_lamp
from garden import blades, fringe, tree, valley
from geometry import Model, light, track
from inspections import examine
from kiln_vault import voussoir
from mountains import wooded_peak
from movement import bind, clip, joint
from ordination import END, FLOOR, STONE, Z, cast
from replay_camera import dolly, moves
from stonework import boulder
from terraces import dais


def ravine(p, rng):
    m = Model("Nameless | two riverbanks")
    valley(m, p, -58, 83, rng, width=78, rise=9.17)
    for x, y, h in (
        (-38, -31, 37),
        (47, -6, 58),
        (39, 58, 51),
        (-27, 69, 37),
        (71, 131, 84),
        (-29, 127, 69),
        (23, -131, 91),
    ):
        wooded_peak(m, (x, y, h * 0.63), (h * 0.71, h * 0.77, h * 1.29), 7.113, rng, 27)
    fringe(m, p, -57, 82, rng, density=0.81, scale=0.53)
    m.build()
    m = Model("Nameless | jointed stones")
    track(
        m,
        p,
        -58,
        83,
        keys=("stoneWalk", "shingle", "stoneWalk", "stoneSteps"),
        columns=7,
        span=1.17,
        apron=0.71,
        bed="stone",
        rng=rng,
    )
    for side in (-1, 1):
        for y in (-52, -39, -21, -11, 35, 47, 61, 73):
            x = p.edge(y, side) + side * 1.13
            z = p.elevation(y)
            stone_lamp(m, x, y, z - 0.11, 0.873)
        for k in range(28):
            y = rng.uniform(-56, 81)
            side_clearance = 9 if -10 < y < 37 else 3.91
            x = p.edge(y, side) + side * rng.uniform(side_clearance, side_clearance + 12)
            z = p.elevation(y)
            tree(m, (x, y, z - 0.61), rng.uniform(6.1, 14.73), rng, full=k % 5 == 1)
        for y in (-32, -19, 37, 54, 74):
            for i in range(7):
                d = y + rng.uniform(-2.1, 1.73)
                x = p.edge(d, side) + side * rng.uniform(0.97, 1.71)
                blades(m, (x, d, p.elevation(d) - 0.13), rng.uniform(0.477, 1.11), rng)
    m.build()


def passage(rng):
    # A row of arches cut through the cliff. Omit the middle bays
    # completely so a patch of sky is visible between the ribs.
    m = Model("Nameless | stone ribs")
    for s in (-1, 1):
        for i in range(23):
            y = -7.31 + i * 1.883
            x = s * rng.uniform(14.117, 16.173)
            boulder(
                m,
                rng.choice(("shale", "basalt", "stone")),
                (x, y, FLOOR + 4.71),
                (2.731, 2.47, rng.uniform(8.117, 11.71)),
                rng,
                lean=0.027,
                fracture=0.051,
            )
        for k, y in enumerate((-6.0, 0.31, 6.73, 17.71, 24.13, 30.47)):
            x = s * 11.13
            column(m, x, y, FLOOR - 0.17, 5.941, 0.39, timber="basalt", metal="bronze", stone="grey")
            for j in range(4):
                m.box(
                    "stoneSteps",
                    (x, y, FLOOR + 5.071 + 0.131 * j),
                    (1.117 + j * 0.27, 1.117 + 0.317 * j, 0.173),
                )
            lantern(m, (x - 0.37 * s, y + 1.217, FLOOR + 3.91), 1.417, "lamp", frame="gold", illuminated=True)
            m.pole(
                "bronze",
                (x - 0.37 * s, y + 1.217, FLOOR + 4.31),
                (x - 0.37 * s, y + 1.217, FLOOR + 5.51),
                0.031,
            )
            m.pole("ebony", (x, y, FLOOR + 5.49), (x - 0.37 * s, y + 1.317, FLOOR + 5.49), 0.081)
    for k, y in enumerate((-6.0, 0.31, 6.73, 17.71, 24.13, 30.47)):
        for j in range(37):
            a = pi * j / 37
            b = pi * (j + 1) / 37
            voussoir(
                m,
                rng.choice(("basalt", "stoneSteps", "grey")),
                0,
                y - 0.617,
                FLOOR + 5.513,
                a + 0.00031,
                b - 0.00031,
                10.671,
                12.13,
                1.234,
            )
            if j % 3 == 0:
                voussoir(m, "bronze", 0, y - 0.631, FLOOR + 5.513, a + 0.021, b - 0.021, 10.637, 11.217, 1.262)
    m.build()


def opening():
    """The aperture is offset towards the entrance, in front of
    both faces. A carved sun wheel hangs inside its rim."""
    m = Model("Nameless | the opening")
    c = Vector((5.137, 9.817, FLOOR + 6.931))
    for i in range(4):
        r = 2.813 + 0.113 * i
        m.hoop("gold" if i == 2 else "bronze", c, r, 0.057, sides=101)
    for i in range(48):
        angle = tau * i / 48
        v = Vector((cos(angle), sin(angle), 0))
        mid = c + 2.711 * v
        m.put(
            "gold" if i % 3 else "pearlGlaze",
            mid,
            v,
            [(0.019, -0.311), (0.117, -0.071), (0.073, 0.071), (0.031, 0.317)],
            sides=11,
        )
        if i % 6 == 0:
            hook = c + 3.193 * v
            end = Vector((11.13 if v.x > 0 else -11.13, 17.71 if v.y > 0 else 6.73, FLOOR + 5.713))
            m.cable("bronze", [hook, hook.lerp(end, 0.47) - Vector((0, 0, 0.417)), end], 0.033, sides=9)
    m.build()
    for i in range(3):
        m = Model(f"Nameless | inner ring {i}")
        r = 2.59 - 0.151 * i
        m.hoop("moonstone", c, r, 0.061, sides=97)
        for j in range(17):
            a = tau * j / 17 + i * 0.831
            at = c + Vector((cos(a), sin(a), 0)) * r
            m.cushion("gold", at, (0.093, 0.093, 0.13), loops=8, sides=13)
        t = 6.117 + i * 0.347
        u = 15.317 + i * 0.417
        keys = [
            (0, (0, 0, 0), (0, 0, 0)),
            (t, (0, 0, 0), (0, 0, 0)),
            (12, (0, 0, 0.397 * i), (0, 0, 0.53)),
            (u, (0, 0, 0.437 * i), (0, 0, 0.773)),
            (END, (0, 0, 0.183 * i), (0, 0, 0.91)),
        ]
        bind(m.build(), joint(f"Nameless | aperture {i}", c, keys, appearance=(t, t + 1.13, u, u + 0.913)))


def tablet():
    """Each corner of the slip is an arc. A narrower bevel catches the
    moving glint without adding a groove on either large plane."""
    x, y, z = STONE
    m = Model("Nameless | altar")
    m.lathe(
        "obsidian",
        (x, y, Z),
        [
            (0.381, 0),
            (0.381, 0.113),
            (0.317, 0.131),
            (0.313, 0.21),
            (0.19, 0.27),
            (0.17, 0.73),
            (0.31, 0.791),
            (0.353, 0.851),
        ],
        sides=32,
    )
    for w, h in ((0.32, 0.171), (0.217, 0.267), (0.201, 0.73), (0.347, 0.83)):
        m.hoop("bronze", (x, y, Z + h), w, 0.013, sides=37)
    m.box("ebony", (x, y, z - 0.057), (0.861, 0.713, 0.081))
    m.box("lotusPile", (x, y, z - 0.00825), (0.713, 0.637, 0.0165))
    for s in (-1, 1):
        m.box("gold", (x + s * 0.37, y, z - 0.011), (0.017, 0.653, 0.009))
        m.box("gold", (x, y + s * 0.331, z - 0.011), (0.753, 0.011, 0.009))
    m.build()
    m = Model("Nameless | unlettered jade")
    last = None
    for margin, h in (
        (0.0043, 0),
        (0.0017, 0.0013),
        (0, 0.0041),
        (0, 0.0179),
        (0.0017, 0.0207),
        (0.0043, 0.022),
    ):
        rim = []
        for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for k in range(8):
                a = (j + k / 7) * pi * 0.5
                u = 0.0693 * sx + (0.0173 - margin) * cos(a)
                v = 0.161 * sy + (0.0173 - margin) * sin(a)
                rim.append(m.top_origin((x + u, y + v, z + h), u / 0.0866, v / 0.1783))
        if last is not None:
            m.band("whiteJade", last + [last[0]], rim + [rim[0]], smooth=True)
        else:
            low = m.top_origin((x, y, z), 0, 0)
            for j, q in enumerate(rim):
                m.face("whiteJade", low, q, rim[j - 1])
        last = rim
    peak = m.top_origin((x, y, z + 0.022), 0, 0)
    for j, q in enumerate(last):
        m.face("whiteJade", peak, last[j - 1], q)
    m.build()
    light("Nameless | high window", (5.11, 11.13, Z + 3.217), 4.17, color=(0.813, 0.911, 1.0), landmark=True)
    light(
        "Nameless | lower reflection", (6.73, 11.717, Z + 1.317), 0.973, color=(1, 0.63, 0.37), landmark=True
    )
    light("Nameless | west", (3.13, 12.17, Z + 2.13), 1.31, color=(1, 0.57, 0.31), landmark=True)


def views():
    wide = ((4.117, 10.317, 10.117), (5.131, 12.97, 9.614), 41.713)
    plain = ((4.97, 11.491, 9.873), (5.117, 12.137, 9.263), 24.13)
    one = ((5.03, 12.137, 9.717), (4.117, 13.131, 9.851), 21.731)
    two = ((5.031, 12.131, 9.731), (6.11, 13.143, 9.823), 23.31)
    high = ((3.97, 13.173, 10.517), (5.137, 9.817, 15.073), 51.713)
    for k, key in (("tablet", wide), ("surface", plain), ("first", one), ("second", two), ("light", high)):
        examine(k, *key)
    dolly(
        "tablet",
        moves(
            (0, (1.317, 9.71, 10.117), (5.07, 12.417, 9.717), 43.71),
            (1.91, *wide),
            (3.31, (4.713, 11.13, 9.931), (5.117, 12.131, 9.37), 31.13),
            (4.173, *plain),
            (5.137, (5.243, 11.573, 9.917), (5.113, 12.131, 9.27), 31.137),
            (6.717, *one),
            (8.103, (5.137, 12.371, 10.171), (4.117, 13.137, 9.871), 22.117),
            (9.117, (5.137, 11.471, 10.317), (5.137, 13.171, 9.717), 51.317),
            (10.471, *two),
            (12.113, (5.117, 12.31, 10.031), (6.171, 13.137, 9.913), 23.317),
            (13.37, (5.131, 12.117, 10.031), (6.171, 13.137, 9.937), 27.73),
            (15.117, *high),
            (16.371, (3.731, 13.731, 10.617), (5.113, 10.171, 14.831), 53.317),
            (17.91, (4.717, 13.93, 10.113), (5.31, 12.131, 9.931), 41.37),
            (19.0, (5.31, 12.931, 9.917), (5.117, 12.137, 9.263), 27.171),
            turn=True,
        ),
    )


def bare_scroll(p, rng):
    clip(END, (5.137, 12.713, 10.417), 7.31, still=0)
    ravine(p, rng)
    passage(rng)
    m = Model("Nameless | altar floor")
    (base,) = p.islands.values()
    dais(m, base, FLOOR, Z, key="stoneWalk", curb="basalt", fillet="bronze")
    m.build()
    opening()
    tablet()
    cast()
    views()
