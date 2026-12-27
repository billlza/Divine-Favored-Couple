"""Reduce the silverwork source's loose silk to a few curved locks at game scale."""

import numpy as np

from .loom import smooth

SECTIONS = 6


# Profile files are shared by the hairpin and the earrings. The waist drop
# uses the same optical widths with a separate cool grey dye.
THREADS = {
    "Blue tassel": ("TealThread", (.0127, .174, .204), .47),
    "Silver tassel": ("AshThread", (.332, .354, .376), .53),
}


def profile(colour):
    """A paired ribbon stores the ratio of silk to supporting width in V."""
    from .comb import ribbon_coverage

    dye = np.asarray(colour)
    if dye.shape != (3,) or not np.all((0. < dye) & (dye < 1.)):
        raise ValueError("Invalid silk dye")
    axis = (np.arange(64, dtype=np.float32) + .5) / 64
    x, fraction = 2 * axis[None, :] - 1., 1. - axis[:, None]
    alpha = ribbon_coverage()
    # A spun bundle catches a narrow reflection. The tint at the edge
    # carries less scattered light than the silk near its centre.
    r = x / (.36 + .64 * fraction)
    silk = .57 + .49 * np.exp(-1.71 * r * r) + .544 * np.exp(-((r - .24) / .228)**2)
    return np.minimum(1., silk[..., None] * dye), alpha


