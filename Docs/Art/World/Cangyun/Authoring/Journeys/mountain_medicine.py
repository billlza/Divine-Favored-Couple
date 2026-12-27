"""Chapters 301–302. A parting at the valley, a consultation down the road."""

from math import sin

from company import gaze_at
from craft import column, hall, roof, stone_lamp
from forest_landing import pine_stand
from garden import blades, flowers, fringe, tree, valley
from garment import smooth
from geometry import Model, light
from herb_gatherers import LEAD, SECOND, walkers
from herbalists import salute, valley_floor
from inspections import examine
from jiange_house import arm_path, hand_pose, lowered
from kitchen import greens, woven
from mathutils import Vector
from mountains import watershed, wooded_peak
from movement import clip
from peach_storm import petals
from provisions import pouch
from reed_grove import bamboo
from replay_camera import dolly, moves
from standing_cast import close_face, standing
from stonework import boulder
from waterside import beds
from yaochi_brazier import bench, jars

END = 18.5
HOLD = 7.25
FLOOR = 7.239
DOCTOR = Vector((3.819, 21.547, FLOOR - 0.006))
CLIENT = Vector((4.088, 19.453, FLOOR - 0.006))
WORDS = (
    (8.317, 0.267, 0.79),
    (8.641, 0.241, 0.37),
    (9, 0.236, 0),
    (9.381, 0.271, 0.636),
    (9.741, 0.261, 0.948),
    (10.157, 0.213, 0.317),
    (10.417, 0.271, 0.941),
    (10.777, 0.281, 0.167),
    (11.647, 0.233, 0.214),
    (12, 0.249, 1),
    (12.36, 0.214, 0.063),
    (12.674, 0.291, 0.719),
    (13.013, 0.217, 0.896),
    (13.414, 0.291, 0.217),
    (13.827, 0.271, 0.946),
)
ARCH = (
    (0, 0),
    (7.52, 0),
    (8.63, 0.41),
    (9.74, 0.119),
    (10.743, 0.224),
    (11.31, 0.051),
    (12.34, 0.799),
    (13.88, 0.273),
    (14.96, 0.397),
    (16.79, 0.135),
    (END, 0.116),
)


def reassure(t):
    diagnose = 1 - smooth(7.914, 8.961, t)
    count = smooth(11.178, 11.916, t) * (1 - smooth(12.82, 13.674, t))
    bow = smooth(15.116, 15.995, t) * (1 - smooth(16.19, 17.364, t))
    return (
        (
            0.017 + 0.069 * diagnose + 0.096 * bow + 0.012 * sin(2.617 * t),
            -0.019 * count,
            -0.041 + 0.083 * count,
        ),
        (
            0.016
            + 0.127 * diagnose
            + 0.136 * bow
            - 0.041 * count
            + 0.017 * sin(t * 3.273),
            0.071 * count,
            0.036 - 0.127 * diagnose,
        ),
    )


def gestures(s, t):
    observe = hand_pose(s, 0.163, -0.312, 1.117, (-0.397 * s, -0.314, 0.43))
    word = hand_pose(
        s, 0.241, -0.409, 1.182, (-0.18 * s, -0.581, 0.431), (-0.274 * s, 0.25, 0.813)
    )
    if s > 0:
        return arm_path(
            s,
            t,
            [
                (7.971, observe),
                (9.33, word),
                (10.48, word),
                (11.614, observe),
                (14.087, observe),
                (15.664, lowered(s)),
            ],
        )
    return arm_path(
        s, t, [(10.746, lowered(s)), (11.95, word), (13.02, word), (14.72, observe)]
    )


def clinic(m, rng):
    z = FLOOR
    # Open to the west. Leave the entire road side of the bay unposted.
    for x in (2.774, 6.801):
        for y in (17.571, 23.583):
            column(m, x, y, z - 0.046, 3.246, 0.091, "elm")
        m.box("cedar", (x, 20.577, z + 3.091), (0.173, 6.831, 0.183))
    for y in (17.571, 23.583):
        m.box("lacquer", (4.788, y, z + 3.173), (4.713, 0.167, 0.141))
    roof(m, (4.788, 20.577, z + 3.192), 5.361, 7.417, 1.091, frame="elm")
    for y in (19.18, 22.418):
        bench(m, 6.181, y, z, 1.046, 2.671, 0.819, rng)
        for j in range(5):
            jars(
                m,
                6.364,
                y - 1.041 + 0.476 * j,
                z + 0.819,
                rng.uniform(0.107, 0.153),
                j != 3,
            )
        woven(m, (5.958, y + 0.316, z + 0.819), 0.197, 0.12, handle=True)
        greens(m, (5.958, y + 0.316, z + 0.931), rng, 18)
    for j in range(5):
        y = 18.317 + j * 1.177
        woven(m, (6.094, y, z + 0.007), 0.287, 0.409)
        greens(m, (6.094, y, z + 0.368), rng, 18)
    for j in range(9):
        h = z + 1.779 + 0.066 * j
        m.pole("elm", (6.773, 17.573, h), (6.773, 23.581, h), 0.016, sides=6)
    light(
        "Lingxi | linen canopy bounce",
        (2.693, 20.57, z + 2.074),
        1.54,
        color=(1, 0.892, 0.711),
    )


