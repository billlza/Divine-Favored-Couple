"""Fit the guide and the cross sections of a strip, keeping the sculpt's endpoints and UV layout."""

import numpy as np

from .loom import smooth


def direction(vector):
    length = np.linalg.norm(vector, axis=-1, keepdims=True)
    if not np.isfinite(length).all() or np.any(length < 1.e-9):
        raise ValueError("Collapsed or non-finite hair segment")
    return vector / length


def lashes(rest, shut, radii, *, upper):
    """Keep a fixed attachment and the same taper in the open and closed sculpts."""
    if rest.shape != shut.shape or radii.shape != rest.shape[:2] or rest.shape[1] < 3:
        raise ValueError("Incomplete lash correspondence")
    rng = np.random.default_rng(733 if upper else 112)
    t = np.linspace(0., 1., rest.shape[1])
    thickness = rng.uniform(.81, 1.13, (len(rest), 1))
    # The lower row is a faint fringe. The denser upper fan also defines the lash line.
    density = 2.56 if upper else 1.26
    # Taper the tips sooner and vary the fan across the lid. Keep the
    # inner corner light, with a slightly fuller arch outside the iris.
    arc = smooth(.019, .033, np.abs(rest[:, :1, 0]))
    fan = .677 + .48 * arc if upper else .81 + .19 * arc
    width = radii * thickness * density * fan * (1. - .985 * smooth(.34, 1., t))
    # Keep the same length, sideways splay and curl for each lash through a blink.
    reach = rng.uniform(-.84, .75, (len(rest), 1, 1))
    tilt = rng.uniform(-1., 1., len(rest))
    drift = np.zeros((len(rest), 1, 3))
    drift[:, 0, 0] = (.000882 if upper else .00057) * tilt
    drift[:, 0, 2] = (.00097 if upper else -.00062) * np.abs(tilt)

    # Sweep the outer lashes laterally. The quadratic falloff below
    # leaves every follicle attached for the full blink.
    outer = arc[:, 0] * np.sign(rest[:, 0, 0])
    drift[:, 0, 0] += (.00222 if upper else .00126) * outer
    drift[:, 0, 2] += (.00157 if upper else -.00151) * arc[:, 0] * (.71 + .29 * tilt)

    # At the temple the longest lashes sweep down into the fringe at
    # quarter closure. Curl them closer to the lid, keeping the roots fixed.
    if upper:
        drift[:, 0, 1] += .00132 * smooth(.035, .043, np.abs(rest[:, 0, 0]))

    def extended(locks):
        return locks + (reach * (locks[:, -1:] - locks[:, -2:-1]) + drift) * (t**2)[None, :, None]

    return extended(rest), extended(shut), width


def falling_quads(points, faces, uv):
    """Draw each fan over its inner sheet. Keep the whole of a lock in one layer.

    Crossing a material boundary in the middle of a lock introduces a step
    in its reflection. At the brush ends, writing depth on a partially
    transparent edge can also hide darker hairs in a neighbouring strip.
    """
    if len(faces) < 4 or len(faces) % 2:
        raise ValueError("Expected a pair of sidelock fans")
    middle = len(faces) // 2

    def depth(group):
        # Distance from the fitted cheek ellipse. Weight the opaque part
        # of the fall more than the nearly transparent roots and tips.
        x, y, _ = points[group].mean(axis=1).T
        v = uv[group, 1].mean(axis=1)
        weight = smooth(.78, .38, v) * smooth(.007, .133, v)
        if not np.any(weight > 0):
            raise ValueError("Untapered sidelock")
        radius = (.825 * (np.abs(x) - .018)) ** 2 + (y + .022) ** 2
        return np.average(radius, weights=weight)

    panels, outer = [], []
    for sheet, *locks in (faces[:middle], faces[middle:]):
        if not len(sheet) or not len(locks[0]) or any(len(arc) != len(locks[0]) for arc in locks):
            raise ValueError("Unequal sidelock sections")
        panels.append(sheet)
        panels.extend(sorted(locks, key=depth))
        outer.extend([False] * len(sheet))
        outer.extend([True] * (len(locks) * len(locks[0])))
    return np.concatenate(panels), np.asarray(outer)


