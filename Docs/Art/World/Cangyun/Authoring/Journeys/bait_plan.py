"""Boardwalk through the lotus ponds. Votive emblems flare briefly on
the dark side of a carved screen as Chen recalls a much earlier vow.
"""

from math import cos, sin

from mathutils import Vector

from craft import column, lantern, roof, stone_lamp
from crossings import lotus
from garden import fringe, tree, valley
from geometry import Model, track
from inspections import examine
from mountains import wooded_peak
from movement import bind, clip, joint
from reed_grove import bamboo
from replay_camera import dolly, moves
from rescue_cast import END, Z, proposal
from terraces import dais

FLOOR = 17.117
BOARD = Vector((5.117, 19.713, Z))


def grounds(p, rng):
    m = Model("Recollection | lakeshore")
    valley(m, p, -57, 78, rng, rise=7.13, width=87.0)
    fringe(m, p, -56, 77, rng, density=0.917, scale=0.431)
    for x, y, z in (
        (-49, -31, 39),
        (51, 6, 53),
        (47, 77, 63),
        (-27, 91, 51),
        (-53, 43, 49),
        (11, -91, 43),
        (19, 127, 71),
    ):
        wooded_peak(m, (x, y, z), (26.0, 27.0, z + 11), 5.31, rng, 19)
    track(m, p, -57, -30, keys=("grey", "old", "stoneWalk"), bed="stone", columns=4, span=1.13, rng=rng)
    track(
        m,
        p,
        -30,
        40,
        keys=("cedar", "elm", "cedar"),
        bed="ebony",
        columns=7,
        span=0.431,
        rng=rng,
        bevel=0.007,
        split=0.009,
    )
    track(m, p, 40, 78, keys=("grey", "stoneWalk", "quartz"), bed="stone", columns=4, span=1.13, rng=rng)
    m.build()
    m = Model("Recollection | water walk")
    for side in (-1, 1):
        for y in (-46, -37, -27, -17, -6, 3, 23, 32, 46, 57, 71):
            x = p.edge(y, side) + side * 1.11
            z = p.elevation(y)
            m.box("stone", (x, y, z - 0.23), (0.931, 1.071, 0.53))
            stone_lamp(m, x, y, z + 0.031, size=0.97 if y == 23 else 0.71)
        for j in range(19):
            y = rng.uniform(-51, 71)
            x = p.edge(y, side) + side * rng.uniform(3.417, 9.91)
            tree(
                m,
                (x, y, p.elevation(y) - 0.37),
                rng.uniform(4.17, 7.71),
                rng,
                species="willow" if j % 3 else "peach",
                full=j % 4 == 0,
            )
        for j in range(6):
            y = 11.17 + 3.17 * j
            x = side * (14.73 + 0.37 * cos(j))
            bamboo(
                m, (x, y, p.elevation(y) - 0.443), rng.uniform(6.17, 8.31), rng, fine=False, facing=0.31 * side
            )
        for j in range(5):
            y = -24.31 + j * 2.417
            column(m, side * 9.31, y, FLOOR, 4.47, timber="cedar")
            if j % 2 == 1:
                lantern(m, (side * 9.31, y + 0.91, FLOOR + 3.63), size=1.31, illuminated=True)
        roof(m, (side * 9.31, -19.47, FLOOR + 4.47), 5.171, 12.317, 1.271, frame="cedar")
    m.build()


def pool(p, rng):
    well, stage = p.islands.values()
    m = Model("Recollection | twin lotus beds")
    x, y = dais(m, well, FLOOR, FLOOR + 0.131, key="pond", curb="grey")
    for s in (-1, 1):
        m.box("stoneWalk", (x + s * 1.817, y, FLOOR + 0.19), (0.187, 8.91, 0.37))
        m.box("stoneWalk", (x, y + s * 4.31, FLOOR + 0.19), (3.71, 0.191, 0.37))
    for j in range(51):
        lotus(
            m,
            (x + rng.uniform(-1.17, 1.17), y + rng.uniform(-3.71, 3.71), FLOOR + 0.131),
            rng.uniform(0.47, 0.99),
            rng,
        )
    for s in (-1, 1):
        x = s * 12.31
        m.box("grey", (x, 12.417, FLOOR - 0.11), (3.371, 15.31, 0.57))
        m.box("pond", (x, 12.417, FLOOR + 0.17), (3.07, 14.91, 0.137))
        for j in range(47):
            lotus(
                m,
                (x + rng.uniform(-0.91, 0.91), rng.uniform(5.731, 19.117), FLOOR + 0.237),
                rng.uniform(0.71, 1.31),
                rng,
            )
        for j in range(9):
            a = 5.17 + j * 1.791
            m.pole("elm", (s * 10.931, a, FLOOR + 0.01), (s * 10.931, a, FLOOR + 0.973), 0.051, sides=9)
        for z in (0.347, 0.871):
            m.pole("cedar", (s * 10.931, 5.17, FLOOR + z), (s * 10.931, 19.5, FLOOR + z), 0.047, sides=8)
    m.build()
    m = Model("Recollection | the upper walk")
    dais(m, stage, FLOOR, Z, key="elm", curb="ebony", fillet="bronze")
    for s in (-1, 1):
        m.box("bronze", (5.17 + 2.737 * s, 14.31, Z + 0.001), (0.019, 12.93, 0.002))
    m.build()


