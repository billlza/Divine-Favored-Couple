"""Shape the silk sash, its knot and the two ends of the tied loops in H space."""

import numpy as np

from . import folds
from .loom import FABRICS, smooth


def fit_sash(points, share=1.):
    """Take in the layers together, easing back out over the hips and underarm.

    Work in the common H-pattern coordinates. A uniform transverse squeeze
    on each horizontal slice preserves layer order, including the back of
    the bow. Let the upper sleeve follow the armhole only at the attachment.
    """
    x, y, z = points.T
    # The sash rises across the front. Bring its upper corners in with the
    # blouse, easing into the narrower skirt instead of flaring at the rim.
    # The neckline turns down at the front. Leave the shoulder blade free
    # above the back of the belt, which sits 23 mm lower than the front.
    release = -.32 + .023 * smooth(.016, -.109, y)
    pull = smooth(release, -.368, z) * smooth(-.679, -.466, z)
    taper = .246 - .054 * smooth(-.352, -.404, z)
    x *= 1. - taper * pull * share


# Pressed into the sash, the silk moves up towards the outer armhole.
# Endpoints, bow, half-width and depth in the fitted torso's metres.
TUCKS = (
    (.053, -.332, .129, -.215, -.009, .011, .0071),
    (.073, -.333, .15, -.258, .0077, .0081, .0075),
    (.074, -.329, .15, -.311, .0091, .0059, .0103),
    (.059, -.332, .148, -.351, .016, .0053, .0087),
    (.097, -.227, .136, -.298, .0071, .0063, .0045),
    (.043, -.14, .082, -.295, .012, .0089, .0055),
    (.059, -.149, .113, -.25, .0076, .0084, .0047),
)


# Tucks between the crossover and the arm seam, in metres above the front sash.
GATHERS = (
    (.016, -.008, .054, .112, -.004, .008, .0069),
    (.047, -.009, .108, .074, -.007, .009, .0101),
    (.072, -.006, .142, .043, .0015, .0097, .0092),
    (.094, .005, .144, .073, -.013, .0117, .0078),
    (.008, -.009, .005, .097, .004, .0058, .0048),
)


def tuck(points):
    """Draw the loose outer panels diagonally into the front of the sash."""
    x, y, z = points.T
    height = z + .337
    press = smooth(-.334, -.314, z) * smooth(-.21, -.284, z)
    press *= smooth(-.087, -.119, y) * smooth(.132, .11, np.abs(x))
    grain = np.abs(x) - .27 * height + np.sign(x) * .0048 * np.sin(41 * height)
    # Ease the crests on the far side of the cinched knot. A
    # full-height fold at the turn of the side seam would peak sharply.
    press *= .93 - .36 * smooth(.025, .102, x)
    tension = folds.tension(grain, height, GATHERS)
    y -= press * .5 * (tension + np.hypot(tension, .0016))


def pleat(points):
    """Ease the extra width into the sash. The two layers bend together.

    A group of creases rises from either side of the lacing. The crease
    spacing increases above the waist until it disappears below the facing.
    """
    x, y, z = points.T
    height = z + .337
    front = smooth(-.083, -.126, y) * smooth(.122, .087, np.abs(x))
    loose = smooth(0., .039, height) * smooth(.130, .046, height)
    fan = (x + .007 * np.sin(43 * x + 21 * height)) / (1. + 3.3 * height)
    ridge = .5 + .5 * np.cos(259 * fan + 1.3 * np.sin(68 * x + 25 * height))
    offset = .0041 * ridge**2 + .0015 * np.sin(332 * x - 43 * height + 1.2)
    y -= front * loose * (1.43 * offset + .0023)
    # The last two ridges transfer the pull of the lapel to the
    # shoulder without moving the armhole or the horizontal facing.
    lift = folds.tension(np.abs(x), z + .0053 * np.sin(38 * x + 7 * z), TUCKS)
    free = smooth(-.335, -.317, z) * smooth(-.144, -.179, z)
    # The cap lies further in at the top of the armhole.
    armscye = .117 + .022 * smooth(-.229, -.294, z)
    # Reserve the 57 mm facing and the 14 mm lapel turn on either side.
    free *= smooth(.071, .088, np.abs(x)) * smooth(armscye, armscye - .022, np.abs(x))
    free *= smooth(-.049, -.082, y)
    y -= free * .5 * (lift + np.hypot(lift, .0024))


