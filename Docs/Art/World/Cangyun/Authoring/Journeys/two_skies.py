"""Walking the ridge gives a reverse view of a double exposure above the pines."""

from math import cos, sin, tau

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from court_dress import mistress
from craft import stone_lamp
from forest_landing import pine_stand
from garden import fringe, tree, valley
from garment import smooth
from geometry import Model, track
from inspections import examine
from jade_players import moment
from jiange_house import eyes, hand_pose, lowered
from mountains import mesa, wooded_peak
from movement import clip
from offering import finery
from palm_fit import blend
from replay_camera import dolly, moves
from standing_cast import standing
from sword_current import CONTACT, END, SIDE, skyfall, strip
from terraces import dais
from windward import pine_group

RIDGE = 22.113
TOP = RIDGE + 0.124
ORIGIN = Vector((-3.413, 11.53, TOP))


def forest(p, rng):
    m = Model("Spur | pine forest")
    valley(m, p, -64, 87, rng, width=121.0, rise=-17.31)
    ground = BVHTree.FromPolygons(m.points, m.faces)
    fringe(m, p, -63, 86, rng, density=1.41, scale=0.43)
    for s in (-1, 1):
        for j in range(18):
            y = rng.uniform(-61, -11) if j < 10 else rng.uniform(46, 83)
            x = p.edge(y, s) + s * rng.uniform(3.3, 5.7)
            z = ground.ray_cast((x, y, 43.0), (0, 0, -1))[0]
            if z is None:
                raise ValueError("Missing ground under pine")
            tree(m, (x, y, z.z - 0.14), rng.uniform(5.1, 10.3), rng, full=j % 4 == 1)
    for s in (-1, 1):
        for j in range(14):
            y = -55 + j * 10.13 + rng.random() * 3
            x = p.edge(y, s) + s * rng.uniform(7.17, 17.91)
            h = rng.uniform(5.1, 9.31)
            if 3 <= j <= 10:
                pine_stand(m, (x, y, p.elevation(y) - 1.63), h, rng, 2)
            for bank in (21, 47):
                pine_group(m, (x + s * bank, y, p.elevation(y)), h + 3.11, rng, 4, ground=ground, sign=s)
    m.build()
    m = Model("Spur | coast range")
    for s in (-1, 1):
        for i in range(5):
            x = s * rng.uniform(49.0, 87.0)
            y = -91 + i * 51.71
            h = rng.uniform(33.71, 59.17)
            wooded_peak(m, (x, y, h), (31.0, 36.0, h + 31.0), rng.uniform(5.17, 7.91), rng, 23)
        for i in range(2):
            x = s * (13.731 + 23 * i)
            y = (-1 if i else 1) * rng.uniform(127.0, 154.0)
            wooded_peak(m, (x, y, 43 + 9 * i), (47.0, 35.0, 79.0), 6.31, rng, 19)
    m.build()
    m = Model("Spur | granite steps")
    track(
        m,
        p,
        -64,
        87,
        keys=("stoneWalk", "grey", "stoneSteps", "old"),
        columns=6,
        span=1.31,
        bed="stone",
        rng=rng,
    )
    for s in (-1, 1):
        # Both stone lanterns sit behind the swept atlas view, clear of
        # the east edge even when looking up from the farthest zoom.
        for y in (-47, -33, -15, -6, 23, 42, 54, 72):
            x = p.edge(y, s) + s * 1.11
            z = p.elevation(y)
            m.box("grey", (x, y, z - 0.17), (0.913, 0.91, 0.37))
            stone_lamp(m, x, y, z + 0.013, size=0.731)
    (ledge,) = p.islands.values()
    dais(m, ledge, RIDGE, TOP, key="stoneWalk")
    for y in (8.47, 16.17):
        m.box("quartz", (-3.971, y, TOP + 0.001), (3.653, 0.037, 0.002))
        for x in (-5.37, -2.531):
            m.hoop("silver", (x, y, TOP), 0.173, 0.0091, sides=23)
            m.hoop("bronze", (x, y, TOP), 0.131, 0.011, sides=23)
    m.build()


def domain(rng):
    m = Model("The little world | ravines")
    crown = Vector((6.417, 35.117, 38.113))
    mesa(m, crown, (7.171, 5.113, 7.17), rng, floating=True, resolution=41)
    for j in range(9):
        a = j * 2.399963
        size = rng.uniform(0.53, 2.17)
        p = crown + Vector((cos(a) * 8.17, sin(a) * 6.39, rng.uniform(-5.31, 1.31)))
        mesa(m, p, (size, size * 0.71, size * 1.531), rng, floating=True, resolution=19)
    for j in range(4):
        line = []
        for i in range(201):
            t = i / 200
            a = t * tau * 1.17 + j * 1.571
            r = 8.71 + 0.713 * sin(3 * a + j)
            line.append(
                crown
                + Vector(
                    (r * cos(a), r * sin(a), -2.731 + 1.07 * cos(a) + 0.31 * j + 0.63 * sin(a * 2.71 + j))
                )
            )
        strip(m, "waterIntent", line, 0.37, SIDE, turns=0.03)
    for j in range(7):
        line = []
        for i in range(81):
            t = i / 80
            a = -1.317 - 0.071 * j
            r = 2.17 + 3.91 * smooth(0, 0.571, t) + 0.471 * t
            line.append(crown + Vector((r * cos(a), r * sin(a), -0.731 - 7.317 * t * t)))
        strip(m, "milkyWay", line, 0.17, SIDE, turns=0.213)
    m.build()