def vow():
    """The blades stay within the frame of the screen. No blade or
    reflection crosses the floor or approaches a present-day listener."""
    m = Model("Recollection | old mountains")
    x, y, z = BOARD
    m.box("ink", (x, y, z + 1.431), (4.137, 0.117, 2.31))
    for s in (-1, 1):
        m.box("elm", (x + s * 2.171, y, z + 1.371), (0.197, 0.251, 2.741))
        m.box("bronze", (x + s * 2.171, y, z + 0.193), (0.213, 0.271, 0.097))
        m.box("grey", (x + s * 2.171, y, z + 0.071), (0.41, 0.79, 0.141))
        m.box("elm", (x, y, z + 1.431 + s * 1.217), (4.713, 0.217, 0.143))
        for h in (0.311, 2.551):
            m.box("bronze", (x, y + 0.059 * s, z + h), (4.131, 0.031, 0.037))
    for j in range(5):
        line = []
        for i in range(57):
            t = i / 56.0
            h = (
                0.71
                + 0.13 * j
                + 0.23 * cos(7.31 * t + j * 0.613)
                + 0.117 * sin(19.71 * t)
                + 0.061 * sin(37.71 * t + 1.73 * j)
            )
            line.append((x - 1.97 + 3.94 * t, y - 0.063, z + h))
        m.cable("bronze", line, 0.0061, sides=5)
    m.build()
    for j in range(11):
        m = Model(f"Vow | shadow {j}")
        dx = j - 5
        root = BOARD + Vector((0.341 * dx, -0.119, 1.337 + 0.17 * cos(dx * 1.513)))
        length = 0.621 + 0.121 * cos(dx * 2.37)
        # Two narrow bevels meet at the point.
        for s in (-1, 1):
            a = m.point(root + Vector((0, 0, length)))
            b = m.point(root + Vector((0.041 * s, 0.017, length)))
            c = m.point(root + Vector((0.033 * s, 0.017, 0.17 - length)))
            d = m.point(root + Vector((0, 0, -length)))
            m.face("silverline", *((a, b, c, d) if s < 0 else (a, d, c, b)))
        m.pole("bronze", root + Vector((-0.131, 0, length)), root + Vector((0.131, 0, length)), 0.013, sides=8)
        m.pole("gold", root + Vector((0, 0, length)), root + Vector((0, 0, length + 0.173)), 0.019, sides=8)
        m.cushion("silverline", root + Vector((0, 0, length + 0.187)), (0.027, 0.031, 0.027))
        a = 13.137 + j * 0.177
        b = 16.71 + j * 0.131
        keys = [
            (0, (0, 0, 0.104), (0, 0, 0)),
            (a, (0, 0, 0.104), (0, 0, 0)),
            (a + 0.731, (0, 0, 0), (0, 0, 0)),
            (b, (0, 0, 0), (0, 0, 0)),
            (b + 0.411, (0, 0, -0.107), (0, 0, 0)),
            (END, (0, 0, -0.107), (0, 0, 0)),
        ]
        bind(m.build(), joint(f"Vow | remembered {j}", root, keys, appearance=(a, a + 0.531, b, b + 0.411)))


def ask():
    boast = ((3.341, 13.417, 18.951), (4.671, 15.231, 18.813), 23.171)
    lift = ((4.117, 13.713, 18.713), (4.713, 15.331, 18.857), 21.37)
    point = ((4.37, 13.913, 18.873), (4.247, 12.513, 18.827), 21.317)
    plan = ((3.731, 13.631, 18.73), (4.217, 12.537, 18.83), 23.113)
    panel = ((4.137, 16.117, 19.113), (5.131, 19.417, 18.613), 43.13)
    master = ((3.513, 14.371, 18.771), (4.617, 15.23, 18.837), 21.71)
    for name, study in (
        ("boast", boast),
        ("pride", lift),
        ("bait", point),
        ("rescue", plan),
        ("remember", panel),
        ("answer", master),
    ):
        examine(name, *study)
    dolly(
        "boast",
        moves(
            (0, (1.17, 12.71, 19.53), (5.113, 14.173, 18.513), 40.713),
            (1.713, *boast),
            (3.713, *lift),
            (4.537, (4.671, 14.13, 18.971), (4.713, 15.37, 18.891), 27.137),
            (6.017, *point),
            (7.617, (3.971, 13.873, 18.917), (4.331, 12.531, 18.827), 21.117),
            (9.47, *plan),
            (10.173, (3.071, 13.971, 19.03), (4.23, 12.613, 18.731), 31.37),
            (11.431, *master),
            (12.937, (3.31, 14.913, 18.991), (4.59, 15.13, 18.797), 26.731),
            (14.517, (3.337, 16.271, 19.317), (4.913, 19.437, 18.517), 48.73),
            (15.871, *panel),
            (17.373, (3.11, 15.031, 18.913), (4.671, 15.231, 18.871), 31.713),
            (18.713, (3.831, 14.171, 18.737), (4.537, 15.271, 18.817), 24.17),
            (END, (2.31, 13.37, 19.317), (5.17, 14.173, 18.417), 46.117),
            turn=True,
        ),
    )


def bait_plan(p, rng):
    clip(END, (5.13, 15.17, 18.417), 6.4, still=0)
    grounds(p, rng)
    pool(p, rng)
    vow()
    proposal()
    ask()
