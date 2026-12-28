"""The practice gallery. The lanes stop at the empty testing bay:
there is nothing immediately behind the fractured slab.
"""

from itertools import pairwise
from random import Random

from mathutils import Vector

from agency_hall import EDGE, lobby, pendant
from brief_chart import FLOOR
from concrete import BASE, CENTRE, CROWN, WIDTH
from disc_wing import glass, towers
from geometry import Model, light, track


def stations(m, start, side):
    """Canvas striking bags. Each stitched belt takes four separate chains."""
    for k in range(4):
        p = Vector((side * 7.117, start + 3.341 * k, FLOOR))
        m.lathe("wet", p, [(0.917, 0), (0.911, 0.077), (0.861, 0.091)], sides=37)
        m.lathe(
            "oxblood" if k % 3 == 0 else "nightWool",
            p,
            [
                (0.171, 0.481),
                (0.277, 0.493),
                (0.31, 0.573),
                (0.313, 0.947),
                (0.317, 1.473),
                (0.311, 1.83),
                (0.294, 1.96),
                (0.117, 2.033),
            ],
            sides=37,
        )
        for h in (0.59, 0.671, 1.371, 1.77, 1.881):
            m.hoop("ebony", p + Vector((0, 0, h)), 0.311, 0.013, sides=39)
        for s in (-1, 1):
            for a in (-1, 1):
                hinge = p + Vector((0.181 * s, 0.181 * a, 1.901))
                cap = p + Vector((0.073 * s, 0.073 * a, 3.181))
                m.pole("silver", hinge, cap, 0.009, sides=5)
                for j in range(13):
                    q = hinge.lerp(cap, j / 13)
                    m.rim("iron", q, 0.031, 0.0057, sides=9)
        m.pole("iron", p + Vector((0, 0, 3.131)), p + Vector((0, 0, 4.531)), 0.091, sides=13)


def bench(m, side, y):
    x = side * 5.07
    for k in range(5):
        m.box("cedar", (x + 0.143 * (k - 2), y, FLOOR + 0.47), (0.131, 4.431, 0.093))
    for k in (-1, 0, 1):
        v = y + 1.87 * k
        m.box("iron", (x, v, FLOOR + 0.411), (0.717, 0.113, 0.077))
        for a in (-1, 1):
            m.box("jet", (x + 0.251 * a, v, FLOOR + 0.21), (0.093, 0.117, 0.421))
        m.box("jet", (x, v, FLOOR + 0.043), (0.713, 0.139, 0.083))


def training_floor(m):
    """Flush sprung wood inside the stone perimeter. Both visits use the
    same cutout. Never cover the contact surface with a second floor.
    """

    def slab(key, x0, x1, y0, y1, spacing=0.289):
        m.panel(
            key,
            ((x0 + x1) / 2, (y0 + y1) / 2, FLOOR - 0.171),
            (x1 - x0, y1 - y0, 0.342),
            spacing=spacing,
        )

    left, right = 2.741, 9.573
    front, back = 7.331, 13.941
    slab("stoneSteps", -11.4555, 11.4555, -8, front)
    slab("stoneSteps", -11.4555, 11.4555, back, 15)
    slab("stoneSteps", -11.4555, left, front, back)
    slab("stoneSteps", right, 11.4555, front, back)
    for depth, key in (
        (0.089, "ebony"),
        (0.013, "brassThread"),
        (0.151, "walnut"),
        (0.009, "brassThread"),
        (0.041, "ebony"),
    ):
        slab(key, left, right, front, front + depth)
        slab(key, left, right, back - depth, back)
        slab(key, left, left + depth, front + depth, back - depth)
        slab(key, right - depth, right, front + depth, back - depth)
        left, right, front, back = left + depth, right - depth, front + depth, back - depth
    plank = (back - front) / 31
    for j in range(31):
        y = front + plank * j
        ends = [left, left + 0.823 + 0.57 * (j % 3), right - 0.61 - 0.47 * ((j + 1) % 3), right]
        for a, b in pairwise(ends):
            slab("walnut", a + 0.00073, b - 0.00073, y + 0.00071, y + plank - 0.00071, 0.059)


