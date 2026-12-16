"""An easy rest pose for the travelling hands, applied before fitting the game's inverse bind.

Finger rotations in the existing locomotion clips are fixed relative to the palm. Use the
actual H finger pivots and four skin weights while they are still available in the source.
The separate, fully posed chapter hands do not pass through this correction.
"""

import numpy as np
from lib import posture
from lib.paths import require

from . import planes
from .geometry import unit

# Additional flexion, in degrees, from the base joint outwards.
CURL = {"thumb": (10, 15, 8), "index": (13, 22, 10), "middle": (16, 26, 12),
        "ring": (18, 28, 12), "pinky": (18, 28, 13)}


def relaxed(points, rig, skin, triangles):
    def influence(index):
        vertices, slots = np.nonzero((skin.bones == index) & (skin.weights > 0))
        require(len(vertices), f"No skin at {rig.names[index]}")
        return vertices, skin.weights[vertices, slots, None]

    result = points.copy()
    amount = np.zeros(len(result))
    for side, sign in (("L", 1), ("R", -1)):
        wrist = rig.heads[rig.index("hand_" + side)]
        long = unit(rig.heads[rig.index("middle_0_" + side)] - wrist)
        span = rig.heads[rig.index("pinky_0_" + side)] - rig.heads[rig.index("index_0_" + side)]
        across = unit(span - np.dot(span, long) * long)
        inside = unit(np.cross(across, long))
        require(inside[0] < -.65, f"Unexpected palm frame on {side}")
        inward = across * sign
        spread_axis = -inside

        def drop(p, wrist=wrist):
            return posture.swung(p, wrist, .252)

        vertices, share = influence(rig.index("hand_" + side))
        result[vertices] += share * (drop(points[vertices]) - points[vertices])
        for digit, angles in CURL.items():
            indices = [rig.index(f"{digit}_{i}_{side}") for i in range(3)]
            bases = rig.heads[indices]
            along = unit(rig.tails[indices[-1]] - bases[0])
            spread = -.809 * np.arctan2(np.dot(along, across), np.dot(along, long))
            if digit == "thumb":
                spread *= .563
            elif digit == "index":
                spread += np.deg2rad(7.)
            # Rotate the bending axis back by the same angle. After
            # reorientation, flexion carries each digit into the palm.
            axis = np.cos(spread) * inward + np.sin(spread) * sign * long
            for last, index in enumerate(indices):
                # Compose distal first. Each parent carries all previously posed descendants.
                vertices, share = influence(index)
                # Preserve finger length and the plane of each nail while
                # softening the faceted roll from the tip into the pad.
                amount[vertices] += (.035, .109, .157)[last] * share[:, 0]
                bent = points[vertices]
                for i in reversed(range(last + 1)):
                    bent = posture.turned(bent, bases[i], axis, np.deg2rad(angles[i]))
                bent = posture.turned(bent, bases[0], spread_axis, spread)
                result[vertices] += share * (drop(bent) - points[vertices])
    return result + planes.normal_offset(result, triangles, amount, steps=2)
