"""Shape the travelling cuffs and the raised, wind-filled sleeves at the river."""

import numpy as np

from .loom import smooth


def _wrist_plane(y, z):
    """Signed distance in metres from the wrist of the fitted H figure."""
    return .695 * (.127 + y) - .719 * (z + .572)


def _relax_rings(grid, weight):
    for _ in range(3):
        grid += weight[:, :, None] * (np.roll(grid, 1, axis=1) + np.roll(grid, -1, axis=1) - 2 * grid)


def open_bell(grid, cap_rows):
    """Spread the sleeve opening across the wrist and relax the return.

    In the fitted pose, the hand leaves the cuff obliquely. Signed distance
    from the wrist plane separates the lip over the knuckles from the silk
    hanging underneath. The armhole and the entire sleeve cap stay still.
    """
    if (grid.ndim != 3 or grid.shape[-1] != 3 or grid.shape[1] < 8 or not np.isfinite(grid).all()
            or cap_rows < 2 or len(grid) < cap_rows + 20):
        raise ValueError("Expected a fitted sleeve and its cap")
    row = np.arange(len(grid))[:, None]
    x, y, z = np.moveaxis(grid, -1, 0)
    distance = _wrist_plane(y, z)
    radius = np.abs(x)
    outer = smooth(.274, .338, radius)
    reach = smooth(-.288, -.662, z) * smooth(cap_rows - 1, cap_rows + 14, row)
    loose = smooth(-.612, -.905, z)
    front = smooth(.031, -.065, distance) * smooth(.201, .274, radius)
    back = smooth(.162, .269, distance)
    side = smooth(-.058, .008, distance) * smooth(.173, .062, distance)
    x += np.sign(x) * reach * (.091 * outer + .064 * loose)
    y += reach * (.021 * back - .041 * front)
    z += reach * (.029 * front - .009 * side * outer)

    # The last few gathers double back. Let each one fall towards a
    # smooth closed rim, easing out of the gathered shaft under the elbow.
    end = grid[cap_rows + 11:]
    rim = end[-1].copy()
    for _ in range(4):
        rim += .21 * (np.roll(rim, 1, axis=0) + np.roll(rim, -1, axis=0) - 2 * rim)
    t = np.linspace(0., 1., len(end))[:, None, None]
    line = end[0] * (1. - t) + rim * t
    end += smooth(0., .55, t) * (line - end)
    # The bias folds run outwards below the elbow. Shift both layers of
    # the hanging silk together where the back lip doubles over the front.
    across = np.abs(x)
    free = smooth(cap_rows + 1, cap_rows + 20, row)
    near = smooth(.280, .374, across)
    under = smooth(.082, .237, distance)
    along = free * (near + .5 * under)
    phase = 68 * across + 36 * y + 4.1 * np.sin(8. * z + .38)
    pleat = np.sin(phase) + .32 * np.cos(1.75 * phase + 7.3 * z)
    x += .0044 * np.sign(x) * along * pleat
    y -= .008 * along * pleat
    z -= .008 * along * np.sin(41 * across - 17 * y - 9 * z)
    _relax_rings(grid, .18 * free)
    _shape_return(grid, smooth(cap_rows + 1, len(grid) - 2, row))


def _shape_return(grid, reach):
    """Keep both sides of the doubled cuff on one continuous displacement field."""
    x, y, z = np.moveaxis(grid, -1, 0)
    radius = np.abs(x)
    lip = _wrist_plane(y, z)
    knuckles = reach * smooth(.352, .028, lip)
    edge = smooth(.277, .378, radius)
    # Pull the outer corner away from the hand and let the upper arc
    # hang over the back of the wrist.
    x += np.sign(x) * knuckles * (.067 * edge - .007)
    y -= knuckles * (.011 + .018 * (1. - edge))
    z -= knuckles * (.032 * edge + .002)
    # A falling tuck eases round the outer corner. Its two branches taper
    # back to a common height where the cloth turns into the lining.
    bias = .57 * np.abs(x) - .38 * y + .36 * z
    wave = pin((bias - .025) / .027) - .55 * pin((bias + .095) / .037)
    tuck = reach * smooth(.22, .326, radius) * wave
    x += np.sign(x) * .007 * tuck
    y -= .014 * tuck
    z -= .011 * tuck
    # Below the wrist the silk returns in a single, soft hanging fold.
    # Keep the continuation of the rolled edge clear of the palm.
    _relax_rings(grid, .209 * reach * smooth(.064, .185, lip))


