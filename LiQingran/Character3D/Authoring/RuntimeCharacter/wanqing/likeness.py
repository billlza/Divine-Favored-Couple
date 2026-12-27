"""Sculpt offsets in the head's local rest frame, in metres.

Front and profile share one physical scale. The frontal guide gives the
malar width and the taper below the ears. The profile gives projection
of the nasal tip and chin relative to the lip that rests on the flute.
Keep this field independent of expression, head rotation and camera.
"""

import numpy as np

from .loom import smooth
from .planes import falloff


def contour(points):
    """Return one displacement per vertex, shared by all facial shapes."""
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError("Expected finite 3D portrait points")
    x, depth, z = (points * 1000.).T
    width = np.abs(x)
    face = smooth(-26., -49., depth) * smooth(-86., -66., z) * smooth(27., 11., z)

    # Narrow the cheek at its outside edge, behind the orbit. Let the
    # turn of the jaw fall away before the tip of the chin rounds out.
    cheek = smooth(27., 58., width) * smooth(-99., -74., depth)
    arch = 3.17 + 1.38 * falloff(z + 22., 10.) + 1.04 * falloff(z - 11., 7.)
    taper = smooth(-55., -37., z)
    inward = face * cheek * (arch * taper)
    oval = smooth(0., 14., width) * smooth(-80., -66., z) * smooth(-52., -62., z)
    inward -= 1.86 * oval * smooth(-59., -77., depth)

    # At the corner of the mouth the masseter gives way to a much
    # narrower pad under the chin. Carry the volume around that bend,
    # leaving the lip lining, throat and midline at their fitted depth.
    turn = smooth(-20., -46., z) * smooth(-83., -69., z)
    turn *= smooth(-40., -65., depth) * smooth(-104., -87., depth)
    inner = 26. * smooth(-55., -37., z)
    jaw = turn * smooth(inner, inner + 19., width) * smooth(64., 45., width)
    inward -= jaw * (.30 + .67 * falloff(z + 62., 13.))

    # Carry the underside of the cartilage with its tip. A wide base
    # lets the nostril turn back into the cheek without folding over.
    ridge = smooth(-91., -108., depth) * smooth(-23., -15., z) * smooth(31., 16., z)
    ridge *= 1. - smooth(6., 12., width) * smooth(6., 16., z)
    bridge = .68 * falloff(width, 8.6) * falloff(z - 11., 19.)
    bulb = falloff(width, 10.5) * falloff(z + 8.9, 7.7)
    rim = falloff(width, 14.) * falloff(z + 11.7, 7.2)
    forward = ridge * (bridge + 3.22 * bulb + 2.06 * rim)
    # Round the plane under the orbital rim into the cheek without
    # pulling the canthus or the outer surface that rests on her hand.
    apple = falloff(width - 35., 13.) * falloff(z + 4., 15.)
    apple *= smooth(57., 46., width) * smooth(-71., -91., depth) * smooth(16., 5., z) * smooth(-27., -12., z)
    forward += 1.15 * apple + 1.21 * jaw
    # Extend the septum and carry both alae down as a unit. Taper the
    # displacement above the philtrum, outside the moving lip lining.
    drop = ridge * (1.84 * bulb + 1.46 * rim + 1.72 * falloff(width, 17.) * falloff(z + 8., 13.))
    inward -= .77 * ridge * falloff(width - 10.8, 5.5) * smooth(0., 7., width) * falloff(z + 9., 6.2)

    # Keep the inner lip, teeth, and the contact on the flute fixed.
    # Hollow the fold below the vermilion and broaden the chin pad.
    pad = falloff(width, 19.) * smooth(-62., -91., depth) * smooth(-42., -49., z) * smooth(-90., -76., z)
    forward += pad * (3.01 * falloff(z + 68., 11.7) - 1.35 * falloff(z + 51., 9.2))
    # Under the mouth the old silhouette turned towards the neck too
    # early. Descend across the entire pad, clear of the lip and throat.
    chin = smooth(-44., -66., z) * smooth(-90., -72., z) * smooth(-48., -78., depth)
    # Distribute the low point of the chin over the whole pad. Keep
    # the upper lip and the backward turn into the throat stationary.
    floor = 4.59 - .53 * falloff(width - 19., 12.) - .34 * falloff(width, 11.)
    drop += chin * floor * smooth(45., 25., width)
    inward -= .74 * chin * falloff(width - 16., 14.) * smooth(0., 12., width)
    return np.column_stack((-np.sign(x) * inward, -forward, -drop)) * .001
