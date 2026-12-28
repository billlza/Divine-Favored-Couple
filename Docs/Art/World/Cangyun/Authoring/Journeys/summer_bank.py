"""The same islet before the trial ends and when the bank empties.
Keep both approaches and every piling in the same place on returning.
"""

from itertools import pairwise
from math import cos, sin, tau
from random import Random

from company import attendant, gaze_at
from craft import column, lantern, roof
from crossings import lotus
from forest_landing import pine_stand
from garden import fringe, tree, valley
from geometry import Model, track
from mountains import mesa, watershed
from stonework import boulder
from thresholds import teatable
from voyage import field

LEVEL = 1.431
POOL = 0.671
TOP = 0.873
SHORE = "Qingshui | listening deck"


def lake(p, rng):
    watershed(rng, base=-10.78, radii=(93.7, 176.34, 283.5), heights=(37.8, 88.7, 157.4), window=0.063)
    m = Model("Qingshui | the far shore")
    field(m, "pond", 147, 137, 104, 115, POOL)
    for j in range(47):
        a = tau * j / 47
        x = 62.21 * cos(a)
        # Leave room beyond both ends of the route. The summer shore
        # continues north, past the old islet's narrower pine ring.
        reach = 88.51 if sin(a) < 0 else 69.41
        y = 19.83 + (reach + 24.73 * abs(sin(a)) ** 7) * sin(a)
        h = rng.uniform(2.413, 12.341)
        mesa(m, (x, y, h), (11.67, 14.337, 23.04), rng, resolution=15)
        pine_stand(m, (x, y, h - 0.731), rng.uniform(4.29, 9.6), rng, 2)
    for j in range(4):
        boulder(m, "rock", (6.77 + 1.716 * j, 38.19 + 3.61 * j, 0.271), (2.744, 3.387, 1.679), rng, sides=9)
    tree(m, (7.916, 39.917, 1.611), 7.716, rng, species="pine", fine=True)
    for j in range(16):
        x = -22.217 + 0.931 * j
        y = 41.31 + 1.931 * sin(j * 1.317)
        boulder(
            m,
            "shale" if j % 3 else "wet",
            (x, y, 0.191),
            (2.241, 2.741, rng.uniform(1.18, 2.76)),
            rng,
            sides=11,
        )
        if j % 5 == 0:
            tree(m, (x, y, 0.93), rng.uniform(5.17, 9.117), rng, species="willow", full=False)
    m.build()


def shores(p, rng):
    m = Model("Qingshui | two willow banks")
    for a, b in ((-65, -16), (54, 93)):
        valley(m, p, a, b, rng, rise=4.117, width=39, apron=1.113)
        fringe(m, p, a, b, rng, density=0.53, scale=0.7)
        for k in range(13):
            y = rng.uniform(a, b)
            s = 1 if k % 2 else -1
            x = p.edge(y, s) + s * rng.uniform(3.731, 8.713)
            tree(
                m,
                (x, y, p.elevation(y) - 0.53),
                rng.uniform(6.11, 11.17),
                rng,
                species="willow" if k % 4 == 0 else "pine",
                full=k % 4 == 1,
            )
    for s in (-1, 1):
        for k in range(28):
            y = rng.uniform(-17, 53)
            x = p.edge(y, s) + s * rng.uniform(1.117, 5.731)
            lotus(m, (x, y, 0.638), rng.uniform(0.73, 1.43), rng)
    m.build()


def bridge(p, rng):
    m = Model("Qingshui | river walk")
    for a, b in ((-65, -11), (51, 92)):
        track(
            m,
            p,
            a,
            b,
            keys=("shale", "stoneWalk", "shingle"),
            span=1.07,
            columns=5,
            bed="stone",
            apron=0.53,
            rng=rng,
        )
    for a, b in ((-11, 4), (23, 51)):
        track(
            m,
            p,
            a,
            b,
            keys=("cedar", "elm", "cedar"),
            span=0.33,
            columns=5,
            base=0.17,
            split=0.009,
            bevel=0.005,
            apron=0.53,
            bed="ebony",
            rng=rng,
        )
    for s in (-1, 1):
        posts = []
        for i in range(25):
            y = -10.83 + i * 2.53
            x = p.edge(y, s) + s * 0.317
            z = p.elevation(y)
            m.pole("cedar", (x, y, -0.771), (x, y, z + 0.913), 0.097, sides=11)
            m.cushion("bronze", (x, y, z + 0.91), (0.119, 0.119, 0.077), sides=12)
            if s == 1 or not 0 < y < 23:
                posts.append((x, y, z + 0.791))
            if i % 6 == 0:
                m.pole("elm", (x, y, z + 0.771), (x, y, z + 3.13), 0.071, sides=9)
                m.pole("bronze", (x - s * 0.13, y, z + 3.013), (x + s * 1.117, y, z + 3.013), 0.057, sides=9)
                lantern(m, (x + 0.791 * s, y, z + 2.531), 1.131, illuminated=True)
        for a, b in pairwise(posts):
            if b[1] - a[1] < 3.0:
                m.pole("elm", a, b, 0.041, sides=9)
    m.build()