def fringe_samples(rows):
    """Spend more of the fixed guard-hair budget on the last bend above the lashes."""
    if not isinstance(rows, int) or rows < 5:
        raise ValueError("Need at least five forelock stations")
    # Keep every other row's worth of samples. Reserve one segment per
    # interval before distributing the surplus across the covered roots.
    count = (rows + 1) // 2
    step = 1. - np.linspace(1., 0., count) ** 2.12
    return np.arange(count) + np.rint((rows - count) * step).astype(int)


def wet_radii(radii, lengths, samples, bundle):
    """Let a wet lock emerge through the crown gradually, in millimetres of cut length.

    All four fibres in a clump part together. Stagger adjacent clumps so
    the entire sheet cannot appear across a single line above the brow.
    """
    if (radii.ndim != 1 or lengths.shape != radii.shape or not len(lengths)
            or not np.all(np.isfinite(radii) & (radii > 0.)) or not np.all(np.isfinite(lengths) & (lengths > 140.))
            or bundle < 1 or len(radii) % bundle or samples < 3):
        raise ValueError("Invalid wet bundle")
    t = np.linspace(0., 1., samples)
    run = lengths[:, None] * t
    clump = np.arange(len(lengths))[:, None] // bundle
    start = 52. + 12. * np.sin(2.39 * clump)
    visible = .021 + .915 * smooth(start, start + 75., run)
    taper = .96 + .08 * np.sin(9 * t) - .94 * t ** 1.65
    return radii[:, None] * visible * taper


def by_length(path, samples):
    """Space a lock by arc length. Extra columns such as radius follow their point."""
    if (path.ndim != 2 or path.shape[1] < 3 or len(path) < 2 or not np.isfinite(path).all()
            or not isinstance(samples, int) or samples < 2):
        raise ValueError("Invalid guide or sample count")
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path[:, :3], axis=0), axis=1))]
    if np.any(np.diff(arc) <= 0.):
        raise ValueError("Collapsed hair guide")
    distances = np.linspace(0., arc[-1], samples)
    return np.column_stack([np.interp(distances, arc, field) for field in path.T])


def loose_sides(curves, radii, *, samples=14):
    """Fit the full guard before redistributing its sections over the cheek.

    Guide intervals become much shorter below the jaw. Bending by index can
    reverse a tapered tip and leaves only a few straight edges above it.
    """
    if (curves.ndim != 3 or curves.shape[2] != 3 or curves.shape[:2] != radii.shape
            or not len(curves) or curves.shape[1] < 3 or not np.isfinite(curves).all()
            or not np.all(np.diff(curves[:, :, 2], axis=1) < 0) or not np.all(np.isfinite(radii) & (radii > 0))):
        raise ValueError("Expected descending cheek guides")
    z = curves[:, :, 2]
    drop = z[:, :1] - z
    t = drop / drop[:, -1:]
    phase = np.arange(len(curves))[:, None] * 2.39
    fall = smooth(.34, 1., t)
    cheek = smooth(.079, .041, z) * smooth(-.067, -.026, z)
    turn = fall * (.007 * np.sin(phase + 6.8 * t) - .004)
    result = curves.copy()
    result[:, :, 0] += np.sign(curves[:, :1, 0]) * (.0047 * cheek + turn)
    result[:, :, 1] -= (.012 + .005 * np.cos(phase - 7.2 * t)) * fall
    result[:, :, 2] += (.104 + .079 * np.cos(phase)) * drop[:, -1:] * fall
    jaw = smooth(.0, -.046, result[:, :, 2])
    result[:, :, 0] -= np.sign(curves[:, :1, 0]) * jaw * (.0107 + .0037 * np.cos(phase + 6.4 * t))
    result[:, :, 1] -= .0138 * jaw * smooth(-.104, -.044, result[:, :, 2])
    result[:, :, 1] += .71 * jaw * np.maximum(-.083 - result[:, :, 1], 0.)
    result[:, :, 2] += .248 * np.maximum(-result[:, :, 2], 0.)
    # A few loose locks on the windward outline stream away from the
    # ear. Adjacent strands share a bow but split again at the tip.
    outside = smooth(-.055, -.068, curves[:, :1, 0])
    escape = outside * smooth(.27, .89, np.cos(phase))
    drift = smooth(.16, .95, t) * (.061 + .022 * np.cos(phase + 5.3 * t))
    result[:, :, 0] -= escape * (drift + .021 * np.sin(np.pi * t))
    result[:, :, 1] += escape * .017 * smooth(.1, .85, t)
    # The original radii describe a clump in the full groom. At the cheek
    # these are individual hairs, tapering from the ear towards the collar.
    # Several nearly parallel guards overlap at the jaw. Decrease their
    # optical width together as they leave the much denser hair at the ear.
    taper = smooth(.225, .76, t)
    fibre = radii * (1.21 - (1.127 - .55 * escape) * taper)
    combined = np.concatenate((result, fibre[:, :, None]), axis=2)
    strands = np.stack([by_length(path, samples) for path in combined])
    # With even spacing a short relaxation rounds the cheek without
    # shifting either endpoint or moving the falloff of the radius.
    shape = strands[:, :, :3]
    for _ in range(2):
        shape[:, 1:-1] += .228 * (shape[:, 2:] + shape[:, :-2] - 2. * shape[:, 1:-1])
    return shape, strands[:, :, 3]


