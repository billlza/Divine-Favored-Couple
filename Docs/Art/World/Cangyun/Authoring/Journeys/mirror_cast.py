"""Three independent hand solvers share the same pendant and mirror axes.
A hand first passes over the free end of the cord, then closes the gap.
"""

from math import atan2, pi, sin

from mathutils import Euler, Quaternion, Vector

from arm_ik import GRIP_WRIST, UP, carried, elbow
from chen_portrait import MOUTH, portrait
from court_dress import lashes
from felines import rigid
from garment import smooth
from jade_search import (
    CHEN,
    CONTACT,
    END,
    EXCHANGE,
    GRIP,
    LACE,
    LEVEL,
    RECEIVE,
    THREAD,
    UNHOOK,
    YUN,
    jewel,
    reflect,
)
from jiange_house import eyes, hand_pose, lowered
from office_cast import stand
from palm_fit import blend, glove, tuck_tail
from shaft_hand import shaft_hand
from speaking import act
from standing_cast import HIPS, close_face, standing
from street_actor import HIP, arm_pole, jacket_arm


def worried(t):
    extend = smooth(3.031, 5.771, t) - smooth(17.377, 19.311, t)
    lean = smooth(8.431, 11.461, t) - smooth(13.23, 15.117, t)
    shock = smooth(11.37, 12.173, t) - smooth(12.51, 13.841, t)
    stare = smooth(12.117, 12.771, t) - smooth(14.123, 16.371, t)
    return (
        0.027 + 0.109 * extend + 0.097 * lean - 0.211 * shock + 0.013 * sin(2.471 * t),
        0.033 * shock,
        -0.043 * extend,
    ), (
        0.137 + 0.19 * extend - 0.117 * lean + 0.073 * sin(2.13 * t) - 0.21 * stare,
        0.117 * shock - 0.087 * stare,
        -0.241 + 0.31 * lean + 0.117 * stare + 0.047 * sin(3.73 * t),
    )


def alert(t):
    left = smooth(0.17, 0.91, t) - smooth(1.371, 2.171, t)
    right = smooth(1.39, 2.37, t) - smooth(2.731, 3.733, t)
    take = smooth(4.017, 6.037, t) - smooth(6.77, 8.63, t)
    examine = smooth(7.43, 9.831, t) - smooth(13.717, 14.413, t)
    return_ = smooth(14.71, 16.113, t) - smooth(17.47, 19.711, t)
    tilt = smooth(11.317, 11.93, t) - smooth(12.637, 13.41, t)
    speak = smooth(16.47, 17.471, t) - smooth(18.13, 19.327, t)
    return (
        0.017 * sin(1.73 * t) + 0.127 * take + 0.087 * examine + 0.137 * return_,
        0.031 * left - 0.021 * right,
        0.147 * left - 0.153 * right + 0.031 * examine,
    ), (
        0.033 + 0.36 * (take + return_) + 0.193 * examine - 0.31 * speak + 0.071 * tilt,
        0.097 * tilt - 0.071 * left + 0.047 * right,
        0.91 * left - 0.99 * right + 0.259 * (take + return_) - 0.357 * examine - 0.19 * speak,
    )


def seat(point, origin, hips, turn, pose, s, shoulder, pole):
    back = Euler(pose).to_quaternion().inverted() @ Quaternion(UP, -turn)
    p = hips + back @ (point - origin - hips)
    offset = Vector((s * shoulder, 0, 1.325 if shoulder < 0.19 else 1.335))
    relative = back.inverted() @ (offset - p)
    rest = atan2(GRIP_WRIST.y, GRIP_WRIST.x)
    # Start the fit at the shoulder-facing side of the grip. The end of
    # the prop can be farther away than the maximum arm extension.
    for _ in range(6):
        q = back @ Quaternion(UP, atan2(relative.y, relative.x) - rest)
        wrist = p + q @ GRIP_WRIST
        relative = back.inverted() @ (elbow(offset, wrist, pole) - p)
    return wrist, q


def grip_mesh(label, s):
    palm = shaft_hand(label + " | palm", s, GRIP_WRIST)
    tuck_tail(palm, GRIP_WRIST)
    palm.points = [tuple(Vector(v) - GRIP_WRIST) for v in palm.points]
    return palm