def pin(distance):
    """The light-catching ridge, with a narrower return fold on its hanging side."""
    return np.exp(-distance**2) - .42 * np.exp(-((distance + 1.31) / .86)**2)


def ease(grid, motion, free):
    """Limit short-range distortion along each yarn and in both bias directions.

    The support points, turned edges and opening are fixed. Share the excess
    between the two free ends of each segment. This also protects the tight
    underside of the fold, where several columns are only millimetres apart.
    """
    index = np.arange(grid.shape[0] * grid.shape[1]).reshape(grid.shape[:2])
    after = np.roll(index, -1, axis=1)
    segments = ((index, after), (index[:-1], index[1:]), (index[:-1], after[1:]), (after[:-1], index[1:]))
    a, b = (np.concatenate([x.ravel() for x in column]) for column in zip(*segments, strict=True))
    points = grid.reshape(-1, 3)
    delta = motion.reshape(-1, 3)
    enabled = free.ravel()
    active = enabled[a] | enabled[b]
    a, b = a[active], b[active]
    edges = points[b] - points[a]
    length2 = np.sum(edges**2, axis=1)
    if not len(length2) or np.min(length2) < 1.e-12:
        raise ValueError("Zero-length sleeve edge")
    for _ in range(32):
        difference = delta[b] - delta[a]
        compression = -np.sum(edges * difference, axis=1) / length2
        gradient = np.sqrt(np.sum(difference**2, axis=1) / length2)
        # Dampen the component along the original edge before reducing
        # the perpendicular bend that produces the visible ridge.
        excess = np.maximum(compression / .16, gradient / .61)
        use = excess > 1.
        if not np.any(use):
            break
        amount = (1. - 1. / excess[use])[:, None]
        i, j = a[use], b[use]
        correction = amount * difference[use]
        counts = np.bincount(np.r_[i, j], minlength=len(delta))
        change = np.zeros_like(delta)
        np.add.at(change, i, correction)
        np.add.at(change, j, -correction)
        adjust = enabled & (counts > 0)
        delta[adjust] += .48 * change[adjust] / counts[adjust, None]
    formed = edges + delta[b] - delta[a]
    stretch = np.sum(formed**2, axis=1) / length2
    if stretch.min() < .70**2 or stretch.max() > 1.72**2:
        raise ValueError("Overstretched fold on the outer sleeve")


def corners(grid, *, closed=True):
    """Include the closing seam on a tube. Leave the two edges of a flat strip separate."""
    quad = np.stack((grid[:-1], np.roll(grid[:-1], -1, 1), np.roll(grid[1:], -1, 1), grid[1:]), axis=2)
    if not closed:
        quad = quad[:, :-1]
    edges = np.roll(quad, -1, axis=2) - quad
    normal = np.cross(edges, np.roll(edges, -1, axis=2))
    length = np.linalg.norm(normal, axis=-1, keepdims=True)
    if not np.isfinite(length).all() or np.min(length) < 1.e-10:
        raise ValueError("Collapsed fabric corner")
    return normal / length


def check_panels(grid, name, *, closed=True):
    """Reject a pinched or bow-tied quad before Blender and USD choose a diagonal."""
    normals = corners(grid, closed=closed)
    facing = (normals * np.roll(normals, 1, axis=2)).sum(axis=-1)
    if facing.min() <= 0:
        row, column, corner = np.unravel_index(facing.argmin(), facing.shape)
        raise ValueError(f"Twisted panel in {name} at row {row}, column {column}, corner {corner}")


def check_facing(original, folded):
    """Test both triangulations. Neither diagonal may fold a face back through the panel."""
    cosine = (corners(original) * corners(folded)).sum(axis=-1)
    if cosine.min() < .18:
        raise ValueError(f"Overturned sleeve at {np.unravel_index(cosine.argmin(), cosine.shape)}")


def _check_pattern(grid):
    if grid.ndim != 3 or grid.shape[2] != 3 or min(grid.shape[:2]) < 32 or not np.isfinite(grid).all():
        raise ValueError("Expected a finite sleeve grid including the cuff return")