def loose_crown(curves):
    """Ease reversals near the knot. The shortest guides may turn back within one strand width."""
    steps = np.diff(curves, axis=1)
    along = direction(steps)
    bend = np.min(np.sum(along[:, 1:] * along[:, :-1], axis=2), axis=1)
    amount = smooth(.55, -.12, bend)[:, None, None]
    result = curves.copy()
    for _ in range(5):
        result[:, 1:-1] += .25 * amount * (result[:, :-2] - 2 * result[:, 1:-1] + result[:, 2:])
    # A short doubled-back tip needs to make steady progress into the bun.
    # Retain the longer arcs that rise naturally away from the cap.
    length = np.linalg.norm(steps, axis=2).sum(axis=1)
    reach = np.linalg.norm(curves[:, -1] - curves[:, 0], axis=1)
    weight = amount * smooth(.64, .46, reach / length)[:, None, None]
    u = np.linspace(0., 1., curves.shape[1])[None, :, None]
    chord = curves[:, :1] * (1. - u) + curves[:, -1:] * u
    result += .80 * weight * (chord - result)
    return result


def tuck_behind_ear(lock):
    """Turn the loose back lengths behind the ear and under the swept temple hair.

    The lowest guides emerge just above the pinna. Hold their first section
    against the head and turn the next few back towards the nape. Move both
    sides with the central guide, with a narrower breadth at the bend.
    """
    if lock.ndim != 3 or lock.shape[1:] != (3, 3) or len(lock) < 3 or not np.isfinite(lock).all():
        raise ValueError("Invalid back lock")
    x, y, z = lock[:, 1].T
    low = smooth(1.607, 1.574, z[0]) * smooth(.013, -.012, y[0]) * smooth(.051, .065, abs(x[0]))
    if not low:
        return
    length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(lock[:, 1], axis=0), axis=1))]
    curve = low * smooth(0., .034, length) * smooth(.116, .035, length)
    lock[:] -= .55 * (lock - lock[:, 1:2]) * curve[:, None, None]
    lock[:, :, 1] += .017 * curve[:, None]
    lock[:, :, 0] -= (.0086 * np.sign(x[0])) * curve[:, None]
    lock[:, :, 2] += .0039 * curve[:, None]


def crown_wisps(curves, centre):
    """Lift a few longer guards above the comb. Leave the roots and the tie in place."""
    if (curves.ndim != 3 or curves.shape[2] != 3 or not len(curves) or curves.shape[1] < 4
            or not np.isfinite(curves).all()):
        raise ValueError("Invalid crown strands")
    intervals = np.linalg.norm(np.diff(curves, axis=1), axis=2)
    if np.any(intervals <= 1.e-8):
        raise ValueError("Collapsed strand on the crown")
    distance = np.column_stack((np.zeros(len(curves)), np.cumsum(intervals, axis=1)))
    length = distance[:, -1:]
    along = distance / length
    outward = direction(curves - centre)
    curve = loose_crown(curves)
    phase = np.arange(len(curves))[:, None] * 2.397
    high = .5 + .5 * np.sin(phase)
    crest = .0045 + .0126 * high
    # The shorter strokes are already close to the silverwork.
    arch = np.sin(np.pi * along) * smooth(.038, .110, length)
    lift = crest * (1 + .18 * np.cos(5.3 * along + phase)) * arch
    curve[:, 1:-1] += lift[:, 1:-1, None] * outward[:, 1:-1]
    # Off the left temple the long guards lift out of the plume,
    # then turn back into the tied hair below the silver pin. The
    # return is shorter than the rise. Keep both attachments fixed.
    temple = smooth(-.045, -.072, curve[:, :1, 0]) * smooth(.082, .13, length)
    air = temple * (.26 + .74 * high)
    bow = smooth(.0, .31, along) * smooth(.83, .31, along)
    lift = air * bow
    # Wind lifts individual arches before they re-enter the knot. Use a
    # different lateral phase on each guide rather than a parallel fan.
    gust = lift * np.sin(10.4 * along + 1.41 * phase)
    curve[:, :, 0] -= lift * (.014 + .034 * high) + .008 * gust
    curve[:, :, 1] -= lift * (.008 + .01 * np.cos(phase))
    curve[:, :, 2] += lift * (.014 * np.sin(8. * along + phase) - .007) + .006 * gust
    # Re-space the windward guards over their longer arch. Spending
    # several stations inside the bun left a single sharp elbow in
    # the free, backlit span. Hold both ends of every strand fixed.
    for idx in np.flatnonzero(temple[:, 0] > 0.):
        uniform = by_length(curve[idx], len(along[idx]))
        curve[idx, 1:-1] += temple[idx, 0] * (uniform[1:-1] - curve[idx, 1:-1])
    for _ in range(4):
        curve[:, 1:-1] += .206 * (curve[:, :-2] - 2 * curve[:, 1:-1] + curve[:, 2:])
    return curve


