"""The short fringe, in the H head's own frame. Only guide fitting uses millimetres."""

from typing import NamedTuple

import numpy as np

from .loom import smooth

# Brow comb in the same millimetre frame as the fitted guides. Each stroke pairs
# the source band with its dressed endpoint (X, Z) and its thickness at the tip.
# The short central section falls almost straight. The longer part at her left
# temple travels over the brow and turns back in alongside the cheek.
BROW_COMB = (
    (-67, -68, -2, .80), (-64, -65, -6, .64), (-60, -61, 14, .74), (-56, -59, 21, .66),
    (-51, -51, 28, .79), (-46, -49, 33, .77), (-41, -46, 36, .56), (-37, -45, 30, .46),
    (-31, -42.6, 30.2, .63), (-25, -36.4, 28.9, .78), (-19, -34.0, 33.9, .55), (-15, -29.8, 31.7, .58),
    (-10, -25.9, 23.9, .81), (-5, -20.6, 32.7, .55), (0, -11.5, 27.79, .71), (6, -4.57, 26.59, .94),
    (11, -4.3, 29.37, .65), (16, .57, 35.31, .49), (22, 6.79, 26.83, .76), (27, 10.3, 30.17, .63),
    (34, 38.6, 33.2, .51), (41, 41.4, 26.8, .76), (46, 48, 24, .62), (51, 55, 19, .86),
    (55, 64, 8, .73), (60, 64, -6, .49), (64, 68, -3, .58), (67, 69, 6, .85),
)


TIERS = 5


def depth_tier(index):
    """Adjacent forelocks alternate in depth. Negative tiers lie closer to the skin."""
    return index * 3 % TIERS - TIERS // 2