def release(points):
    """Draw three lengths of cloth through the same broad gathers beneath the sash.

    Bend both panels through the same angle to preserve their spacing.
    Stop short of the metal drop, the knots and the walking hem.
    """
    x, y, z = points.T
    angle = np.arctan2(x, -.017 - y)
    radius = np.hypot(x, y + .017)
    under = smooth(-.443, -.629, z) * smooth(-1.444, -1.176, z)
    drop = smooth(-.504, -1.24, z)
    clasp = smooth(.312, .139, np.abs(angle - .35)) * smooth(-.679, -.587, z)
    # Keep the side folds close at the hip, where the sleeve swings in
    # between footfalls. Release the full width again below the hands.
    hip = smooth(.746, .968, np.abs(np.sin(angle))) * smooth(-.957, -.704, z)
    free = under * (1. - clasp) * (1. - hip)
    drift = .019 * np.sin(6. * angle - 3.4 * drop) + .012 * np.cos(10. * angle + 2.3 * drop)
    drift += .061 * np.cos(2. * angle + 3.4 * drop) + .084 * np.sin(angle + .34 - 3.1 * drop)
    phase = 12. * angle + 1.04 * np.sin(3. * angle + 1.7 * drop) - 1.18 * drop
    width = .008 * np.cos(phase) + .004 * np.sin(2. * phase + .952)
    width += .008 * np.sin(6. * angle + .61 * np.cos(5. * angle) + 1.36 * drop)
    # The pattern already makes room for a raised knee. Lift crests away
    # from that envelope and let the valleys return to it tangentially.
    width = .5 * (width + np.hypot(width, .003))
    angle += drift * free
    radius += width * free
    active = free > 0
    x[active] = radius[active] * np.sin(angle[active])
    y[active] = -.017 - radius[active] * np.cos(angle[active])


def sweep(points):
    """Open the lower panels and carry both hems and the ribbons in the same sweep."""
    release(points)
    x, y, z = points.T
    drop = smooth(-.71, -1.46, z)
    around = np.arctan2(x, -.017 - y)
    bias = .72 * drop + 1.13 * np.sin(2 * around)
    folds = .012 * np.cos(7 * around + bias) + .007 * np.sin(12 * around - 1.2 * drop)
    trail = .025 * (1 - np.cos(around))
    lift = smooth(-1.19, -1.42, z)
    scale = 1. + drop * (.072 + (folds + trail) / np.hypot(x, y))
    x *= scale
    y *= scale
    x -= .033 * drop ** 2
    # The two side panels swing closest to the ground as a foot swings
    # through. Take up the added flare at the sides and leave the back long.
    sides = np.sin(around) ** 4
    z += lift * (.025 * sides - .006 + .008 * np.sin(5 * around + .5 * bias) + .51 * folds)

    # Wind takes the loose hem to the same side as the ends of the sash.
    # The hem rises fastest at the exposed corner, leaving the front long.
    sail = smooth(-.625, -1.504, z)
    corner = smooth(-.087, -.357, x)
    reach = sail * (.016 + .091 * corner)
    x -= reach
    y += .024 * corner * sail
    z += .173 * corner**1.45 * sail**2


def _check_ends(ends):
    if (ends.ndim != 4 or ends.shape[0] != 3 or ends.shape[-1] != 3
            or min(ends.shape[1:3]) < 2 or not np.isfinite(ends).all()):
        raise ValueError("Expected three lengths of silk under the knot")


def loose_ends(ends):
    """Give the two returning ends separate cuts. Leave the longest fall intact."""
    _check_ends(ends)
    for index, length in enumerate((.090, .028)):
        strip = ends[index]
        across = np.linspace(-1., 1., strip.shape[1])[None, :]
        free = smooth(.102, .644, strip[0, :, 2] - strip[:, :, 2])
        roll = 1.2 + 1.7 * index + 6. * free
        strip[:, :, 2] += length * free
        strip[:, :, 1] -= free * (.014 + .004 * np.sin(roll) + .003 * across * np.cos(roll))
        strip[:, :, 0] += free * (.004 * np.cos(roll + .6))


