"""The outside turns of the topknot. U runs across the windings and V around the head."""

import math

import numpy as np

from .loom import periodic, smooth


def directions(rings, segments):
    """Map the upright section grid onto turns crossing over the top of the knot.

    The river ribbon still follows the same horizontal rings. Align both
    poles of the rotated chart to existing vertices, so neither can fall
    inside a triangle. Angles are in radians, including the duplicated seam.
    """
    if not (isinstance(rings, int) and isinstance(segments, int) and rings >= 8 and segments >= 8 and not segments % 2):
        raise ValueError("The knot needs a pair of opposite meridians")
    polar = np.arange(rings + 1)[:, None] * (math.pi / rings)
    theta = np.arange(segments + 1)[None] * (math.tau / segments)
    # Tip the turn about 69 degrees across the original upright axis.
    turn = round(rings * 69. / 180.) * math.pi / rings
    x = np.sin(polar) * np.cos(theta)
    y = np.sin(polar) * np.sin(theta)
    z = np.cos(polar)
    across = math.cos(turn) * x - math.sin(turn) * z
    along = math.sin(turn) * x + math.cos(turn) * z
    latitude = np.arctan2(np.hypot(across, y), along)
    return 2. * latitude, np.arctan2(y, across)


def chart(crossing, turn, *, front):
    """Use the face side for points on the cut. Open a small UV fan at each pole."""
    longitude = .5 + (.5 if front else -.5) * (np.abs(turn) / math.pi)
    latitude = crossing / math.tau
    poles = (latitude < 1.e-8) | (latitude > 1 - 1.e-8)
    if np.any(poles):
        longitude[poles] = longitude[~poles].mean()
    return np.stack((latitude, longitude), axis=1)


def wrap(u, v):
    """Return a bent comb coordinate common to the sculpt and its pigmentation.

    The top turn winds obliquely over the one beneath it. Both close at
    the UV seam. The rings shrink to a point at either end of U.
    """
    turn = np.sin(.5 * u)
    drift = np.sin(v + 1.22 * np.cos(u - .37)) + .36 * np.cos(2 * v + u - .45)
    return u + .398 * turn**2 * drift + .054 * turn**2 * np.sin(4 * v - 1.1 * np.cos(u))


def ridges(comb, v):
    body = np.cos(6 * comb + .59 * np.sin(3 * comb + .53))
    crease = np.cos(13 * comb + .73 * np.sin(5 * comb + v))
    return body, crease


def relief(u, v):
    """Pull the outer turns into a hollow at the pole. Leave room under the comb."""
    body, crease = ridges(wrap(u, v), v)
    ring = np.sin(u * .5)
    top = smooth(3., 1.58, u)
    turn = (.36 + .64 * top) * (.00137 * body + .00068 * crease)
    turn += .00170 * top * np.sin(3 * v + 1.31 * u)
    return (.00069 + turn) * ring - .0038 * np.exp(-np.square(u / .49))


def dye(u, v):
    """Layer dark underhair and light guard hairs in the same winding direction."""
    rng = np.random.default_rng(1297)
    comb = wrap(u, v)
    body, crease = ridges(comb, v)
    curls = .020 * np.sin(3 * v + 5 * comb) + .007 * np.cos(v - 7 * comb)
    strands = periodic(rng, (comb + curls) / math.tau, 581)
    silk = periodic(rng, (comb + .76 * curls) / math.tau, 156)
    clump = periodic(rng, (comb + .011 * np.sin(2 * v)) / math.tau, 42)
    bright = .57 * body + .31 * crease + .29 * np.sin(3 * v + 2 * comb)
    loose = periodic(rng, (comb - .145 * np.cos(v + u)) / math.tau, 312)
    grain = .804 * strands + .662 * silk + .55 * clump + .294 * loose
    weight = smooth(.01, .31, np.sin(.5 * u))
    polish = weight * np.tanh(.84 * bright + .86 * grain)
    intensity = (1. + .536 * polish + .407 * weight * np.tanh(.83 * grain)) * (.387 + .613 * weight)
    colour = intensity[..., None] * np.array([.00558, .00524, .00612])
    roughness = .389 - .155 * polish + .041 * loose * weight
    height = weight * (.121 * grain + .512 * bright + .026 * loose)
    return colour, height, roughness
