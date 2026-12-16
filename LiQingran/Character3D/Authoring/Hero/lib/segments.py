"""Smooth regions of the head that take their own identity coefficients.

A scan population's shape modes move the whole head at once, so asking them for
larger eyes also asks for a larger face. Blending separate coefficient sets
through these masks - the segmented morphable model of Blanz and Vetter (1999) -
lets a brief change one feature and leave the rest of the head alone. The masks
depend on the neutral mesh only and sum to one at every vertex.
"""
import numpy as np

from . import ict, measure
from .ease import smoothstep
from .paths import require

NAMES = ("eyes", "nose", "mouth", "ears", "neck", "jaw", "cheeks", "cranium")
L = ict.LANDMARKS_68
# Parts that keep their shape. Each group takes one blend of the segments, the mean of all its vertices' own, so
# the identity can move and size it but does not bend it the way a blend changing across it would. The teeth sit in
# the gums, so the two are one group: blended apart, they slid 0.65 mm against each other on head E.
RIGID = (("teeth", "gums_tongue"), ("eyeball_L",), ("eyeball_R",))


def _blob(points, centre, radii):
    """1 inside an ellipsoid, fading to 0 between 0.75 and 1.25 of its radii."""
    return 1.0 - smoothstep(np.linalg.norm((points - centre) / np.asarray(radii), axis=1), 0.75, 1.25)


def _near(points, targets, reach):
    """1 on the target vertices, fading to 0 at ``reach`` metres from the nearest one."""
    nearest = np.empty(len(points))
    for start in range(0, len(points), 2048):
        block = points[start:start + 2048, None, :] - targets[None, :, :]
        nearest[start:start + 2048] = np.linalg.norm(block, axis=2).min(axis=1)
    return 1.0 - smoothstep(nearest, 0.0, reach)


def masks(model, ears):
    """Weights of every segment at every vertex: ``(len(NAMES), V)``, columns summing to one.

    The features come first and share any overlap between them; the neck, the jaw and the cheeks
    then take what is left, in that order, and the cranium keeps the remainder. Every vertex of a
    rigid group (``RIGID``) has the same weights.
    """
    points = model.neutral
    require(ears.shape == (len(points),), "Ear weights must cover every vertex")
    y, z = points[:, 1], points[:, 2]
    sellion, tip, subnasale, gnathion = points[L[27]], points[L[30]], points[L[33]], points[L[8]]
    stomion = 0.5 * (points[L[62]] + points[L[66]])
    eyes, level = np.zeros(len(points)), 0.0
    for side in ("L", "R"):
        centre, _ = measure.sphere(points[measure.globe_band(points, side)])
        level += 0.5 * centre[2]
        eyes = np.maximum(eyes, _blob(points, centre + np.array([0.0, 0.0, 0.004]), (0.027, 0.045, 0.024)))
    # Bridge, tip and wings: centred low and a little behind the ridge so that the wings are inside.
    nose_centre = np.array([0.0, 0.5 * (sellion[1] + tip[1]) + 0.006, 0.35 * sellion[2] + 0.65 * subnasale[2]])
    nose = _blob(points, nose_centre, (0.026, 0.030, 0.033))
    # Lips and the corners of the mouth, with room beside the corners so that they move with the lips.
    mouth = _blob(points, stomion, (0.040, 0.030, 0.019))
    ear = _near(points, points[ears > 0.5], 0.012)
    features = np.stack([eyes, nose, mouth, ear])
    features = features / np.maximum(features.sum(axis=0), 1.0)
    left = 1.0 - features.sum(axis=0)
    # The neck starts under the chin and its upper edge rises towards the nape.
    rise = (-0.020 - (gnathion[2] + 0.004)) / 0.140
    neck = left * smoothstep(gnathion[2] + 0.004 + (y + 0.080) * rise - z, 0.0, 0.020)
    left = left - neck
    # Below the nose and in front of the ears.
    jaw = left * smoothstep(subnasale[2] + 0.012 - z, 0.0, 0.024) * smoothstep(0.020 - y, 0.0, 0.035)
    left = left - jaw
    # Between the eyes and the jaw, over the cheekbones.
    cheeks = left * smoothstep(level + 0.012 - z, 0.0, 0.016) * smoothstep(-0.010 - y, 0.0, 0.025)
    weights = rigid_blends(np.concatenate([features, np.stack([neck, jaw, cheeks, left - cheeks])]))
    require(bool(np.allclose(weights.sum(axis=0), 1.0) and (weights > -1e-12).all()), "The head segments do not partition the head")
    return weights


def rigid_blends(weights):
    """``weights``, ``(segments, V)``, with every vertex of a rigid group given the mean of the group's own."""
    weights = np.array(weights, dtype=np.float64)
    for group in RIGID:
        rows = np.concatenate([np.arange(*ict.REGIONS[part]) for part in group])
        weights[:, rows] = weights[:, rows].mean(axis=1, keepdims=True)
    return weights
