"""How the head is carried on the neck.

The head base is modelled tipped back: seen from eye level it shows its nostrils and the underside of
the chin. People hold their heads level, photographs and paintings show them so, and anthropometry
defines its projected dimensions on a level head, so both the review renders and the measurements nod
the head forward by ``LEVEL_PITCH``. The skull turns about the top of the neck and the neck bends with
it; its base stays in place.
"""
import math

import numpy as np

from . import ict
from .ease import smoothstep
from .paths import require

# How far the base's frame is tipped back from a level head: the turn that lays the base's face on the face of the
# body generator's young East Asian head, which is taken to stand level. s15_anchors stores that turn as
# ``face_rotation_female_asian`` (5.88 degrees), and a test holds this constant to it. The similarity of the
# whole-head transfer (7.1 degrees) is not the turn of the face: the identity modes that fit that head turn the
# base's face back by 1.3 degrees, and the similarity makes up for them. The angle depends on the shape of a face as
# well as on how it is held: the upper and lower halves of this face give 2.9 and 6.6 degrees on their own, and the
# generator's other heads, built on the same rest pose, give -2.1 to 5.9. People also hold their heads level to
# within several degrees of one another. So this is a convention for this head base, uncertain by several degrees,
# and not a measurement.
LEVEL_PITCH = math.radians(5.9)
# The skull turns on the spine between the tips of the mastoids: this far below the middle of the ears, in metres at life size.
JOINT_DROP = 0.027
SKIN_STOP = ict.REGIONS["head_neck"][1]


def pitched(points, angle):
    """``points`` turned forward by ``angle`` radians about the left-right axis through the origin: the frame of a nodded head."""
    cosine, sine = math.cos(angle), math.sin(angle)
    points = np.asarray(points, dtype=np.float64)
    y, z = points[..., 1], points[..., 2]
    return np.stack([points[..., 0], y * cosine - z * sine, z * cosine + y * sine], axis=-1)


def pitch_of(rotation):
    """How far ``rotation`` turns forward about the left-right axis, in radians: the angle ``pitched`` turns by."""
    return math.asin(float(rotation[2, 1]))


def carriage(points, neck, ears, scale):
    """The joint the head nods about, and how much of the nod each vertex takes: 1 on the head, 0 at the base of the neck.

    ``neck`` is the neck segment's weight and ``ears`` the ear region's, both per vertex.
    """
    require(neck.shape == (len(points),) and ears.shape == (len(points),), "Neck and ear weights must cover every vertex")
    require(int((ears > 0.5).sum()) >= 2, "The head has no ears to place the joint by")
    joint = points[ears > 0.5].mean(axis=0) - np.array([0.0, 0.0, JOINT_DROP]) * scale
    base = float(points[:SKIN_STOP, 2].min())
    require(joint[2] - base > 0.03 * scale, "The neck is too short to carry the head")
    share = 1.0 - neck * (1.0 - smoothstep(points[:, 2], base, joint[2]))
    return joint, share


def swung(points, joint, angle):
    """``points`` turned forward about the left-right axis through ``joint``, by ``angle`` radians or by one angle per point."""
    points = np.asarray(points, dtype=np.float64)
    cosine, sine = np.cos(angle), np.sin(angle)
    y, z = points[..., 1] - joint[1], points[..., 2] - joint[2]
    return np.stack([points[..., 0], joint[1] + y * cosine - z * sine, joint[2] + y * sine + z * cosine], axis=-1)


def turned(points, centre, axis, angle):
    """``points`` turned about the unit vector ``axis`` through ``centre``, by ``angle`` radians or by one angle per point.

    ``swung`` is the turn about the left-right axis, worked out on its own two coordinates.
    """
    points = np.asarray(points, dtype=np.float64)
    offset = points - centre
    cosine, sine = np.cos(angle)[..., None], np.sin(angle)[..., None]
    along = (offset @ axis)[..., None] * axis
    return centre + along + (offset - along) * cosine + np.cross(axis, offset) * sine


def nod(points, neck, ears, scale, angle):
    """Nod the head forward by ``angle`` radians (backward when negative). Returns the vertices and the joint they turned about."""
    joint, share = carriage(points, neck, ears, scale)
    return swung(points, joint, share * angle), joint
