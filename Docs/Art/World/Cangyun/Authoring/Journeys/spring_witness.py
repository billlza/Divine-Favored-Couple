"""A fork in the tree line. The walk goes to either side of all three islands."""

from math import cos, sin

from mathutils import Vector

from craft import stone_lamp
from garden import blades, flowers, fringe, tree, valley
from garment import smooth
from geometry import Model, track
from inspections import examine
from mountains import wooded_peak
from movement import FPS, bind, clip, joint
from replay_camera import dolly, moves
from spring_cast import END, FLOOR, HEIGHT, cast
from terraces import dais


def path(p, rng):
    m = Model("The ascent | crags and winter pines")
    valley(m, p, -59, 84, rng, rise=7.0, width=83.0)
    for summit, base, h in (
        ((-46, -39, 39), (26, 29, 83), 6.3),
        ((53, 21, 45), (25, 31, 69), 7.1),
        ((-41, 62, 37), (18, 23, 61), 5.4),
        ((-19, 117, 43), (31, 27, 79), 9.1),
        ((61, 132, 63), (51, 29, 113), 8.1),
        ((-38, 183, 87), (77, 56, 121), 11.1),
        ((23, -131, 73), (73, 58, 153), 10.3),
    ):
        wooded_peak(m, summit, base, h, rng, 27)
    m.build()
    m = Model("The ascent | divided stair")
    track(
        m,
        p,
        -59,
        84,
        keys=("stoneWalk", "stoneSteps", "shingle", "quartz"),
        span=1.17,
        columns=9,
        bed="stone",
        rng=rng,
    )
    for side in (-1, 1):
        for j, y in enumerate((-53, -35, -7, 3, 24, 48, 63, 79)):
            y += 0.53 * side
            x = p.edge(y, side) + side * 1.071
            z = p.elevation(y)
            m.cushion("stone", (x, y, z - 0.231), (0.687, 0.719, 0.317), loops=6)
            stone_lamp(m, x, y, z + 0.067, 0.71 + 0.271 * (j % 3))
    m.build()
    m = Model("The ascent | forest fringe")
    fringe(m, p, -59, 84, rng, density=0.83, scale=0.67)
    for side in (-1, 1):
        for j in range(28):
            y = rng.uniform(-57, 82)
            h = rng.uniform(6.17, 16.71)
            x = p.edge(y, side) + side * rng.uniform(3.117, 14.71)
            tree(m, (x, y, p.elevation(y) - 0.37), h, rng, full=j % 5 == 1)
    m.build()


def edging(m, q, top):
    for side in (-1, 1):
        x = q.left + 0.091 if side < 0 else q.right - 0.091
        y = q.near + 0.091 if side < 0 else q.far - 0.091
        m.box("grey", (x, (q.near + q.far) / 2, top + 0.043), (0.141, q.far - q.near - 0.037, 0.087))
        m.box("grey", ((q.left + q.right) / 2, y, top + 0.043), (q.right - q.left - 0.337, 0.141, 0.087))


def beds(p, rng):
    first, stage, last = p.islands.values()
    m = Model("Spring | mirrored gardens")
    for j, q in enumerate((first, last)):
        x, y = dais(m, q, FLOOR, FLOOR + 0.213, key="fern")
        top = FLOOR + 0.213
        edging(m, q, top)
        for i in range(47):
            rx = rng.uniform(q.left + 0.579, q.right - 0.579)
            ry = rng.uniform(q.near + 0.579, q.far - 0.579)
            if i % 7 == 0:
                flowers(m, (rx, ry, top), rng, heads=7)
            elif i % 3 == 1:
                m.cushion("stone", (rx, ry, top - 0.031), (0.27, 0.311, rng.uniform(0.21, 0.387)), yaw=i)
            else:
                blades(m, (rx, ry, top), rng.uniform(0.19, 0.67), rng)
        if j == 0:
            tree(m, (x, y, top), 5.1, rng, species="peach", fine=True)
        else:
            for s in (-1, 1):
                stone_lamp(m, x + s * 0.97, y + s * 2.11, top, 1.531)
            m.cushion("grey", (x, y, top), (1.017, 1.291, 0.831), loops=8)
            tree(m, (x, y, top + 0.77), 4.11, rng, fine=True)
    m.build()
    m = Model("Spring | the stone support")
    dais(m, stage, FLOOR, HEIGHT, key="pale", fillet="bronze")
    for s in (-1, 1):
        x = stage.left + 0.31 if s < 0 else stage.right - 0.31
        m.box("shingle", (x, 13.01, HEIGHT + 0.0011), (0.061, 8.37, 0.0027))
        for y in (9.131, 16.891):
            m.hoop("bronze", (x, y, HEIGHT + 0.0021), 0.107, 0.0047, sides=24)
            m.hoop("grey", (x, y, HEIGHT + 0.0021), 0.073, 0.0037, sides=21)
    m.cushion("fern", (2.93, 9.921, HEIGHT), (0.557, 0.81, 0.119), loops=6, sides=17)
    m.build()