def gather(grid, side):
    """The warp runs round the elbow towards the wrist. Work on the free outer panel only."""
    _check_pattern(grid)
    if side not in ("R", "L"):
        raise ValueError(f"Unknown sleeve side {side}")
    rows, columns, _ = grid.shape
    u = np.arange(rows)[:, None] / (rows - 4)
    v = (np.arange(columns)[None, :] / columns + .5) % 1 - .5
    release = smooth(.07, .178, u) * smooth(.936, .747, u)
    face = smooth(-.246, -.132, v) * smooth(.248, .15, v)
    # The pleats curve over the upper arm, meet the elbow, then fan away from the raised wrist.
    turn = .5 + .5 * np.cos(2 * np.pi * (u - .55))
    upper = .076 + .046 * (1 - turn) + .02 * np.sin(7 * u)
    length = .014 * pin((v - upper) / .029) * smooth(.74, .47, u)
    length += .012 * pin((v - .032 - .05 * (1 - turn)) / .035) * smooth(.44, .76, u)
    length += .021 * pin((v + .034 - .085 * (1 - turn) - .009 * np.sin(11 * u)) / .038)
    length += .017 * pin((v + .119 - .161 * (1 - turn)) / .032) * smooth(.23, .34, u)
    # Below the flexure a pair of cross-grain creases die out into the billow.
    lower = .013 * pin((u - .280 - .45 * v + 1.71 * v**2) / .048)
    lower += .018 * pin((u - .827 + .78 * v) / .048) * smooth(-.128, .02, v)
    lower *= smooth(.217, .091, v)
    sign = -1 if side == "R" else 1
    throat = .013 * pin((u - .134 + .48 * v) / .031) * smooth(.048, -.078, v)
    throat += .014 * pin((u - .22 - .28 * v) / .034) * smooth(-.18, .0, v)
    elbow = .018 * pin((u - .626 - .81 * v + 3.43 * v**2) / .038)
    elbow += .012 * pin((u - .508 + .73 * v) / .034) * smooth(.069, -.041, v)
    elbow *= smooth(-.169, -.076, v)
    hang = .02 * pin((v - .014 + .135 * u - .121 * u**2) / .022) * np.exp(-((u - .562) / .182)**2)
    pull = .026 * pin((v + .088 + .241 * (.637 - u)) / .029) * np.exp(-((u - .681) / .134)**2)
    if side == "L":
        release *= smooth(.682, .49, u)
    height = release * face * (1.14 * length + lower + throat + elbow + hang + pull) * (.39 if side == "L" else 1.)
    motion = np.zeros_like(grid)
    motion[:, :, 1] = -height
    motion[:, :, 0] = sign * (.48 - .76 * u) * height
    ease(grid, motion, release * face > 0)
    check_facing(grid, grid + motion)
    grid += motion


# Endpoints in the plane of the folded arm (in metres), bow, width and height.
# The first group fans from the shoulder into the elbow. The longer pleats
# between the elbow and wrist open out across the trailing corner.
RIVERSIDE = (
    (-.104, 1.339, -.048, 1.123, .019, .022, .019),
    (-.067, 1.325, .009, 1.163, .021, .019, .022),
    (-.039, 1.332, .071, 1.197, .013, .019, .017),
    (-.093, 1.271, .028, 1.178, -.012, .014, .012),
    (-.066, 1.224, .075, 1.146, -.018, .021, .024),
    (-.095, 1.147, .100, 1.119, -.028, .014, .015),
    (.143, 1.304, .029, 1.107, -.012, .016, .016),
    (.158, 1.305, .122, 1.073, .019, .024, .020),
    (.177, 1.241, -.108, 1.093, .033, .022, .026),
    (.169, 1.206, -.163, 1.025, .028, .018, .024),
    (.135, 1.135, -.174, .971, .014, .031, .026),
    (.156, 1.087, -.224, .918, .035, .016, .013),
    (.081, 1.023, -.211, .912, -.019, .030, .025),
    (.002, 1.012, -.245, .858, -.041, .033, .018),
    # Two shallower returns ease out of the main elbow fold towards the
    # hem. Their ends stop inside the panel, away from the turning edge.
    (.104, 1.168, -.141, 1.059, -.019, .015, .0125),
    (.059, 1.055, -.184, .973, -.026, .018, .012),
)


