"""Grip fitting shared by a stationary sword and a sliding door.

One local frame along the cylinder, with a common raised web at the
index knuckle. The wrist angle and the amount of curl vary by shot.
"""

import numpy as np
from mathutils import Vector
from townsfolk.fitting_math import smooth as ramp

from arm_ik import GRIP_WRIST

BRACED_AXIS = (0.728, -0.631025, -0.268)


def fingers(points, source, weights, release, grip_radius):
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
    margin = grip_radius + 0.00047 + 0.00135 * web - radius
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