def shoulder_sweep(points):
    """Bend the loose lengths behind the left shoulder, keeping the nape still.

    The lower guides travel on the tangent to the same circular arc, with
    a little more lift at the free ends. Work in the rig's bind frame.
    """
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError("Invalid long hair guides")
    x, y, z = points.T
    length = np.maximum(0., 1.498 - z)
    length *= 1. + .149 * smooth(.05, .47, length)
    radius, turn = .267, .692
    bend = np.minimum(length / radius, turn)
    free = np.maximum(0., length - radius * turn)
    side = radius * (1 - np.cos(bend)) + free * np.sin(turn)
    down = radius * np.sin(bend) + free * np.cos(turn)
    angle = .32 - .15 * smooth(.066, .43, length)
    loosen = smooth(.051, .382, length)
    roll = np.cos(26. * length - 8. * y)
    outward = .118 * x + .008 * roll + .0063 * np.sin(48. * x + 28. * length)
    rear = .012 * np.cos(32 * x + 17 * length)
    return np.column_stack((x - side * np.cos(angle) + loosen * outward,
                            y + side * np.sin(angle) + loosen * rear + .031 * smooth(.018, .243, length),
                            z + length - down))


def untwist(lock):
    """Retain every centre point. A short last segment can be narrower than the turn of its two edges."""
    across = direction(lock[:, 2] - lock[:, 0])
    turn = np.sum(across[1:] * across[:-1], axis=1)
    curl = smooth(.5, .15, turn)
    # Share turns steeper than sixty degrees over the neighbouring sections.
    bend = np.maximum(curl[1:], curl[:-1])[:, None, None]
    cross = lock - lock[:, 1:2]
    lock[1:-1] += .23 * bend * (cross[:-2] - 2 * cross[1:-1] + cross[2:])

    advance_tip(lock)


def advance_tip(lock):
    """Where either edge stalls, carry the previous section through to the tip."""
    step = lock[-1] - lock[-2]
    middle = step[1]
    length = float(middle @ middle)
    if not np.isfinite(length) or length < 1.e-12:
        raise ValueError("Collapsed centreline at the tip")
    progress = np.min(step @ middle) / length
    amount = smooth(.82, .22, progress)
    lock[-1, [0, 2]] += amount * (middle - step[[0, 2]])


def ease_tip(lock):
    """Spread a turn sharper than sixty degrees over the last two intervals of a windblown card."""
    before, after = direction(np.diff(lock[-3:, 1], axis=0))
    bend = smooth(.50, .02, before @ after)
    lock[-2] += bend * (.43 * lock[-3] + .57 * lock[-1] - lock[-2])


TIP_ROWS = 6


