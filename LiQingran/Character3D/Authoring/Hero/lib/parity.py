"""How far the baked skin renders from the procedural skin (``stages/s41_bake_parity.py``), zone by zone. Pure numpy.

Two pictures of the figure from one camera, one with the skin's shaders and one with its baked textures, are compared
pixel by pixel as colours are seen: in CIELAB under daylight (D65), the difference of two colours the distance between
them there (CIE 1976 Delta E; one unit is about the least difference that can be told apart side by side). Each pixel
of the skin falls in one zone (``zones``), drawn by a picture of its own in which each face of the skin gives its
zone's code as light (``code``), and the differences are summed up over each zone by their mean and 95th percentile.
"""
import numpy as np

from . import figure, skinatlas, texture
from .paths import require

# The zones, in the order their codes are given: the face (the head's texture set), the lips, the skin round the eyes,
# the seam at the base of the neck, the body, and the rest of the head (the back of the head and the neck above the
# seam). A face lies in the first of these it is near enough to, in the order SEAM, LIPS, EYES. The inside of the mouth
# lies in none (NONE): both pictures shade it with its own shader (``stages/s41_bake_parity.py``).
NAMES = ("face", "lips", "eyes", "seam", "body", "back")
FACE, LIPS, EYES, SEAM, BODY, BACK = range(len(NAMES))
NONE = -1
SEAM_REACH = 0.015          # metres from the seam's loop within which a face is the seam's, on either side of it
EYE_REACH = 0.020           # metres from an eye's centre within which a face of the head is the eyes'
LIP_SHARE = 0.5             # the lip mask (``makeup.lip_mask``), averaged over a face's corners, from which it is the lips'
# The eight-bit level each zone's faces give in the picture of the zones, a grey seen through the sRGB transfer
# function, undithered (``code``): whole levels far apart, so that a pixel's level names its zone exactly. Level 0 is no
# zone's: the backdrop, the eyes and all that is not the skin give no light.
LEVELS = (40, 80, 120, 160, 200, 240)
# Daylight's white (D65), and the matrix that takes linear sRGB to CIE XYZ under it (IEC 61966-2-1).
WHITE = np.array([0.95047, 1.0, 1.08883])
TO_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
PERCENTILE = 95.0


def zones(made, lips, eye_centres, texture_set, slot):
    """The zone of each face of the figure ``made`` (``NAMES``, or NONE). ``lips`` is the lip mask at each of the
    figure's vertices, ``eye_centres`` the centres of the eyes, and ``texture_set`` and ``slot`` the set each face is baked
    in and the material slot it wears (``skinatlas.Layout``): the head's set is the face, and the inside of the mouth
    (``skinatlas.MOUTH``) is in no zone."""
    lips, texture_set, slot = np.asarray(lips, dtype=np.float64), np.asarray(texture_set), np.asarray(slot)
    count = len(made.starts) - 1
    require(lips.shape == (len(made.points),) and texture_set.shape == (count,) and slot.shape == (count,),
            "A lip mask for each vertex, and a set and a slot for each face")
    face_of = np.repeat(np.arange(count), np.diff(made.starts))
    to_seam = np.min(np.linalg.norm(made.points[:, None, :] - made.points[made.loop][None, :, :], axis=2), axis=1)
    to_eyes = np.min(np.linalg.norm(made.points[:, None, :] - np.asarray(eye_centres)[None, :, :], axis=2), axis=1)

    def any_corner(flags):
        found = np.zeros(count, dtype=bool)
        np.logical_or.at(found, face_of, flags[made.corners])
        return found

    mean_lips = np.bincount(face_of, weights=lips[made.corners], minlength=count) / np.diff(made.starts)
    head = made.material == figure.HEAD
    zone = np.where(texture_set == skinatlas.HEAD_SET, FACE, np.where(head, BACK, BODY))
    zone = np.where(head & any_corner(to_eyes <= EYE_REACH), EYES, zone)
    zone = np.where(head & (mean_lips >= LIP_SHARE), LIPS, zone)
    zone = np.where(any_corner(to_seam <= SEAM_REACH), SEAM, zone)
    return np.where(slot == skinatlas.MOUTH, NONE, zone).astype(np.int32)


def code(zone):
    """The light, as a grey, that faces of zone ``zone`` give in the picture of the zones: the linear value whose sRGB
    encoding is its zone's level (LEVELS), none for NONE."""
    zone = np.asarray(zone)
    require(bool(np.all((zone >= NONE) & (zone < len(NAMES)))), "Zones are those of NAMES, or NONE")
    return np.where(zone == NONE, 0.0, texture.linear(np.asarray(LEVELS)[np.maximum(zone, 0)] / 255.0))


def decoded(picture):
    """The zone of each pixel of the picture of the zones, from its eight-bit red, green and blue ``picture``: NONE at
    level 0, where no skin is. A pixel that is not a grey, or whose level is neither 0 nor a zone's, is refused: the
    picture was dithered, filtered, lit or tinted."""
    picture = np.asarray(picture)
    require(picture.ndim == 3 and picture.shape[-1] == 3, f"A picture of the zones in red, green and blue, not of shape {picture.shape}")
    levels = picture[..., 0]
    tinted = np.any(picture != levels[..., None], axis=-1)
    if tinted.any():
        raise RuntimeError(f"The picture of the zones holds {int(tinted.sum())} pixels that are not a grey, such as "
                           f"{picture[tinted][0].tolist()}")
    zone = np.full(levels.shape, NONE, dtype=np.int32)
    for index, level in enumerate(LEVELS):
        zone[levels == level] = index
    stray = (zone == NONE) & (levels != 0)
    if stray.any():
        raise RuntimeError(f"The picture of the zones holds {int(stray.sum())} pixels of levels no zone has, such as "
                           f"{sorted(set(levels[stray].tolist()))[:5]}")
    return zone


def lab(pixels):
    """CIELAB (D65) of eight-bit sRGB ``pixels`` (..., 3)."""
    linear = texture.linear(np.asarray(pixels, dtype=np.float64) / 255.0)
    xyz = linear @ TO_XYZ.T / WHITE
    f = np.where(xyz > (6.0 / 29.0) ** 3, np.cbrt(xyz), xyz / (3.0 * (6.0 / 29.0) ** 2) + 4.0 / 29.0)
    return np.stack([116.0 * f[..., 1] - 16.0, 500.0 * (f[..., 0] - f[..., 1]), 200.0 * (f[..., 1] - f[..., 2])], axis=-1)


def difference(first, second):
    """The CIE 1976 colour difference between two pictures of eight-bit sRGB pixels, pixel by pixel."""
    first, second = np.asarray(first), np.asarray(second)
    require(first.shape == second.shape and first.shape[-1] == 3, "Two pictures of the same size, in red, green and blue")
    return np.linalg.norm(lab(first) - lab(second), axis=-1)


def statistics(differences, zone):
    """For each zone that some pixel of ``zone`` (``decoded``) lies in, by name: how many pixels, and the mean and the
    95th percentile of ``differences`` over them. A zone no pixel lies in is left out: not every camera sees every
    zone."""
    differences, zone = np.asarray(differences, dtype=np.float64), np.asarray(zone)
    require(differences.shape == zone.shape, "A difference and a zone for each pixel")
    found = {}
    for index, name in enumerate(NAMES):
        chosen = differences[zone == index]
        if chosen.size:
            found[name] = {"pixels": int(chosen.size), "mean": float(chosen.mean()), "p95": float(np.percentile(chosen, PERCENTILE))}
    return found