def offer(s, t):
    if s > 0:
        pose = hand_pose(s, 0.217, -0.341, 1.113, (-0.33, -0.71, 0.61))
        d = smooth(10.37, 12.177, t) - smooth(13.371, 16.21, t)
        return blend(lowered(s), pose, d)
    lift = smooth(CONTACT, 7.31, t) - smooth(15.83, RECEIVE, t)
    draw = smooth(7.31, 8.617, t) - smooth(14.717, 15.83, t)
    base = (jewel(t) if t < CONTACT or t > RECEIVE else EXCHANGE) - UP * LACE
    base += UP * 0.177 * lift + Vector((-0.031, 0.19, -0.29)) * draw
    return seat(base, YUN, HIPS, 0, worried(t)[0], s, 0.179, Vector((-1.281, 0.17, -1.24)))


def hands(label, s, role):
    return grip_mesh(label, s) if s == -1 else glove(label, s, role=role)


def visitor(t, s):
    if s < 0:
        return reflect(t) - UP * 0.213
    if CONTACT <= t <= RECEIVE:
        release = smooth(THREAD, 11.41, t) - smooth(13.11, UNHOOK, t)
        slide = smooth(11.41, 11.987, t) - smooth(12.541, 13.11, t)
        return jewel(t) - UP * (GRIP + 0.16 * release) + Vector((-0.177, -0.041, 0)) * slide
    poised = EXCHANGE - UP * (GRIP + 0.147)
    wait = Vector((4.071, 3.947, LEVEL + 0.919))
    approach = smooth(3.37, 5.417, t) - smooth(17.873, 19.37, t)
    pickup = smooth(5.417, CONTACT, t) - smooth(RECEIVE, 17.873, t)
    return wait.lerp(poised, approach) + UP * (0.147 * pickup)


def hold(label, base, waist, times, s):
    pole = arm_pole(s)
    keys = [seat(visitor(t, s), base, HIP, pi, alert(t)[0], s, 0.197, pole) for t in times]
    hand = grip_mesh(label, s)
    anchor, turn = keys[0]
    hand.points = [tuple(anchor + turn @ Vector(v)) for v in hand.points]
    rigid(hand, base, 0, 1, carried(label + " | wrist", base, keys, parent=waist))
    jacket_arm(label, base, s, [p for p, _ in keys], waist, "litCoat", ribbed=True)


def explain(name, base, neck):
    head = portrait(name, base, 1.568)
    phrases = (
        (16.217, 0.233, 0.69),
        (16.637, 0.237, 0.39),
        (17.0, 0.217, 1),
        (17.31, 0.217, 0.433),
        (17.77, 0.13, 0.77),
        (18.017, 0.19, 0.531),
        (18.417, 0.231, 0.891),
        (18.739, 0.169, 0.39),
        (19.0, 0.219, 0),
    )
    brows = (
        (0, 0.17),
        (0.927, 0.977),
        (2.343, 0.471),
        (4.617, 0.123),
        (8.31, 0.37),
        (11.717, 0.13),
        (13.313, -0.23),
        (16.137, 0.21),
        (17.571, 0.871),
        (18.517, 0.317),
        (END, 0.113),
    )
    act(head, neck, END, name, phrases, brows, smile=True, astonished=True, mouth=MOUTH)
    head.attach(neck, eyes((0.477, 2.17, 4.371, 6.417, 8.137, 10.347, 12.941, 16.17, 17.131, 19.391), END))
    lashes(head)


def cast():
    face = close_face(
        END,
        (0.817, 2.37, 4.637, 6.137, 8.31, 10.91, 11.937, 12.531, 14.37, 16.17, 18.317),
        skin=(0.53, 0.317, 0.237),
        formal=True,
    )
    standing("Baiyu", YUN, 0.0, END, worried, offer, "peacockCloth", "silver", "dyer", face, hand_fit=hands)
    stand(
        "Chen",
        CHEN,
        pi,
        END,
        role="porter",
        coat="litCoat",
        pose=alert,
        hood=True,
        portrait=explain,
        animate=hold,
    )
