"""Three days before the two realms open. The sect assembles outside the hall."""

from math import sin, cos
from random import Random
from company import attendant, gaze_at
from movement import clip, joint
from crowd import standing
from inspections import examine
from sword_court import court
from geometry import Model
from mathutils import Vector
from garment import smooth
from jiange_house import ORIGIN, Bearing, master, hand_pose, lowered, arm_path, elder

FLOOR = 4.35
TOP = FLOOR + 0.816
SU = Vector((0, 25.361, TOP))
END = 12.25
STILL = 5.25
WORDS = (
    (0.57, 0.24, 0.38),
    (0.867, 0.16, 0.73),
    (1.083, 0.21, 1),
    (1.397, 0.13, 0.31),
    (1.59, 0.21, 0.71),
    (2.13, 0.18, 0.46),
    (2.343, 0.16, 0.84),
    (2.619, 0.27, 0.3),
    (3.114, 0.261, 0.817),
    (3.385, 0.197, 0.523),
    (3.652, 0.32, 0.11),
    (4.217, 0.34, 0),
    (4.731, 0.231, 0.21),
    (5.79, 0.203, 0.337),
    (6.041, 0.193, 0.591),
    (6.287, 0.21, 0.937),
    (6.617, 0.167, 0.51),
    (6.863, 0.247, 0.81),
    (7.214, 0.161, 0.52),
    (7.437, 0.21, 0.941),
    (7.697, 0.241, 0.23),
    (8.413, 0.181, 0.551),
    (8.672, 0.241, 0.17),
    (9.087, 0.24, 0.61),
    (9.43, 0.207, 0.931),
    (9.789, 0.221, 0.513),
    (10.136, 0.297, 0.116),
    (10.736, 0.317, 0.0),
)
BROWS = (
    (0, 0),
    (0.633, 0.261),
    (1.733, -0.29),
    (2.683, -0.17),
    (3.421, 0.29),
    (4.387, 0),
    (5.817, -0.34),
    (6.421, 0.114),
    (7.89, -0.583),
    (8.691, -0.436),
    (9.237, 0.136),
    (10.561, -0.657),
    (11.33, -0.26),
    (END, -0.19),
)


def address(t):
    glance = -0.39 * smooth(0.137, 1.76, t) + 0.818 * smooth(2.891, 5.613, t) - 0.467 * smooth(6.417, 8.793, t)
    lean = smooth(6.741, 8.797, t) * (1 - smooth(9.031, 10.97, t))
    beat = sin(t * 4.827) * sin(1.417 * t)
    nod = smooth(9.41, 9.79, t) * (1 - smooth(9.87, 10.331, t))
    return Bearing(
        chest=(0.017 + 0.031 * lean + 0.009 * beat, -0.011 * sin(t * 1.731), 0.316 * glance),
        head=(0.061 + 0.066 * lean + 0.116 * nod + 0.019 * beat, 0.011 * sin(t * 1.21), glance),
    )


def gesture(s, t, palm):
    def hand(x, y, z, u, v):
        return hand_pose(s, x, y, z, (s * u, -1, v))

    if s == -1:
        return arm_path(
            s,
            t,
            [
                (0.577, hand(0.391, -0.241, 0.981, 0.103, -1.417)),
                (1.31, hand(0.253, -0.278, 1.143, -0.427, -0.113)),
                (2.331, hand(0.331, -0.416, 1.313, 0.131, 0.113)),
                (3.231, hand(0.343, -0.371, 1.283, 0.177, 0.143)),
                (4.733, hand(0.211, -0.342, 1.151, -0.63, 0.04)),
                (6.861, hand(0.201, -0.351, 1.164, -0.617, 0.117)),
                (8.297, hand(0.367, -0.431, 1.271, 0.367, 0.217)),
                (9.733, hand(0.297, -0.369, 1.218, -0.117, -0.141)),
                (11.971, lowered(s)),
            ],
        )
    return arm_path(
        s,
        t,
        [
            (3.917, hand(0.401, -0.262, 0.911, 0.141, -1.27)),
            (5.291, hand(0.302, -0.341, 1.093, -0.271, 0.084)),
            (6.446, hand(0.249, -0.391, 1.361, -0.226, 1.447)),
            (7.699, hand(0.312, -0.484, 1.314, -0.061, 0.493)),
            (8.617, hand(0.307, -0.476, 1.298, 0.039, 0.167)),
            (9.137, hand(0.283, -0.461, 1.293, 0.039, 0.144)),
            (9.767, hand(0.211, -0.346, 1.233, -0.473, -0.037)),
            (10.85, hand(0.209, -0.338, 1.23, -0.49, 0.027)),
            (END, hand(0.309, -0.21, 1.0, -0.17, -0.91)),
        ],
    )