def foothills(p, rng):
    watershed(rng, base=-3.4, radii=(82, 154, 271), heights=(66, 100, 148))
    trail = Model("Lingxi | red earth")
    # The level aprons are the actual contact patches used by the gait solver.
    marks = [DOCTOR, CLIENT]
    for route in (LEAD, SECOND):
        marks += [Vector((route.x, route.first + 0.52 * j, 0)) for j in range(13)]
    valley_floor(trail, p, -51, 47, rng, apron=5.297, marks=marks)
    trail.build()
    m = Model("Lakeside | herb terraces")
    valley(m, p, -67, 71, rng, width=68, rise=11.217, apron=10.296)
    for i, (x, y, z) in enumerate(m.points):
        water = smooth(-6.673, -10.446, x) * (1 - smooth(-20.59, -25.73, x))
        m.points[i] = (x, y, z - 6.17 * water)
    m.panel("pond", (-15.631, -3, 5.82), (16.717, 119, 0.079), spacing=1.237)
    for s in (-1, 1):
        for j in range(8):
            x = s * rng.uniform(35, 49)
            y = -62 + j * 16.721
            h = rng.uniform(13, 30)
            wooded_peak(
                m,
                (x, y, 5.71 + h * 0.837),
                (12.74, 12.991, h),
                h * 0.397,
                rng,
                5,
                resolution=23,
            )
        for j in range(5):
            y = -48 + j * 24.137
            pine_stand(
                m,
                (19.17 * s, y, p.elevation(y) - 2.347),
                rng.uniform(5.441, 8.131),
                rng,
                3,
            )
        for y in (-43, -36, -29, -15.714, -1.419, 9.862, 27.491, 37.971, 43.71):
            x = s * rng.uniform(5.214, 6.394)
            z = p.elevation(y)
            tree(
                m,
                (x, y, z - 0.374),
                rng.uniform(4.36, 6.83),
                rng,
                species="peach" if y < 31 else "pine",
                full=False,
            )
            flowers(m, (x - 0.596 * s, y + 0.671, z - 0.047), rng, heads=6)
    for j in range(62):
        y = rng.uniform(-48, 41)
        x = rng.uniform(-10.383, -8.63)
        h = rng.uniform(0.321, 1.962)
        boulder(
            m,
            rng.choice(("shale", "rock", "moss")),
            (x, y, 5.436),
            (h * 1.341, h * 0.843, h * 0.791),
            rng,
        )
        blades(m, (x + 0.611, y + 0.31, 5.816), h * 0.784, rng)
    beds(m, (-4.713, -23.871, 7.38), rng, rows=3)
    beds(m, (-4.817, 11.917, FLOOR), rng, rows=6)
    for i in range(23):
        y = rng.uniform(-43, 42)
        bamboo(
            m,
            (rng.uniform(7.413, 10.53), y, p.elevation(y) - 0.694),
            rng.uniform(3.713, 10.247),
            rng,
            fine=False,
        )
    for y in (-34, -21, 15, 33):
        hall(m, (14.71, y, p.elevation(y) - 0.724), 8.116, 7.441, 4.737, timber="elm")
    hall(m, (-0.713, 52.42, p.elevation(42) - 0.83), 15.311, 9.551, 5.21, gate=True)
    hall(m, (0.571, -55.72, p.elevation(-45) - 0.87), 13.741, 7.411, 6.141, gate=True)
    for s, y in ((-1, -31), (-1, -16), (1, -10), (-1, 5), (1, 13), (-1, 24), (1, 30)):
        stone_lamp(m, p.edge(y, s) + s * 1.073, y, p.elevation(y) - 0.041, 0.921)
    for a, b in ((-44, -26), (-18, 17), (24, 41)):
        fringe(m, p, a, b, rng, left=0.291, right=1.119, density=7.113, scale=0.611)
    petals(m, ((-8, 8), (-39, 36), (7.551, 15.212)), 617, rng)
    # The food is still visible beside the departure road after the two pass.
    bench(m, 3.591, -26.373, 7.397, 0.971, 1.239, 0.731, rng)
    for j in range(5):
        pouch(
            m,
            (3.391 + (0.213 if j > 2 else 0), -26.341 + 0.249 * (j % 3 - 1), 8.128),
            flavour=j % 4,
            yaw=0.13 - 0.147 * j,
        )
    woven(m, (3.809, -26.031, 8.128), 0.186, 0.191, handle=True)
    greens(m, (3.809, -26.031, 8.312), rng, 17)
    for j in range(32):
        y = rng.uniform(12.219, 26.887)
        x = rng.uniform(7.168, 8.913)
        blades(m, (x, y, FLOOR - 0.23), rng.uniform(0.41, 1.426), rng)
    for j in range(18):
        x = rng.uniform(5.978, 7.53)
        y = rng.uniform(-25.371, -14.941)
        h = rng.uniform(0.331, 1.482)
        boulder(m, "moss", (x, y, 7.143), (h * 1.07, h * 0.76, h * 0.69), rng)
        flowers(m, (x - 0.641, y + 0.811, 7.379), rng, heads=3)
    clinic(m, rng)
    m.build()


