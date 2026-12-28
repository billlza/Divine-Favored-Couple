"""Su arrives in the thin air, Chen considers a question, Wang makes an offer."""

from math import atan2, pi, sin
from random import Random

from arm_ik import GRIP_WRIST, UP, carried, elbow
from chen_portrait import MOUTH, portrait
from company import gaze_at
from court_dress import lashes
from felines import rigid
from garment import smooth
from jiange_house import Bearing, arm_path, eyes, hand_pose, lowered, master
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from palm_fit import blend, fit, frame, glove, rest_surface, tuck_tail
from porcelain import (
    CHEN,
    END,
    SU,
    SUPPORT,
    TIMES,
    WANG,
    ZERO,
    neck,
    palm_offset,
    reading,
    support,
)
from shaft_hand import shaft_hand
from speaking import act
from standing_cast import HIPS, close_face, standing
from street_actor import HIP, fist, head_and_torso, jacket_arm, trousers

COAT = "litCoat"
TURN = Quaternion(UP, pi)
GAZE = Vector((0.0, -0.011, 1.458))


def encounter():
    yaw = gaze_at(*SU.xy, CHEN)

    def pose(t):
        fall = 1.0 - smooth(0.313, 1.791, t)
        land = smooth(1.464, 1.801, t) - smooth(1.894, 2.411, t)
        inhale = smooth(2.411, 2.997, t) - smooth(3.091, 3.491, t)
        recoil = smooth(3.13, 3.45, t) - smooth(3.571, 4.231, t)
        up = smooth(3.43, 4.571, t)
        listen = smooth(8.97, 12.681, t) - smooth(17.41, 18.731, t)
        chest = (
            0.23 * fall + 0.191 * land - 0.067 * inhale - 0.04 * recoil + 0.047 * listen + 0.017 * sin(2.13 * t),
            0.033 * land + 0.113 * fall,
            -0.253 * listen + 0.027 * up,
        )
        face = (
            0.24 * fall + 0.217 * (1.0 - up) - 0.161 * inhale - 0.13 * recoil + 0.133 * listen - 0.087 * up,
            0.123 * recoil + 0.031 * inhale,
            0.197 * (1.0 - up) - 0.219 * recoil - 0.113 * listen,
        )
        return Bearing((0.71 * fall, -0.29 * fall, 2.46 * fall), yaw + 0.337 * fall, chest, face)

    def arm(s, t, _palm):
        glide = hand_pose(s, 0.617, -0.187, 1.133, (0.811 * s, 0.119, -0.37))
        brake = hand_pose(s, 0.521, -0.341, 1.147, (0.53 * s, -0.411, -0.67))
        settle = hand_pose(s, 0.41, -0.161, 0.921, (0.137 * s, -0.517, -1.0))
        resting = hand_pose(s, 0.401, -0.207, 0.89, (0.073 * s, -0.331, -0.947))
        folded = hand_pose(s, 0.397, -0.293, 1.097, (0.31 * s, -0.317, -0.67))
        return arm_path(
            s,
            t,
            [
                (0.0, glide),
                (1.443, glide),
                (1.873, brake),
                (2.71, settle),
                (3.1, resting),
                (3.71, folded if s < 0 else settle),
                (4.71, resting),
                (10.917, resting),
                (13.27, folded if s > 0 else settle),
                (17.613, settle),
                (END, resting),
            ],
        )

    master(SU, END, pose, arm, blinks=(1.817, 3.373, 4.867, 7.61, 10.21, 13.37, 16.97, 18.71), close=True)


def concern(t):
    into = smooth(0.271, 1.417, t) - smooth(6.791, 8.581, t)
    offer = smooth(8.719, 10.747, t) - smooth(11.771, 12.91, t)
    release = smooth(12.771, 13.541, t) - smooth(14.441, 15.417, t)
    returned = smooth(15.271, 16.791, t) - smooth(18.771, 19.81, t)
    close = smooth(18.173, 19.87, t)
    bend = 0.03 + 0.13 * offer + 0.057 * returned + 0.017 * sin(2.81 * t)
    return (
        (bend, 0.041 * offer - 0.023 * returned, 0.33 * into - 0.057 * offer),
        (
            0.077 + 0.586 * offer + 0.437 * returned + 0.143 * release + 0.361 * close - 0.417 * into,
            0.137 * release - 0.071 * close,
            0.713 * into - 0.367 * offer - 0.231 * release - 0.281 * returned,
        ),
    )


