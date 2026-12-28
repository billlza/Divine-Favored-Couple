"""Three responses to the trial. Ziping gathers his feet before
the third question. Mu studies the unsheathed sword, Chen the spectators.
"""

from functools import partial
from math import cos, sin

from mathutils import Vector

from arm_ik import free_hand
from garment import smooth
from jade_players import moment
from jiange_house import hand_pose, lowered
from palm_fit import blend, glove
from procession import ProcessionPath, procession
from silver_drape import silver_portrait
from standing_cast import close_face, standing
from summer_bank import LEVEL, TOP

END = 20.0
MU = Vector((4.317, 16.771, TOP))
CHEN = Vector((3.397, 10.437, LEVEL))
ARRIVAL = ProcessionPath(6.171, 6.93, 12.317, 174, 12, 11)
SIGNAL = Vector((4.931, 10.947, 2.617))


def remember(t):
    shift = moment(t, 1.137, 2.771, 4.31, 5.71)
    listen = moment(t, 9.31, 11.71, 12.73, 14.71)
    follow = smooth(14.7, 17.13, t)
    look = 0.083 * shift - 0.071 * listen + 0.051 * follow
    air = 0.011 * sin(t * 1.97)
    return (
        (0.031 + air, 0.019, 0.13 * shift - 0.219 * listen),
        (0.037 + look + air, -0.037 * shift, 0.083 + 0.43 * shift - 0.41 * listen - 0.17 * follow),
    )


def consider(t):
    forward = moment(t, 0.71, 2.83, 4.13, 5.73)
    higher = moment(t, 4.41, 6.17, 9.13, 10.73)
    beside = moment(t, 11.24, 13.1, 15.331, 16.71)
    quiet = smooth(16.37, 18.13, t)
    return (
        (0.037 + 0.111 * forward - 0.071 * higher, 0.017 * beside, 0.077 * beside - 0.031 * forward),
        (
            0.017 + 0.21 * forward - 0.131 * higher + 0.071 * quiet + 0.013 * cos(t * 2.137),
            -0.031 * forward,
            0.031 + 0.207 * beside - 0.11 * quiet,
        ),
    )


def rethink(s, t):
    base = lowered(s)
    offer = hand_pose(s, 0.247, -0.373, 1.197, (-0.31 * s, -0.671, 0.337))
    return blend(base, offer, moment(t, 2.17, 3.97, 5.73, 7.117) if s > 0 else 0.0)


def sight(t):
    # The change of breathing and attention signals his relief.
    step = ARRIVAL.swing(t)
    air = 0.011 * sin(2.137 * t)
    recognise = moment(t, 8.317, 12.73, 16.731, 18.31)
    turn = smooth(9.13, 12.71, t)
    ask = moment(t, 14.3, 15.713, 16.217, 16.93)
    sigh = moment(t, 16.471, 17.271, 17.71, 19.61)
    return (
        (
            0.049 * ARRIVAL.effort(t) + 0.053 * sigh + air - 0.033 * ask,
            0.017 * step,
            0.331 * turn - 0.097 * step,
        ),
        (
            0.037 + 0.081 * recognise + 0.113 * sigh - 0.173 * ask + air,
            -0.013 + 0.047 * recognise,
            0.117 + 0.237 * turn + 0.153 * recognise + 0.057 * step + 0.023 * sin(2.317 * t),
        ),
    )


def walking_arms(label, base, torso, times, *, path, coat, trim):
    for s in (-1, 1):
        name = f"{label} | arm {s:+}"
        palm = glove(name, s, role="porter")
        poses = []
        for t in times:
            swing = path.swing(t) * s
            poses.append(
                hand_pose(
                    s,
                    0.351,
                    -0.156 + 0.131 * swing,
                    0.876 + 0.057 * abs(swing),
                    (-0.179 * s, -0.321 + 0.417 * swing, -1),
                )
            )
        free_hand(
            name,
            base,
            s,
            poses,
            coat,
            trim,
            torso,
            role="porter",
            palm=palm,
            layered=True,
            outward=0.846,
            setback=0.094,
            tied=True,
            phase=0.71 * s + 0.113,
        )


def actors(p):
    mu = close_face(
        END,
        (0.31, 2.113, 3.71, 6.131, 8.171, 10.731, 13.731, 15.171, 17.31, 19.171),
        skin=(0.613, 0.37, 0.273),
    )
    standing("Mu Congyu", MU, 0.37, END, consider, rethink, "whiteCloth", "teal", "porter", mu)
    chen = silver_portrait(END, (1.731, 3.171, 4.31, 7.31, 9.213, 12.371, 14.31, 17.113, 19.31), wind=True)
    standing(
        "Chen",
        CHEN,
        2.913,
        END,
        remember,
        lambda s, t: lowered(s),
        "inkSatin",
        "silver",
        "porter",
        chen,
        belt="night",
    )
    reader = close_face(
        END,
        (0.73, 3.317, 5.731, 7.171, 9.731, 11.117, 13.731, 15.137, 16.713, 18.91),
        skin=(0.553, 0.317, 0.217),
    )
    hands = partial(walking_arms, path=ARRIVAL, coat="tideWeave", trim="silver")
    procession(
        "Ziping",
        ARRIVAL,
        p.elevation,
        END,
        sight,
        reader,
        hands,
        role="porter",
        coat="tideWeave",
        edge="silver",
        belt="deepBand",
    )