def tension(width, height, ridges):
    result = np.zeros(np.broadcast(width, height).shape)
    for x0, z0, x1, z1, bow, radius, depth in ridges:
        dx, dz = x1 - x0, z1 - z0
        x, z = width - x0, height - z0
        t = np.clip((x * dx + z * dz) / (dx**2 + dz**2), 0, 1)
        arch = 4 * t * (1 - t)
        v = (dx * z - dz * x) / np.hypot(dx, dz) - bow * arch
        result += depth * arch**1.48 * pin(v / (radius * (.67 + .33 * arch)))
    return result


# The travelling sleeve opens from a much narrower cap. Positions and
# widths here are fractions along the warp and around a section of the arm.
# The crest heights remain in metres.
TRAVELLING = (
    (.105, .478, .620, .556, .049, .038, .007),
    (.086, .598, .582, .655, -.015, .027, .009),
    (.148, .680, .548, .709, -.024, .023, .006),
    (.173, .586, .387, .762, .028, .024, .008),
    (.302, .745, .617, .481, .035, .031, .012),
    (.443, .758, .643, .552, .013, .021, .009),
    (.490, .541, .904, .658, -.045, .034, .019),
    (.735, .728, .877, .417, .064, .024, .011),
    (.524, .481, .879, .392, .032, .031, .018),
    (.573, .394, .964, .221, .007, .038, .013),
    (.429, .231, .928, .315, -.074, .023, .012),
)


def pull_seams(rings):
    """Follow the outer sleeve from the shoulder to the cuff, clear of the inside of the elbow."""
    _check_pattern(rings)
    along = np.linspace(0., 1., len(rings))[:, None]
    around = np.arange(rings.shape[1])[None, :] / rings.shape[1]
    outer = smooth(.155, .291, around) * smooth(.817, .711, around)
    free = smooth(.124, .316, along) * smooth(1., .868, along) * outer
    ridge = tension(along, around, TRAVELLING)
    # Keep the existing fit as the inner envelope of every fold.
    lift = .5 * (ridge + np.hypot(ridge, .002))
    radial = rings - rings.mean(axis=1, keepdims=True)
    radial[:, :, 2] *= .53
    radius = np.linalg.norm(radial, axis=2)
    if radius.min() < 1.e-7:
        raise ValueError("Pinched fold at the centre of the sleeve")
    shift = radial * (lift * free / radius)[:, :, None]
    ease(rings, shift, free > 0.)
    check_facing(rings, rings + shift)
    rings += shift


# Axes of the folded right arm in the fitted performance. The vertical
# sections through the elbow and the wrist share this horizontal plane.
ALONG = (.907, -.42)
OUTWARD = (-.42, -.907)

# Nine courses of edging precede the mouth, then three fold inside.
# Each piping line specifies its offset from the lip and the share of
# excess width to take from its first side. Hold both sides of the lip.
TRIM_ROWS = 9
PIPING = ((-8, .5), (-1, 1.), (1, 0.))


def kneeling_hem(columns):
    """Old hemp folded over both shins. Metres in the Z-up rig's rest frame.

    The open skirt would pool through the floor when the hips drop.
    The top follows the existing waistband. Short folds spread across
    the knees and finish in one continuous, slightly uneven contact ring.
    """
    if columns < 48:
        raise ValueError("Insufficient pleats for the kneeling hem")
    angle = np.linspace(0., 2 * np.pi, columns, endpoint=False)
    u = np.linspace(0., 1., 41)[:, None]
    knee = smooth(.28, .85, u)
    pool = smooth(.74, .99, u)
    roundness = smooth(.12, .59, u)
    phase = 12 * angle + .75 * np.sin(3 * angle + 3.3 * u) + 1.7 * u
    fold = (.003 + .013 * roundness) * (np.sin(phase) + .31 * np.sin(2 * phase + .7))
    # A pair of wide bias folds runs diagonally towards the sides. The
    # return softens where the underside of the pleat meets the floor.
    bias = 7 * angle + 10 * u + .62 * np.sin(5 * angle - 4 * u)
    fold += .012 * knee * np.sin(bias)
    fold += .007 * roundness * np.sin(4 * angle - 5 * u) * (1 - .63 * pool)
    width = .132 + .041 * roundness + .049 * knee + .049 * pool
    radius = .114 + .051 * roundness + .159 * knee + .043 * pool
    x = -(width + fold) * np.sin(angle)
    y = -.036 + .086 * knee - (radius + fold) * np.cos(angle)
    # The knees hold up the leading quadrant. Take the excess cloth
    # into diagonal wrinkles that flatten at the boards.
    held = smooth(-.22, .95, np.cos(angle))
    gathered = np.sin(np.pi * u) * (.075 * held + .013 * np.sin(5 * angle + 11 * u))
    z = 1.147 - .627 * u + gathered + .003 * pool * np.cos(7 * angle)
    cloth = np.stack((x, y, z), axis=2)
    check_panels(cloth, "kneeling skirt")
    waist = 1. - smooth(.04, .41, u)
    edge = smooth(.39, .85, u)
    weights = np.broadcast_to(np.dstack((waist, 1. - waist - edge, edge)), cloth.shape)
    return cloth, weights


