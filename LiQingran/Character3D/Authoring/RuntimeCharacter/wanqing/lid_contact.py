"""Seat both margins of the final bound blink, in the same frame as Metal.

The upper lid wraps in front of the lower shelf. Sliding the two edges
straight down the cornea trapped the lining between the folds well before
full closure. Shape the two banks in the *open* domain so a contact pair
can slide past one another without reversing the fold.
"""

import numpy as np

from . import lid_arc
from .loom import smooth


def closing_offset(rest, shut):
    """Return the change to the closed target only, in Blender bind metres."""
    if rest.ndim != 2 or rest.shape[1] != 3 or rest.shape != shut.shape or not np.isfinite(rest + shut).all():
        raise ValueError("Invalid blink correspondence")
    # Millimetres above the socket datum, mirrored about the facial midline.
    x, depth, height = (rest * 1000 - (0, 0, 1550)).T
    span = abs(x)
    shell = (smooth(11, 17, span) * smooth(57, 51, span) * smooth(24, 13, height)
             * smooth(-9, 0, height) * smooth(-73, -89, depth))
    temple = smooth(42, 49, span)
    hinge = shell * (.19 * smooth(24, 19, span) + .3235 * temple)
    delta = (rest - shut) * hinge[:, None] * 1000

    def sweep(weight, lateral, forward, up):
        delta[:, 0] += np.sign(x) * lateral * weight
        delta[:, 1] -= forward * weight
        delta[:, 2] += up * weight

    # Central arch: carry the tarsal plate out around the corneal dome.
    # The wide transition fades on the fixed skin below the brow.
    moving = smooth(.1, .81, abs((rest - shut)[:, 2]) * 1000)
    upper = smooth(4, 9.17, height - 1.7 * temple)
    arch = shell * smooth(19, 24, span) * smooth(50, 45, span) * upper
    sweep(arch * (moving + (1 - moving) * smooth(18, 11, height)), 0, 2.031, -.17)
    skin = smooth(-74, -88, depth) * smooth(21, 13, height) * smooth(-4, 1, height)
    centre = skin * smooth(21, 25, span) * smooth(36, 32, span)
    sweep(centre * smooth(4.1, 9.3, height) * smooth(15.9, 12, height), -.01833, -.07797, -.10589)

    # Inner fold wraps towards the nose. Leave room for the lower tear duct.
    duct = skin * smooth(13, 18, span) * smooth(27, 21, span)
    sweep(duct * smooth(1.97, 7.31, height), -1.912, .256, -2.149)
    sweep(duct * smooth(6.3, 2.91, height), 0, -.666, 0)
    pool = smooth(16, 18.2, span) * smooth(20.6, 19.3, span)
    sweep(skin * pool * smooth(1.6, 2.47, height) * smooth(3.83, 2.97, height), -.01755, .07594, .24007)
    crease = smooth(16.4, 18.3, span) * smooth(21.5, 19.42, span)
    sweep(skin * crease * smooth(3.65, 4.67, height) * smooth(7.7, 5.84, height), -.0201, .03177, -.0089)

    # The temporal corner climbs laterally. Set back the lining while
    # lifting its outer shelf, then roll the upper lip over that shelf.
    outer = skin * smooth(35, 43, span) * smooth(54, 48, span)
    sweep(outer * smooth(5.73, 10.51, height), 1.208, .914, -.137)
    sweep(outer * smooth(8.9, 5.97, height), 0, 0, 2.27)
    corner = skin * smooth(42, 47, span) * smooth(54, 49, span)
    sweep(corner * smooth(9.31, 6.37, height), 0, 1.91, -1.37)
    base = skin * smooth(40, 47, span) * smooth(52, 49, span)
    sweep(base * smooth(8.967, 7.447, height), 0, 0, -.19247)
    upper_lip = smooth(43, 46, span) * smooth(50.4, 48, span)
    lower_lip = smooth(44.3, 47, span) * smooth(51, 48.41, span)
    sweep(skin * upper_lip * smooth(8.7, 9.817, height) * smooth(12, 10.63, height), -.31903, .54832, -.24906)
    sweep(skin * lower_lip * smooth(4, 6, height) * smooth(7.81, 6.47, height), .00791, -.23626, .193)
    sill = smooth(45, 47.7, span) * smooth(50.7, 48.7, span)
    sweep(skin * sill * smooth(4.3, 6.42, height) * smooth(8.65, 7.45, height), .03268, .03149, .00214)

    # In profile the seam turns back on itself. Ease the leading edge
    # and the return independently so the inner wall keeps its thickness.
    tip = smooth(45, 46.72, span) * smooth(50.3, 48.3, span)
    front = tip * smooth(-93.1, -91.6, depth) * smooth(-89.7, -90.42, depth)
    back = tip * smooth(-90.42, -89.61, depth) * smooth(-87.7, -88.72, depth)
    top = smooth(8.52, 9.26, height) * smooth(11.37, 10.19, height)
    bottom = smooth(6.21, 6.83, height) * smooth(8.36, 7.59, height)
    sweep(front * top, .03496, -.01986, -.02232)
    sweep(front * bottom, .06595, .06749, .02963)
    sweep(back * top, -.01561, .01115, .12145)
    sweep(back * bottom, .15766, -.05443, .03355)
    change = delta * .001
    change[:, 2] += margin_roll(shut + change)
    return change


