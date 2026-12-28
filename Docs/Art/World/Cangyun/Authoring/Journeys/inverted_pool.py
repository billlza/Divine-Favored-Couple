"""The light below the water. A ripple is fixed in place. Only the
two interwoven halves of the diagram turn, well above the footpath.
"""

from math import cos, sin, tau

from mathutils import Vector

from geometry import Model, light
from inspections import examine
from movement import clip
from replay_camera import dolly, moves
from sword_case import AT, CHEN, END, LEVEL, reliquary, two_men
from taiji import revolving, sign

FIGURE = Vector((4.937, 11.717, LEVEL + 3.63))


def bed(p):
    m = Model("Inverted | mirrored threshold")
    # A continuous receiving surface beneath both men. Keep the same
    # profile through the descent, the quiet middle and the far ascent.
    for a, b in ((-67, -32), (57, 94)):
        for u, v in p.bands(a, b, 1.1):
            corners = [(x, y, p.elevation(y)) for x, y in ((-33, u), (33, u), (33, v), (-33, v))]
            m.slab("lakeGlaze", corners, min(c[-1] for c in corners) - 0.61, bevel=0.006)
    m.panel("lakeGlaze", (0, 12.5, LEVEL - 0.171), (66.0, 89.0, 0.342), spacing=0.413)
    m.build()


def water(p):
    m = Model("Inverted | held water")
    prev = None
    # A single membrane above the solid surface. The centre of each
    # flow fold is at a different distance from the witness.
    for j in range(413):
        y = -61 + j * 0.37
        row = []
        for k in range(113):
            x = (k - 56) * 0.31
            r = ((x - 4.937) ** 2 + (y - 6.717) ** 2) ** 0.5
            z = 0.021 + 0.011 * cos(7.13 * r) + 0.007 * sin(3.71 * y + sin(x * 2.17))
            row.append(m.point((x, y, p.elevation(y) + z)))
        if prev:
            m.band("heldWater", prev, row, smooth=True)
        prev = row
    for x, y, z in (CHEN, AT):
        for j in range(7):
            r = 0.49 + j * 0.271
            line = []
            for i in range(97):
                a = tau * i / 97
                radius = r + 0.071 * sin(3 * a + j) + 0.033 * cos(5 * a)
                h = 0.067 + 0.013 * cos(a * 6.31) + 0.007 * sin(i * 1.371)
                line.append((x + radius * cos(a), y + radius * sin(a), z + h))
            m.cable("pearlGlaze", line, 0.0061, sides=5, closed=True)
    m.build()
    # Free-standing folds outside the walk catch the skylight without
    # forcing a uniform layer of translucent glass over the cast.
    for s in (-1, 1):
        m = Model(f"Inverted | silver margins {s}")
        for j in range(7):
            prev = None
            for i in range(131):
                v = i / 130
                y = -56 + 134 * v
                offset = 3.17 * sin(v * 17.13 + j * 0.731) + 0.71 * cos(v * 41.31)
                x = (18.17 + offset + 2.713 * j) * s
                height = 5.37 + 3.171 * j + 2.17 * cos(17.11 * v + j * 0.73)
                row = []
                for k in range(27):
                    u = k / 26
                    edge = s * (3.73 * sin(5.1 * u) + 1.13 * cos(u * 11.17 + v * 21.17))
                    row.append(m.point((x + edge, y, p.elevation(y) - 0.73 + u * height)))
                if prev:
                    m.band("heldWater", prev, row, smooth=True)
                prev = row
        m.build()


def wells(rng):
    m = Model("Inverted | drops of sky")
    for j in range(357):
        x = rng.uniform(-17, 17)
        y = rng.uniform(-53, 67)
        z = rng.uniform(11.37, 24.17) + 0.073 * abs(y - 11.27)
        r = rng.uniform(0.037, 0.171)
        if j % 5 == 1:
            r *= 1.371
        m.cushion("heldWater", (x, y, z), (r, r, r * rng.uniform(1, 1.31)), loops=6, sides=11)
        if j % 5 == 1:
            m.cushion(
                "moonstone",
                (x + 0.13 * r, y - 0.31 * r, z + 0.47 * r),
                (0.173 * r, 0.173 * r, 0.271 * r),
                loops=5,
            )
    m.build()
    for j, (x, y, z) in enumerate(((1.713, 7.91, 9.57), (6.731, 16.13, 8.81), (4.717, 19.31, 8.117))):
        light(f"Inverted | pool of light {j}", (x, y, z), 2.31, landmark=True, color=(0.57, 0.891, 1.0))


def dialogue():
    early = ((2.17, 4.113, 8.271), (4.933, 7.137, 7.417), 43.37)
    look = ((3.731, 5.93, 7.197), (4.917, 6.831, 6.27), 29.137)
    up = ((4.131, 10.317, 6.71), FIGURE, 63.113)
    white = ((3.917, 14.217, 7.531), (4.937, 16.713, 7.413), 33.431)
    hand = ((5.913, 16.537, 7.451), (5.357, 17.111, 7.29), 19.31)
    voice = ((5.731, 18.317, 7.773), (5.013, 16.817, 7.637), 23.113)
    again = ((5.71, 17.931, 7.873), (5.017, 16.831, 7.617), 21.37)
    for name, key in (
        ("floor", early),
        ("waves", look),
        ("fish", up),
        ("back", white),
        ("box", hand),
        ("voice", voice),
        ("again", again),
    ):
        examine(name, *key)
    dolly(
        "floor",
        moves(
            (0, *early),
            (1.713, (3.331, 5.371, 7.373), (4.731, 6.731, 6.71), 39.17),
            (2.971, *look),
            (4.217, (3.673, 7.931, 7.91), (4.871, 6.731, 7.617), 27.31),
            (5.317, (3.517, 9.31, 7.737), (4.917, 12.173, 8.917), 53.17),
            (6.647, *up),
            (7.731, (4.317, 12.271, 7.731), (4.937, 16.71, 7.613), 43.37),
            (8.913, *white),
            (10.317, (5.231, 15.71, 7.771), (5.33, 16.971, 7.31), 27.713),
            (11.371, *hand),
            (12.417, (6.117, 17.731, 7.617), (5.173, 16.971, 7.531), 31.71),
            (13.731, *voice),
            (15.31, (5.371, 18.731, 7.71), (4.967, 16.831, 7.617), 21.713),
            (17.217, *again),
            (18.537, (6.31, 17.413, 7.671), (5.07, 16.813, 7.713), 31.31),
            (20, (7.737, 18.913, 8.331), (4.87, 14.31, 7.37), 51.171),
            turn=True,
        ),
    )


def inverted_pool(p, rng):
    clip(END, (4.931, 11.731, 7.371), 10.317, still=0)
    bed(p)
    water(p)
    wells(rng)
    two_men()
    reliquary()
    sign(FIGURE, 2.071, revolving(END))
    dialogue()