def skirt_returns(rings, edge):
    """Split the hem influence into a fixed centre and two soft side returns.

    Only the sides can lag behind the wearer. Keep the front of the skirt
    on the shins and the back seam on the original hem control.
    """
    x = rings[..., 0]
    fullness = smooth(.036, .218, np.abs(x))
    free = edge * fullness
    return edge - free, np.where(x > 0, free, 0.), np.where(x < 0, free, 0.)


def kneeling_panels(rings, weights):
    """Gather the cloth above the shins while the shoulder passes the knee.

    The first column is the centre front of the skirt. Feather the tuck
    around both legs and leave the whole ground ring on the original hem.
    Split only the hem weight so no vertex needs a fifth influence.
    """
    if weights.shape != rings.shape or rings.ndim != 3 or rings.shape[2] != 3:
        raise ValueError("Expected matching skirt rings and weights")
    courses, columns, _ = rings.shape
    u = np.linspace(0., 1., courses)[:, None]
    front = np.cos(np.arange(columns) * (2 * np.pi / columns))
    waist, lap, edge = np.moveaxis(weights, 2, 0)
    tuck = edge * smooth(.42, .62, u) * smooth(1., .738, u) * smooth(-.65, .56, front)
    centre, left, right = skirt_returns(rings, edge - tuck)
    return {"root": waist, "Kneel_lap": lap, "Kneel_hem": centre,
            "Kneel_tuck": tuck, "Fan_L": left, "Fan_R": right}


def hanging_sleeve(t):
    """Follow the forearm at both seams while freeing the elbow pocket.

    Interpolate on the same cloth courses for the patch and the underlying
    sleeve. The cuff return, including all courses beyond 1, stays rigid.
    """
    cap = 1 - smooth(.07, .29, t)
    forearm = smooth(.39, .64, t)
    drape = forearm * smooth(.96, .69, t)
    return cap, 1 - cap - forearm, forearm - drape, drape


def fan(grid):
    """Open the hanging corner along the wind, keeping both layers of the cuff free."""
    _check_pattern(grid)
    z = grid[:, :, 2]
    u = grid[:, :, :2] @ ALONG
    row = np.arange(len(grid))[:, None]
    loose = smooth(6, 15, row) * smooth(len(grid) - 9, len(grid) - 21, row)
    section = (np.arange(grid.shape[1]) / grid.shape[1] + .5) % 1 - .5
    # The ridges end before the underside turns away at a quarter turn.
    # Extending the pleats through this turn would fold the narrow panels back.
    outer = smooth(.274, .105, section) * smooth(-.219, -.063, section)
    pleat = tension(u, z, RIVERSIDE) * loose * smooth(.208, .147, u) * outer
    # A narrow course carries less spare cloth. Cap the ridge height in
    # proportion to its circumference before distributing the local strain.
    circumference = np.linalg.norm(grid - np.roll(grid, 1, axis=1), axis=2).sum(axis=1)
    if np.any(circumference < 1.e-5):
        raise ValueError("Collapsed sleeve ring")
    allowance = .072 * circumference[:, None]
    press = np.zeros_like(grid)
    press[:, :, :2] = (.96 * allowance * np.tanh(pleat / allowance))[:, :, None] * OUTWARD
    if np.any(pleat):
        ease(grid, press, pleat != 0.)
    wing = grid + press
    free = smooth(0, 9, row) * smooth(len(grid) - 4, len(grid) - 9, row)
    stream = free * smooth(1.17, .731, z) * smooth(-.032, -.303, u)
    drop = free * smooth(1.084, .694, z)
    sweep = loose * smooth(1.233, .876, z) * smooth(.102, -.137, u)
    # Retain slack below the elbow. Stretching the entire bias into the
    # wind makes the corner a straight extension of the forearm.
    wing[:, :, :2] -= (.087 * stream + .073 * drop + .044 * sweep)[:, :, None] * ALONG
    hem = free * smooth(-.116, -.578, wing[:, :, :2] @ ALONG) * smooth(1.292, 1.082, z)
    wing[:, :, 2] += .031 * hem + .012 * stream * np.sin(11.4 * u + 1.3 * z)
    check_facing(grid, wing)
    check_panels(wing, "windswept sleeve")
    return wing


