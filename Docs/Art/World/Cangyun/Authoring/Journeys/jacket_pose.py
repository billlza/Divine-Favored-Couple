"""Standing actors in the modern districts. The shoe hinges and jacket
follow the hips independently; custom gestures receive the same cuff.
"""

from random import Random

from arm_ik import UP, carried
from felines import rigid
from mathutils import Quaternion, Vector
from movement import bind, joint
from palm_fit import tuck_tail
from street_actor import head_and_torso, jacket_arm, trousers

ZERO = (0.0, 0.0, 0.0)
SHIFT = Vector((0.0, 0.0, 0.039))
NECK = Vector((0.0, -0.011, 1.458))


def standing_jacket(name, base, turn, times, pose, face, *, fabric, trim="vinyl", hood=True, trouser="vinyl"):
    body, gaze = zip(*(pose(t) for t in times), strict=True)
    station = joint(name + " | pivot", base, [(t, ZERO, (0, 0, turn)) for t in (0.0, times[-1])])
    waist = head_and_torso(
        name,
        base,
        [(SHIFT, b) for b in body],
        gaze,
        Random(name),
        "porter",
        fabric,
        trim,
        portrait_fit=face,
        hood=hood,
    )
    bind(waist, station)
    hips = [(SHIFT, Quaternion(UP, 0.117 * v.z)) for v in body]
    for s in (-1, 1):
        trousers(
            f"{name} | leg {s}",
            base,
            s,
            hips,
            [Vector()] * len(times),
            laced=True,
            station=station,
            fabric=trouser,
        )
    return waist


def cuff(label, base, side, waist, palm, poses, material, *, poles=None):
    tuck_tail(palm, Vector())
    hinge = carried(label + " | wrist", base, poses, parent=waist)
    start, rotation = poses[0]
    palm.points = [tuple(start + rotation @ Vector(v)) for v in palm.points]
    rigid(palm, base, 0, 1, hinge)
    jacket_arm(label, base, side, [p for p, _ in poses], waist, material, ribbed=True, poles=poles)