def tip_weights(centres, path):
    """Spread the lag across the bend without pinning the whole tip to one joint."""
    if (centres.ndim != 3 or centres.shape[1] != TIP_ROWS or not len(centres)
            or not np.isfinite(centres).all() or np.any(centres < 0.)
            or not np.allclose(centres.sum(axis=2), 1., rtol=0., atol=2.e-6)):
        raise ValueError("Invalid terminal joint weights")
    # Work in measured arc length. A cropped tip may have only a tenth
    # of the spacing of its neighbours. A full row of joint travel there
    # can turn the outer edge through the centre during a gust.
    if path.shape != (*centres.shape[:2], 3):
        raise ValueError("Mismatched terminal guide")
    steps = np.linalg.norm(np.diff(path, axis=1), axis=2)
    if not np.isfinite(steps).all() or np.any(steps <= 1.e-8):
        raise ValueError("Collapsed terminal guide")
    arc = np.cumsum(np.column_stack((np.zeros(len(steps)), steps)), axis=1)
    arc /= arc[:, -1:]
    # Integrate a speed ramp from one at the shaft to zero at the tip.
    # Sample the original weight field at these distances on each lock.
    sample = arc - .5 * arc**2
    first = np.sum(arc[:, None, 1:] <= sample[:, :, None], axis=2)
    lock = np.arange(len(arc))[:, None]
    low, high = arc[lock, first], arc[lock, first + 1]
    blend = ((sample - low) / (high - low))[:, :, None]
    return (1. - blend) * centres[lock, first] + blend * centres[lock, first + 1]


def flow_turn(points, weight, gust):
    """Curve the last handspan around the wind without stretching the fitted lock."""
    if (points.ndim != 2 or points.shape[1] != 3 or len(points) < 4 or weight.shape != (len(points),)
            or not -1. <= gust <= 1. or not np.isfinite(points).all() or not np.all(np.diff(weight) > 0.)
            or weight[0] != 0. or not np.isclose(weight[-1], 1.)):
        raise ValueError("Invalid wind path")
    segment = np.diff(points, axis=0)
    length = np.linalg.norm(segment, axis=1)
    t = .5 * (weight[1:] + weight[:-1])
    # The first crest rolls away from the nape. At the end of the gust
    # the trailing groups curl back underneath at slightly different times.
    pulse = np.tanh(1.98 * gust)
    wake = np.sin(14.8 * t + 1.56 * pulse + .853)
    lift = smooth(.387, .702, t)
    twist = lift * (.543 + .613 * pulse)
    twist += (.432 * wake + .261 * pulse - .168) * smooth(.268, .394, t) * smooth(.775, .514, t)
    tip = smooth(.78 + .061 * pulse, .999, t)
    twist -= (2.124 + .391 * pulse) * tip
    # Leave the shaft over the collar on its original guide.
    free = smooth(1.385, 1.289, points[:-1, 2])
    twist *= free
    cosine, sine = np.cos(twist), np.sin(twist)
    x, y, z = segment.T
    spun = np.column_stack((x * cosine + z * sine, y, z * cosine - x * sine))
    tangents = direction(spun)
    relax = .228 * free[1:-1, None] * smooth(.342, .686, t[1:-1, None])
    for _ in range(3):
        tangents[1:-1] += relax * (tangents[2:] + tangents[:-2] - 2. * tangents[1:-1])
        tangents = direction(tangents)
    delta = length[:, None] * tangents - segment
    return points + np.vstack((np.zeros(3), np.cumsum(delta, axis=0)))


def _trace(root, length, tangent):
    """Walk a unit tangent field with the measured step lengths."""
    if not np.isfinite(length).all() or np.any(length <= 1.e-8):
        raise ValueError("Collapsed hair course")
    return root + np.vstack((np.zeros(3), np.cumsum(length[:, None] * tangent, axis=0)))


def wind_guide(path, blown, gust):
    """Take the direction from the gust and the length from each still-air segment."""
    if (path.shape != blown.shape or path.ndim != 2 or path.shape[1] != 3
            or not np.isfinite(path).all() or not -1. <= gust <= 1.):
        raise ValueError("Invalid wind guide")
    length = np.linalg.norm(np.diff(path, axis=0), axis=1)
    if len(length) < 3 or np.any(length <= 1.e-8):
        raise ValueError("Collapsed wind guide")
    weight = np.r_[0., np.cumsum(length)] / length.sum()
    # Nearby roots share a wave. Let a few outer sections catch it earlier
    # and maintain small differences between the overlying cards.
    x = np.interp(.362, weight, path[:, 0])
    band = x / .036
    curl = np.sin(2.532 * (band - .15 * np.sin(2 * np.pi * band)) + .609)
    target = flow_turn(blown, weight, .651 * curl + .052 * gust + .297 * np.tanh(-19.5 * x))
    return _trace(path[0], length, direction(np.diff(target, axis=0)))