def billow(height, along):
    """Wind pressure below the elbow, in the plane of the silk.

    The shoulder, inner cuff and hand stay sewn in. The broad middle
    bows out before the much lighter corner curls up. Both faces of a
    fold follow the same displacement, including at the closing seam.
    """
    loose = smooth(1.205, .878, height) * smooth(.113, -.151, along)
    belly = loose * smooth(.627, .974, height)
    tip = loose * smooth(.968, .626, height)
    # The hem turns up after the heavier belly has fallen. Keep the
    # second, finer ridge in phase around both sides of the closed tube.
    bias = 13.8 * along + 5.85 * (height - .83)
    # A broad diagonal valley separates the rolling edge from the elbow.
    valley = np.sin(bias + 2.08) + .09 * np.cos(2 * bias - .43)
    lift = .079 * tip + .023 * belly * valley
    spread = .121 * belly + .078 * tip
    return spread, lift


def trailing_fold(grid):
    """Take the weight of the loose sleeve into the downwind corner."""
    _check_pattern(grid)
    u = grid[:, :, :2] @ ALONG - .155
    z = grid[:, :, 2] - 1.165
    run = -.8 * u - .6 * z
    cross = .6 * u - .8 * z
    free = smooth(.170, .69, run)
    fold = .344 * free * cross
    drift = free * .018
    wing = grid.copy()
    wing[:, :, :2] -= (.6 * fold + drift)[:, :, None] * ALONG
    wing[:, :, 2] += .8 * fold + .012 * free
    # Lift the return below the elbow and let the weighted hem fall
    # before it curls back. Carry the ridge around the whole closed ring.
    wave = 15.9 * run + 7.8 * cross
    wing[:, :, 2] += free * (.036 * np.sin(wave - .64) + .014 * np.cos(wave * 1.6))
    wing[:, :, :2] += (.014 * free * np.sin(wave + .76))[:, :, None] * OUTWARD
    # The heavier return hangs nearly straight beneath the elbow.
    # Rotate both faces of the loose bias together, then curl the last
    # course back into the wind. Coordinates are in the arm plane.
    hang = smooth(.161, .672, run)
    weight = hang * smooth(.28, .06, cross)
    wing[:, :, :2] += (.069 * weight)[:, :, None] * ALONG
    wing[:, :, 2] -= .066 * hang - .023 * free * np.sin(19. * run + 4. * cross)
    ripple = pin((cross + .05 + .038 * np.cos(10. * run)) / .039)
    wing[:, :, :2] += (.022 * free * ripple)[:, :, None] * OUTWARD
    # The corner now falls past the four loose belt ends. Carry both
    # layers forward at the low point without moving the elbow or cuff.
    wing[:, :, 1] -= .041 * smooth(.995, .689, wing[:, :, 2]) * smooth(.051, -.122, wing[:, :, 0])
    # Open the diamonds on the inside bend. The long bias courses have
    # nearly parallel edges here, so deforming only their four endpoints
    # would fold one of the triangles back into the lining.
    facing = -(grid[:, :, :2] @ OUTWARD)
    loose = smooth(.015, .142, run) * smooth(-.435, -.263, facing) * smooth(-.018, -.127, z)
    trim = len(grid) - 4 - TRIM_ROWS
    loose *= smooth(trim, trim - 4, np.arange(len(grid)))[:, None]
    for _ in range(8):
        neighbours = sum(np.roll(wing, step, axis=axis) for axis in (0, 1) for step in (-1, 1))
        wing += .20 * loose[:, :, None] * (neighbours - 4 * wing)
    along = wing[:, :, :2] @ ALONG
    span, lift = billow(wing[..., 2], along)
    # Height alone includes the underside of the armhole. Fade by
    # pattern course as well to protect the yoke and both cuff seams.
    row = np.arange(len(grid))[:, None]
    slack = smooth(5, 20, row) * smooth(trim + 4, trim - 5, row)
    wing[..., :2] -= (slack * span)[..., None] * ALONG
    wing[..., 2] += slack * lift
    check_facing(grid, wing)
    check_panels(wing, "trailing sleeve")
    return wing