def cradled(t, seat):
    """Keep the palm horizontal but allow it to roll around the bottle
    so the wrist follows the elbow as the arm folds back inwards."""
    inverse = Euler(concern(t)[0]).to_quaternion().inverted()
    axis = support(t)
    reach = HIPS + inverse @ (axis - WANG - HIPS)
    wrist = reach
    shoulder = Vector((-0.179, 0.0, 1.325))
    pole = Vector((-1.281, 0.17, -1.24))
    for _ in range(6):
        bend = elbow(shoulder, wrist, pole)
        line = inverse.inverted() @ (reach - bend)
        yaw = atan2(line.y, line.x) - atan2(seat.y, seat.x)
        turn = inverse @ Quaternion(UP, yaw)
        wrist = reach - turn @ seat
    return wrist, turn @ SUPPORT


def giver():
    # palm_offset measures the already upturned palm in world axes.
    seat = palm_offset()

    def arm(s, t):
        if s > 0:
            open_hand = hand_pose(s, 0.283, -0.371, 1.103, (-0.113, -0.637, 0.29), (-0.79, 0.013, 0.611))
            step = hand_pose(s, 0.364, -0.271, 1.013, (0.113, -0.437, -0.63))
            return arm_path(
                s,
                t,
                [
                    (0.0, lowered(s)),
                    (8.131, lowered(s)),
                    (9.41, step),
                    (10.737, open_hand),
                    (11.37, open_hand),
                    (12.13, step),
                    (14.743, step),
                    (16.917, open_hand),
                    (18.17, open_hand),
                    (19.61, step),
                ],
            )
        return cradled(t, seat)

    face = close_face(
        END, (0.71, 2.33, 5.71, 8.271, 11.83, 13.71, 14.173, 16.473, 18.121), skin=(0.497, 0.29, 0.181)
    )
    standing("Wang", WANG, 0.0, END, concern, arm, "teal", "gold", "porter", face, support=-1)


def response(t):
    up = smooth(0.0, 1.5, t) - smooth(2.137, 4.217, t)
    greet = smooth(0.17, 1.141, t) - smooth(4.97, 6.979, t)
    think = smooth(5.397, 6.837, t) - smooth(7.817, 9.117, t)
    lift = smooth(9.473, 10.673, t) - smooth(11.771, 12.831, t)
    inspect = smooth(11.941, 12.841, t) - smooth(13.591, 14.591, t)
    return_ = smooth(15.187, 16.573, t) - smooth(17.637, 18.751, t)
    refusal = smooth(14.371, 14.731, t) - smooth(14.73, 15.291, t)
    nod = smooth(17.731, 18.297, t) - smooth(18.317, 18.831, t)
    body = Euler(
        (
            0.017 * sin(2.137 * t) + 0.121 * lift + 0.127 * return_ + 0.047 * think,
            -0.079 * think,
            -0.453 * greet + 0.087 * inspect - 0.083 * think,
        )
    )
    face = Euler(
        (
            -0.47 * up + 0.167 * think + 0.339 * lift + 0.397 * inspect + 0.383 * return_ + 0.131 * nod - 0.031,
            -0.097 * think - 0.113 * inspect,
            -0.83 * greet - 0.387 * think + 0.371 * lift + 0.11 * inspect + 0.277 * return_ + 0.14 * refusal,
        )
    )
    return body, face