def gather_lining(rest, columns, *, wind=None):
    """Keep the dense layer inside the falling locks.

    Compress complete rows about their own centres. The last few rows
    are unevenly cut, so tapering each vertex separately can fold a quad.
    """
    if (rest.ndim != 2 or rest.shape[1] != 3 or not isinstance(columns, int) or columns < 3
            or len(rest) % columns or len(rest) < 3 * columns or not np.isfinite(rest).all()):
        raise ValueError("Incomplete hair lining")
    grid = rest.reshape(-1, columns, 3)
    centre = grid.mean(axis=1, keepdims=True)
    reach = smooth(1.385, 1.085, centre[:, :, 2:])
    # As the locks fan out the lining carries only the broad, soft bend.
    section = grid + reach * (centre - grid) * (.713, .74, .86)
    if wind is None:
        moved = shoulder_sweep(section.reshape(-1, 3)).reshape(grid.shape)
    else:
        # The sheet ends under the open locks. Follow the mean
        # drop, without the independent turns of their tips.
        if wind.shape != rest.shape:
            raise ValueError("Missing rows in the windblown lining")
        gust = wind.reshape(grid.shape).mean(axis=1)
        length = np.linalg.norm(np.diff(centre[:, 0], axis=0), axis=1)
        curve = _trace(centre[0, 0], length, direction(np.diff(gust, axis=0)))
        moved = section + (curve[:, None] - centre)
    for _ in range(3):
        moved[1:-1] += .215 * reach[1:-1] * (moved[:-2] - 2. * moved[1:-1] + moved[2:])
    moved[:, :, 2:] += .013 * reach
    return moved.reshape(rest.shape)


def waist_cut(points, columns):
    """Extend the still-air guide below the shoulder. Move a full transverse
    section so each guard's physical width agrees with the opacity lookup.
    """
    if (points.ndim != 2 or points.shape[1] != 3 or columns not in (2, 3) or not len(points)
            or len(points) % columns or not np.isfinite(points).all()):
        raise ValueError("Incomplete cross section in the hanging hair")
    section = points.reshape(-1, columns, 3)
    x, _, height = section.mean(axis=1).T
    reach = smooth(1.38, .934, height)
    # Leave the outer sweep slightly longer where it clears the sleeve.
    section[:, :, 2] -= (.067 + .052 * smooth(.018, -.097, x))[:, None] * reach[:, None]


def hanging_guide(rest, bent, gust, *, stray=False):
    """Comb neighbouring locks into a shared wave below the shoulder.

    Integrate unit tangents with the original segment lengths. Moving the
    vertices directly would stretch the outer curve and flatten its tips.
    """
    if (rest.shape != bent.shape or rest.ndim != 2 or rest.shape[1] != 3 or len(rest) < 4
            or not np.isfinite(rest).all() or not -1. <= gust <= 1.):
        raise ValueError("Invalid hanging guide")
    length = np.linalg.norm(np.diff(rest, axis=0), axis=1)
    if np.any(length <= 1.e-8):
        raise ValueError("Collapsed hanging guide")
    stations = np.r_[0., np.cumsum(length)]
    t = (stations[1:] - .5 * length) / stations[-1]
    # Sample by distance from the scalp. Both outer and inner layers
    # use the same side of the part to choose their shared curl.
    x = np.interp(stations[-1] * .43, stations, rest[:, 0])
    # Gather into 30 mm sections without snapping the paths at their boundaries.
    offset = x / .030 + .047 * gust
    band = offset - .143 * np.sin(2 * np.pi * offset)
    phase = 1.76 * band - 2.71 + .28 * gust
    drop = np.maximum(0., 1.445 - rest[:-1, 2])
    free = smooth(.008, .212, drop)
    # Fan the longer tresses out by angle, not by moving their tips.
    # The leeward side trails the windward section by part of a wave.
    # Lift some grouped lengths over the adjacent fall, exposing gaps
    # through the lower half of the curtain. Let the shorter turn begin
    # sooner, then vary the return by strand within the same lock.
    fan = np.sin(band * 2.43 - .4)
    turn = .875 - .072 * band + .159 * fan + .112 * gust
    arc = .445 * np.sin(17.4 * drop + phase) * smooth(.037, .31, drop)
    tip = smooth(.727 + .046 * fan + .032 * gust, 1., t)
    pitch = turn + arc - tip * (.91 + .44 * np.cos(band * 1.74 + .91) + .291 * gust)
    rear = .136 + .102 * np.sin(15.7 * drop + phase) + .064 * gust
    if stray:
        # A few peripheral hairs leave the dense part at the nape and
        # travel on a longer arc before falling back towards the shoulder.
        air = np.maximum(0., 1.513 - rest[:-1, 2])
        free = smooth(.008, .17, air)
        lift = smooth(.1, .24, t) * smooth(.897, .58, t)
        pitch += lift * (.42 + .24 * np.cos(phase)) + .263 * np.cos(10.8 * t + phase)
        rear += .122 * smooth(.339, .047, air) + .056 + .083 * np.sin(5.7 * t + phase)
    target = np.column_stack((-np.sin(pitch) * np.cos(rear), np.sin(rear), -np.cos(pitch) * np.cos(rear)))
    fall = direction(np.diff(bent, axis=0))
    tangent = direction(fall + free[:, None] * (target - fall))
    # The fourteen-station outer wisps have much longer segments than
    # the main fall. Round their directions before tracing at rest length,
    # otherwise abrupt changes of angle form jagged lines against the sky.
    if stray:
        for _ in range(2):
            bend = tangent[:-2] + tangent[2:] - 2. * tangent[1:-1]
            tangent[1:-1] = direction(tangent[1:-1] + .23 * free[1:-1, None] * bend)
    return _trace(rest[0], length, tangent)


