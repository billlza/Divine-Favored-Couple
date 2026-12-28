"""Closed fingers with their axes in the travelling hand's bind space."""

from math import radians

from hand_pivots import NAMES, fitted
from mathutils import Quaternion, Vector

# Bend axes and rotation arcs (base, middle, tip). The outside fingers
# converge on the palm on either side of the longer middle finger.
CURL = (
    ((0.1448, 0.240, -1.0), (48.591, 63.0, 54.0)),
    ((-0.02601, 0.11679, -1.0), (56.093, 41.683, 51.41)),
    ((-0.10348, -0.06783, -1.0), (48.032, 48.493, 48.433)),
    ((-0.03403, 0.05176, -1.0), (44.064, 62.393, 31.218)),
)

# Axis-angle vectors in degrees. Opposition turns the thumb over the
# two leading fingers after the pads have passed the inside of the palm.
THUMB = ((-1.59071, 22.32677, -2.88039), (6.76317, -1.16161, 29.84235), (-16.20102, -11.1751, 19.57115))


class Fist:
    def __init__(self, resources):
        self.centres = {name: Vector(p) for name, p in fitted(resources).items()}

    def offsets(self, amount):
        if not 0.0 <= amount <= 1.0:
            raise ValueError("Invalid grip")
        result = {}
        for j, name in enumerate(NAMES):
            if j < 3:
                v = Vector(THUMB[j])
                v.z -= 4.0 * (1.0 - amount) * (4.3 if j == 0 else 3.7)
                q = Quaternion(v, radians(v.length) * amount)
            else:
                axis, angles = CURL[j // 3 - 1]
                q = Quaternion(axis, radians(angles[j % 3]) * amount)
            p = self.centres[name]
            # In the coordinate system of the undistorted hand.
            result[name] = (q, p - q @ p)
        return result