def counsel(rng):
    master(SU, END, address, gesture, blinks=[1.84, 4.176, 6.59, 10.954], words=WORDS, brows=BROWS)
    for j in range(4):
        x = (j - 1.5) * 1.721
        x += 0.614 if x > 0 else -0.614
        delay = 0.104 * j
        turn = [
            (0, (0.013, 0, 0)),
            (3.109 + delay, (0.017, 0, -0.05 * x)),
            (6.897 + delay, (0.029, 0, -0.039 * x)),
            (9.128 + delay, (0.023, 0, -0.023 * x)),
            (9.723 + delay, (0.113, 0, -0.019 * x)),
            (11.73 + delay, (0.037, 0, 0)),
        ]
        elder(j, (x, 26.19 + 0.021 * x * x, TOP), -0.023 * x, rng, turn=turn)


def pupils(rng):
    """The file nearest the visitor wears complete fittings. Farther
    disciples keep scaled swords, their own bodies and real silhouettes.
    """
    site = Model("Sword hall | attending disciples")
    for side in (-1, 1):
        for row in range(11):
            y = -14.637 + row * 2.931
            for j in range(10):
                x = side * (3.276 + j * 0.941 + 0.173 * sin(3.19 * row))
                d = y + rng.uniform(-0.237, 0.237)
                angle = gaze_at(x, d, SU)
                if j == 0 and row % 2 == 0:
                    listener(side, row, x, d, angle, rng)
                    continue
                standing(
                    site,
                    (x, d, FLOOR - 0.007),
                    angle + rng.uniform(-0.19, 0.19),
                    rng,
                    coat=rng.choice(("iceSilk", "riverFlax", "moonFlax", "iceSilk")),
                    trim="deepBand",
                    hats=False,
                    sword=True,
                    middle=j < 3,
                )
        for row in range(5):
            x = side * (13.161 + row * 0.841)
            for j in range(6):
                d = 18.431 + j * 0.741
                if (row == 0 and j >= 3) or (j in (4, 5) and row in (3, 4)):
                    continue
                standing(
                    site,
                    (x, d, FLOOR + 0.001),
                    gaze_at(x, d, SU),
                    rng,
                    coat="riverFlax",
                    trim="deepBand",
                    hats=False,
                    sword=True,
                )
    site.build()


def listener(side, row, x, d, angle, rng):
    label = f"Disciple {side:+} {row:02}"
    group = Vector((x, d, FLOOR))
    t = 10.526 - row * 0.047 + rng.uniform(-0.046, 0.093)
    turn = -0.076 * side + 0.021 * sin(row * 1.371)
    chest = joint(
        label + " | answer",
        group + Vector((0, 0, 0.981)),
        [
            (sec, ORIGIN, (pitch * cos(angle), pitch * sin(angle), yaw))
            for sec, pitch, yaw in (
                (0, 0.053, 0),
                (5.63, 0.014, 0.027 * side),
                (t - 0.47, 0.021, 0.006),
                (t, 0.111, 0),
                (t + 0.447, 0.313, 0),
                (t + 0.659, 0.309, 0),
                (END, 0.071, 0.011),
            )
        ],
    )
    neck = joint(
        label + " | listen",
        group + Vector((0, 0, 1.441)),
        [
            (sec, ORIGIN, (pitch * cos(angle), pitch * sin(angle), yaw))
            for sec, pitch, yaw in (
                (0, 0.037, turn),
                (2.167 + 0.036 * row, -0.061, -0.137 * side),
                (4.993, 0.017, 0.04 * side),
                (7.911, -0.057, 0),
                (t, 0.067, 0),
                (t + 0.48, 0.161, 0),
                (END, 0.027, 0),
            )
        ],
        parent=chest,
    )
    pieces = attendant(
        label,
        group,
        angle,
        rng,
        height=1.69,
        role="porter" if (row // 2 + side) % 3 else "dyer",
        neck=neck,
        waist=chest,
        coat="iceSilk" if row % 4 else "riverFlax",
        trim="deepBand",
        belt="deepBand",
        weapon=True,
        together=True,
    )
    if row == 0:
        return
    lower = next(v for v in pieces if v.name.endswith(" | hem and shoes"))
    lower["sole_marks"] = [c for s in (-1, 1) for c in (0.107 * s, -0.052 + 0.046 * s, 0.006, 0.133 * s)]


def sect_sendoff(p, rng):
    clip(END, (0, 11.117, FLOOR + 1.611), 36.17, still=STILL)
    court(p, rng, FLOOR, TOP)
    pupils(Random("Jiange.departing"))
    counsel(Random("Jiange.elders"))
    examine("cloud", (0.167, -28.319, 4.794), (0.15, -22.973, 5.239), 39.377)
    examine("pupils", (0.761, -9.631, FLOOR + 1.738), (-4.316, -3.971, FLOOR + 1.326), 42.413)
    examine("words", (-0.451, 23.354, TOP + 1.437), (0.014, 25.319, TOP + 1.321), 27.941)
