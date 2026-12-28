"""After a quarter of an hour Lin Hao gives the signal on the rim.
The five approaches are legible together from the upper traverse.
"""

from math import pi, sin

from array_mark import END, LIN, TIME, Z
from company import attendant, gaze_at
from garment import smooth
from jiange_house import arm_path, hand_pose, lowered
from mathutils import Vector
from movement import joint
from standing_cast import close_face, standing

HAO = Vector((8.717, 5.917, Z + 1.231))
RIM = (
    Vector((15.171, -3.471, Z + 0.691)),
    Vector((-5.417, 1.817, Z + 1.479)),
    Vector((-5.714, -10.31, Z + 0.841)),
    Vector((8.73, -13.717, Z + 1.117)),
)
ZERO = (0.0, 0.0, 0.0)


def command(t):
    watch = smooth(12.541, 13.611, t)
    push = smooth(14.139, 14.543, t) * (1.0 - smooth(14.576, 15.893, t))
    face = smooth(15.27, 17.41, t) * (1.0 - smooth(17.61, 19.47, t))
    return (
        (0.015 * sin(t * 2.73) + 0.123 * push, 0.067 * watch, -0.131 * push),
        (0.031 + 0.127 * watch - 0.139 * push, -0.031 * watch, 0.137 - 0.197 * watch + 0.417 * face),
    )


def signal(s, t):
    if s == 1:
        return lowered(s)
    lift = hand_pose(s, 0.319, -0.243, 1.427, (0.121, -0.17, 0.943))
    call = hand_pose(s, 0.237, -0.286, 1.541, (0.19, -0.331, 0.931), (0.049, -0.914, -0.011))
    move = hand_pose(s, 0.171, -0.486, 1.413, (0.29, -0.77, -0.431))
    point = hand_pose(s, 0.217, -0.409, 1.179, (0.11, -0.57, -0.713))
    return arm_path(
        s,
        t,
        [
            (12.98, lowered(s)),
            (13.566, lift),
            (13.97, call),
            (14.151, call),
            (14.483, move),
            (15.037, point),
            (15.73, point),
            (17.171, lowered(s)),
        ],
    )


def five(rng):
    guard = close_face(END, (1.93, 4.21, 10.17, 12.617, 15.19, 19.771), skin=(0.47, 0.279, 0.174))
    standing(
        "Lin Hao",
        HAO - Vector((0, 0, 0.0057)),
        gaze_at(*HAO.xy, LIN),
        END,
        command,
        signal,
        "fadedIndigo",
        "gold",
        "porter",
        guard,
        belt="ink",
        support=-1,
    )
    for i, mark in enumerate(RIM):
        label = f"Approach {i}"
        away = (mark - LIN).xy.normalized().to_3d()
        toward = gaze_at(*mark.xy, LIN)
        origin = mark - Vector((0, 0, 0.00571))
        reach = 1.517 + 0.177 * i
        first = 14.563 + 0.143 * i
        moves = []
        turns = []
        for t in TIME:
            jump = smooth(first, first + 0.83, t)
            foot = Vector((0, 0, 0.493 * sin(pi * jump)))
            offset = reach * (1.0 - jump) * away + foot
            moves.append((t, offset, (0, 0, toward)))
            dip = smooth(first + 0.41, first + 0.83, t) * (1.0 - smooth(first + 0.83, first + 1.36, t))
            hold = smooth(first + 1.143, first + 2.114, t)
            turns.append(
                (
                    t,
                    ZERO,
                    (0.02 * sin(2.1 * t + i) + 0.253 * dip + 0.059 * hold, 0.051 * dip, 0.087 * sin(i + 2.41 * t)),
                )
            )
        stride = joint(label + " | landing", origin, moves)
        torso = joint(label + " | leaning", origin + Vector((0, 0, 0.983)), turns, parent=stride)
        attendant(
            label,
            origin,
            0,
            rng,
            role="porter",
            coat=("seaThread", "deepBand", "plum", "nightWool")[i],
            trim="linen",
            height=1.69,
            waist=torso,
            hem=stride,
            feet={s: stride for s in (-1, 1)},
            belt="deepBand",
            together=False,
        )
