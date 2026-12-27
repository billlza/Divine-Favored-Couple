"""Correct the straight chord of a blink while keeping the two endpoint sculpts intact."""

import numpy as np

from .loom import smooth

# Radius of curvature used to fit the H portrait's moving lids, in metres.
RADIUS = .0078
# Account for the faceted underside of the eyelid margin at the tear film.
SETBACK = .00021
# Between adjacent corrective samples, linear interpolation of 4t(1-t) errs by at
# most the square of the change in closure. At most 12 microns for a 3.1 mm lift.
MAX_STEP = 1. / 16.


def sclera(points):
    """Carry the temporal edge of the eye back into the outer corner in H space.

    The short, almost vertical edge of the unmodified globe shows through
    the opening at the temple. Shape just the return, behind the iris.
    Preserve the original UVs so neither pupil nor limbus changes size.
    """
    x, y, z = points.T
    side = smooth(.041, .046, np.abs(x)) * smooth(.010, .005, np.abs(z - .0282))
    turn = smooth(-.094, -.0867, y)
    result = points.copy()
    result[:, 0] += .00133 * np.sign(x) * side * (.19 + .81 * turn)
    result[:, 1] += .00059 * side
    return result


def hold_corner(rest, closed):
    """Keep the canthus fixed laterally while the eyelid and lash fan close.

    The fitted blink pulls the outside of the fold about a third of a
    millimetre into the globe. Ease out just that sideways motion. Both
    endpoint sculpts keep their full height and forward sweep.
    """
    x, y, z = np.moveaxis(rest, -1, 0)
    span = np.abs(x)
    corner = smooth(.041, .046, span) * smooth(.056, .050, span)
    corner *= smooth(-.078, -.087, y) * smooth(.013, .004, np.abs(z - .028))
    result = closed.copy()
    result[..., 0] += (x - closed[..., 0]) * corner
    return result


def fit_closure(rest, closed):
    """Carry the inner fold around the duct as the upper lid settles.

    In the uncorrected blink the upper edge passes the lower one even
    at the medial attachment. Its first two rings turn inside out there.
    Share the turn between the upper and lower margins, stopping before
    the free edge crosses the globe. Use the open pose to identify the
    two banks since they are nearly coincident in the closing pose.
    """
    x, depth, z = np.moveaxis(rest, -1, 0)
    hinge = smooth(.012, .016, abs(x)) * smooth(.0227, .0204, abs(x))
    hinge *= smooth(-.088, -.094, depth) * smooth(.015, .022, z) * smooth(.032, .027, z)
    # Three quarters of the travel belongs to the mobile upper rim.
    # Its small forward roll keeps the wall of the duct from flattening.
    turn = hinge * (smooth(.024, .0275, z) - .25)
    result = hold_corner(rest, closed)
    result[..., 1] -= .0008 * turn
    result[..., 2] += .002 * turn
    return result


def weight(closure):
    return 4. * closure * (1. - closure)


def sculpt(rest, closed):
    """Forward sagitta for each moving point in the head frame, including the lash roots."""
    if rest.ndim != 2 or rest.shape[1] != 3 or rest.shape != closed.shape or not np.isfinite(rest + closed).all():
        raise ValueError("Invalid lid correspondence")
    drop = closed[:, 2] - rest[:, 2]
    depth = drop**2 / (8. * RADIUS)
    if depth.max() > .004:
        raise ValueError("Eyelid sweep exceeds the fitted corneal dome")
    result = rest.copy()
    result[:, 1] -= depth
    return result


def relaxed(rest, closed):
    """Rest the lids and their lashes slightly farther along the same corneal arc.

    The sagitta is quadratic in travel. Recomputing it with the remaining
    travel exactly reproduces the original arc up to the closed endpoint.
    """
    initial = rest.reshape(-1, 3)
    end = closed.reshape(-1, 3)
    # Fade before the corner. The socket turns behind the globe
    # here and must retain its exact overlap with the scleral return.
    # Drape the central arch over the iris. Ease the extra travel out
    # before the temporal shoulder, leaving the canthi open.
    span = np.abs(initial[:, :1])
    arch = smooth(.019, .029, span) * smooth(.041, .032, span)
    start = (.063 + .069 * arch) * smooth(.044, .035, span)
    bend = sculpt(initial, end) - initial
    return (initial + start * (end - initial) + weight(start) * bend).reshape(rest.shape)


def segments(first, last):
    if not (0. <= first <= 1. and 0. <= last <= 1.):
        raise ValueError("Invalid lid closure")
    return max(1, int(np.ceil(abs(first - last) / MAX_STEP)))


def channel_order(tokens, weights):
    """SceneKit drops the first global UsdSkel expression when importing these actors.

    Put a channel that is identically zero in the authored clip first. Its shape
    and local slot stay intact, so the dialogue controller can still drive it.
    """
    if (not tokens or len(set(tokens)) != len(tokens) or weights.ndim != 2 or weights.shape[1] != len(tokens)
            or not len(weights) or not np.isfinite(weights).all()):
        raise ValueError("Invalid expression channels")
    active = np.any(weights != 0, axis=0)
    if active.all():
        raise ValueError("All expression slots carry motion. No inactive first column for SceneKit")
    return np.asarray(sorted(range(len(tokens)), key=lambda i: (active[i], tokens[i])))
