"""Ziping steps aside with the jade already resting in his palm. The two
soles settle before he rubs one forefoot forward and back against the stone.
"""

from math import cos, sin, tau

from mathutils import Euler, Vector

from arm_ik import free_hand
from garment import smooth
from geometry import Model
from inspections import examine
from jade_players import moment
from jiange_house import hand_pose
from movement import clip
from paired_slips import stone
from palm_fit import glove, on_palm
from procession import ProcessionPath, procession
from replay_camera import dolly, moves
from returning_flame import valley
from shenjiang import AT, END, STILL, swordsman
from standing_cast import close_face

X, Y = 5.617, 10.417
PLATFORM = Vector((X, Y, AT.z))
WARD = 1.571
TIP = "Ziping | receiver"


def rub(t):
    start = moment(t, 9.73, 10.137, 11.117, 11.613)
    second = moment(t, 11.491, 12.17, 13.871, 14.531)
    return start * sin((t - 9.73) * 4.41) + second * sin((t - 11.31) * 5.971 + 0.37)


def settle(t, hip, soles):
    shift = moment(t, 9.17, 9.71, 14.13, 14.97)
    r = rub(t)
    # Hold the weight on the left. Turn the right about the ball, only
    # sliding it longitudinally at the contact plane, never lifting it.
    pose, angles = hip
    body = (Vector(pose) + Vector((-0.017 * shift, 0.009 * r, -0.003 * shift)), angles)
    feet = dict(soles)
    pos, angle = feet[1]
    if max(map(abs, angle)) > 1.0e-5:
        raise ValueError("The forefoot pivot needs a level stone facing down the causeway")
    yaw = Euler((0, 0, 0.17 * r))
    contact = Vector((0.107, -0.107, 0.0))
    slide = Vector((0.019 * r, -0.057 * r, 0.0))
    feet[1] = (Vector(pos) + contact - yaw.to_matrix() @ contact + slide, yaw)
    return body, feet


ASIDE = ProcessionPath(X, 15.517, Y, 37, 12, 10, settle=settle)
WORDS = (
    (9.93, 0.19, 0.67),
    (10.17, 0.17, 0.83),
    (10.36, 0.16, 0.21),
    (10.61, 0.21, 1.0),
    (11.31, 0.19, 0.47),
    (11.53, 0.17, 0.67),
    (11.71, 0.183, 0.317),
    (11.917, 0.17, 0.73),
    (12.13, 0.17, 0.57),
    (12.41, 0.21, 0.97),
    (13.11, 0.211, 0.17),
    (13.317, 0.17, 0.69),
    (13.531, 0.2, 0.47),
    (13.71, 0.171, 0.671),
    (13.917, 0.19, 0.313),
    (14.13, 0.171, 0.717),
    (14.371, 0.213, 0.0),
)


def bearer(t):
    walk = ASIDE.swing(t)
    listen = moment(t, 7.37, 8.93, 14.113, 15.731)
    worried = moment(t, 13.471, 14.731, 15.71, 16.31)
    urgent = smooth(16.41, 17.317, t)
    glance = moment(t, 17.17, 18.417, 19.07, 20.31)
    inhale = 0.0091 * sin(2.171 * t)
    return (
        (
            0.031 + 0.051 * ASIDE.effort(t) + 0.031 * listen + inhale - 0.11 * urgent,
            0.019 * walk + 0.013 * rub(t),
            -0.076 * walk + 0.213 * glance,
        ),
        (
            0.173 + 0.237 * listen + 0.021 * worried - 0.271 * urgent + inhale,
            0.019 * sin(3.117 * t) - 0.073 * listen,
            -0.117 - 0.21 * listen + 0.17 * urgent + 0.731 * glance + 0.051 * walk,
        ),
    )


def message(palm):
    m = Model(TIP)
    stone(m, "whiteJade")
    m.hoop("gold", (0, 0.069, 0.0177), 0.0181, 0.00171, sides=39)
    for j in range(5):
        a = tau * j / 5
        m.cushion(
            "jade",
            (0.0093 * cos(a), 0.069 + 0.0093 * sin(a), 0.0179),
            (0.0051, 0.0051, 0.0027),
            loops=5,
            sides=7,
        )
    m.points = [(0.59 * y, -0.717 * x, 0.783 * z) for x, y, z in m.points]
    return on_palm(palm, m, along=0.089, offset=0.0)


def take(t):
    pick = smooth(0.17, 1.331, t)
    read = moment(t, 7.23, 8.713, 16.41, 18.713)
    lift = moment(t, 9.13, 10.13, 14.41, 15.317)
    swing = ASIDE.swing(t)
    # The hand stays under the jade, fingers pointing away and slightly up.
    return hand_pose(
        -1,
        0.273 - 0.051 * pick - 0.037 * read,
        -0.313 - 0.071 * pick + 0.017 * swing - 0.023 * read,
        1.017 + 0.113 * pick + 0.117 * read + 0.057 * lift + 0.017 * abs(swing),
        (0.313, -0.937, 0.071 + 0.257 * read),
        (-0.071, 0.31, 1.0),
    )


