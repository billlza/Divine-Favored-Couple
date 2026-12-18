"""Local modelling of the H head. The scale of this sculpt is millimetres about the bridge.

The offsets are shared by corresponding vertices in all performances. The hairline,
the point of cheek contact and the neck below the collar stay in place.
"""
import numpy as np

from .loom import smooth


def falloff(distance, radius):
    return np.exp(-(distance / radius) ** 2)


def eyelid(points):
    """Shape the outer canthus and carry the lower lash roots along the front of the globe."""
    x, forward, high = np.moveaxis(points * (1000., -1000., 1000.), -1, 0)
    lateral = np.abs(x)
    area = smooth(79., 92., forward) * smooth(13., 19., lateral) * smooth(55., 46., lateral)
    area *= smooth(9., 19., high) * smooth(41., 34., high)
    # Follow the rounded upper margin at the inner corner. The outer third narrows
    # towards a single lifted point instead of the bottom edge running out level.
    outer = falloff(lateral - 43., 6.9)
    lower = smooth(30., 21., high)
    centre = falloff(lateral - 31., 9.)
    rise = (.43 + .31 * centre + 1.36 * outer) * lower - .274 * outer * (1. - lower)
    rise += .408 * falloff(lateral - 30.8, 5.8) * (1. - lower)
    # Sweep from a softer canthus into the lifted outer lash line.
    arc = .296 * centre * (1. - lower)
    tilt = (.619 * centre + .278 * outer) * lower
    # Curve the lower rim into both corners. Roll it forward where it
    # approaches the globe, including the moving roots of the lower lashes.
    inner = smooth(31., 19., lateral)
    bow = lower * (.392 * inner + .616 * smooth(30., 42., lateral) - .166 * centre)
    lift = area * (rise + arc + tilt + bow)
    # The front of the lower lid rolls towards the corneal apex as it rises.
    depth = area * (.215 + lower * (.192 + outer * .41 + .131 * centre))
    depth += area * (tilt + .68 * np.maximum(0., bow)) * (.95 * centre + .51 * outer + .68 * inner)
    return np.stack((np.zeros_like(lift), -depth, lift), axis=-1) * .001


def jaw_to_neck(points):
    """Blend the edge of the jaw into the softer sides of the neck.

    Keep the cheek that rests on her hand, the throat above the collar
    and the skin under the shoulder seams fixed in all expressions.
    """
    x, depth, z = (points * 1000.).T
    width = np.abs(x)
    chin = smooth(-46., -65., z) * smooth(-82., -69., z) * smooth(-60., -91., depth)
    chin *= smooth(36., 11., width)
    mandible = smooth(-14., -37., z) * smooth(-68., -47., z)
    jaw = mandible * smooth(-26., -63., depth) * smooth(24., 49., width)
    neck = smooth(-19., -55., z) * smooth(-151., -86., z)
    neck *= smooth(-75., -31., depth) * smooth(70., 38., depth) * smooth(87., 53., width)
    inward = 2.81 * np.sign(x) * jaw + .148 * x * neck
    # Turn the floor of the chin upward as it approaches the throat.
    # Round the pad in profile, keeping the free lip and cricoid clear.
    sweep = smooth(-46., -66., z) * smooth(-111., -83., z)
    under = sweep * falloff(depth + 57., 20.) * smooth(53., 28., width)
    pad = smooth(-45., -56., z) * smooth(-77., -65., z) * smooth(-63., -91., depth)
    pad *= falloff(width, 24.)
    inward += .075 * x * pad
    forward = 1.08 * pad - .38 * jaw
    lift = 1.07 * chin + .31 * jaw + 5.52 * under
    # Taper the turn below the smile while keeping the fullness at the
    # angle of the jaw. Fade the lift under the chin before the throat.
    turn = smooth(-42., -62., z) * smooth(-86., -74., z) * smooth(-51., -85., depth)
    ridge = turn * falloff(width - 17., 11.) * smooth(0., 11., width)
    lift += .83 * ridge - .88 * turn * falloff(width, 16.) * smooth(-65., -72., z)
    cheek_turn = smooth(-26., -48., z) * smooth(-68., -55., z) * smooth(-32., -68., depth)
    cheek_turn *= falloff(width - 39., 10.) * smooth(25., 34., width)
    inward += np.sign(x) * (.66 * ridge - 1.19 * cheek_turn)
    forward += .67 * turn * falloff(width, 16.)
    return np.column_stack((-inward, -forward, lift)) * .001