def _front_path(path, drop):
    """Spread the two outer tails across the hip. Leave the upper turn under the loop."""
    # Use the axis of the gathers under the belt. The longer ends
    # pass over two different ridges in the pleated skirt.
    x, y = path[:, :, 0], path[:, :, 1]
    angle = np.arctan2(x, -.017 - y)
    radius = np.hypot(x, y + .017)
    if radius.min() < 1.e-5:
        raise ValueError("Belt end falls inside the waist")
    fan = smooth(.024, .236, drop) * smooth(.736, .362, drop)
    angle -= np.array([.134, .225, .16])[:, None] * fan
    angle[0] += .069 * smooth(.021, .081, drop[0]) * smooth(.28, .11, drop[0])
    angle[2] -= .187 * smooth(.016, .074, drop[2]) * smooth(.353, .133, drop[2])
    radius[1] += .023 * smooth(.097, .281, drop[1]) * smooth(.65, .409, drop[1])
    radius[2] += .02 * smooth(.199, .439, drop[2])
    x[:] = radius * np.sin(angle)
    y[:] = -.017 - radius * np.cos(angle)

    # Present the broad side of the middle strip and let the longest
    # turn edge-on as it clears the bow. Roll is relative to the skirt.
    angle[0] += .021 + .283 * smooth(.09, .298, drop[0]) + .09 * np.sin(17 * drop[0])
    angle[1] += .43 + .09 * np.cos(17 * drop[1])
    angle[2] += -.407 + .46 * smooth(.052, .231, drop[2]) + .072 * np.sin(26 * drop[2])
    return angle


def drape_front(ends, width):
    """Fit each row to the cut width perpendicular to the falling ribbon.

    The skirt's pleats can stretch a strip to twice its width. Keep the
    bias cut as a shift along the tangent and the roll across the strip.
    """
    _check_ends(ends)
    path = ends.mean(axis=2)
    drop = path[:, :1, 2] - path[:, :, 2]
    if not np.isfinite(width) or width <= 0. or np.any(np.diff(drop, axis=1) <= 1.e-6):
        raise ValueError("Invalid ribbon width or collapsed length")
    centred = ends - path[:, :, None]
    angle = _front_path(path, drop)
    across = np.stack((np.cos(angle), np.sin(angle), np.zeros_like(angle)), axis=-1)
    tangent = np.gradient(path, axis=1)
    tangent /= np.linalg.norm(tangent, axis=-1, keepdims=True)
    normal = np.cross(tangent, across)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    flat = np.cross(normal, tangent)
    bias = ends[:, :, 0, 2] - ends[:, :, -1, 2]
    edge = width * flat + bias[:, :, None] * tangent
    u = np.linspace(-1., 1., ends.shape[2])[None, None, :, None]
    roll = (.0009 + .0005 * np.cos(19 * drop))[:, :, None, None]
    strip = .5 * u * edge[:, :, None] + roll * (np.mean(u**2) - u**2) * normal[:, :, None]
    # Keep the gathered section and its original binding at the keeper.
    free = smooth(.022, .096, drop)[:, :, None, None]
    ends[:] = path[:, :, None] + centred + free * (strip - centred)


# Turn about the waist in pattern coordinates, before fitting the figure.
KNOT_TURN = .154