def arrange(points, radius):
    """Take samples around the cap, not consecutively from the randomised spool.

    A finer transverse sampling keeps the drop legible in profile. Six sections
    suffice for these nearly vertical threads. Leave the first row under the cap.
    """
    if (points.ndim != 3 or points.shape[-1] != 3 or points.shape[:2] != radius.shape
            or points.shape[1] < SECTIONS or len(points) < 10 or not np.isfinite(points).all()
            or not np.all(np.isfinite(radius) & (radius > 0))):
        raise ValueError("Invalid tassel guides")
    centre = points[:, 0, :2].mean(axis=0)
    x, y = (points[:, 0, :2] - centre).T
    angle = np.arctan2(y, x)
    distance = np.hypot(x, y)
    # Sample across the depth of the tuft, taking turns at the core and
    # on the outside. Vary the bearing to keep the core visible in profile.
    groups = np.array_split(np.argsort(angle, kind="stable"), len(points) // 7)
    ranks = (1, 5, 3, 2, 6, 4, 0)
    strands = np.asarray([group[np.argsort(distance[group])[ranks[i % len(ranks)]]] for i, group in enumerate(groups)])
    sample = np.linspace(0, points.shape[1] - 1, SECTIONS).round().astype(int)
    locks = points[strands][:, sample].copy()
    t = np.linspace(0, 1, SECTIONS)
    phase = angle[strands, None]
    twist = phase + .91 * np.sin(2.39 * np.arange(len(strands))[:, None])
    tangent = np.stack((-np.sin(twist), np.cos(twist), np.zeros_like(twist)), axis=-1)
    # A slight flare and stagger below the binding separate the tips without
    # moving the silk where it enters the metal ferrule.
    locks[:, :, :2] += (locks[:, :, :2] - centre) * (.21 * t**2)[:, None]
    length = locks[:, :1, 2] - locks[:, -1:, 2]
    wave = .015 * length * np.sin(5. * phase + 5.2 * t)
    locks += tangent * (wave * t)[:, :, None]
    # Round the transition into the flare with the cap and cut ends held.
    for _ in range(2):
        locks[:, 1:-1] += .24 * (locks[:, :-2] + locks[:, 2:] - 2. * locks[:, 1:-1])
    strength = 1. + .159 * np.cos(7.23 * phase)
    taper = 1.78 + 2.22 * smooth(.0, .34, t) - 1.41 * smooth(.54, 1., t)
    width = radius[strands][:, sample] * taper * strength
    return locks, width, tangent


def hook(silver):
    """Axis through the piercing, in the unbound, metre-scale fitting frame."""
    if silver.ndim != 2 or silver.shape[1] != 3 or not np.isfinite(silver).all() or len(silver) == 0:
        raise ValueError("Invalid silver earring")
    lo, hi = silver.min(axis=0), silver.max(axis=0)
    if not (.030 < hi[2] - lo[2] < .037 and .010 < hi[0] - lo[0] < .014):
        raise ValueError("Expected a 12 mm medallion under its hoop")
    return np.array((.5 * (lo[0] + hi[0]), .5 * (lo[1] + hi[1]), hi[2]))


def drop(points, axis):
    """Curve the frame and openwork together, then flare the tips of the silk.

    Keep the piercing, both bails, the bead and its ferrule at their original
    diameters. The same axial field carries the bead and silk with the frame.
    """
    result = points.copy()
    depth = axis[2] - points[:, 2]
    bell = smooth(.0078, .0102, depth) * smooth(.0209, .0184, depth)
    flare = -.19 + .53 * smooth(.009, .017, depth)
    result[:, 0] += (points[:, 0] - axis[0]) * bell * flare
    tips = smooth(.033, .056, depth)
    result[:, :2] += (points[:, :2] - axis[:2]) * (.29 * tips)[:, None]
    result[:, 2] -= .0014 * smooth(.009, .019, depth) + .0021 * tips
    return result


# The rod and comb tilt together, the detachable pendant hangs as a unit.
PIN_SLOPE = .121
# The two scrolls sit outside the loose crown hairs. Only the straight
# shaft gains length. Links, bead and threads move as one plumb assembly.
OVERHANG = .015
PIN_DROP = .087 + OVERHANG
UPPER_LINK = 5
LOWER_LINK = 6


def _silver(breaks, pin):
    # The H pin consists of two scrolls, two knobs, a rod, two links, wire,
    # spacer and cap. Record the two link boundaries before moving any silver.
    if (breaks is None or breaks.shape != (11,) or breaks[0] != 0 or breaks[-1] != len(pin)
            or not np.issubdtype(breaks.dtype, np.integer) or not np.all(np.diff(breaks) > 0)
            or pin.shape[1:] != (3,) or not np.isfinite(pin).all()):
        raise ValueError("Invalid hairpin components")
    if np.ptp(np.diff(breaks[UPPER_LINK:LOWER_LINK + 2])) != 0:
        raise ValueError("Unmatched hairpin links")
    return breaks[UPPER_LINK], breaks[LOWER_LINK]


def pin_height(points, name, breaks=None):
    """Raise the silverwork into the turned knot. Only the anchored pieces tilt."""
    result = points.copy()
    height = .003 + PIN_SLOPE * result[:, 0]
    # The cut ends of the two polygonal links touch before the analytic
    # circles do. Lift the upper link 30 microns and the lower assembly
    # another 80 microns to keep the two polygonal wire surfaces apart.
    drop = .003 + PIN_SLOPE * PIN_DROP + .00011
    if name == "Hairpin":
        upper, lower = _silver(breaks, points)
        shaft = breaks[4]
        rod = points[shaft:upper, 0]
        extent = np.max(np.abs(rod))
        if extent < .001:
            raise ValueError("Missing hairpin shaft")
        reach = np.full(len(points), OVERHANG)
        reach[:breaks[2]] *= -1.
        reach[shaft:upper] *= rod / extent
        result[:, 0] += reach
        height += PIN_SLOPE * reach
        height[upper:lower] = drop - .00008
        height[lower:] = drop
    elif name in ("Hairpin_Bead", "Hairpin_Tassel"):
        result[:, 0] += OVERHANG
        height[:] = drop
    elif name != "Crown":
        raise ValueError(f"Unknown pin component {name}")
    result[:, 2] += height
    return result


def _pitch(points, angle):
    """A positive rotation around Y carries a hanging thread towards negative X."""
    x, y, z = np.moveaxis(points, -1, 0)
    c, s = np.cos(angle), np.sin(angle)
    return np.stack((x * c + z * s, y, z * c - x * s), axis=-1)


def stream(threads, pivot, lean):
    """Transport each of the six silk sections without stretching the centreline.

    The heavy bead and the roots share one rotation. The light ends pick up the
    breeze along the river. Each thread leaves the cap in its original order.
    """
    if (threads.ndim != 4 or threads.shape[1:] != (SECTIONS, 2, 3) or not len(threads)
            or not np.isfinite(threads).all() or pivot.shape != (3,) or not np.isfinite(pivot).all()
            or not np.isfinite(lean)):
        raise ValueError("Invalid hairpin silk")
    centres = threads.mean(axis=2)
    steps = np.diff(centres, axis=1)
    if not np.all(steps[..., 2] < 0):
        raise ValueError("A hairpin thread turns back into the cap")
    t = np.linspace(0., 1., SECTIONS)
    x, y = (centres[:, 0, :2] - pivot[:2]).T
    # The longer windward wisps crest beside the low scroll. Let the
    # silk turn clear of that arc below the jade, leaving the hook and
    # the seated roots unchanged. Angles here are in radians.
    gust = .73 + .048 * np.sin(3. * np.arctan2(y, x))
    turn = lean + gust[:, None] * smooth(0., .702, t)
    bent = _pitch(steps, .5 * (turn[:, 1:] + turn[:, :-1]))
    root = _pitch(centres[:, :1] - pivot, lean)
    path = pivot + np.cumsum(np.concatenate((root, bent), axis=1), axis=1)
    spread = _pitch(threads - centres[:, :, None], turn[:, :, None])
    return path[:, :, None] + spread


def change_hook(pin, breaks, bead, silk):
    """Transfer the silver links, jade and silk to the other scroll for the flute pose."""
    upper, lower = _silver(breaks, pin)
    axis = pin[upper:lower].mean(axis=0)
    if (bead.ndim != 2 or bead.shape[1:] != (3,) or not len(bead) or not np.isfinite(bead).all()
            or abs(axis[0] - PIN_DROP) > .001 or not np.allclose(bead.mean(axis=0)[:2], axis[:2], atol=.0001)):
        raise ValueError("Missing drop at the high scroll")
    # Both curls are tilted with the shaft. Slide the drop along the shaft
    # through the same distance in X on either side of its centre.
    shift = -2. * axis[0] * np.array((1., 0., PIN_SLOPE))
    # Both links stay interlocked. The post swivels independently at
    # the foot of the lower link, so the bead clears the side of the head.
    shift[2] += .000075
    chain, lean = .177, .449
    wire = pin[breaks[LOWER_LINK + 1]:breaks[LOWER_LINK + 2]]
    pivot = np.array((axis[0], axis[1], wire[:, 2].max()))
    hinge = axis + shift + _pitch(pivot - axis, chain)
    silver = pin.copy()
    end = breaks[LOWER_LINK + 1]
    silver[upper:end] = axis + shift + _pitch(pin[upper:end] - axis, chain)
    silver[end:] = hinge + _pitch(pin[end:] - pivot, lean)
    stone = hinge + _pitch(bead - pivot, lean)
    return silver, stone, stream(silk, pivot, lean) + (hinge - pivot)