def practice(p, rng, *, focus_wall=True):
    m = Model("Practice | city")
    towers(m, Random("Practice wing | outside"))
    m.build()
    m = Model("Practice | overhead tracks, floor markings and braces")
    track(m, p, p.d[0], -42, apron=3.93, columns=6, bed="concrete", rng=rng)
    track(m, p, 49, p.d[-1], apron=3.93, columns=6, bed="concrete", rng=rng)
    m.box("concrete", (0, 3.5, FLOOR - 2.713), (22.981, 91, 4.817))
    m.box("vinyl", (0, 3.5, FLOOR + 4.673), (22.983, 91, 0.311))
    for start, stop, key in (
        (-42, -31, "stoneWalk"),
        (-31, -8, "wornFloor"),
        (15, 37, "wornFloor"),
        (37, 49, "stoneWalk"),
    ):
        m.panel(
            key,
            (0, (start + stop) * 0.5, FLOOR - 0.171),
            (22.911, stop - start, 0.342),
            spacing=0.613,
        )
    training_floor(m)
    for d in (-39.371, -28.31, -8.471, 16.037, 36.113, 45.73):
        centre = (p.edge(d, 1) + p.edge(d, -1)) * 0.5
        lobby(m, d, centre, 5.711, 4.53)
    for side in (-1, 1):
        glass(m, side)
        for y in (-39.411, 45.771):
            m.box("panel", (side * EDGE, y, FLOOR + 2.23), (0.373, 9.371, 4.497))
        for i in range(17):
            y = -39.173 + i * 5.317
            pendant(m, side * 4.27, y, 4.511, amber=i % 4 == 0)
            m.box("iron", (side * 5.677, y, FLOOR + 4.417), (11.379, 0.141, 0.257))
            m.box("silver", (side * 10.731, y, FLOOR + 2.317), (0.223, 0.247, 4.631))
            m.pole(
                "silver", (side * 10.731, y, FLOOR + 2.271), (side * 8.17, y, FLOOR + 4.437), 0.093, sides=9
            )
        m.pole("iron", (side * 7.111, -42, FLOOR + 4.27), (side * 7.111, 49, FLOOR + 4.27), 0.117, sides=11)
        stations(m, -25.41, side)
        stations(m, 19.71, side)
        for end in (-27.13, 17.31):
            for k in range(6):
                d = end + 2.917 * k
                m.box("whiteCloth", (side * 5.93, d, FLOOR + 0.003), (0.057, 2.51, 0.004))
                m.box("wheat", (side * 8.731, d, FLOOR + 0.003), (0.087, 2.51, 0.004))
        for d in (-35.411, 39.781):
            bench(m, side, d)
    # Low guard rails on the spectator side, open in the middle.
    for a, b in ((-6.71, 0.7), (11.71, 15.17)):
        for x in (-3.57, 3.31):
            for j in range(5):
                y = a + (b - a) * j / 4
                m.pole("silver", (x, y, FLOOR), (x, y, FLOOR + 1.057), 0.041, sides=9)
                m.pole("ebony", (x, y, FLOOR), (x, y, FLOOR + 0.067), 0.137, sides=13)
            for z in (0.311, 0.677, 1.073):
                m.pole("iron", (x, a - 0.031, FLOOR + z), (x, b + 0.031, FLOOR + z), 0.033, sides=11)
    bench(m, -1, 3.71)
    for side in (-1, 1):
        post = CENTRE + Vector((0, side * (WIDTH / 2 + 0.077), BASE))
        m.box("iron", post + Vector((0, 0, 1.501)), (0.23, 0.147, 3.013))
        m.box("jet", post + Vector((0, 0, 0.073)), (0.71, 0.311, 0.147))
        for j in range(5):
            z = FLOOR + 0.237 + 0.55 * j
            for sign in (-1, 1):
                m.pole("silver", (post.x, post.y, z), (post.x + sign * 0.14, post.y, z), 0.033, sides=6)
        for k in range(8):
            y = post.y + 0.337 * side
            m.box(
                "wheat" if k % 2 else "jet", (4.21 + 0.37 * k, y, FLOOR + 0.005), (0.297, 0.127, 0.007), 0.27
            )
    m.box("jet", CENTRE + Vector((0, 0, CROWN + 0.039)), (0.17, WIDTH + 0.31, 0.093))
    m.build()
    light(
        "Bay | glancing window", (6.731, 2.77, FLOOR + 2.73), 4.17, color=(1.173, 1.019, 0.763), landmark=True
    )
    light(
        "Bay | reflected light",
        (2.37, 2.19, FLOOR + 2.33),
        2.71,
        color=(0.837, 0.911, 1.081),
        landmark=focus_wall,
    )
    light("Bay | portrait", (3.017, 7.541, FLOOR + 2.53), 4.19, color=(1.117, 0.977, 0.861), landmark=True)
