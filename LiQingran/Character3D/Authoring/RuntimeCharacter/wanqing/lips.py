"""Fit the rolled lip margins independently for the smile, speech and embouchure."""

import numpy as np

from .loom import smooth


def opening(shape, marks, movement, *, ease, taper, span):
    """Use the person's own speaking motion to distinguish the two sides of a folded corner."""
    left, high, right, low = shape[marks[::2]]
    centre = .5 * (high + low)
    width = .5 * abs(right[0] - left[0])
    if not (.013 < width < .024 and .0004 < high[2] - low[2] < .0025):
        raise ValueError("Lip contour outside the fitted, nearly closed pose")
    x, depth, z = (shape - centre).T
    reach = abs(x) / width
    median = (.5 * (left[2] + right[2]) - centre[2]) * np.minimum(reach, 1.)**2
    # Only unfold the tucked inner seam. The free edge and the corners of
    # the smile stay under control of the original expression.
    side = smooth(*span, reach) * smooth(1.17, .98, reach)
    inside = smooth(-.001, .0018, depth) * smooth(.012, .009, depth)
    middle = smooth(.0064, .0018, abs(z - median))
    separated = ease * side * inside * middle * movement
    above = z + separated - median
    # Ease the separated edges back toward the curved line between the commissures.
    fold = smooth(.007, .0022, abs(above)) * smooth(.015, .010, depth) * smooth(-.004, -.001, depth)
    result = shape.copy()
    result[:, 2] += separated - taper * side * fold * above
    return result


def smile(rest, speaking, marks):
    """Lift the centre of the bow and part the lips slightly in the relaxed expression.

    The inner rims double back on themselves. Follow the opening motion instead
    of dividing the mesh on a plane through the corners. The mouthpiece and
    the composed expression each keep their own closed shape.
    """
    high, low = marks[2], marks[6]
    motion = speaking[:, 2] - rest[:, 2]
    span = motion[high] - motion[low]
    if not np.isfinite(span) or span < .004:
        raise ValueError("Missing jaw motion at the lip margins")
    x, depth, z = (rest - .5 * (rest[high] + rest[low])).T
    mid = .5 * (motion[high] + motion[low])
    opening = np.clip((motion - mid) / span, -.6, .6)
    support = smooth(.0128, .0032, np.abs(x)) * smooth(.010, .004, depth) * smooth(.013, .003, np.abs(z))
    result = rest.copy()
    result[:, 2] += (.000071 + .000236 * opening) * support
    # Let the very front of the upper lip turn up at the paired
    # peaks of the bow, preserving depth against the seated teeth.
    body = smooth(.0145, .008, np.abs(x)) * smooth(.003, -.0014, depth)
    upper = smooth(.013, .008, z) * smooth(-.0001, .0034, z)
    bow = np.exp(-((np.abs(x) - .0046) / .0031) ** 2)
    result[:, 2] += .00043 * body * upper * (bow - .51)
    # The lower roll broadens below the opening. Fade out before the
    # inner margin and before the crease where the chin begins.
    lower = smooth(-.0009, -.005, z) * smooth(-.017, -.008, z)
    cushion = smooth(.019, .006, abs(x)) * smooth(.005, -.0006, depth)
    result[:, 2] -= .00091 * cushion * lower
    return result


def repose(rest, marks):
    """Offset the whole relaxed mouth, with no displacement of the upper nose or chin.

    Carry the folded lining through the same translation as both margins.
    This is a resting expression. The speaking and flute poses retain their
    own openings, lengths and contact points.
    """
    high, low = rest[marks[[2, 6]]]
    x, depth, z = (rest - .5 * (high + low)).T
    span = smooth(.036, .021, abs(x)) * smooth(.021, .011, depth)
    span *= smooth(.023, .009, abs(z))
    stretch = .112 * x * span
    # Let the corners turn upward gently relative to the central seam.
    drop = (.00326 + .00082 * np.exp(-(x / .012)**2)) * span
    return np.column_stack((stretch, np.zeros_like(x), -drop))


def corner_lift(rest, marks):
    """A slightly higher corner on her left, independent of the opening at the centre.

    Translate the tucked fold with the cheek. Limit the field to the front
    of the mouth so that the chin, teeth and inner lining keep their shape.
    """
    x, depth, z = (rest - .5 * (rest[marks[2]] + rest[marks[6]])).T
    corners = np.exp(-((abs(x) - .020) / .0076)**2 - ((z - .003) / .0088)**2)
    corners *= smooth(.013, .004, depth) * smooth(.005, .014, abs(x))
    corners *= smooth(.035, .026, abs(x)) * smooth(.020, .013, abs(z - .003))
    lift = (.00023 + .00022 * np.tanh(x / .011)) * corners
    return np.column_stack((np.zeros_like(x), .00062 * corners, lift))


def seat(points):
    """Seat the crowns and gingiva behind the rolled lip in H coordinates.

    Use one continuous displacement for the two surfaces, before posing the
    jaw. The back of the tongue and the molars stay in their fitted places.
    """
    x, y, z = points.T
    front = smooth(-.071, -.097, y) * smooth(.026, .015, np.abs(x))
    gum = smooth(-.041, -.035, z) * smooth(-.011, -.024, z)
    result = points.copy()
    result[:, 1] += .00324 * front
    result[:, 2] += .00145 * front * gum
    return result


def fit(rest, targets, marks):
    """Keep the rest of the face independent of the jaw and the lid channels."""
    motion = targets["Speak"][:, 2] - rest[:, 2]
    motion -= np.mean(motion[marks])
    seated = opening(rest, marks, motion, ease=.17, taper=.47, span=(.56, .91))
    targets["Composed"] = opening(targets["Composed"], marks, motion, ease=.22, taper=.47, span=(.56, .91))
    targets["Embouchure"] = opening(targets["Embouchure"], marks, motion, ease=.34, taper=.75, span=(.466, .78))
    return seated