def profile(points):
    """Shorten the alar wings, soften the jaw angle and keep the chin oval."""
    x, depth, high = (points * 1000.).T
    side, width = np.sign(x), np.abs(x)
    front = smooth(-24., -66., depth)
    jaw = falloff(high + 38., 19.) * smooth(22., 54., width)
    cheek = falloff(width - 37., 20.) * falloff(high + 13., 21.)
    chin = falloff(high + 65., 13.) * falloff(width, 24.)
    malar = falloff(high + 7., 26.) * smooth(35., 59., width)
    inward = front * (2.15 * jaw - 1.29 * malar - 2.48 * chin * smooth(0., 13., width))
    back = front * (.85 * jaw - 1.93 * cheek + 1.17 * chin)
    down = front * (-.96 * chin + .44 * jaw)
    # Fill the change of plane below the cheek. Stop before the corner of the mouth.
    oval = front * smooth(-13., -30., high) * smooth(-72., -51., high) * smooth(20., 44., width)
    inward -= 3.77 * oval
    back -= 1.27 * oval

    # Round the tip without flattening the side walls. Fall off before the eyelids
    # and the upper lip. Do not carry a surface displacement into the oral lining.
    nose = smooth(-91., -105., depth) * smooth(-23., -13., high) * smooth(29., 13., high)
    wing = falloff(width - 13., 7.8) * falloff(high + 8., 9.6)
    bridge = falloff(width, 11.4) * falloff(high - 7., 18.)
    tip = falloff(width, 9.9) * falloff(high + 5., 8.)
    inward += nose * (1.47 * wing + .35 * bridge) * smooth(0., 7., width)
    back += nose * (1.31 * bridge + .83 * tip + .76 * wing)
    down += nose * (.24 * wing + .47 * tip - .84 * falloff(width, 5.2) * falloff(high + 14., 5.1))

    # Soften the peaks of the vermilion and the dimple at each commissure.
    lip = smooth(-89., -103., depth) * smooth(26., 16., width)
    upper = falloff(high + 28., 5.6)
    corner = falloff(width - 22., 6.4) * falloff(high + 32., 6.8)
    down += lip * (1.16 * upper + .86 * corner)
    back += lip * (1.79 * upper - .84 * corner)
    # Lift the entire folded lining together. Ending a weight ramp in the
    # commissure would shear the two adjacent rims when the smile relaxes.
    mouth = smooth(-77., -93., depth) * smooth(34., 21., width) * smooth(23., 10., abs(high + 35.))
    down -= 1.24 * mouth
    inward -= .034 * width * mouth
    return np.column_stack((-side * inward, back, -down)) * .001


def alar_curve(points):
    """Roll the front of each nostril down over the opening, keeping the philtrum fixed."""
    x, depth, z = (points * 1000.).T
    width = np.abs(x)
    nose = smooth(20., 10., width) * smooth(-19., -12., z) * smooth(6., -4., z)
    ala = falloff(width - 7.4, 5.14)
    rim = smooth(-103.6, -112.8, depth)
    arch = smooth(-95., -104., depth)
    lower = nose * (.438 * arch + rim * (.137 + .512 * ala))
    narrow = .314 * nose * ala * (width - 7.56) * smooth(0., 3., width) * arch
    # The septum rolls away under the tip. A little more fullness at
    # each outer rim brings the opening in as it turns down the cheek.
    lower += .139 * nose * smooth(5.1, 11., width) * rim
    lower -= .12 * nose * falloff(width - 7., 4.) * smooth(-109., -104., depth)
    # Roll the paired domes of the tip into a single light-catching plane.
    apex = falloff(width, 8.65) * falloff(z + 4.4, 8.9)
    # Round the two corners into the opening. Keep the septal base and
    # the deep lining fixed, letting the small central arch rise between them.
    centre = width - 7.6
    margin = nose * arch * falloff(z + 12.85, 3.48) * falloff(depth + 109.1, 5.32)
    margin *= smooth(2.3, 4.9, width) * smooth(14., 10., width)
    # Round the entrance in section. Keep tangential compression gentle
    # near the septum so the inner corner does not end in a straight slit.
    crown = falloff(centre, 2.21)
    lower += margin * (.481 - 1.74 * crown)
    narrow += (.100 * centre - .22) * margin
    # The cheek-side wing turns back more gradually than the septum.
    # Round the outside wall below the highlight without pinching the lumen.
    wing = nose * falloff(width - 12.6, 4.23) * falloff(z + 10.0, 4.92) * arch
    narrow += .727 * wing
    lower -= .045 * wing
    lower += .196 * nose * crown * smooth(-106., -102., depth)
    # Distribute the projection over the cartilage instead of sharpening
    # the midline. Lift the dorsum slightly, clear of the alar rim.
    push = nose * rim * (.12 * falloff(width, 7.) - .79 * apex) - .582 * wing
    lower -= .46 * nose * rim * apex * smooth(-12., -6., z)
    lower += .203 * rim * nose * falloff(width, 8.8) - .228 * arch * nose * ala
    # Ease the septum into the floor. Translate both openings as a
    # whole rather than stretching the curved edges into long slits.
    floor = nose * smooth(-101., -108., depth) * smooth(-5., -10., z)
    pad = floor * falloff(width, 4.25)
    # The outer corner rolls down towards the cheek. Lift the inner
    # return and deepen the upper margin to soften the diagonal slit.
    lower += 1.21 * floor * falloff(width - 11.1, 3.62) - 1.76 * pad
    opening = floor * falloff(centre, 3.56)
    lower -= .53 * opening * smooth(-111., -105., depth)
    push += .45 * opening * smooth(-110., -104., depth)
    # Keep a soft, shallow roll where the lower rim meets the upper
    # lip. Spread the return in depth so it rounds under the side light.
    lining = smooth(-100., -106., depth) * smooth(-118., -112., depth)
    lining *= falloff(centre, 4.3) * smooth(2.5, 6., width)
    lower += .785 * lining * smooth(-11.8, -15.8, z) * smooth(-20., -16., z)
    lower -= .55 * lining * falloff(z + 6.2, 2.71)
    push += .77 * pad
    narrow -= 1.20 * nose * arch * smooth(0., 4.5, width) * smooth(17., 12., width)
    return np.column_stack((-np.sign(x) * narrow, push, -lower)) * .001