def gather(points, ribbon):
    """Gather the sash into the knot on the right. Keep the stone drop free on the left."""
    x, y, z = points.T
    azimuth = np.arctan2(x, -y)
    above = z + .40961
    if ribbon:
        local = azimuth + KNOT_TURN
        toward_knot = smooth(-1.07, -.496, local) * smooth(.19, -.42, local)
        # Keep the back edge fixed. Pull both selvedges into the knot at the front.
        slack = .00215 * np.sin(4 * azimuth + .34) + .0015 * np.sin(7 * azimuth)
        z += toward_knot * (.59 * slack - .47 * above)
        z += .0024 * np.sin(3. * azimuth - .09) * smooth(.04, .39, np.abs(azimuth))
        z -= .0016 * smooth(.11, .4, azimuth) * smooth(.89, .5, azimuth)
        lift = .0029 * smooth(.031, .002, np.abs(above)) * (.69 + .61 * np.sin(323 * above + 3 * azimuth))
        lift += .00084 * (1. + np.sin(6. * azimuth + 173 * above)) * smooth(.37, .78, np.abs(azimuth))
        lift *= 1 - smooth(-.91, -.72, local) * smooth(.12, -.08, local)
        lift += .00079 * toward_knot
    else:
        # Draw both faces of the double layer into a fold above the ribbon.
        # Follow the oblique wrap around the waist on both sides of the seam.
        height = .041 + .011 * np.sin(2 * azimuth + .61) + .005 * np.cos(5 * azimuth + .27)
        arch = np.exp(-((above - height) / .0128) ** 2)
        twist = .5 + .5 * np.cos(182 * above + 2.4 * np.sin(3 * azimuth - .16))
        top = smooth(.014, .029, above) * smooth(.077, .058, above)
        front = smooth(1.13, .623, np.abs(azimuth))
        lift = top * (.0025 + .00346 * twist + .0048 * arch)
        lift += front * smooth(.019, .036, above) * top * (.0041 + .0027 * np.cos(8. * azimuth + 141 * above + .56))
        z += (.0037 + .0026 * front) * top * np.sin(3 * azimuth + 58 * above)
    points[:, :2] *= 1 + (lift / np.hypot(x, y))[:, None]


def bias_knot(points):
    """Move the knot and all returning ends together, easing back to the skirt over the hip."""
    reach = smooth(-.663, -.443, points[:, 2])
    angle = KNOT_TURN * reach
    sine, cosine = np.sin(angle), np.cos(angle)
    # Move the gathering point along the pattern and turn the entire
    # fastening with it. Take up the difference from a circular waist.
    x = points[:, 0] - .019 * reach
    y = points[:, 1]
    points[:, 0] = cosine * x + sine * y
    points[:, 1] = cosine * y - sine * x - .00615 * reach


