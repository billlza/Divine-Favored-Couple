"""Only the root itself rises with the leaves. The pottery stays put."""

from math import sin

from arm_ik import GRIP_WRIST, carried
from chen_portrait import portrait
from court_dress import lashes
from felines import rigid
from garment import smooth
from jiange_house import eyes, hand_pose
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from orchid import (
    ANGLE,
    DATES,
    END,
    LAND,
    NURSERY,
    START,
    UP,
    ZERO,
    bench,
    bundle,
    lift,
)
from palm_fit import sample
from shaft_hand import shaft_hand
from street_actor import gesture, head_and_torso, jacket_arm, trousers


def likeness(name, base, neck):
    head = portrait(name, base, 1.568)
    head.attach(neck, eyes((0.237, 2.853, 4.261, 6.681, 8.671), END))
    lashes(head)


def grasp(t):
    """Clear the narrow tips vertically. The wrist only travels
    sideways with the bundle, never through it."""
    release = smooth(LAND, 7.241, t)
    retreat = smooth(7.227, 8.397, t)
    high = 1 - smooth(0.47, 1.786, t)
    hold = lift(t) + UP * (0.209 * high + 0.236 * release)
    pivot = hold.lerp(Vector((-0.349, -0.167, hold.z)), retreat)
    pivot.z += (0.991 - hold.z) * smooth(7.763, 8.611, t)
    angle = -0.514 - 0.201 * retreat
    return pivot, Quaternion(UP, angle)


def actor(rng):
    parent = joint("Nursery | mark", NURSERY, [(t, ZERO, (0, 0, ANGLE)) for t in (0, END)])
    bench(parent)
    bundle(parent, rng)
    hips, soles, posture, looks = [], [], [], []
    for t in DATES:
        shift = smooth(3.719, 5.847, t)
        up = smooth(START, 3.167, t) * (1 - smooth(4.519, 6.037, t))
        end = smooth(7.617, 8.947, t)
        # Plant and fist share a rigid orientation between the two
        # supports. The head follows the plant, leaving the hip still.
        hips.append((Vector(), Quaternion()))
        soles.append(Vector())
        posture.append((Vector(), Euler(ZERO)))
        looks.append(
            (
                0.393 - 0.299 * up - 0.274 * end,
                0.069 * up,
                -0.21 - 0.637 * shift + 0.561 * end + 0.017 * sin(3.21 * t),
            )
        )
    shirt = "nightWool"
    waist = head_and_torso(
        "Chen | herb bed", NURSERY, posture, looks, rng, "porter", shirt, "vinyl", portrait_fit=likeness
    )
    bind(waist, parent)
    for s in (-1, 1):
        trousers(f"Chen | nursery leg {s}", NURSERY, s, hips, soles, station=parent, laced=True)
    pose = [grasp(t) for t in DATES]
    hand = shaft_hand("Chen | grip on the leaves", -1, GRIP_WRIST)
    palm = carried("Chen | lift orchid", NURSERY, pose, parent=waist)
    p, q = pose[0]
    hand.points = [tuple(p + q @ Vector(x)) for x in hand.points]
    rigid(hand, NURSERY, 0, 1, palm)
    jacket_arm("Chen | pulling arm", NURSERY, -1, [p + q @ GRIP_WRIST for p, q in pose], waist, shirt, ribbed=True)
    left = hand_pose(1, 0.351, -0.157, 0.862, (0.23, -0.29, -0.87))
    back = hand_pose(1, 0.413, -0.253, 1.249, (0.41, -0.67, 0.441))
    reach = hand_pose(1, 0.237, -0.378, 1.094, (-0.614, -0.431, -0.61))
    keys = [(0, left), (1.431, reach), (2.633, reach), (3.034, back), (5.217, reach), (7.38, left), (END, left)]
    gesture("Chen | free arm", NURSERY, 1, [sample(keys, t) for t in DATES], "porter", waist, shirt, ribbed=True)
