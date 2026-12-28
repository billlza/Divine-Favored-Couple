"""The public house is open to the street. The men by the table
trade reports while an empty ceramic wine cup rides the guest's palm.
"""

from math import cos, sin, tau

from mathutils import Euler, Vector

from company import gaze_at
from geometry import Model
from jade_players import moment
from jiange_house import hand_pose, lowered
from palm_fit import blend, frame, on_palm
from standing_cast import close_face, standing

END = 20
STREET = 10
Z = 4.37
GUEST = Vector((4.311, -16.413, Z - 0.0037))
SLEEPER = Vector((4.047, -18.917, Z - 0.0037))
TABLE = (4.231, -17.631, Z)
UP = Vector((0, 0, 1))


def cup(m, p):
    m.lathe(
        "pearlGlaze",
        p,
        [
            (0.021, 0),
            (0.021, 0.003),
            (0.0207, 0.0041),
            (0.031, 0.013),
            (0.034, 0.029),
            (0.037, 0.042),
            (0.0373, 0.046),
            (0.0347, 0.046),
            (0.034, 0.043),
            (0.031, 0.033),
            (0.027, 0.017),
            (0.018, 0.009),
        ],
        sides=44,
    )
    for h, r in ((0.003, 0.021), (0.024, 0.03317), (0.039, 0.0365), (0.043, 0.037)):
        m.hoop("gold" if h > 0.041 else "jade", p + UP * h, r, 0.00073, sides=41)
    for j in range(13):
        a = tau * j / 13
        line = []
        for k in range(11):
            f = k / 10
            u = a + 0.137 * sin(tau * f)
            r = 0.0337 + 0.00271 * f
            line.append(p + Vector((cos(u) * r, sin(u) * r, 0.026 + 0.011 * f)))
        m.cable("celadon", line, 0.00071, end_radius=0.00027, sides=6)


def carry(s, palm):
    if s != 1:
        return None
    m = Model("Guest | glazed cup")
    cup(m, Vector())
    return on_palm(palm, m)


def speak(t):
    address = moment(t, 0.217, 1.17, 2.011, 2.97)
    debt = moment(t, 2.317, 3.817, 4.017, 5.37)
    hear = moment(t, 5.31, 6.371, 7.437, 8.317)
    return (0.037 + 0.081 * address - 0.043 * debt + 0.011 * sin(1.91 * t), 0.071 * debt, 0.073 * hear), (
        -0.11 * address - 0.091 * debt + 0.13 * hear + 0.017 * sin(t * 2.73),
        0.037 * address - 0.071 * hear,
        0.121 * address - 0.113 * debt + 0.017 * cos(1.71 * t),
    )


def guest_hand(s, t):
    say = moment(t, 0.717, 2.113, 3.317, 4.971)
    if s == 1:
        lift = moment(t, 3.717, 5.11, 6.93, 8.531)
        pose = Vector(
            (0.231 - 0.047 * lift, -0.317 - 0.071 * lift, 1.071 + 0.273 * lift + 0.009 * sin(t * 2.117))
        )
        cancel = Euler(speak(t)[0]).to_quaternion().inverted()
        return pose, cancel @ frame((-0.391, -0.871, 0), UP)
    gesture = hand_pose(s, 0.201 + 0.091 * say, -0.41, 1.217, (0.11, -0.811, 0.133), (0.31, -0.17, 0.73))
    return blend(lowered(s), gesture, say)


def late(t):
    ask = moment(t, 4.83, 6.531, 7.913, 9.671)
    dip = moment(t, 5.613, 6.117, 6.33, 6.871)
    surprise = moment(t, 1.917, 3.817, 4.17, 5.13)
    return (
        0.09 + 0.07 * ask - 0.09 * surprise + 0.117 * dip + 0.017 * sin(2.93 * t),
        0.037 * ask,
        -0.117 * ask,
    ), (
        -0.091 - 0.117 * surprise - 0.13 * ask - 0.077 * dip + 0.017 * cos(1.13 * t),
        0.047 * surprise - 0.117 * ask,
        0.13 * ask + 0.037 * sin(t * 1.07),
    )


def late_hand(s, t):
    u = moment(t, 4.91, 6.443, 7.37, 9.217)
    return blend(
        lowered(s),
        hand_pose(s, 0.237, -0.37, 1.23 if s < 0 else 1.13, (-s * 0.13, -0.81, 0.17), (-s, 0.17, 0.91)),
        u,
    )


def debate():
    words = (
        (0.63, 0.151, 0.37),
        (0.91, 0.191, 0.771),
        (1.31, 0.137, 0.51),
        (1.67, 0.117, 0.31),
        (2, 0.177, 1),
        (2.33, 0.191, 0.57),
        (2.711, 0.197, 0.331),
        (3.113, 0.197, 0.731),
        (3.37, 0.13, 0.71),
        (3.71, 0.171, 0.931),
        (4, 0.21, 0),
        (4.37, 0.147, 0.51),
        (4.671, 0.173, 0.331),
    )
    brows = (
        (0, 0.131),
        (0.617, 0.831),
        (1.37, 0.171),
        (2, 0.91),
        (3.17, 0.471),
        (4, -0.317),
        (5.17, 0.131),
        (6.91, 0.47),
        (9.53, 0.13),
        (END, 0),
    )
    face = close_face(
        END,
        (0.713, 2.417, 4.937, 7.17, 9.713, 11.73, 13.17, 16.47, 19.37),
        skin=(0.517, 0.317, 0.197),
        words=words,
        brows=brows,
        open_mouth=True,
    )
    standing(
        "Guest",
        GUEST,
        gaze_at(*GUEST.xy, SLEEPER),
        END,
        speak,
        guest_hand,
        "fadedIndigo",
        "sandFlax",
        "porter",
        face,
        prop=carry,
    )
    extra = (
        (5.817, 0.217, 0.391),
        (6.171, 0.131, 0.71),
        (6.411, 0.133, 0.47),
        (6.73, 0.131, 0.611),
        (7, 0.217, 1),
        (7.371, 0.141, 0.37),
        (7.677, 0.137, 0.717),
        (8, 0.211, 0),
        (8.317, 0.173, 0.47),
        (8.611, 0.179, 0.31),
    )
    interest = (
        (0, 0.137),
        (2.37, 0.61),
        (4.37, 0.813),
        (6.31, 0.93),
        (7.71, 0.37),
        (8.71, -0.117),
        (9.711, 0.131),
        (END, 0.033),
    )
    face = close_face(
        END,
        (1.011, 2.131, 3.37, 5.017, 7.917, 9.17, 12.411, 15.61, 17.31),
        skin=(0.651, 0.391, 0.281),
        words=extra,
        brows=interest,
        open_mouth=True,
    )
    standing(
        "Sleeper",
        SLEEPER,
        gaze_at(*SLEEPER.xy, GUEST),
        END,
        late,
        late_hand,
        "sandFlax",
        "deepBand",
        "porter",
        face,
    )