def wrist_drop(grid, side):
    """Let the oversleeve fall away from the narrow wrist inset as the arms rise."""
    _check_pattern(grid)
    row = np.arange(len(grid))[:, None]
    z = grid[:, :, 2]
    sleeve = grid.copy()
    if side == "R":
        along = grid[:, :, :2] @ ALONG
        grip = smooth(.068, .178, along) * smooth(24, 41, row)
        fall = .096 * smooth(1.077, 1.387, z) * grip
        sleeve[:, :, :2] += (.43 * fall)[:, :, None] * OUTWARD
    elif side == "L":
        reach = smooth(6, 32, row) * smooth(65, 31, row)
        fall = .092 * smooth(1.079, 1.351, z) * reach
        sleeve[:, :, 0] += .158 * fall
    else:
        raise ValueError(f"Unknown playing sleeve {side}")
    sleeve[:, :, 2] -= fall
    check_facing(grid, sleeve)
    check_panels(sleeve, f"raised cuff {side}")
    return sleeve


def arm_wrap(grid, side):
    """Bias folds in the narrow silk between the rolled edge and the wrist.

    Work on entire rings in forearm space. The pressure is greatest
    towards the heel of the hand, fading out at the bound edge.
    """
    _check_pattern(grid)
    if side not in ("R", "L"):
        raise ValueError(f"Unknown playing arm {side}")
    sign = 1. if side == "R" else -1.
    rows, columns, _ = grid.shape
    t = np.arange(rows)[:, None] / (rows - 4)
    angle = 2 * np.pi * np.arange(columns) / columns
    bias = sign * np.cos(angle)
    elbow = pin((t - .449 - .068 * np.sin(angle)) / .052)
    gather = pin((t - .625 + .096 * bias + .037 * np.sin(2 * angle)) / .043)
    press = pin((t - .746 - .116 * bias + .033 * np.sin(angle)) / .037)
    cuff = pin((t - .881 - .063 * bias) / .029)
    freedom = smooth(.274, .50, t) * smooth(.968, .853, t)
    crest = .0018 * elbow + .0030 * gather + .00243 * press + .0018 * cuff
    # Measure locally so a flat section stays planar even away from the origin.
    radial = grid - grid[:, :1]
    radial -= radial.mean(axis=1, keepdims=True)
    width = np.linalg.norm(radial, axis=2)
    if np.any(width < 1.e-6):
        raise ValueError("Collapsed wrist section")
    sleeve = grid + radial * (freedom * crest / width)[:, :, None]
    check_facing(grid, sleeve)
    check_panels(sleeve, f"wrist lining {side}")
    return sleeve


def bound_edge(grid):
    """Redistribute courses between the azure hem and both narrow piping lines.

    A row at the dropped end of a bell can be several times wider than
    its neighbour above the wrist. Measure in the fitted pose, keeping
    the mouth and the returned edge on the same contact lines.
    """
    _check_pattern(grid)
    edge = grid.copy()
    lip = len(grid) - 4
    for offset, centre in PIPING:
        row = lip + offset
        direction = grid[row + 1] - grid[row]
        width = np.linalg.norm(direction, axis=1)
        if not np.all(width > 1.e-6):
            raise ValueError("Collapsed piping")
        excess = np.clip(1. - .0027 / width, 0., .78)
        pinch = direction * excess[:, None]
        edge[row] += centre * pinch
        edge[row + 1] -= (1. - centre) * pinch
    check_facing(grid, edge)
    check_panels(edge, "cuff binding")
    return edge