def study():
    examine("journey", (2.794, -26.733, 8.796), (3.529, -26.31, 8.164), 37.741)
    examine("venom", (3.34, 20.392, 8.873), (3.829, 21.404, 8.732), 23.131)
    examine("fee", (2.713, 20.594, 8.753), (4.063, 19.913, 8.507), 39.41)
    dolly(
        "journey",
        moves(
            (0, (1.217, -27.661, 9.336), (3.921, -24.86, 8.409), 37.145),
            (1.947, (2.721, -24.878, 9.287), (3.612, -23.837, 8.707), 32.741),
            (3.476, (1.843, -21.847, 8.533), (3.931, -22.064, 8.417), 42.813),
            (5.721, (2.96, -18.034, 9.121), (3.671, -19.819, 8.947), 25.457),
            (HOLD, (1.441, -16.368, 9.363), (4.194, -19.71, 8.447), 31.61),
            turn=True,
        ),
        span=(0, HOLD),
    )
    dolly(
        "fee",
        moves(
            (0, (0.217, 18.394, 9.067), (4.017, 20.613, 8.383), 34.313),
            (HOLD, (0.217, 18.394, 9.067), (4.017, 20.613, 8.383), 34.313),
            (9.714, (2.983, 20.524, 8.89), (3.803, 21.491, 8.764), 25.361),
            (12.117, (3.587, 20.339, 8.751), (3.809, 21.419, 8.741), 21.91),
            (13.893, (1.413, 20.516, 8.544), (3.839, 20.649, 8.49), 36.316),
            (15.337, (2.56, 20.611, 8.811), (4.041, 19.939, 8.418), 36.611),
            (16.916, (3.024, 20.591, 8.709), (4.013, 19.594, 8.661), 31.648),
            (END, (1.013, 20.613, 8.793), (3.841, 20.51, 8.299), 37.671),
            turn=True,
        ),
        span=(HOLD, END),
    )


def roving_healers(p, rng):
    foothills(p, rng)
    clip(END, (3.617, 19.712, 8.515), 59, still=HOLD)
    walkers(p, END)
    portrait = close_face(
        END,
        (1.738, 5.464, 8.121, 11.413, 14.195, 15.71, 18.196),
        skin=(0.739, 0.473, 0.321),
        words=WORDS,
        brows=ARCH,
        open_mouth=True,
    )
    standing(
        "Healer",
        DOCTOR,
        gaze_at(*DOCTOR[:2], CLIENT),
        END,
        reassure,
        gestures,
        "moonFlax",
        "teal",
        "dyer",
        portrait,
    )
    portrait = close_face(
        END,
        (1.071, 4.717, 7.361, 9.71, 11.536, 14.094, 16.813),
        skin=(0.531, 0.311, 0.237),
    )
    salute(
        "Wanderer",
        CLIENT,
        gaze_at(*CLIENT[:2], DOCTOR),
        rng,
        14.116,
        "indigo",
        "linen",
        weapon=False,
        portrait=portrait,
        fitted=True,
    )
    study()