def touch(hand, face, t):
    low = lowered(-1)
    near = hand_pose(-1, 0.241, -0.317, 1.133, (0.271, -0.57, 0.41))
    midway = hand_pose(-1, 0.171, -0.291, 1.321, (0.531, 0.233, 0.813), (0.017, 0.94, -0.171))
    if t < 6.0 or t > 8.717:
        return arm_path(
            -1,
            t,
            [(0.0, low), (5.171, low), (5.6, near), (6.0, midway), (8.717, midway), (9.131, near), (9.71, low)],
        )
    rub = sin(4.13 * (t - 6.917))
    direction = frame((0.681, 0.127, 0.817), (0.137, 0.941, -0.279))
    point, align = fit(hand, direction, -0.0073 + 0.0093 * rub, 1.464 + 0.00179 * rub, face, clearance=0.00107)
    q = response(t)[1].to_quaternion()
    held = (GAZE + q @ (point - GAZE), q @ align)
    return blend(midway, held, smooth(6.0, 6.697, t) - smooth(8.073, 8.717, t))


def visitor():
    expressions = (
        (14.583, 0.213, 0.79),
        (14.831, 0.17, 0.213),
        (15.041, 0.187, 1.0),
        (15.257, 0.131, 0.57),
        (15.57, 0.187, 0.471),
        (15.79, 0.173, 0.86),
        (16.037, 0.17, 0.287),
        (16.321, 0.181, 0.91),
        (16.531, 0.159, 0.37),
        (18.0, 0.711, 0.0),
    )
    arches = (
        (0.0, 0.31),
        (1.0, 0.77),
        (4.131, 0.33),
        (6.73, 0.061),
        (8.81, 0.271),
        (10.617, 0.73),
        (12.937, 0.931),
        (14.17, 0.217),
        (15.417, 0.49),
        (16.731, 0.271),
        (18.177, 0.719),
        (END, 0.311),
    )
    faces = []

    def likeness(name, origin, gaze):
        head = portrait(name, origin, 1.568)
        visage = act(head, gaze, END, name, expressions, arches, smile=True, astonished=True, mouth=MOUTH)
        head.attach(gaze, eyes((1.817, 4.313, 5.731, 7.17, 9.21, 11.33, 13.37, 14.671, 17.27, 18.913), END))
        lashes(head)
        faces.append(rest_surface(visage, Vector()))

    station = joint("Chen | station", CHEN, [(t, ZERO, (0, 0, pi)) for t in (0.0, END)])
    posture = []
    hips = []
    eyes_at = []
    right = []
    for t in TIMES:
        chest, look = response(t)
        pos = Vector((0.0, 0.0, 0.039))
        posture.append((pos, chest))
        hips.append((pos, Quaternion(UP, 0.117 * chest.z)))
        eyes_at.append(look)
        q = chest.to_quaternion().inverted()
        p = HIP + q @ (TURN.inverted() @ (neck(t) - CHEN) - pos - HIP)
        right.append((p, q @ TURN.inverted() @ reading(t) @ TURN))
    waist = head_and_torso(
        "Chen", CHEN, posture, eyes_at, Random("Chen"), "porter", COAT, "vinyl", portrait_fit=likeness
    )
    bind(waist, station)
    for s in (-1, 1):
        trousers(
            f"Chen | leg {s}", CHEN, s, hips, [Vector()] * len(TIMES), station=station, laced=True, fabric=COAT
        )
    hand = glove("Chen | thought", -1, role="porter", gesture="rest")
    tuck_tail(hand, Vector())
    left = [touch(hand, faces[0], t) for t in TIMES]
    hinge = carried("Chen | thinking", CHEN, left, parent=waist)
    offset, q = left[0]
    hand.points = [tuple(offset + q @ Vector(p)) for p in hand.points]
    rigid(hand, CHEN, 0, 1, hinge)
    jacket_arm("Chen | left", CHEN, -1, [p for p, _ in left], waist, COAT, ribbed=True)
    grip = shaft_hand("Chen | neck grip", 1, GRIP_WRIST)
    tuck_tail(grip, GRIP_WRIST)
    fist("Chen | right", CHEN, 1, right, "porter", waist, COAT, None, ribbed=True, palm=grip)
