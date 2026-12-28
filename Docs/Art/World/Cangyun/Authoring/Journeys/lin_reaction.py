"""The misunderstanding is carried by glances and a finger, not the caption."""

from math import pi, sin
from random import Random

from array_mark import CHEN, END, LIN, TIME
from garment import smooth
from jiange_house import arm_path, hand_pose, lowered
from lin_portrait import SCALE, lin_face
from mathutils import Euler, Quaternion, Vector
from mountain_walk import stroll
from movement import bind, joint
from street_actor import gesture, head_and_torso, trousers


def leave():
    def glance(t):
        interest = smooth(0.137, 0.873, t) * (1.0 - smooth(3.837, 4.97, t))
        down = smooth(0.991, 1.7, t) * (1.0 - smooth(2.574, 3.393, t))
        noticed = smooth(2.748, 3.331, t) * (1.0 - smooth(4.181, 4.93, t))
        q = Euler((0.023 * sin(2.41 * t) - 0.091 * down, 0.031 * noticed, -0.537 * interest))
        return q, (
            0.037 + 0.317 * down,
            -0.091 * interest,
            -0.391 - 0.563 * interest + 0.32 * smooth(3.913, 5.613, t),
        )

    stroll(
        CHEN, TIME, (5.038, 11.763), 9.181, 19, glance, blinks=(0.477, 2.841, 4.371, 7.414, 10.856, 13.471, 18.117)
    )


def which_one(s, t):
    if s > 0:
        return lowered(s)
    half = hand_pose(s, 0.236, -0.261, 1.107, (0.31, -0.371, 0.681))
    me = hand_pose(s, 0.141, -0.258, 1.234, (0.487, 0.917, 0.251), (0.291, -0.173, 0.887))
    open_hand = hand_pose(s, 0.217, -0.319, 1.273, (0.327, 0.631, 0.571), (0.517, -0.174, 0.431))
    return arm_path(
        s,
        t,
        [
            (3.191, lowered(s)),
            (3.73, half),
            (4.149, me),
            (4.843, me),
            (5.713, open_hand),
            (6.39, half),
            (7.13, lowered(s)),
        ],
    )


def lin():
    origin = LIN + Vector((0, 0, -0.003 * SCALE + 0.00031))
    station = joint("Lin | firm feet", origin, [(t, (0, 0, 0), (0, 0, pi)) for t in (0, END)])
    station.scale = (SCALE,) * 3
    body, looks = [], []
    for t in TIME:
        surprise = smooth(3.21, 4.157, t) * (1.0 - smooth(5.631, 6.7, t))
        glance = smooth(4.183, 4.761, t) - smooth(4.949, 5.407, t)
        other = smooth(5.441, 6.123, t) - smooth(6.257, 7.43, t)
        turn = smooth(6.421, 8.229, t)
        threat = smooth(13.911, 14.713, t)
        catch = smooth(15.791, 16.71, t) - 0.73 * smooth(17.17, 18.857, t)
        chest = 0.117 - 0.256 * glance + 0.119 * other - 0.547 * turn + 0.691 * threat - 0.291 * catch
        body.append(
            (Vector(), Euler((0.019 * sin(t * 2.41) - 0.093 * surprise + 0.057 * threat, 0.014 * glance, chest)))
        )
        looks.append(
            (
                -0.061
                - 0.047 * surprise
                + 0.361 * (smooth(3.651, 4.031, t) - smooth(4.071, 4.418, t))
                + 0.037 * sin(2.817 * t),
                -0.071 * surprise + 0.049 * threat,
                0.197 - 0.517 * glance + 0.193 * other - 0.936 * turn + 0.993 * threat - 0.617 * catch,
            )
        )

    def face(name, mark, neck):
        lin_face(name, mark, neck, END, (0.317, 2.113, 3.723, 5.271, 8.113, 11.943, 14.917, 18.171))

    waist = head_and_torso(
        "Lin", origin, body, looks, Random("Lin"), "dyer", "agencyBlue", "fibre", portrait_fit=face
    )
    bind(waist, station)
    for s in (-1, 1):
        hips = [(Vector(), Quaternion())] * len(TIME)
        positions = [Vector()] * len(TIME)
        trousers(f"Lin | leg {s}", origin, s, hips, positions, laced=True, station=station)
        gesture(
            f"Lin | arm {s:+}",
            origin,
            s,
            [which_one(s, t) for t in TIME],
            "dyer",
            waist,
            "agencyBlue",
            ribbed=True,
            pose="indicate" if s < 0 else "rest",
        )