def tier_offset(index, t, x):
    """Separate the overlapping locks through the bend above the forehead.

    Five locks share one cycle of depth. At the crown even neighbours
    a full cycle apart overlap. Alternate their heights by a quarter
    interval near the temple and a third near the denser middle, then return to the fitted depths at the brow and the part.
    Values are fractions of the local radius in the crown envelope.
    """
    arch = smooth(.05, .24, t) * smooth(.735, .601, t)
    spacing = .0068 + .010 * arch
    stagger = .25 + smooth(.049, .025, np.abs(x)) / 12.
    if (index // TIERS) % 2:
        stagger = -stagger
    return spacing * (depth_tier(index) + stagger * arch)


# Lateral controls at the last overlap and on the free arc, in head-local
# millimetres. The two sides of a part turn as a group, while the inner
# and outer wisps of that group leave it at different angles.
_BROW_ARCS = {
    # guide: (shoulder, bend, approach)
    -37: (-34., -41., -47.),
    -31: (-30., -39., -45.),
    -25: (-24., -34., -41.),
    -19: (-21., -33., -34.),
    -15: (-22., -29., -33.),
    -10: (-21., -28., -26.),
    -5: (-11., -17.8, -23.),
    0: (-3.8, -6., -6.),
    6: (1., -1., -3.),
    11: (2., 3., 2.),
    16: (6., 8., 8.),
    22: (12., 16., 12.),
    27: (15., 16.5, 17.),
    34: (30., 32., 39.),
    41: (37., 43., 41.),
}


def _brow_fall(t, arc, end, comb_x):
    """Join the fitted crown to a cubic curve with an independent tip tangent."""
    if end not in _BROW_ARCS:
        return arc
    shoulder, bend, approach = _BROW_ARCS[end]
    u = np.clip((t - .70) / .30, 0., 1.)
    v = 1. - u
    stroke = v**3 * shoulder + 3. * v * u * (v * bend + u * approach) + u**3 * comb_x
    x = arc + smooth(.702, .83, t) * (stroke - arc)
    # Pull the supporting strokes towards the dense group on either
    # side of each part. Keep the joint with the crown overlapped.
    lean = np.interp(end, (-37., -25., -15., -5., 0., 6., 16., 27., 34., 41.),
                     (0., -1.8, -1.1, -1.85, 1.24, .5, -.13, .28, 1.46, .57))
    # Offset the opening height and use a broad arch on the longer
    # return. The smaller break on the far side fans out sooner.
    outward = smooth(-8., 18., end)
    start = .737 + .036 * outward
    arch = np.sin(np.pi * smooth(start, 1., t))
    # Fall from the part in two unequal arcs. The left-hand opening
    # begins higher. The heavier lock over the bridge turns back at the
    # free end while the finer strokes follow the first bend.
    shoulder = np.interp(end, (-37., -25., -10., -5., 0., 6., 11., 16., 22., 27., 34., 41.),
                           (0., -.61, -1.72, -3.28, -2.41, -3.14, -1.81, -1.73, -1.59, -.84, -1.73, .1))
    drop = np.interp(end, (-37., -25., -10., -5., 0., 6., 11., 16., 22., 27., 34., 41.),
                       (0., .71, .27, -.13, -.11, .19, .17, .17, .27, .13, -.917, -.47))
    bend = smooth(.691, .797, t) * smooth(.92, .756, t)
    tip = smooth(.843, .977, t)
    return x + lean * arch + bend * shoulder + tip * drop


def _frontal_arc(t, index, end, comb_x, curve, inner_left, jitter):
    """Horizontal section from the root at the crown to the cut edge above the eye."""
    part = abs(end) / 67.
    fall = smooth(.47, 1, t)
    # Broad arch over the crown, then an inward turn at the end. Follow the common sweep
    # while letting each wisp keep its own fringe-tip height and change in direction.
    root = 7.8 + .14 * end
    drift = 3.1 * np.tanh((curve[-1, 0] - curve[-5, 0]) / 2.7)
    curl = 2.45 * np.sin(6.4 * t + .46 * index) * np.sin(np.pi * t)
    x = root + (end - root) * (1 - (1 - t) ** 1.49) + curl
    x += (np.sign(end) * part ** 1.42 * 6.3 + jitter) * np.sin(np.pi * t)
    x += (drift + 1.76 * np.cos(.6 * index)) * fall ** 1.5
    x += (comb_x - x[-1]) * smooth(.46, 1., t)
    # The middle pair descend over the bridge of the nose. Ease them
    # into a slight curl, leaving a glimpse of either brow above the arch.
    inner_right = smooth(4., 12., end) * smooth(34., 27., end)
    centre = inner_left + inner_right
    fringe = smooth(53., 25., abs(end))
    tip = comb_x + (.68 * drift + 10. * np.cos(index * 1.38) + 9.9) * (1 - t)
    x += centre * (tip - x) * smooth(.381, .845, t)
    x += 1.48 * centre * np.sin(np.pi * smooth(.555, 1., t))
    x += 4.48 * inner_right * np.sin(np.pi * smooth(.62, 1., t))
    x += fringe * (1.28 + 1.29 * np.sin(2.21 * index)) * np.sin(np.pi * smooth(.409, 1., t))
    # Open a narrow part above the brow. The long bundle to the left
    # turns in sooner than the finer strokes that return over the nose.
    opening = smooth(-30., -19., end) * smooth(-6., -11., end)
    x -= 1.416 * inner_right * np.sin(np.pi * smooth(.445, 1., t))
    x -= 2.7 * opening * np.sin(np.pi * smooth(.48, 1., t))
    # Continue the diagonal opening up from the cut edge. The two
    # sides curve towards their neighbours before reaching the brow.
    parting = np.tanh((end + 7.5) / 2.7) * smooth(19., 4., abs(end + 7.5))
    x += 2.07 * parting * np.sin(np.pi * smooth(.51, 1., t))
    # Turn the outer tips in toward the face. Keep the last few
    # millimetres free of the crown spring.
    end_turn = (t - 1.) * smooth(.65, .9, t)
    x += smooth(31., 34., end) * smooth(43., 38., end) * -8.47 * np.sin(np.pi * smooth(.526, 1., t))
    x += fringe * (12. * np.cos(index * 1.05) - 4. * np.sin(.53 * index) - 18.42 * inner_right) * end_turn
    # The fan pulls left from the part, then curls back above the inner brow.
    # Localise the reversal to the free ends so the roots stay interleaved.
    return_arc = np.sin(np.pi * smooth(.732, 1., t))
    x -= 3.05 * opening * return_arc
    x += 1.96 * inner_right * return_arc
    # The brow separates into a broad sweep, a short break and a smaller
    # return. The last arch bends as one before the tips diverge.
    group = np.interp(end, (-31., -19., -10., -5., 6., 16., 22., 27., 34.),
                      (0., -1.72, -1.38, 1.94, 1.52, .76, 2.04, 1.41, 0.))
    x += group * np.sin(np.pi * smooth(.67, 1., t))
    # Keep the bases together over the brow. The shorter strands leave
    # the mass at different heights and turn in again just at the tip.
    split = .766 + .061 * np.cos(1.57 * index)
    turn = smooth(split, .978, t)
    curl = 1.29 * np.sin(1.81 * index) + .96 * np.sin(.54 * index)
    x += curl * fringe * np.sin(np.pi * turn)
    # Offset the bend of neighbouring wisps without shifting their roots
    # or last tangent. The brow shows through at different heights.
    sweep = smooth(.656, .784, t) * smooth(.907, .788, t)
    x += 1.12 * fringe * sweep * np.sin(index * 1.33 + .47)
    # The short tips turn back towards their own group. Keep the root
    # and the endpoint fixed while breaking up the straight final chord.
    end_bend = smooth(.72, .91, t) * smooth(1., .91, t)
    x += 2.47 * fringe * end_bend * np.cos(1.19 * index + .55)
    # A shallow reverse curve in the lower sweep gives the central
    # wisps different exit tangents while keeping the root fixed.
    # The narrow strokes at the nose cannot carry the same bend as
    # the wider locks. Keep their offset below the section width.
    shoulder = smooth(9., 27., abs(comb_x))
    x += 1.92 * fringe * shoulder * np.sin(2.29 * index) * np.sin(np.pi * smooth(.806, 1., t))
    for _ in range(3):
        x[1:-1] += .25 * (x[:-2] + x[2:] - 2. * x[1:-1])
    return _brow_fall(t, x, end, comb_x)


def _section(t, index, x, height, tier):
    """Drape each frontal arc around the forehead above the brow ridge."""
    # Neighbouring locks share the crown arc before they break into unequal ends.
    free = smooth(.48, .82, t)
    # Keep the inner fan on one arc. The short strokes separate from
    # their neighbours only after leaving the dense part of the crown.
    middle = smooth(46., 22., abs(x[-1]))
    brow = 43. + (height - 43.) * free
    brow += middle * (height - 34.) * (smooth(.653, .961, t) - free)
    z = 150 - (150 - brow) * (1 - np.cos(.5 * np.pi * t))
    z -= 4.7 * (x / 64.) ** 2 * (1 - free)
    z += (.22 + 2.18 * free) * np.sin(np.pi * t) * np.cos(3.7 * t + .73 * index)
    # Fitted clearance of the outer lash fan and brow ridge in this head's local frame.
    front = 116.1 - 8.85 * (np.abs(x) / 50) ** 4.0
    y = -32 - (front - 32) * np.sin(1.742 * t)
    # Stagger the locks in depth. A phase offset along each strip used to
    # reverse the order halfway down, leaving a hard edge on the forehead.
    y -= (.85 + (.163 + .797 * free) * tier) * np.sin(t * 1.67) + .30 * np.cos(5 * t + .47 * index)
    return np.stack((x, y, z), axis=1)


def _half_width(t, end, width, taper, inner_left):
    """Thickness along the cut, leaving room for the outer strands to separate."""
    part = abs(end) / 67.
    half = width * (.61 + .87 * np.sin(t * np.pi * .72)) * (1 - (1 - taper) * smooth(.73, .973, t))
    half *= 1 + (.053 + .165 * part) * smooth(.048, .37, t) * smooth(.936, .69, t)
    # The broad side sweep separates above the fine locks on the bridge.
    separate = smooth(.785, .929, t) * smooth(42., 19., abs(end))
    half *= 1. - .312 * separate
    body = smooth(.564, .724, t) * smooth(.93, .807, t)
    # Fill the wedge where the long sweep leaves the short return.
    # Keep this backing well above the ends so the eyebrows still show.
    backing = smooth(8., 22., end) * smooth(44., 33., end)
    half *= 1. + body * (.064 * smooth(46., 23., abs(end)) + .15 * backing)
    # Widen the body of each lock before it tapers. Isolated wisps
    # follow a smaller radius and peel away from the fuller locks.
    half *= 1. + separate * (.58 * (taper - .82) - .12 * smooth(.87, 1., t))
    half *= 1 + .156 * smooth(.07, .26, t) * smooth(.7, .43, t)
    # The main tresses carry their mass almost to the lashes. Thin locks
    # leave the shared arc higher up. Spread at the final section belongs
    # to the individual silk tips in the atlas, not a flared ribbon.
    primary = smooth(.43, .75, taper)
    forehead = smooth(47., 28., abs(end))
    release = .702 + .085 * primary - .022 * inner_left
    bridge = smooth(21., 7., abs(end - 9.))
    tip = width * (.23 + .79 * primary) * (1. - .23 * smooth(.92, 1., t))
    tip *= 1. + .49 * bridge * smooth(.85, 1., t)
    half += forehead * smooth(release, .878, t) * (tip - half)
    # Let the two sides of the part narrow before the twist. Keep the
    # dense middle through the brow and gather its tips less abruptly.
    shoulder = smooth(.748, .842, t) * smooth(.97, .81, t)
    half *= 1. - forehead * (.29 - .16 * primary) * shoulder
    half *= 1. + .22 * forehead * primary * smooth(.86, .99, t)
    # Keep the long bundles full to the cut but let the shorter
    # flanking locks diverge into the thinner supporting layer.
    gather = np.interp(end, (-47., -37., -26., -12., -5., 0., 7., 18., 27., 34., 41., 50.),
                     (0., .26, .47, .1, .52, .39, .08, .17, .39, .32, .23, 0.))
    start = .741 + .031 * smooth(-4., 23., end)
    half *= 1. - gather * smooth(start, .866, t) * smooth(1., .89, t)
    half *= 1. - .11 * (1. - forehead) * smooth(.86, 1., t)
    # The open part travels farther up than the free cut. Narrow only
    # the shoulder. At the lower end, the main locks regain their full
    # section, separated by finer strands across both brow lines.
    split = np.interp(end, (-51., -32., -13., -5., 0., 8., 16., 25., 35., 47., 55.),
                            (0., .134, .143, .269, .183, .081, .107, .166, .237, .107, 0.))
    opening = smooth(.737, .814, t) * smooth(.902, .819, t)
    half *= 1. - split * opening
    body = smooth(.83, .961, t) * smooth(27., 13., abs(end - 8.))
    half *= 1. + .39 * primary * body
    return half


def cut(guides, rows):
    """Return centrelines, half-widths in metres, direction and layer for scalp fitting."""
    if (guides.ndim != 3 or guides.shape[2] != 3 or guides.shape[1] < 5 or not np.isfinite(guides).all()
            or not isinstance(rows, int) or rows < 5):
        raise ValueError("Invalid fringe guides")
    rng = np.random.default_rng(1876)
    t = np.linspace(0., 1., rows)
    for index, (end, comb_x, comb_z, taper) in enumerate(BROW_COMB):
        group = guides[np.abs(guides[:, -1, 0] * 1000 - end) <= 3.7]
        if len(group) < 10:
            raise ValueError(f"Missing forelocks at {end} mm")
        # Shorter hairs are represented by the tapered pigment within the strip.
        long = group[group[:, -1, 2] <= np.quantile(group[:, -1, 2], .45)]
        curve = np.median(long, axis=0) * 1000.
        inner_left = smooth(-16., -10., end) * smooth(11., 5., end)
        x = _frontal_arc(t, index, end, comb_x, curve, inner_left, rng.normal(0., 1.57))
        height = comb_z + .13 * (curve[-1, 2] - 40.)
        tier = depth_tier(index)
        line = _section(t, index, x, height, tier)
        width = rng.uniform(4.10, 5.48) * (1 - .18 * abs(end / 67.))
        half = _half_width(t, end, width, taper, inner_left)
        yield line * .001, half * .001, end / 67., tier


def progress(t, edge):
    """The finer central break and the outer arcs divide at different rates.

    Edge is the signed position in metres across the forehead. Warp
    longitudinal spacing only. The transverse atlas gutters stay intact.
    """
    # Fewer hairs reach the lower edge of the thin wisp over the bridge.
    # Sample its split end earlier than on the fuller neighbouring strokes.
    # The stations are in the same head frame as BROW_COMB.
    power = np.interp(edge * 1000.,
                      [-45., -38., -25., -18., -12., -6., 2., 9., 14., 40., 48.],
                      [1.12, 1.13, .84, .94, 1.22, .79, .61, 1.01, 1.31, .90, 1.12])
    along = t**power
    # Stretch the body of each bundle, then catch up over the cut.
    # The rising ramp has maximum slope 1.5 / .23. Its largest delay
    # (.082) keeps the derivative below .54, less than the minimum
    # speed of t**power on this interval (.61). No UV row can turn
    # back on its neighbour, even between sampled mesh sections.
    reach = np.interp(edge * 1000., (-49., -39., -27., -17., -5., 1., 7., 14., 39., 48.),
                      (0., .06, .076, .01, .082, .01, .073, 0., .04, 0.))
    hold = smooth(.653, .883, t) * smooth(1., .883, t)
    return along - reach * hold


def trailing_hairs(line, width, index, count, rng):
    """Fine guard hairs follow the dressed lock, then part with their own weight.

    The card centre already includes the crown lift. Keep the inner fibres
    buried until the bend, and let the longer flyaways rise gradually out
    of the surface. A smooth secondary bow keeps the exposed part of each
    guide continuous when reduced to the mobile mesh's eleven stations.
    """
    t = np.linspace(0., 1., len(line))
    brow = smooth(.049, .025, abs(line[-1, 0]))
    for j in range(count):
        phase = rng.uniform(-np.pi, np.pi)
        lean = 2. * (j + rng.uniform(.09, .91)) / count - 1.
        release = rng.uniform(.38, .71)
        loose = smooth(release, .98, t)
        bow = np.sin(np.pi * smooth(release - .12, 1., t))
        outside = j in (0, count - 1)
        spread = .0043 + .013 * outside
        drift = spread * (.43 * lean + .66 * np.sin(phase))
        # A few long strands escape the outline. Inner fibres stay
        # closer to the visible cut where the lock has more weight.
        along = rng.uniform(-.010, .0090) * (1. - .38 * brow * (not outside))
        strand = line.copy()
        strand[:, 0] += lean * width * (.57 + .37 * loose)
        strand[:, 0] += drift * loose + spread * .59 * np.cos(phase) * bow
        # A single finer wisp can slip across its neighbour. Keep the
        # rest with the parent bundle, especially over the upper lids.
        if j == 0:
            strand[:, 0] += .0083 * brow * np.sin(index * 2.13) * smooth(.69, 1., t)
            strand[:, 2] -= .0031 * brow * loose
        strand[:, 1] += .0016 * (1. - loose) - (.0017 + .0038 * outside) * bow - .00073 * loose
        # Off the centreline the brow curves away. At the temples an
        # inward wisp needs to stand farther in front of the lashes.
        inward = np.maximum(0., abs(line[:, 0]) - abs(strand[:, 0]))
        strand[:, 1] -= 1.46 * inward * smooth(.033, .057, abs(line[:, 0])) * smooth(.10, .06, line[:, 2])
        strand[:, 2] += along * loose
        # The spring at the tie and the exposed arch have different
        # lengths. A few fine shafts cross neighbouring locks before the
        # turn. The outer fan has a longer silhouette in cross light.
        seed = np.cos(index * 1.83 + j)
        start = .008 + .023 * (1. + seed)
        end = .736 + .093 * np.sin(index * 2.11 - phase)
        reach = np.clip((t - start) / (end - start), 0., 1.)
        spring = np.sin(np.pi * reach) ** 2
        outward = strand - np.array([0., -.005, .057])
        outward /= np.linalg.norm(outward, axis=1)[:, None]
        outside_brow = smooth(.037, .068, abs(line[-1, 0]))
        bounce = .0047 + .0037 * outside + .0014 * np.cos(phase)
        bow = spring * (1. - .279 * outside_brow)
        strand += outward * (bounce * bow)[:, None]
        direction = .0067 * lean + .0052 * np.sin(phase * 1.21)
        strand[:, 0] += (direction + .0021 * np.sin(4.7 * reach + phase)) * spring
        strand[:, 1] -= .0019 * spring * np.sin(4.2 * reach + phase)
        # Keep the anchored knot and the cut tips fixed. The accelerated
        # turn across the part needs a wider fairing kernel than the ends.
        fair = smooth(.689, .48, t[1:-1, None])
        for i in range(15):
            weight = 1. if i < 3 else fair
            strand[1:-1] += .23 * weight * (strand[2:] + strand[:-2] - 2. * strand[1:-1])
        # The projected area varies continuously through the bend. A long
        # guard tapers later than the soft, shorter hairs over the part.
        radius = rng.uniform(.000055, .000119) * (1. - .992 * t ** (4.2 + .94 * np.sin(phase + index)))
        yield strand, radius


class CheekArc(NamedTuple):
    """Temple dimensions in the same local millimetres as BROW_COMB."""
    drop: float
    breadth: float
    inward: float
    thickness: float


# The longer return over the lit cheek follows the edge of the portrait.
# The opposite side folds sooner into the sidelock in front of the ear.
CHEEKS = (
    (-1, (CheekArc(144., 67.9, 6.5, .87), CheekArc(153., 69.6, 12.8, .67), CheekArc(139., 64.6, 6.2, .69))),
    (1, (CheekArc(146., 62.4, 31.6, 1.96), CheekArc(141., 58.4, 34.3, 1.34), CheekArc(153., 65.4, 19.4, 1.11))),
)
HAIRS_PER_ARC = 4


def cheek_guards(rows, rng):
    """Yield a guide, its optical radii and the clearance at its free end, all in metres."""
    if not isinstance(rows, int) or rows < 5:
        raise ValueError("Invalid cheek guard resolution")
    progress = np.linspace(0., 1., rows)
    t = 1. - (1. - progress) ** 1.286
    for side, locks in CHEEKS:
        for group, lock in enumerate(locks):
            for index in range(HAIRS_PER_ARC):
                number = group * HAIRS_PER_ARC + index
                lean = index / (HAIRS_PER_ARC - 1.) - .5
                curve, radius = _guard(t, side, group, number, lean, lock, rng)
                yield curve, radius, .00335 + .00102 * np.cos(1.73 * number)


def _guard(t, side, group, number, lean, lock, rng):
    phase = 2.4 * number + .93 * side
    length = lock.drop + 4.3 * lean + rng.uniform(-5., 6.)
    z = 121. - length * t
    arc = smooth(113., 19., z)
    x = (37. + 8. * lean) * (1 - arc) + lock.breadth * arc
    x += (2.62 * lean + .85 * np.sin(phase - t)) * arc + (group - 1) * 1.06 * np.sin(4.9 * t)
    x += .64 * np.sin(phase + 4.1 * t) + rng.uniform(-.44, .44)
    # Stagger the inward turn at the cheekbone so the tips separate.
    tip = smooth(8.1 + 8. * lean, -48., z)
    x -= (lock.inward + 4.16 * np.cos(phase)) * tip
    # Hold the fine hairs clear of the thicker fringe over the moving lid.
    y = -83. - 28. * np.sin(t * 2.37) + 2.8 * lean + .97 * np.sin(5.5 * t + phase)
    depth = -100. - 7.7 * smooth(-5., 49., z) + .84 * (x - 54.)
    depth += 16.2 * smooth(12., -41., z) + 1.62 * np.cos(phase + 7 * t)
    y += (depth - y) * smooth(67., 19., z)
    y -= (1.37 + 1.06 * group + .66 * np.cos(phase)) * smooth(81., 38., z) * smooth(-7., 15., z)
    x += 1.2 * np.sin(11.3 * t + .74 * number) * smooth(50., -32., z)
    radius = rng.uniform(.088, .165) * (1. - .993 * t ** 4.81)
    radius *= .45 + .61 * smooth(39., -5., z)
    radius *= lock.thickness
    return .001 * np.column_stack((side * x, y, z)), .001 * radius