def loose_lock(rest, moved, turn, *, tip_width, gust, stray=False):
    """Seat one loose lock behind a travelling shoulder, then let the tip fall."""
    if (rest.shape != moved.shape or rest.ndim != 3 or rest.shape[1:] != (3, 3)
            or turn.shape != (len(rest),) or not 0. < tip_width <= 1.):
        raise ValueError("Incomplete loose lock")
    middle = hanging_guide(rest[:, 1], moved[:, 1], gust, stray=stray)
    lengths = np.linalg.norm(np.diff(rest[:, 1], axis=0), axis=1)
    travel = np.r_[0., np.cumsum(lengths)] / lengths.sum()
    _taper(rest, moved, turn, middle, travel, .492 + .111 * gust, tip_width)


def comb_lengths(rest, moved, turn, *, tip_width, gust, riverside=False):
    """Soften windblown bends over the exposed lengths and draw out the ends.

    Use arc length on the still-air guide so stretching in a gust does not
    move the taper. Translate each section as a whole, keeping the new ends
    fixed while the centreline settles. Carry the breadth to the new arc.
    """
    if (rest.shape != moved.shape or rest.ndim != 3 or rest.shape[1:] != (3, 3)
            or len(rest) < 4 or turn.shape != (len(rest),) or not np.isfinite(rest).all() or not np.isfinite(moved).all()):
        raise ValueError("Incomplete lock in the wind")
    lengths = np.linalg.norm(np.diff(rest[:, 1], axis=0), axis=1)
    if not np.all(np.isfinite(lengths) & (lengths > 1.e-8)):
        raise ValueError("Collapsed still-air guide")
    weight = np.r_[0., np.cumsum(lengths)] / lengths.sum()
    if not (0. < tip_width <= 1. and -1. <= gust <= 1.) or not np.all((0 <= turn) & (turn <= 1)):
        raise ValueError("Invalid curl or taper in a lock")
    # One shallow wave rolls through neighbouring locks. The ends turn
    # down as they leave the wind, preserving the different cut lengths.
    u = weight[:, None]
    arc = smooth(.48, .93, u)
    fall = smooth(.679, 1.194, u)
    sway = .54 * gust + .46 * np.sin(45. * rest[len(rest) // 2, 1, 0])
    wave = np.sin(11.87 * u + 2.49 * sway)
    moved[:, :, 0] += .056 * fall + .033 * arc * wave
    moved[:, :, 2] += .035 * arc * wave - .097 * fall + .017 * gust * arc
    free = smooth(.19, .61, weight) * smooth(1.477, 1.346, rest[:, 1, 2])
    # Retain the drift of the arc. Short kinks settle into the neighbouring
    # rows before they can produce a line of glints across separate locks.
    middle = moved[:, 1].copy()
    for _ in range(10):
        middle[1:-1] += .234 * free[1:-1, None] * (middle[:-2] + middle[2:] - 2 * middle[1:-1])
    if riverside:
        middle = wind_guide(rest[:, 1], middle, sway)
    _taper(rest, moved, turn, middle, weight, .632 if riverside else .51, tip_width, curl=riverside)


def _taper(rest, moved, turn, middle, travel, start, tip_width, *, curl=False):
    """Transport the cross sections of a settled lock, then draw out its tip."""
    moved += (middle - moved[:, 1])[:, None, :]
    follow_guide(rest[None], moved[None], turn[None], curl=curl)
    width = 1. - (1. - tip_width) * smooth(start, 1., travel)
    moved += (width - 1.)[:, None, None] * (moved - middle[:, None])


def _swing(start, end):
    """Shortest rotations between unit tangents. Parallel directions give identity."""
    x, y, z = np.moveaxis(np.cross(start, end), -1, 0)
    zero = np.zeros_like(x)
    skew = np.stack((zero, -z, y, z, zero, -x, -y, x, zero), axis=-1).reshape(*x.shape, 3, 3)
    denominator = 1. + np.sum(start * end, axis=-1)
    if np.any(denominator < 1.e-4):
        raise ValueError("A windblown lock reverses its tangent")
    return np.eye(3) + skew + (skew @ skew) / denominator[..., None, None]


def _turns(rest, moved, tip):
    """Carry the authored twist through the curl using parallel transport.

    The free end can turn almost all the way back. Rotating its sections
    independently from rest would spin the final edge as the tangents
    approach opposite directions. Instead, undo each small rest bend, map
    through the previous section, then follow the posed bend.
    """
    anchor = max(0, rest.shape[1] - 1 - tip)
    turns = _swing(rest[:, :anchor + 1], moved[:, :anchor + 1])
    if not tip:
        return turns
    undo = _swing(rest[:, anchor + 1:], rest[:, anchor:-1])
    follow = _swing(moved[:, anchor:-1], moved[:, anchor + 1:])
    current = turns[:, -1]
    tail = []
    for before, after in zip(undo.swapaxes(0, 1), follow.swapaxes(0, 1), strict=True):
        current = after @ current @ before
        tail.append(current)
    return np.concatenate((turns, np.stack(tail, axis=1)), axis=1)


def follow_guide(rest, blown, free, *, curl=False):
    """Carry the transverse sections onto the posed centre line."""
    if free.shape != rest.shape[:2] or not np.all((0 <= free) & (free <= 1)):
        raise ValueError("Invalid weight for windblown sections")
    a = direction(np.gradient(rest[:, :, 1], axis=1))
    b = direction(np.gradient(blown[:, :, 1], axis=1))
    rotations = _turns(a, b, TIP_ROWS if curl else 0)
    width = rest - rest[:, :, 1:2]
    target = blown[:, :, 1:2] + width @ rotations.swapaxes(-1, -2)
    blown += free[:, :, None, None] * (target - blown)


def facing_field(points, triangles, axes):
    """Find a shared outward normal at each vertex, even around tight bends in a draped strip."""
    total = np.zeros_like(points)
    for corners in triangles.T:
        np.add.at(total, corners, axes)
    local = direction(total)
    # Usually the mean of incident unit normals suffices. At a tight fold project into each
    # incident hemisphere with a small reserve for skinning and split-normal quantisation.
    iterations = 32
    for attempt in range(iterations + 1):
        score = np.sum(local[triangles] * axes[:, None], axis=2)
        weak, corner = np.where(score < .13)
        if not len(weak):
            return local, score
        if attempt == iterations:
            break
        step = np.zeros_like(local)
        np.add.at(step, triangles[weak, corner], axes[weak] * (.135 - score[weak, corner, None]))
        local = direction(local + step)
    raise ValueError(f"No consistent outward normal on {len(weak)} hair corners")


def fit_normals(points, triangles, original=None):
    """Retain the hull shading wherever it faces out of every incident triangle."""
    a, b, c = points[triangles].transpose(1, 0, 2)
    axes = direction(np.cross(b - a, c - a))
    local, forward = facing_field(points, triangles, axes)
    if original is None:
        return local
    # Solve the half-space constraint for the least change at each corner.
    # The largest required change at a shared vertex satisfies all its faces.
    alignment = np.sum(original[triangles] * axes[:, None], axis=2)
    change = np.zeros_like(alignment)
    weak = alignment < .08
    change[weak] = (.08 - alignment[weak]) / (forward[weak] - alignment[weak])
    share = np.zeros(len(points))
    np.maximum.at(share, triangles, change)
    return direction(original + share[:, None] * (local - original))
