"""Curl a fitted hand around a shaft. Positive Z follows the index
finger side of a right handed grip. The wrist remains in the same frame
as the forearm solver. Angles and clearances use metres and radians.
"""

import numpy as np
from company import fittings
from geometry import Model
from townsfolk.fitting_math import phalanges, smooth


def finger_weights(source, markers, quads):
    """Diffuse across the webs along existing mesh edges. Euclidean
    proximity alone can bind a fold to the neighbouring digit."""
    _, weights = phalanges(source, markers)
    edges = np.column_stack((quads.ravel(), np.roll(quads, 1, axis=1).ravel()))
    left, right = np.unique(np.sort(edges, axis=1), axis=0).T
    nodes = np.concatenate((left, right))
    neighbours = np.concatenate((right, left))
    count = np.bincount(nodes)
    if len(count) != len(source) or not np.all(count):
        raise ValueError("Unconnected vertex in the fitted hand")
    for _ in range(4):
        mean = np.stack([np.bincount(nodes, v[neighbours]) / count for v in weights.T], axis=1)
        weights += 0.71 * (mean - weights)
    return weights


def curl(source, markers, quads, side, wrist):
    if side not in (-1, 1) or len(markers) != 5:
        raise ValueError("A shaft requires one five-finger hand")
    weights = finger_weights(source, markers, quads)
    # Coordinates from the town fitting are across the palm, into the
    # palm and along the fingers. Each finger keeps its own arc length.
    a, b, s = source.T
    w = np.asarray(wrist)
    # Start at the wrist. Remove the supplied finger fan progressively,
    # keeping the webs between the metacarpals intact.
    arm = np.maximum(0, 0.022 - s)
    radial = 1 - 0.693 * smooth(0, 0.068, arm)
    palm = np.column_stack((w[0] + b * radial, w[1] + 0.022 - s - 0.669 * arm, a * radial))
    ring = np.zeros_like(source)
    # The index and middle fingers cover more of the circumference.
    # Share curvature at the webs, then free the shorter little finger.
    for i, chain in enumerate(markers[1:]):
        mid = np.interp(s, chain[:, 2], chain[:, 1])
        slope = (s - 0.095) * 0.153
        depth = b - (0.0067 + mid * 0.65 + slope * 0.237)
        f = smooth(0.093, 0.131, s) if i == 3 else smooth(0.112, 0.159, s)
        turn = (s - (0.078, 0.078, 0.074, 0.071)[i]) / (0.028, 0.029, 0.028, 0.021)[i]
        theta = (s - 0.074) / 0.028
        angle = theta + f * (turn - theta)
        radius = 0.0261 - 0.857 * depth
        # Compress the pad near the wood, without collapsing the skin on
        # a single cylinder. Account for chords between adjacent vertices.
        margin = radius - 0.0183
        radius = 0.01455 + 0.5 * (margin + np.hypot(margin, 0.004))
        axial = a * 0.82 + 0.0127 * smooth(0.051, 0.119, s)
        path = np.column_stack((-radius * np.cos(angle), -radius * np.sin(angle), axial))
        ring += path * weights[:, i + 1, None]
    # Oppose the thumb over the first two digits, leaving the nail exposed.
    lift = smooth(0.031, 0.078, a + 0.53 * b)
    thumb = np.column_stack((b - 0.047 + 0.015 * lift, 0.064 - 0.53 * s, 0.006 + 0.771 * a - 0.024 * lift))
    ring += thumb * weights[:, 0, None]
    pose = palm + smooth(0.033, 0.085, s + 0.27 * b)[:, None] * (ring - palm)
    pose[:, 2] *= -side
    return pose


def shaft_hand(name, side, wrist):
    """One topology for both hands. The fit covers the 28.8–29.2 mm
    diameters used by the sword wrap, lacquered scabbard and chain.
    """
    spec = fittings("porter")
    m = Model(name)
    m.points.extend(map(tuple, curl(spec["hand"], spec["knuckles"], spec["fingers"], side, wrist)))
    for row in spec["fingers"]:
        m.smooth.append(len(m.faces))
        m.face("tanned", *(row if side > 0 else row[::-1]))
    return m