def polish(points, triangles):
    """Relax the change of direction below the cheekbone without shifting the mouth.

    Limit relaxation to the original surface normal so the UV chart does not crawl
    tangentially down the jaw. Compute it once in the resting pose, before animation.
    """
    x, depth, z = (points * 1000.).T
    width = np.abs(x)
    jaw = smooth(18., 38., width) * smooth(-4., -32., z) * smooth(-78., -57., z)
    jaw *= smooth(-27., -53., depth) * smooth(71., 54., width)
    nose = smooth(21., 13., width) * smooth(-16., -10., z) * smooth(20., 0., z)
    chin = smooth(-42., -52., z) * smooth(-86., -64., z) * smooth(38., 15., width)
    chin *= smooth(-57., -89., depth)
    amount = np.maximum(.61 * jaw, .54 * nose * smooth(-104., -112., depth))
    # Smooth the underside as well as the dome. A narrow strip of the
    # alar roll faces away from the main light even in a frontal view.
    roll = falloff(width - 8.1, 5.4) * falloff(z + 12., 3.9)
    roll *= smooth(-98., -106., depth) * smooth(-18., -14., z)
    # The transition onto the inner wall is visible through the opening.
    # Relax the corners more than the crown to preserve the opening height.
    corner = falloff(width - 5.3, 1.8) + falloff(width - 10.6, 2.1)
    amount = np.maximum(amount, (.65 + .19 * corner) * roll)
    amount = np.maximum(amount, .43 * chin)
    return normal_offset(points, triangles, amount, steps=8)


def normal_offset(points, triangles, amount, *, steps):
    """Relax a surface along its normals, leaving the surrounding chart and joints fixed."""
    selected = np.flatnonzero(amount)
    faces = triangles[np.any(amount[triangles] > 0, axis=1)]
    a, b, c = points[faces].transpose(1, 0, 2)
    area = np.cross(b - a, c - a)
    normals = np.zeros_like(points)
    for index in faces.T:
        np.add.at(normals, index, area)
    direction = normals[selected]
    length = np.linalg.norm(direction, axis=1, keepdims=True)
    if not len(length) or not np.all(length > 1.e-10):
        raise ValueError("Incomplete skin surface")
    direction /= length
    edges = np.unique(np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)), axis=0)
    start, end = np.vstack((edges, edges[:, ::-1])).T
    count = np.bincount(start)[selected, None]
    result = points.copy()
    for _ in range(steps):
        step = np.zeros_like(result)
        np.add.at(step, start, result[end] - result[start])
        normal_step = np.sum(direction * step[selected], axis=1, keepdims=True)
        result[selected] += direction * (normal_step * amount[selected, None] / count)
    return result - points