def hands(label, base, torso, times):
    for s in (-1, 1):
        name = f"{label} | arm {s:+}"
        hand = glove(name, s, role="porter")
        item = message(hand) if s < 0 else None
        poses = []
        for t in times:
            if s < 0:
                poses.append(take(t))
            else:
                swing = ASIDE.swing(t)
                form = moment(t, 6.53, 7.73, 8.13, 9.31)
                poses.append(
                    hand_pose(
                        s,
                        0.351 + 0.073 * form,
                        -0.156 + 0.131 * swing - 0.237 * form,
                        0.876 + 0.057 * abs(swing) + 0.331 * form,
                        (0.13, -0.317 + 0.417 * swing - 0.591 * form, -1.0 + 1.47 * form),
                    )
                )
        free_hand(
            name,
            base,
            s,
            poses,
            "tideWeave",
            "silver",
            torso,
            role="porter",
            palm=hand,
            held=item,
            tied=True,
            layered=True,
            outward=1.117,
            setback=0.093,
            phase=1.317 + s,
        )


def actors(p):
    swordsman(origin=Vector((3.591, 16.937, AT.z)), yaw=0.731, stroke=lambda t: STILL)
    face = close_face(
        END,
        (0.13, 1.53, 3.71, 5.917, 7.913, 9.317, 11.917, 14.37, 15.71, 16.917, 18.131, 19.37),
        skin=(0.553, 0.317, 0.217),
        words=WORDS,
        brows=(
            (0, 0),
            (7.31, 0),
            (9.37, -0.73),
            (11.37, -0.57),
            (13.93, -0.77),
            (15.91, -0.19),
            (17.13, 0.83),
            (18.17, 0.37),
            (20, 0.31),
        ),
    )
    procession(
        "Ziping",
        ASIDE,
        p.elevation,
        END,
        bearer,
        face,
        hands,
        role="porter",
        coat="tideWeave",
        edge="silver",
        belt="deepBand",
    )


def field():
    m = Model("Ziping | boundary")
    last = None
    for i in range(49):
        f = i / 48
        pitch = -0.713 + 2.277 * f
        row = []
        for j in range(113):
            a = tau * j / 112
            r = WARD * cos(pitch)
            row.append(
                m.mapped(PLATFORM + Vector((r * cos(a), r * sin(a), 0.791 + 1.33 * sin(pitch))), j / 112, f)
            )
        if last:
            m.band("silentGlass", last, row, smooth=True)
        last = row
    m.build()


def views():
    opening = ((2.371, 11.73, 13.731), (5.01, 15.731, 13.371), 29.71)
    moving = ((3.037, 11.173, 13.117), (5.617, 13.471, 13.217), 29.31)
    ward = ((3.117, 8.471, 13.17), (5.617, 10.417, 13.171), 47.13)
    jade = ((5.131, 9.391, 13.713), (5.47, 9.931, 13.47), 21.73)
    question = ((5.413, 9.173, 13.47), (5.573, 10.317, 13.631), 17.131)
    toe = ((6.117, 9.731, 12.253), (5.737, 10.413, 12.223), 21.31)
    sound = ((4.931, 9.571, 13.71), (5.447, 9.961, 13.427), 15.137)
    sudden = ((5.317, 9.53, 13.731), (5.61, 10.317, 13.713), 17.117)
    for name, item in (
        ("aside", opening),
        ("step", moving),
        ("seal", ward),
        ("slip", jade),
        ("ask", question),
        ("sole", toe),
        ("call", sound),
        ("return", sudden),
    ):
        examine(name, *item)
    dolly(
        "aside",
        moves(
            (0.0, *opening),
            (1.67, (4.171, 12.931, 13.531), (5.47, 15.131, 13.371), 23.17),
            (3.531, *moving),
            (5.17, (3.917, 8.713, 12.93), (5.617, 11.87, 13.073), 29.713),
            (6.93, (4.071, 7.91, 13.131), (5.613, 10.43, 13.17), 37.71),
            (8.13, *ward),
            (9.97, *jade),
            (10.93, *question),
            (11.71, (5.837, 9.231, 13.47), (5.617, 10.317, 13.67), 19.71),
            (12.87, *toe),
            (13.97, (6.071, 9.917, 12.217), (5.717, 10.373, 12.21), 23.31),
            (15.13, *sound),
            (15.71, (4.971, 9.531, 13.67), (5.447, 9.962, 13.429), 15.137),
            (16.53, *sudden),
            (17.531, (5.97, 9.531, 13.713), (5.637, 10.371, 13.69), 17.17),
            (18.731, (6.717, 8.317, 13.617), (5.617, 10.713, 13.471), 29.97),
            (20.0, (7.73, 6.931, 13.571), (4.79, 13.13, 13.43), 27.31),
            turn=True,
        ),
    )


def muted_jade(p, rng):
    clip(END, PLATFORM + Vector((0, 1.93, 1.13)), 7.713, still=8.831)
    valley(p)
    actors(p)
    field()
    views()