def planks(m, left, right, a, b):
    """The walk and the acting deck join without a step. The reflected
    pond stays visible through the open bay behind the performers."""
    count = round((b - a) / 0.31)
    for j in range(count):
        y = a + (j + 0.5) * (b - a) / count
        m.box(
            "cedar" if j % 3 else "elm",
            ((left + right) / 2, y, LEVEL - 0.083),
            (right - left, (b - a) / count - 0.003, 0.166),
        )
    for x in (left + 0.131, right - 0.131):
        m.box("ebony", (x, (a + b) / 2, LEVEL - 0.191), (0.173, b - a, 0.147))
        for i in range(1 + int((b - a) / 2.17)):
            y = a + 0.117 + i * 2.17
            if y < b - 0.1:
                m.pole("elm", (x, y, -0.37), (x, y, LEVEL - 0.131), 0.093, sides=11)


def teahouse(rng):
    m = Model("Qingshui | waterside teahouse")
    m.box("ebony", (-14.53, 13.53, LEVEL - 0.17), (7.591, 18.91, 0.34))
    for y in (4.73, 10.431, 16.531, 22.31):
        for x in (-11.311, -17.417):
            column(m, x, y, LEVEL, 4.117, 0.151, timber="elm")
        if y < 22:
            teatable(m, -13.73, y + 2.37, LEVEL, 0.13)
            for s in (-1, 1):
                m.box("elm", (-13.71, y + 2.37 + s * 0.863, LEVEL + 0.413), (2.071, 0.37, 0.073))
                for vx in (-14.417, -13.017):
                    m.pole(
                        "ebony",
                        (vx, y + 2.37 + s * 0.863, LEVEL),
                        (vx, y + 2.37 + s * 0.863, LEVEL + 0.391),
                        0.069,
                    )
        lantern(m, (-11.713, y + 0.613, LEVEL + 3.283), 1.43, "lamp", frame="bronze", illuminated=True)
    roof(m, (-14.337, 13.53, LEVEL + 4.163), 8.73, 20.93, 1.813, frame="cedar")
    m.build()
    for j in range(5):
        x, y = -12.013 - 0.227 * cos(j * 2.731), 6.231 + 3.617 * j
        attendant(
            "Teahouse | listener " + str(j),
            (x, y, LEVEL),
            gaze_at(x, y, (4.37, 16.71)),
            rng,
            coat=("hemp", "teal", "linen")[j % 3],
            trim="brocade",
            role="dyer" if j % 3 == 1 else "porter",
            height=1.627 + 0.081 * sin(j),
        )


def audience(rng):
    for s in (-1, 1):
        for i in range(6):
            y = 5.731 + i * 2.71
            x = (11.737 if s > 0 else -16.713) + rng.uniform(-0.217, 0.113)
            attendant(
                f"Qingshui | onlooker {s} {i}",
                (x, y, LEVEL),
                gaze_at(x, y, (4.317, 16.771)),
                rng,
                coat=rng.choice(("hemp", "brocade", "linen", "ink", "indigo")),
                trim="bronze",
                role="dyer" if i % 3 == 1 else "porter",
                weapon=True,
                height=rng.uniform(1.63, 1.79),
            )


def summer_bank(p):
    rng = Random("Qingshui | third question")
    lake(p, rng)
    shores(p, rng)
    bridge(p, rng)
    m = Model(SHORE)
    planks(m, -10.731, 10.731, 4, 5.13)
    planks(m, -10.731, 2.21, 5.13, 21.131)
    planks(m, 2.21, 8.431, 5.13, 13.717)
    planks(m, 8.431, 10.731, 5.13, 21.131)
    planks(m, -10.731, 10.731, 21.131, 23)
    planks(m, 10.731, 12.43, 4, 23)
    m.build()
    m = Model("Qingshui | moonstone")
    m.lathe(
        "shale",
        (4.317, 16.771, 0),
        [(1.53, -0.13), (1.13, 0.57), (0.971, 0.761), (0.921, TOP)],
        sides=37,
        irregular=0.027,
    )
    m.build()
    teahouse(rng)
    audience(rng)
