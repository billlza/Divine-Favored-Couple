"""A fingertip clamp in the local hand scan, shared by both diners."""

import numpy as np
from company import fittings, flex
from cylindrical_grip import carpal
from geometry import Model
from townsfolk.fitting_math import phalanges, smooth


def fingertip(name, side):
    spec = fittings("porter")
    hand, joints = spec["hand"], spec["knuckles"]
    # Rotate about the base of the thumb. The index curls over the
    # strip while the remaining fingers curl inwards below the grip.
    _, weights = phalanges(hand, joints)
    digits, _ = flex(hand, joints, (-0.057, 0.739, 0.91, 1.071, 1.17), 0.73)
    centre = joints[0, 0]
    x, y, _ = (digits - centre).T
    angle = 0.565 * weights[:, 0] * smooth(0.007, 0.049, np.linalg.norm(hand - centre, axis=1))
    digits[:, 0] = centre[0] + x * np.cos(angle) - y * np.sin(angle)
    digits[:, 1] = centre[1] + x * np.sin(angle) + y * np.cos(angle)
    # Fit the cut end inside the moving forearm. The thumb and
    # fingertips lie above the transition to the wrist.
    x, y, z = digits.T
    points = carpal(np.column_stack((y, 0.022 - z, -x)), hand, (0.17, -0.97, -0.16))
    palm = Model(name + " | palm")
    for v in points:
        palm.point((v[0], v[1], side * v[2]))
    for face in spec["fingers"]:
        palm.smooth.append(len(palm.faces))
        palm.face("tanned", *(face if side > 0 else face[::-1]))
    return palm
