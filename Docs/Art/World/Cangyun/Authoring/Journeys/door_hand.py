"""One palm on the sliding door, in the vertical pull's local frame.

The fingers unroll about a cylinder. Preserving the arc length as the
curvature falls gives two intermediate joint-local surfaces, with the same
webs, index order and sleeve attachment. The thumb turns about its own base.
"""

import numpy as np
from mathutils import Quaternion, Vector
from townsfolk.fitting_math import smooth as ramp

from arm_ik import GRIP_WRIST, elbow
from company import fittings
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
PULL_AXIS = (0.728, -0.631025, -0.268)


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


def fingers(points, source, weights, release):
    """Morph about the handle axis. All lengths are Blender metres."""
    _, depth, station = source.T
    thumb = weights[:, 0]
    mobile = (1 - thumb) * ramp(0.058, 0.107, station)
    pose = points.copy()
    x, y, _ = pose.T
    # The widest quad forms a chord at the first index knuckle. Give
    # the web extra room there, then taper the support into the palm.
    web = np.exp(-(((station - 0.086) / 0.012) ** 2)) * weights[:, 1]
    radius = np.hypot(x, y)
    if np.min(radius) < 0.01:
        raise ValueError("The shaft passes through the hand")
    margin = RADIUS + 0.00047 + 0.00135 * web - radius
    support = 0.5 * (margin + np.hypot(margin, 0.00055))
    pose[:, :2] *= 1 + (support / radius)[:, None]

    # Unwrap the distal phalanges beyond pi. The centre of curvature
    # moves as the fingers open so their arc length stays constant.
    angle = np.arctan2(-y, -x)
    angle = np.where((station > 0.122) & (angle < 0), angle + 2 * np.pi, angle)
    curvature = 1 - 0.61 * release
    lean = 0.024 * (1 / curvature - 1)
    radius = np.hypot(x, y) + lean
    path = np.column_stack((lean - radius * np.cos(angle * curvature), -radius * np.sin(angle * curvature)))
    pose[:, :2] += (path - pose[:, :2]) * mobile[:, None]
    turn = 0.55 * release * thumb * ramp(0.034, 0.063, station + 0.35 * depth)
    u, v = x + 0.039, y - 0.019
    pose[:, 0] = np.cos(turn) * u - np.sin(turn) * v - 0.039
    pose[:, 1] = np.sin(turn) * u + np.cos(turn) * v + 0.019
    return pose - np.asarray(GRIP_WRIST)


def carpal(points, source, axis):
    """Return the fitted palm in metres, with a rounded base inside the wrist.

    Each column follows a station in the hand fitting. The centres and
    eccentricity account for the thenar pad on the thumb side. Circumferential
    motion follows the three wrist poses while the finger joints stay put.
    """
    across, depth, station = source.T
    sections = (0, 0.015, 0.023, 0.043, 0.066)
    thumb = np.interp(station, sections, (1.0, 1.7, 3.8, 7.2, 8.7)) * 0.001
    palm = np.interp(station, sections, (1.3, 2.2, 3.6, 9.5, 11.71)) * 0.001
    ratio = np.interp(station, sections, (1.33, 1.371, 1.461, 1.71, 1.823))
    x, z = (depth - palm) * ratio, thumb - across
    radius = np.hypot(x, z)
    if np.min(radius) < 1.0e-6:
        raise ValueError("Missing carpal cross-section")
    # The crease meets the end of the gently rounded forearm below its
    # widest point. Compress only the unused tail, inside the skin.
    extent = 0.023625 + 0.000565 * ramp(0.011, 0.037, station) - 0.0131 * ramp(0.004807, -0.033, station)
    along = 0.013196 + 0.908 * (station - 0.022)
    inside = np.minimum(0, along + 0.003)
    along += inside / (1 - inside / 0.016) - inside
    rotation = Vector((0, -1, 0)).rotation_difference(Vector(axis).normalized())
    arch = np.column_stack((x * extent / radius, -along, z * extent / radius))
    heel = arch @ np.asarray(rotation.to_matrix()).T
    mix = 1 - ramp(0.012808, 0.0556, station)
    return points + (heel - points) * mix[:, None]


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
            swung = fingers(points, spec["hand"], weights, release) @ rotation.T
            return carpal(swung, spec["hand"], axis)

        self.palm.points = list(map(tuple, pose(0.88, OPEN_TURN, OPEN_AXIS)))
        self.targets = (pose(0.41, CUP_TURN, CUP_AXIS), pose(0.0, 0.0, PULL_AXIS))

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
