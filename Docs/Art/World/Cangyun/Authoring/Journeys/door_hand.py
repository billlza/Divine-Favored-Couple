"""One palm on the sliding door, in the vertical pull's local frame.

The fingers unroll about a cylinder. Preserving the arc length as the
curvature falls gives two intermediate joint-local surfaces, with the same
webs, index order and sleeve attachment. The thumb turns about its own base.
"""

import numpy as np
from mathutils import Quaternion, Vector

from arm_ik import GRIP_WRIST, elbow
from company import fittings
from cylindrical_grip import BRACED_AXIS, carpal, fingers
from garment import smooth
from palm_fit import frame, tuck_tail
from quiet_room import RADIUS
from shaft_hand import finger_weights, shaft_hand

OPEN_TURN = 0.57
CUP_TURN = 0.17
CATCH = 323
LET_GO = 382
REACH_POLE = 1.137
# Axes of the fitted carpal tunnel in the three local wrist poses.
OPEN_AXIS = (0.877, -0.341507, -0.338)
CUP_AXIS = (0.854, -0.476008, -0.21)


def squeeze(tick):
    """First present an open hook, then close the fingers before the stride."""
    cup = smooth(301, 312, tick) - smooth(391, 402, tick)
    hold = smooth(CATCH - 11, CATCH, tick) - smooth(LET_GO, 391, tick)
    return cup - hold, hold


def bend_wrist(controls):
    """Take the common turn out of the three local hand sculpts. The
    forearm owns that rotation and all three poses keep the same pivot.
    """
    result = []
    for tick, (point, rotation) in enumerate(controls):
        cup, hold = squeeze(tick)
        roll = (1 - cup - hold) * OPEN_TURN + cup * CUP_TURN
        q = rotation @ Quaternion((0, 0, 1), -roll)
        # On the lift and the follow-through let the open hand trail the
        # forearm. Once presented to the handle the pull owns the wrist.
        lift = smooth(280, 287, tick) * (1 - smooth(290, 294, tick))
        drop = smooth(402, 410, tick) * (1 - smooth(417, 425, tick))
        follow = lift + drop
        if follow:
            pivot = elbow(Vector((0.179, 0, 1.325)), point, Vector((REACH_POLE, 0.17, -1.24)))
            turn = (q @ Vector(OPEN_AXIS)).rotation_difference(point - pivot)
            q = Quaternion().slerp(turn, follow) @ q
        result.append((point, q))
    return result


def offset(tick):
    """The last few millimetres of approach follow the closing pads."""
    cup, hold = squeeze(tick)
    free = 1 - cup - hold
    rotation = frame((1, 0, 0), (0, -1, 0))
    away = Vector((0.054, -0.021, 0)) * free + Vector((0.003, 0, 0)) * cup
    return rotation @ (GRIP_WRIST - away), rotation


class DoorHand:
    """The rest pose stays in the shared mesh. Only the two flexed poses move."""

    def __init__(self, tag):
        spec = fittings("porter")
        self.palm = shaft_hand(tag + " | palm", 1, GRIP_WRIST)
        tuck_tail(self.palm, GRIP_WRIST)
        weights = finger_weights(spec["hand"], spec["knuckles"], spec["fingers"])
        points = np.asarray(self.palm.points)

        def pose(release, roll, axis):
            rotation = np.asarray(Quaternion((0, 0, 1), roll).to_matrix())
            swung = fingers(points, spec["hand"], weights, release, RADIUS) @ rotation.T
            return carpal(swung, spec["hand"], axis)

        self.palm.points = list(map(tuple, pose(0.88, OPEN_TURN, OPEN_AXIS)))
        self.targets = (pose(0.41, CUP_TURN, CUP_AXIS), pose(0.0, 0.0, BRACED_AXIS))

    def bind(self, mesh, initial, times):
        position, rotation = initial
        mesh.shape_key_add(name="Basis", from_mix=False)
        for i, (key, points) in enumerate(zip(("Curl", "Clench"), self.targets, strict=True)):
            shape = mesh.shape_key_add(name=key, from_mix=False)
            for vertex, p in zip(shape.data, points, strict=True):
                vertex.co = position + rotation @ Vector(p)
            for tick in range(len(times)):
                shape.value = squeeze(tick)[i]
                shape.keyframe_insert("value", frame=tick + 1)