def composure(t):
    turn = smooth(0.617, 2.31, t)
    stun = moment(t, 2.37, 3.371, 4.97, 6.17)
    fall = moment(t, 5.67, 8.41, 9.071, 11.31)
    flinch = moment(t, 9.41, 10.67, 11.21, 13.531)
    lock = smooth(10.71, 12.17, t)
    quiver = 0.013 * sin(21.71 * t) * flinch + 0.008 * sin(14.73 * t + 1.17) * stun
    chest = (
        0.031 - 0.117 * turn - 0.061 * stun - 0.089 * fall - 0.087 * flinch + quiver + 0.009 * sin(t * 1.97),
        -0.071 * stun + 0.033 * flinch,
        0.191 - 0.127 * turn + 0.173 * fall,
    )
    look = (
        0.037 - 0.387 * turn - 0.073 * stun - 0.227 * fall - 0.14 * flinch - 0.083 * lock + quiver,
        0.073 * stun - 0.033 * flinch,
        0.239 - 0.233 * turn + 0.231 * fall + 0.137 * lock + 0.039 * sin(3.11 * t),
    )
    return chest, look


def fend(side, t):
    flinch = moment(t, 8.47, 10.781, 11.23, 14.731)
    weak = moment(t, 2.11, 3.171, 6.917, 8.73)
    hold = hand_pose(side, 0.231, -0.231, 1.117, (-0.71 * side, -0.531, -0.391))
    guard = hand_pose(side, 0.281, -0.373, 1.23 + 0.07 * side, (-0.317 * side, -0.31, 0.817))
    return blend(blend(lowered(side), hold, weak), guard, flinch)


def witness():
    blinks = eyes((0.71, 2.571, 3.91, 5.13, 7.311, 10.571, 10.937, 12.731, 15.71, 18.17), END)
    phrases = (
        (2.43, 0.213, 0.47),
        (2.97, 0.171, 0.79),
        (3.371, 0.193, 0.63),
        (3.73, 0.151, 0.471),
        (3.991, 0.143, 1.0),
        (4.411, 0.217, 0.611),
        (4.811, 0.177, 0.37),
        (5.127, 0.21, 0.613),
        (5.53, 0.193, 0.731),
        (6.17, 0.437, 0.0),
    )
    eyebrows = (
        (0, 0.1),
        (0.87, 0.217),
        (2.73, 1.0),
        (3.73, 0.87),
        (5.71, -0.27),
        (8.37, 0.91),
        (10.73, 0.931),
        (11.83, -0.21),
        (13.7, 0.21),
        (END, 0.03),
    )
    face = mistress(blinks, END, lambda t: composure(t)[1], words=phrases, brows=eyebrows)
    standing(
        "Yuyao",
        ORIGIN,
        2.757,
        END,
        composure,
        fend,
        "keeperSilk",
        "gold",
        "mender",
        face,
        belt="teal",
        adornments=finery,
    )


def camera():
    y = ((-2.217, 13.173, 24.217), (-3.37, 11.571, 23.813), 19.371)
    above = ((-2.47, 9.937, 23.871), (1.19, 19.117, 28.917), 41.713)
    fall = ((-1.73, 14.17, 24.31), (-1.43, 22.831, 30.717), 61.171)
    held = ((2.471, 18.317, 23.917), CONTACT, 73.71)
    for note, pose in (("awe", y), ("above", above), ("stars", fall), ("cross", held)):
        examine(note, *pose)
    dolly(
        "awe",
        moves(
            (0, (0.413, 14.17, 24.071), (-3.413, 11.317, 23.53), 33.73),
            (1.431, (-1.31, 13.37, 24.317), (-3.371, 11.417, 23.87), 21.731),
            (2.913, *y),
            (3.873, (-1.837, 11.231, 23.971), (-3.313, 11.571, 23.87), 34.13),
            (5.217, *above),
            (6.317, (-2.93, 9.27, 23.611), (5.171, 31.917, 36.37), 51.71),
            (7.571, (-3.013, 8.741, 23.931), (-0.917, 27.17, 40.31), 59.37),
            (9.217, (-1.19, 11.737, 24.83), (-1.13, 26.137, 39.271), 63.317),
            (10.917, (1.17, 14.173, 25.13), CONTACT, 69.71),
            (12.933, (3.973, 16.913, 25.731), CONTACT, 71.37),
            (15.41, (5.617, 20.371, 26.213), CONTACT, 77.71),
            (17.217, (5.171, 22.54, 27.14), CONTACT, 73.11),
            (END, (3.231, 23.91, 27.417), (-1.31, 24.737, 31.71), 69.71),
            turn=True,
        ),
    )


def two_skies(p, rng):
    clip(END, (1.41, 23.1, 34.317), 32.71, still=0)
    forest(p, rng)
    domain(rng)
    witness()
    skyfall(rng)
    camera()