def margin_roll(closed):
    """Tilt the two banks together through their *closed* positions.

    The upper lip is nearer the viewer at mid-eye and at the temple.
    A common shear along the local depth moves it down in front of
    the shelf, keeping a return behind it for low three-quarter views.
    The tear duct turns in the other direction toward the bridge.
    """
    x, depth, z = (closed * 1000 - (0, 0, 1550)).T
    span = abs(x)
    centre = smooth(19.51, 23.01, span) * smooth(40, 36.77, span)
    rim = depth + 101.4 + .15 * (span - 30)
    centre *= smooth(4.35, 2.23, abs(z - 1.31)) * smooth(5, 2, abs(rim))
    temple = smooth(39.7, 45.4, span) * smooth(55, 50, span)
    edge = depth + 93.214 - .67 * (span - 48)
    temple *= smooth(3.902, 1.539, abs(z - 6.61)) * smooth(3.902, 1.539, abs(edge))
    # The shallow ledge at the lacrimal lake needs only a fraction
    # of the movement at the tarsal plate. Leave the nasal bridge fixed.
    pool = smooth(1.9709, 1.11, abs(span - 17.21)) * smooth(1.9709, 1.11, abs(depth + 95.327))
    pool *= smooth(3.2813, .71, abs(z - 2.313))
    rise = .0659 - .0942 * (span - 17) - .1069 * (depth + 95.327)
    return (.338 * centre * rim + .387 * temple * edge + pool * rise) * .001


def lash_offset(rest, shut, samples):
    """Carry a whole tapered strip by its follicle, preserving width and curl."""
    if samples < 3 or len(rest) % (2 * samples) or rest.shape != shut.shape:
        raise ValueError("Invalid lash correspondence")

    def roots(points):
        return points.reshape(-1, samples, 2, 3)[:, 0].mean(axis=1)

    return np.repeat(closing_offset(roots(rest), roots(shut)), 2 * samples, axis=0)


def turn_lashes(rest, closed, samples):
    """Tilt the fan about its follicles as the upper lid rolls down.

    The tips sweep out towards the temples, clear of the wet fringe.
    Both edges of each padded strip receive one rotation, preserving the
    radius used by the coverage texture and the curvature of its spine.
    """
    strips = closed.reshape(-1, samples * 2, 3)
    roots = strips[:, :2].mean(axis=1)
    x = rest.reshape(-1, samples * 2, 3)[:, :2, 0].mean(axis=1)
    outer = smooth(.032, .041, abs(x)) * smooth(.050, .045, abs(x))
    a = (.12 * (1 - smooth(.027, .033, abs(x))) + .04 * outer)[:, None]
    b = (np.sign(x) * .43 * outer)[:, None]
    delta = strips - roots[:, None]
    dx, dy, dz = np.moveaxis(delta, -1, 0)
    down = np.sin(a) * dy + np.cos(a) * dz
    reach = np.cos(a) * dy - np.sin(a) * dz
    spread = np.cos(b) * dx - np.sin(b) * reach
    back = np.sin(b) * dx + np.cos(b) * reach
    return (np.stack((spread, back, down), axis=-1) + roots[:, None]).reshape(-1, 3)


def seat(obj, *, lash_samples=None):
    from .binding import positions

    rest = positions(obj, shape="Basis")
    shut = positions(obj, shape="Blink")
    offset = closing_offset(rest, shut) if lash_samples is None else lash_offset(rest, shut, lash_samples)
    if np.max(abs(offset)) < .0005:
        raise ValueError(f"Missing blink in the bound frame on {obj.name}")
    targets = obj.data.shape_keys.key_blocks
    target = shut + offset
    if lash_samples is not None and obj.name == "Live lashes upper":
        target = turn_lashes(rest, target, lash_samples)
    closed = target.astype(np.float32)
    targets["Blink"].data.foreach_set("co", closed.ravel())
    arc = lid_arc.sculpt(rest, closed).astype(np.float32)
    targets["LidArc"].data.foreach_set("co", arc.ravel())
    obj.data.update()
