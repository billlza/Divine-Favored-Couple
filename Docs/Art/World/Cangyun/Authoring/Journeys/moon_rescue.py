"""A quiet crossing in the little world. One camera moves from her
lowered lids, past the swordsman's shoulder, back to the startled face.
"""

from math import cos, pi, sin

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from craft import stone_lamp
from garden import blades, fringe, tree, valley
from garment import smooth
from geometry import Model, track
from inspections import examine
from mountains import wooded_peak
from movement import clip
from replay_camera import dolly, moves
from silver_drape import watching
from terraces import dais
from waking import CHEN, END, FLOOR, TOP, YUE, recover
from windward import pine_group


def shore(p, rng):
    m = Model("Little world | island")
    valley(m, p, -53, 81, rng, floor="fern", width=71.0, rise=-24.0)
    ground = BVHTree.FromPolygons(m.points, m.faces)
    fringe(m, p, -53, 81, rng, density=1.31, scale=0.41)
    for side in (-1, 1):
        for i in range(37):
            y = rng.uniform(-49, 76)
            # A cluster can spread more than a single crown in both
            # directions. Keep its lowest boughs outside the trail.
            buffer = 4.37 if i % 2 else 12.31
            x = p.edge(y, side) + side * rng.uniform(buffer, 19.31)
            z = ground.ray_cast((x, y, 38.0), (0, 0, -1))[0]
            if z is None:
                raise ValueError("Missing island under pine")
            # Leave a clear arc from the stone to the southern horizon.
            if x > 4 and -19 < y < 14:
                continue
            if i % 2:
                tree(
                    m,
                    z,
                    rng.uniform(4.11, 9.11),
                    rng,
                    species="maple" if i % 5 == 1 else "pine",
                    full=i % 5 == 1,
                )
            else:
                pine_group(
                    m, z, rng.uniform(5.01, 8.37), rng, 3, ground=ground, sign=side, verge=abs(y - 16) < 7
                )
    for x, y, h, r in (
        (-41, -32, 47, 19),
        (-51, 31, 59, 23),
        (63, 27, 31, 28),
        (-13, 111, 43, 39),
        (41, 121, 73, 29),
        (21, -97, 23, 39),
        (-41, -131, 57, 47),
        (131, -34, 31, 39),
    ):
        wooded_peak(m, (x, y, h), (r, r * 0.73, h + 37.0), 6.71, rng, 29)
    m.build()
    m = Model("Little world | stone steps")
    track(
        m,
        p,
        -53,
        81,
        keys=("old", "grey", "stoneWalk", "stoneSteps"),
        span=1.51,
        columns=6,
        rng=rng,
        bed="stone",
    )
    for side in (-1, 1):
        for y in (-41, -23, -11, 1, 29, 39, 48, 61, 77):
            x = p.edge(y, side) + side * 1.117
            z = p.elevation(y)
            m.cushion("basalt", (x, y, z - 0.33), (0.91, 0.71, 0.43))
            stone_lamp(m, x, y, z + 0.071, size=0.731)
    (ledge,) = p.islands.values()
    dais(m, ledge, FLOOR, TOP, key="stoneSteps", fillet="silver")
    for x in (ledge.left + 0.31, ledge.right - 0.31):
        m.box("grey", (x, 13.87, TOP + 0.001), (0.063, 9.91, 0.002))
    for j in range(11):
        x = 2.837 + j * 0.413
        y = 18.37 + 0.131 * sin(j * 0.93)
        m.cushion(
            "shingle" if j % 3 == 0 else "stone",
            (x, y, TOP - 0.041),
            (0.27, 0.237, 0.311 + 0.097 * sin(j)),
            yaw=j,
        )
        blades(m, (x, y - 0.171, TOP), rng.uniform(0.31, 0.59), rng)
    stone_lamp(m, 6.917, 17.47, TOP, size=1.13)
    stone_lamp(m, 2.891, 9.74, TOP, size=0.87)
    m.build()


