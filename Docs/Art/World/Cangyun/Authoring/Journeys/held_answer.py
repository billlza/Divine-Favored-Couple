"""The promise and the news occupy opposite ends of one open court.
A visitor can cross behind the listeners or stay under the eaves.
"""

from math import cos

from apology import END, Z, debate
from craft import column, hall, roof, stone_lamp
from garden import blades, flowers, fringe, tree, valley
from geometry import Model, track
from inspections import examine
from mountains import wooded_peak
from movement import clip
from replay_camera import dolly, moves
from terraces import dais

FLOOR = 9.731


def eaves(m, x, y, z):
    """Leave the inner row of posts in the garden. Both walks pass
    below the same ridge pole with headroom for a raised camera."""
    for side in (-1, 1):
        column(m, x, y + side * 2.97, z, 4.31, radius=0.151, timber="elm")
        column(m, x - 6.31, y + side * 2.97, FLOOR, 4.43, radius=0.171, timber="elm")
        m.box("elm", (x - 3.155, y + side * 2.97, FLOOR + 4.27), (6.61, 0.197, 0.23))
    roof(m, (x - 3.155, y, FLOOR + 4.47), 8.717, 7.53, 1.31, frame="elm", accent="ebony")


def gardens(p, rng):
    fore, stage, back = p.islands.values()
    for k, q in enumerate((fore, back)):
        m = Model(f"Waiting | garden {k}")
        h = FLOOR + 0.197
        x, y = dais(m, q, FLOOR, h, key="fern")
        if k == 1:
            eaves(m, x, y, h)
        tree(m, (x, y, h), 4.71 if not k else 2.871, rng, species="peach" if not k else "pine", fine=True)
        for j in range(17):
            rx = rng.uniform(q.left + 0.53, q.right - 0.53)
            ry = rng.uniform(q.near + 0.53, q.far - 0.53)
            if j % 3 == 1:
                flowers(m, (rx, ry, h), rng, heads=6)
            else:
                blades(m, (rx, ry, h), rng.uniform(0.3, 0.7), rng, stems=14)
        for s in (-1, 1):
            stone_lamp(m, x + s * 1.23, y + s * 2.37, h, size=0.713)
        m.build()
    m = Model("Waiting | dialogue terrace")
    x, y = dais(m, stage, FLOOR, Z, key="pale", fillet="bronze")
    for s in (-1, 1):
        x1 = x + s * 2.67
        m.box("quartz", (x1, y, Z + 0.0013), (0.047, 10.117, 0.0027))
        for a in (-1, 1):
            y1 = y + a * 4.817
            m.hoop("bronze", (x1, y1, Z + 0.003), 0.13, 0.006, sides=23)
        m.box("grey", (x, y + s * 4.91, Z + 0.0013), (5.71, 0.037, 0.0027))
    m.build()


def lower(p, rng):
    m = Model("Waiting | footpath")
    track(
        m,
        p,
        -54,
        81,
        keys=("stoneSteps", "stoneWalk", "quartz", "grey"),
        columns=7,
        span=1.217,
        bed="stone",
        rng=rng,
    )
    valley(m, p, -54, 81, rng, rise=16.0, width=90.0)
    for side in (-1, 1):
        for y in (-41, -31, -23, -11, 2, 22, 49, 61, 71):
            x = p.edge(y, side) + side * 1.237
            z = p.elevation(y)
            m.box("stone", (x, y, z - 0.217), (0.941, 0.997, 0.491))
            stone_lamp(m, x, y, z + 0.017, size=0.71 + 0.39 * abs(cos(y)))
        for y in (-21, 16, 51):
            x = side * (19.3 if y == 16 else 17.1)
            z = p.elevation(y)
            m.box("stone", (x, y, z - 0.631), (13.3, 14.13, 1.31))
            hall(m, (x, y, z + 0.11), 10.17, 10.71, 5.71, timber="elm", lit=y == 16, aged=y == 51)
    m.build()
    m = Model("Waiting | hanging foothills")
    for summit, drop in (
        ((-51.0, -9.0, 47.0), 71.0),
        ((61.0, 37.0, 56.0), 93.0),
        ((-39, 71, 39), 73),
        ((17.0, 121.0, 41.0), 77.0),
        ((-46.0, 119.0, 73.0), 93.0),
        ((3.0, -97.0, 37.0), 81.0),
    ):
        wooded_peak(m, summit, (33.0, 31.0, drop), 6.71, rng, 31)
    fringe(m, p, -54, 81, rng, density=1.17)
    for side in (-1, 1):
        for i in range(28):
            y = rng.uniform(-52, 79.0)
            x = p.edge(y, side) + side * rng.uniform(3.117, 7.3)
            if abs(x) > 11.0 and min(abs(y - d) for d in (-21, 16, 51)) < 7.71:
                continue
            tree(
                m,
                (x, y, p.elevation(y) - 0.19),
                rng.uniform(5.11, 9.71),
                rng,
                species="pine" if i % 3 else "maple",
                full=i % 4 == 1,
            )
    m.build()


def answers():
    q = ((3.13, 14.31, 11.47), (4.431, 15.491, 11.41), 21.731)
    meet = ((4.17, 14.53, 11.451), (3.757, 13.517, 11.413), 23.31)
    dip = ((4.013, 14.47, 11.327), (3.761, 13.587, 11.383), 24.137)
    expect = ((5.471, 15.171, 11.571), (6.417, 16.417, 11.413), 21.113)
    word = ((5.731, 15.171, 11.471), (6.673, 14.071, 11.437), 21.417)
    side = ((6.017, 15.131, 11.317), (6.617, 14.031, 11.417), 23.417)
    for note, lens in (
        ("ask", q),
        ("lift", meet),
        ("reply", dip),
        ("news", word),
        ("wait", expect),
        ("sigh", side),
    ):
        examine(note, *lens)
    dolly(
        "ask",
        moves(
            (0, (1.31, 13.517, 11.97), (4.217, 14.717, 11.113), 44.317),
            (1.537, *q),
            (2.53, (3.847, 14.117, 11.437), (4.471, 15.471, 11.413), 18.413),
            (3.047, (4.271, 14.017, 11.417), (4.417, 15.417, 11.387), 27.37),
            (4.681, *meet),
            (5.417, (4.117, 14.417, 11.417), (3.767, 13.527, 11.403), 21.131),
            (6.787, *dip),
            (8.93, (4.327, 14.471, 11.151), (3.783, 13.603, 11.347), 24.31),
            (9.41, (4.837, 14.571, 11.217), (3.797, 13.597, 11.383), 31.137),
            (10.937, *expect),
            (11.913, (5.73, 15.017, 11.431), (6.431, 16.417, 11.413), 18.371),
            (13.13, *word),
            (14.347, (5.131, 14.43, 11.531), (4.57, 15.531, 11.437), 21.413),
            (15.47, (5.271, 15.031, 11.431), (6.617, 14.07, 11.417), 22.71),
            (16.41, *side),
            (18.217, (6.37, 15.173, 11.417), (6.65, 14.07, 11.411), 22.17),
            (END, (4.971, 12.731, 11.931), (5.417, 15.117, 11.071), 56.37),
            turn=True,
        ),
    )


def held_answer(p, rng):
    clip(END, (5.17, 14.37, 11.137), 4.17, still=0)
    lower(p, rng)
    gardens(p, rng)
    debate()
    answers()
