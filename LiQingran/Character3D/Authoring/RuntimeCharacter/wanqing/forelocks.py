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
    (-31, -39.7, 36.4, .65), (-25, -37.3, 33.6, .89), (-19, -34.2, 36.7, .85), (-15, -30.5, 38.1, .52),
    (-10, -27.2, 34.7, .89), (-5, -20.7, 37.5, .58), (0, -16.9, 36.3, .95), (6, -12.6, 34.0, .98),
    (11, -8.9, 36.8, .76), (16, -4.1, 39.9, .43), (22, 2.1, 35.6, .92), (27, 7.6, 37.2, .71),
    (34, 40, 30, .52), (41, 43, 29, .79), (46, 47, 28, .72), (51, 55, 19, .86),
    (55, 64, 8, .73), (60, 64, -6, .49), (64, 68, -3, .58), (67, 69, 6, .85),
)


TIERS = 5


def depth_tier(index):
    """Adjacent forelocks alternate in depth. Negative tiers lie closer to the skin."""
    return index * 3 % TIERS - TIERS // 2


def tier_offset(index, t):
    """Separate the overlapping locks through the bend above the forehead.

    Five locks share one cycle of depth. At the crown even neighbours
    a full cycle apart overlap. Alternate their heights by a quarter
    interval, then return to the fitted depths at the brow and the part.
    Values are fractions of the local radius in the crown envelope.
    """
    arch = smooth(.05, .24, t) * smooth(.735, .601, t)
    spacing = .0068 + .010 * arch
    stagger = .25 if (index // TIERS) % 2 == 0 else -.25
    return spacing * (depth_tier(index) + stagger * arch)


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
                      (0., -1.45, -1.28, 1.67, 1.87, .47, 1.68, 1.22, 0.))
    x += group * np.sin(np.pi * smooth(.67, 1., t))
    # Keep the bases together over the brow. The shorter strands leave
    # the mass at different heights and turn in again just at the tip.
    split = .77 + .048 * np.cos(1.57 * index)
    turn = smooth(split, .978, t)
    curl = 1.04 * np.sin(1.81 * index) + .85 * np.sin(.54 * index)
    x += curl * fringe * np.sin(np.pi * turn)
    for _ in range(3):
        x[1:-1] += .25 * (x[:-2] + x[2:] - 2. * x[1:-1])
    return x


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
    # Hold the lower part together until the fringe divides at the brows.
    separate = smooth(.785, .929, t) * smooth(42., 19., abs(end))
    half *= 1. + .405 * separate
    body = smooth(.564, .724, t) * smooth(.93, .807, t)
    # Fill the wedge where the long sweep leaves the short return.
    # Keep this backing well above the ends so the eyebrows still show.
    backing = smooth(8., 22., end) * smooth(44., 33., end)
    half *= 1. + body * (.178 * smooth(46., 23., abs(end)) + .34 * backing)
    # Widen the body of each lock before it tapers. Isolated wisps
    # follow a smaller radius and peel away from the fuller locks.
    half *= 1. + separate * (.58 * (taper - .82) - .12 * smooth(.87, 1., t))
    half *= 1 + .156 * smooth(.07, .26, t) * smooth(.7, .43, t)
    # The diagonal part opens just above the brow. Let the short
    # strokes break cleanly while retaining the dense layer above.
    cut = smooth(.682, .931, t) * smooth(.999, .824, t)
    half *= 1. - .206 * cut * smooth(42., 23., abs(end))
    half *= 1. - (.146 * smooth(50., 28., abs(end)) + .054 * inner_left) * smooth(.635, .85, t)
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
                      [1.12, 1.45, 1.58, .93, 1.57, .81, .64, 1.67, 1.83, 1.23, 1.12])
    along = t**power
    brow = smooth(.022, .008, abs(edge + .0031))
    # Keep the airy gaps, finish in shorter strokes at the cut edge.
    cut = .013 * brow * smooth(.774, 1., t)
    return along - cut * np.sin(np.pi * smooth(.719, 1., t))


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