def _bight(pattern, sign, knot_size):
    """Turn one flat strip back through the keeper, with a different lay on each side."""
    tall, deep, wide = knot_size
    u = -sign * np.linspace(-1., 1., len(pattern))[:, None]
    angle = np.arange(pattern.shape[1]) * (2. * np.pi / pattern.shape[1])
    s = .5 - .5 * np.cos(angle)
    face = np.sin(angle)
    # The keeper covers the two short turns. Open up the width only
    # as the whole strip clears the lip of the knot.
    length = np.ptp(pattern[len(pattern) // 2, :, 0])
    if length <= .5 * wide + .028:
        raise ValueError("Ribbon shorter than the return fold")
    reach = .0034 + (1.254 + .013 * sign) * length * s
    free = smooth(.5 * wide + .0014, .5 * wide + .0354, reach)
    turn = smooth(.0066, .049, reach)
    breadth = (.44 * tall + .00898 * free) * u
    tilt = (.507 - .032 * sign) * turn
    fall = (.431 - .047 * sign) * smooth(.008, .022, reach) * (reach - .008)
    # A crisp fold at the outer end. The short side shows a little
    # more of the inside of the fold, as if turned by the trailing ribbon.
    hollow = np.tanh(3.46 * face)
    # The open bight shows a narrow crescent of daylight. Keep the
    # opposite return pressed against itself, with a small roll at its end.
    opening = .00522 if sign < 0. else -.00087
    gap = .41 * deep + opening * free * (1.55 - s)
    crown = np.sin(np.pi * s)
    # One long valley runs out of the centre and separates the two
    # tension ridges. The seam stays tucked into the turn at either end.
    crease = np.exp(-((u + .23 * np.sin(3.7 * s)) / .37) ** 2)
    fold = free * crown * (.00248 * (1 - u**2) + .00332 * np.sin(4.2 * u - 2.5 * s))
    fold -= .00184 * crease * free * crown
    depth = gap * hollow + fold
    bend = .618 if sign < 0. else .031
    twist = (.33 - .252 * sign + bend * np.sin(2.88 * s)) * turn
    front = .0007 + .0103 * turn + .0046 * crown * turn + depth * np.cos(twist) - breadth * np.sin(twist)
    height = depth * np.sin(twist) + breadth * np.cos(twist)
    rise = height * np.cos(tilt) - fall
    extension = reach + height * np.sin(tilt)
    loop = np.stack((extension, front, rise), axis=-1)
    # Round the change from the pinched root to the gathered ribbon.
    # Preserve the hidden fold and pressed edge at the opposite end.
    blend = .17 * smooth(.006, .019, reach) * smooth(.069, .051, reach)
    for _ in range(2):
        laplacian = np.roll(loop, 1, axis=1) + np.roll(loop, -1, axis=1) - 2. * loop
        loop += blend[None, :, None] * laplacian
    return loop


def draw_loops(points, knot_size, directions):
    """Thread each bight through its own end of the keeper, before skinning.

    Sample the two strips in the local axes of the knot. The seven courses
    across each strip stay continuous around the fold and back to the pinched end.
    """
    if (points.ndim != 4 or len(points) != 3 or points.shape[-1] != 3
            or points.shape[1] < 3 or points.shape[2] < 8 or len(directions) != 2 or set(directions) != {-1, 1}):
        raise ValueError("Expected a keeper and two opposed ribbon loops")
    if not np.isfinite(points).all() or not all(size > 0 and np.isfinite(size) for size in knot_size):
        raise ValueError("Invalid ribbon dimensions")
    _, deep, wide = knot_size
    knot = points[0]
    axis = (knot[-1] - knot[0]).mean(axis=0)
    if not np.isclose(np.linalg.norm(axis), wide) or not np.isclose(axis[2], 0):
        raise ValueError("The ribbon ends do not span the keeper")
    axis /= wide
    up = np.array((0., 0., 1.))
    out = np.cross(axis, up)
    centre = knot[[0, -1]].mean(axis=(0, 1))
    across = np.linspace(-1, 1, len(knot))[:, None]
    for loop, sign in zip(points[1:], directions, strict=True):
        frame = np.stack((sign * axis, out, up))
        local = (loop - centre) @ frame.T
        loop[:] = centre + _bight(local, sign, knot_size) @ frame

    # The wrap narrows as it is pulled over the bundle. Leave the
    # inner radii and both roots of the loops in place.
    knot -= (.155 * .5 * wide * across)[:, :, None] * axis
    # A small bias ridge follows the outer part of the wound silk.
    radial = (knot - centre) @ out
    level = (knot - centre) @ up
    outside = smooth(.001, deep, radial)
    ridge = np.cos(6.1 * across + 163 * level + .41)
    ridge += .3 * np.cos(9.6 * across - 246 * level - .34)
    knot += (.00211 * (1 - across ** 2) * ridge * outside)[:, :, None] * out
    knot -= (.29 * level * outside)[:, :, None] * axis
    # Allow for the three returning ends laid one over the next under the keeper.
    points += .0011 * out


def ribbon_uv(piece, pattern):
    """One continuous repeat down the length and a pair of selvedges across every strip."""
    index = piece.corners
    if piece.name == "tails":
        rows = pattern.TAIL_ACROSS
        across = index % rows
        length = piece.uv[:, 1] / FABRICS["Peacock"].scale
    elif piece.name == "bow":
        rows = pattern.BOW_ACROSS
        across = index // pattern.LOOP_GRID % rows
        length = closed_warp(piece, pattern.LOOP_GRID, 1)
    elif piece.name == "ribbon":
        rows = len(piece.points) // pattern.DRAWN.band_columns
        across = index // pattern.DRAWN.band_columns
        length = closed_warp(piece, pattern.DRAWN.band_columns, 8)
    else:
        raise ValueError(f"Not a ribbon strip: {piece.name}")
    return np.column_stack((length, across / (rows - 1)))


def closed_warp(piece, columns, repeats):
    """Measure each course and match its last stitch to the first one."""
    course = piece.corners // columns
    length = np.zeros(len(piece.points) // columns)
    np.maximum.at(length, course, piece.uv[:, 0])
    if not np.isfinite(length).all() or length.min() <= 0:
        raise ValueError(f"Missing course in {piece.name}")
    return repeats * piece.uv[:, 0] / length[course]