def cushion(m, pt):
    """Depressed centre, piping at the selvage and a row of stitches.
    The top plane stays at the same height beneath the sitting bones."""

    def border(w, d, height, ripple, *, inlay=0):
        rim = []
        for side in range(4):
            sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[side]
            for i in range(13):
                a = (side + i / 12) * pi / 2
                rim.append((sx * (w - 0.046) + 0.046 * cos(a), sy * (d - 0.046) + 0.046 * sin(a)))
            for i in range(1, 16):
                u = i / 16
                if side % 2 == 0:
                    rim.append((sx * (w - 0.046) * (1 - 2 * u), sy * d))
                else:
                    rim.append((sx * w, sy * (d - 0.046) * (1 - 2 * u)))
        points = []
        for x, y in rim:
            rest = height + ripple * (sin(x * 77 + y * 33) + 0.41 * cos(y * 107))
            # The compressed portion continues across the forward roll,
            # including the cord sewn into it. Retain the loft at each end.
            weight = 1.0 - smooth(0.177, 0.343, abs(x))
            z = rest + weight * (0.45246 - inlay - rest) if height > 0.44 else rest
            points.append(pt(x, 0.645 + y, z))
        return points

    last = None
    for w, d, z, wave in (
        (0.361, 0.211, 0.389, 0),
        (0.409, 0.241, 0.397, 0.001),
        (0.42, 0.251, 0.421, 0.0017),
        (0.413, 0.249, 0.451, 0.0021),
        (0.387, 0.223, 0.469, 0.0013),
        (0.321, 0.181, 0.463, 0.0013),
        (0.241, 0.139, 0.45246, 0),
        (0.137, 0.091, 0.45246, 0),
    ):
        points = border(w, d, z, wave)
        ring = [m.mapped(q, q[0] * 2.37, q[1] * 2.37) for q in points]
        if last:
            m.band("inkSatin", last + [last[0]], ring + [ring[0]], smooth=True)
        else:
            base = m.point(pt(0, 0.645, z))
            for j, v in enumerate(ring):
                m.face("inkSatin", base, v, ring[j - 1])
        last = ring
    middle = m.point(pt(0, 0.645, 0.45246))
    for j, v in enumerate(last):
        m.face("inkSatin", middle, last[j - 1], v)
    for z, h in ((0.417, 0.0027), (0.423, 0.0017)):
        m.cable("brassThread", border(0.421, 0.252, z, 0.0017), h, sides=7, closed=True)
    trim = border(0.371, 0.211, 0.468, 0.0013, inlay=0.00257)
    m.cable("tideWeave", trim, 0.0027, sides=7, closed=True)
    for j, a in enumerate(trim):
        b = trim[j - 1]
        m.pole("brassThread", a, Vector(a).lerp(Vector(b), 0.53), 0.00091, sides=5)


def seat():
    m = Model("Little world | inkstone bench")

    def pt(x, y, z):
        return (YUE[0] + x, YUE[1] + y, TOP + z)

    m.box("stone", pt(0, 0.697, 0.341), (1.11, 0.483, 0.113))
    cushion(m, pt)
    for s in (-1, 1):
        x = 0.43 * s
        m.lathe(
            "grey",
            pt(x, 0.697, 0),
            [
                (0.131, 0),
                (0.131, 0.073),
                (0.097, 0.089),
                (0.081, 0.131),
                (0.077, 0.231),
                (0.131, 0.26),
                (0.131, 0.291),
            ],
            sides=16,
        )
        m.hoop("bronze", pt(x, 0.697, 0.081), 0.117, 0.013, sides=21)
        m.hoop("bronze", pt(x, 0.697, 0.231), 0.093, 0.009, sides=21)
    m.build()


def look():
    first = ((4.317, 14.343, 17.671), (3.83, 15.37, 17.711), 24.31)
    lunar = ((3.383, 16.317, 17.981), (5.717, 12.371, 18.973), 44.117)
    silver = ((4.713, 14.471, 18.137), (5.497, 12.431, 17.947), 30.71)
    cheek = ((4.551, 14.613, 17.843), (3.891, 15.377, 17.673), 27.913)
    smile = ((4.197, 14.273, 17.731), (3.877, 15.377, 17.751), 22.713)
    for note, p in (("lids", first), ("moon", lunar), ("silver", silver), ("palm", cheek), ("laugh", smile)):
        examine(note, *p)
    dolly(
        "lids",
        moves(
            (0, (5.417, 13.813, 17.913), (3.831, 15.417, 17.417), 36.311),
            (1.781, (4.617, 14.211, 17.67), (3.857, 15.37, 17.68), 21.17),
            (2.981, *first),
            (4.371, (5.11, 14.917, 17.971), (3.91, 15.47, 17.817), 29.17),
            (5.71, (5.017, 16.317, 18.27), (4.431, 14.137, 17.931), 41.71),
            (6.881, *silver),
            (8.31, *lunar),
            (9.037, (3.237, 16.43, 17.917), (5.971, 11.31, 18.797), 37.113),
            (10.31, (5.391, 15.811, 18.317), (3.97, 15.117, 17.731), 34.271),
            (11.487, (4.947, 14.817, 17.937), (3.931, 15.271, 17.713), 31.371),
            (12.037, *cheek),
            (13.073, (4.43, 14.371, 17.847), (3.913, 15.31, 17.697), 27.37),
            (14.377, *smile),
            (16.731, (4.037, 14.371, 17.673), (3.917, 15.347, 17.731), 23.137),
            (END, (2.471, 14.117, 17.971), (4.671, 14.071, 17.817), 48.31),
            turn=True,
        ),
    )


def moon_rescue(p, rng):
    clip(END, (4.713, 14.171, 17.417), 4.913, still=0)
    shore(p, rng)
    seat()
    recover()
    watching(CHEN, END)
    look()