def inclination(rng):
    """The nearest flowers turn first. Their roots never lift from the soil."""
    for i in range(7):
        dx, dy = 0.287 * cos(i * 2.39), 0.513 * sin(i * 2.39)
        pivot = Vector((2.931 + dx, 9.917 + dy, HEIGHT + 0.041))
        name = f"Long spring | {i}"
        plant = Model(name + " | petals")
        flowers(plant, pivot, rng, heads=3)
        keys = []
        for frame in range(round(END * FPS) + 1):
            t = frame / FPS
            phase = t - 0.134 * i
            spring = smooth(0.17, 1.71, phase) - 0.37 * smooth(1.71, 2.817, phase)
            a = (0.413 + 0.067 * sin(i * 1.73)) * spring + 0.031 * sin(3.2 * t + i * 0.771)
            keys.append((t, (0, 0, 0), (-a * (1.13 - dy), a * (1.107 - dx), 0.033 * cos(phase * 3.1))))
        bind(plant.build(), joint(name, pivot, keys))


def witness():
    sprig = ((2.117, 9.071, 14.371), (3.117, 10.187, 14.117), 31.17)
    yu = ((3.137, 12.571, 15.071), (4.013, 11.197, 15.047), 17.137)
    dan = ((3.97, 12.731, 15.037), (5.571, 13.137, 15.091), 18.37)
    blade = ((2.937, 13.371, 13.641), (3.709, 14.343, 13.587), 17.71)
    hand = ((2.847, 13.54, 14.631), (3.617, 14.5, 14.621), 23.31)
    answer = ((2.731, 13.137, 15.031), (3.567, 14.597, 15.017), 19.41)
    for note, lens in (("lean", sprig), ("look", yu), ("quiet", dan), ("reply", answer)):
        examine(note, *lens)
    dolly(
        "lean",
        moves(
            (0, (1.17, 7.73, 14.771), (3.43, 10.713, 14.313), 39.71),
            (1.63, *sprig),
            (2.73, (2.217, 9.137, 14.27), (3.271, 10.237, 14.037), 27.171),
            (4.51, (1.631, 11.531, 15.03), (4.071, 11.71, 14.93), 37.731),
            (5.93, (2.471, 12.37, 15.093), (4.037, 11.171, 15.017), 21.317),
            (7.873, *yu),
            (9.211, (3.273, 12.937, 14.913), (5.413, 13.117, 15.031), 31.71),
            (10.571, *dan),
            (11.873, (2.617, 12.931, 14.291), (3.587, 14.37, 14.091), 41.371),
            (12.713, *blade),
            (13.893, *hand),
            (15.131, *answer),
            (17.671, (3.119, 13.177, 14.917), (3.617, 14.587, 15.071), 16.831),
            (END, (1.717, 12.171, 15.271), (3.791, 13.337, 14.671), 49.17),
            turn=True,
        ),
    )


def spring_witness(p, rng):
    clip(END, (4.0, 12.0, HEIGHT + 1.0), 3.7, still=0)
    path(p, rng)
    beds(p, rng)
    inclination(rng)
    cast()
    witness()
