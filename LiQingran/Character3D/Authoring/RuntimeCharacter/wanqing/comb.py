"""Separate the fitted forelocks in head space and build their eight-strip fibre atlas."""

from typing import NamedTuple

import numpy as np

from . import hair_frames
from .loom import smooth

LANES = 8
WIDTH = 256
SIZE = WIDTH * LANES
ROOT_FADE_END = .126
CRANIUM = (0, -.005, .057)
# Ellipsoid in metres. The forehead is flatter from front to back than from side to side.
RADII = (.091, .111, .101)


class CrownEnvelope:
    """Local radius of the combed guide surface, as a function of direction."""

    def __init__(self, locks):
        points = np.concatenate([line for line, _ in locks])
        self.direction, self.radius = self.decompose(points)

    @staticmethod
    def decompose(points):
        if points.ndim not in (2, 3) or not points.size or points.shape[-1] != 3:
            raise ValueError("Expected 3D lock sections")
        vector = (points - CRANIUM) / RADII
        radius = np.linalg.norm(vector, axis=-1)
        if not np.isfinite(radius).all() or np.min(radius) < .5:
            raise ValueError("Invalid forelock guide")
        return vector / radius[..., None], radius

    def dress(self, points, height, reach):
        """The centre and both selvages of each stroke follow the same shallow arc.

        In a transverse section even a small ripple can push a card through its
        neighbour. Average out that ripple in angular coordinates before adding
        back the depth of each overlapping group, from inside out.
        """
        direction, radius = self.decompose(points)
        gap = np.maximum(0., 1. - direction @ self.direction.T)
        kernel = np.exp(-gap / .138**2)
        total = kernel.sum(axis=-1)
        if np.min(total) < .00001:
            raise ValueError("Missing support under a forelock")
        field = (kernel @ self.radius) / total
        shift = (field + height - radius) * reach
        return points + (shift[..., None] * direction) * RADII

    def sweep(self, grid, offset, free):
        """The middle of the fan and its two edges share a raised shoulder."""
        x, _, z = np.moveaxis(grid, -1, 0)
        body = smooth(.007, .068, np.abs(x)) * smooth(.064, .098, z) * smooth(.152, .114, z)
        return self.dress(grid, offset[:, None] + .032 * body, free[:, None])


def lift_roots(grid, lane, layer):
    """Stagger the emergence of the short fringe. Leave the lower arc and brow fit intact."""
    if (grid.ndim != 3 or grid.shape[2] != 3 or min(grid.shape[:2]) < 3 or not np.isfinite(grid).all()
            or layer not in range(-2, 3) or lane not in range(LANES)):
        raise ValueError("Invalid fringe sections")
    # Turn about the head as the upper tiers leave the combed underlayer.
    # Lifting them together creates a straight seam across the crown.
    t = np.linspace(0., 1., len(grid))
    rise = smooth(.429, .038, t)[:, None]
    angle = (.074 + .019 * layer + .022 * np.cos(2.39 * lane)) * rise
    y = grid[:, :, 1] - CRANIUM[1]
    z = grid[:, :, 2] - CRANIUM[2]
    roots = grid.copy()
    roots[:, :, 1] = CRANIUM[1] + np.cos(angle) * y + np.sin(angle) * z
    roots[:, :, 2] = CRANIUM[2] - np.sin(angle) * y + np.cos(angle) * z
    lift = (.00346 + .000937 * layer) * rise
    return roots + hair_frames.direction(roots - CRANIUM) * lift[:, :, None]


def temple_roll(grid, layer):
    """Carry the outer layers past the forehead towards the raised bundle."""
    if (grid.ndim != 3 or grid.shape[1:] not in ((3, 3), (5, 3)) or len(grid) < 4 or not np.isfinite(grid).all()
            or layer not in range(4)):
        raise ValueError("Invalid temple sections")
    middle = grid.shape[1] // 2
    if layer == 0:
        return grid
    t = np.linspace(0., 1., len(grid))
    if layer == 1:
        # One arc follows the face to cover the roots of the falling locks.
        turn = (.035 * smooth(.162, .579, t) * smooth(1., .616, t))[:, None]
        x, y, z = np.moveaxis((grid - CRANIUM) / RADII, -1, 0)
        c, s = np.cos(turn), np.sin(turn) * np.sign(x)
        grid = CRANIUM + RADII * np.stack((c * x - s * y, s * x + c * y, z), axis=-1)
        return grid + (grid - grid[:, middle:middle + 1]) * (8.4 * turn[:, :, None])

    # Use the ellipsoid normal for each cross section. Twisting a whole card
    # about its centre would leave it edge-on as the arc rises behind the ear.
    # Stagger the two turns and carry their ends up towards the knot.
    # Ease the radius into the crown at each end to hide the roots.
    level = layer - 2
    direction, radius = CrownEnvelope.decompose(grid[:, middle])
    x, y, z = direction[0]
    if abs(x) < 1.e-6:
        raise ValueError("Ambiguous temple side")
    side = np.sign(x)
    angle = np.arctan2(abs(x), -y) + (1.531 + .059 * level + .02 * side) * t**1.23
    bottom = .151 + .108 * level + .014 * side
    bend = .731 - .037 * level
    phase = np.where(t < bend, t / bend, 1. + .83 * (t - bend) / (1. - bend))
    top = bottom + (np.arcsin(z) - bottom) * (.5 + .5 * np.cos(np.pi * phase))
    ring = np.cos(top)
    roll = np.column_stack((side * np.sin(angle) * ring, -np.cos(angle) * ring, np.sin(top)))
    hollow = np.exp(-((t - .558) / .177) ** 2)
    # The curl turns beneath the swept hair. Keep the two ends high,
    # letting the fold slip into the cap before the return towards the knot.
    crown = 1.019 + .073 * smooth(.311, .548, t) - (.043 - .022 * level) * hollow
    crown += .021 * smooth(.6, .768, t) - .082 * smooth(.839, 1., t)
    tuck = .096 * smooth(.118, .35, t) * smooth(1., .815, t)
    tuck += .069 * smooth(.44, .63, t) * smooth(.978, .818, t)
    height = crown - tuck
    radius += (height - radius) * smooth(0., .432, t)
    centre = CRANIUM + roll * radius[:, None] * RADII
    for _ in range(2):
        centre[1:-1] += .219 * (centre[:-2] + centre[2:] - 2. * centre[1:-1])
    tangent = hair_frames.direction(np.gradient(centre, axis=0))
    across = hair_frames.direction(np.cross(roll / RADII, tangent))
    normal = hair_frames.direction(np.cross(tangent, across))
    width = (.0031 + .0042 * np.sin(np.pi * t)) * (1. - .39 * smooth(.67, .98, t))
    width *= 1. - .48 * smooth(.245, .632, t) * smooth(.91, .71, t)
    band = np.linspace(-1., 1., grid.shape[1])[None, :, None]
    span = across[:, None, :] * band + .14 * (1 - band**2) * normal[:, None, :]
    return centre[:, None, :] + width[:, None, None] * span


def temple_fan(field, grid, layer):
    """Return a dressed ribbon and the progress of its fibres down the texture.

    Two forward curls overlap the forelocks in profile. The other two
    leave the same part, turn under the comb and rise behind the ear.
    The latter only use the separated tips of the atlas.
    """
    t = np.linspace(0., 1., len(grid))
    if layer >= 2:
        return temple_roll(grid, layer), 1. - (.038 - .008 * (layer - 2)) * (1. - t)

    # Bring the falling arcs closer together at the bend above the ear.
    # Both taper into the parting and retain their free ends below.
    bend = smooth(.14, .352, t) * smooth(.665, .46, t)
    free = smooth(.007, .291, t) * smooth(.993, .799, t)
    offset = .024 + .012 * layer + (.0277 + .0015 * layer) * smooth(.818, .53, t)
    offset -= (.015 + .014 * layer) * bend
    grid = field.sweep(grid, offset, free)
    spread = .439 * smooth(.034, .347, t) * smooth(.844, .585, t)
    middle = grid.shape[1] // 2
    grid += spread[:, None, None] * (grid - grid[:, middle:middle + 1])
    grid = temple_roll(grid, layer)
    for _ in range(5):
        grid[1:-1] += .187 * (grid[:-2] + grid[2:] - 2. * grid[1:-1])
    # The two falling arcs cross the forehead locks in the first third.
    # Let the embedded roots sample the transparent edge of the atlas.
    # Reach the full fibre density before the turn over the sideburn.
    along = t * (.121 + .879 * smooth(.206, .635, t))
    # Keep a little over one texel between each pair of embedded sections.
    embedded = t * (len(t) - 1) * 1.06 / SIZE
    along = embedded + (along - embedded) * smooth(.351, .417, t)
    return grid, along


def sweep_rings(points):
    """Carry the inner comb towards the bun along the same arcs as the temple locks.

    Slide the vertices around each closed ring. The silhouette and the two
    rows attached to the scalp stay in place. Angular speed falls off near
    the back seam to keep the inner fibres in order on both sides.
    """
    if (points.ndim != 3 or points.shape[2] != 3 or min(points.shape[:2]) < 4
            or not np.isfinite(points).all()):
        raise ValueError("Invalid crown rings")
    count, rows = points.shape[:2]
    phase = np.arange(count) * (2 * np.pi / count)
    arc = np.minimum(phase, 2 * np.pi - phase)
    flow = np.sin(phase) * smooth(.25, 1., arc)
    t = np.linspace(0., 1., rows)
    turn = .71 * (1. - np.minimum(1., (1. - t) / (1. - t[1])) ** 2)
    along = np.arange(count)[:, None] + np.outer(flow, turn) * count / (2 * np.pi)
    low = np.floor(along).astype(int)
    blend = (along - low)[..., None]
    ring = np.arange(rows)
    return (1. - blend) * points[low % count, ring] + blend * points[(low + 1) % count, ring]


class Atlas(NamedTuple):
    coverage: np.ndarray
    lightness: np.ndarray
    relief: np.ndarray
    roughness: np.ndarray


def lock_uv(lane, along, across):
    """Keep every tip inside the divided end of its own strip.

    The sampler repeats in both axes. Crossing V=0 even at the corner of a
    ribbon would bring back the solid root below the end of a fine strand.
    """
    if (not isinstance(lane, (int, np.integer)) or not 0 <= lane < LANES
            or any(a.ndim != 1 or len(a) < 2 or not np.all(np.diff(a) > 0.) for a in (along, across))
            or not np.all((0 <= along) & (along <= 1)) or not np.all(np.abs(across) <= 1)):
        raise ValueError("Invalid forelock coordinates")
    progress = along - .526 * along**4 * (1 - along)
    u, v = np.meshgrid((lane + .5 + .485 * across) / LANES, .997 - .994 * progress)
    lead = np.cos(lane * 2.39)
    v += .011 * (abs(lead) + lead * across) * smooth(.78, 1., along[:, None])
    return np.stack((u, v), axis=-1)


def lining_uv(stations, strips):
    """Give each brow strip its own corner UVs on the continuous underlayer.

    Sample the denser part of each tile in the same direction. Mirroring a
    single tile at the column boundaries makes pairs of V-shaped tips.
    """
    if stations < 2 or strips < 1:
        raise ValueError("Incomplete hair lining")
    row, column = np.indices((stations - 1, strips)).reshape(2, -1, 1)
    lane = (3 * column + 1) % LANES
    angle = 2.39 * column
    left = .176 + .045 * np.sin(angle)
    right = .824 + .045 * np.cos(angle)
    u = (lane + np.where(np.array([0, 0, 1, 1]), right, left)) / LANES
    # Let the outer veil divide first. The inner strands end at unequal
    # heights, with the last section just reaching the split ends.
    t = (row + [0, 1, 1, 0]) / (stations - 1)
    fall = .726 + .011 * np.cos(angle + .5)
    # The supporting hair divides before the outer locks do. Retain
    # the dense, continuous root behind the centre and both temples.
    span = (column + .5) / strips
    openings = np.interp(span, (.19, .32, .405, .50, .56, .656, .711, .82),
                        (0., .41, .89, .13, .19, 1., .91, 0.))
    # The inner locks turn towards the skull before the visible ends.
    # Keep the insides dense a little longer and release the tips on
    # alternating courses. The loose strands retain their own cutoff.
    v = .74 - fall * t ** (3.441 - .527 * openings)
    return np.stack((u, v), axis=-1)


def settle_temples(grid):
    """Tuck both temple fans into the comb before their transparent tips.

    At the top of the head the sweep crosses the fringe. Shorten the
    radius of the whole cross section on the approach, leaving the fine
    wisps, the tied ends and the embedded parts over the ears in place.
    """
    if (grid.ndim != 4 or grid.shape[2:] != (3, 3) or grid.shape[1] < 6
            or not np.isfinite(grid).all() or not len(grid)):
        raise ValueError("Invalid return to the crown")
    t = np.linspace(0., 1., grid.shape[1])
    guide = grid[:, :, 1] - CRANIUM
    normal = hair_frames.direction(guide)
    turn = smooth(.371, .657, t) * smooth(1., .706, t)
    high = smooth(.033, .054, guide[..., 2])
    return grid - (.0023 * high * turn)[..., None, None] * normal[:, :, None, :]


def temple_uv(count, rows):
    """Fan out the divided ends over the sideburns, then sweep into the denser crown.

    Keep a linear contribution all the way to the knot. A smooth step
    alone puts several successive rows on the same near-transparent texel.
    """
    if not isinstance(count, int) or count < 1 or not isinstance(rows, int) or rows < 3:
        raise ValueError("Invalid temple chart")
    lane = np.arange(count) * 3 % LANES
    u = (lane[:, None, None] + np.array([.014, .5, .986])) / LANES
    t = np.linspace(0., 1., rows)
    # Meet the nearly transparent root before each arc tucks beneath
    # the cap. Alternate the release along the comb to break up the seam.
    rise = .708 + .061 * np.cos(2.37 * lane)
    progress = .245 * (1. - (1. - t)**24) + .14 * t + .615 * smooth(.36, rise[:, None], t)
    v = .002 + .996 * progress[:, :, None]
    return np.stack(np.broadcast_arrays(u, v), axis=-1)


def lash_alpha(x, fraction):
    """Resolve a short tapered lash inside its padded strip, preserving the covered width.

    The integral of a smooth step is half its support. Narrow tips fade in opacity,
    while wider roots acquire an opaque core. Both axes sample texel centres.
    """
    outer = .407 + .593 * fraction
    inner = np.maximum(0., 2 * fraction - outer)
    alpha = np.minimum(1., 2 * fraction / (inner + outer))
    return alpha * smooth(outer, inner, np.abs(x))


def ribbon_coverage():
    """Integrate each 64-pixel transverse row before quantising the coverage map.

    The last four wide rows have a transition narrower than one texel.
    Four sub-samples keep both those roots and fine tips at their true area.
    """
    width, taps = 64, 4
    x = (np.arange(width * taps) + .5) * (2. / (width * taps)) - 1.
    fraction = 1. - (np.arange(width) + .5) / width
    alpha = lash_alpha(x[None], fraction[:, None])
    return alpha.reshape(width, width, taps).mean(axis=2).astype(np.float32)


def _spread(field):
    """A transverse footprint slightly wider than one pixel. Never mix neighbouring UV lanes."""
    mass = np.pad(field, ((0, 0), (2, 2)))
    return (.356 * mass[:, 2:-2] + .244 * (mass[:, 1:-3] + mass[:, 3:-1])
            + .078 * (mass[:, 4:] + mass[:, :-4]))


def _lock(rng, colour):
    """Grow unequal lengths of silk-fine hairs along bundles, projecting them onto one card."""
    rows, width = SIZE, WIDTH
    fibres = 356
    t = (np.arange(rows, dtype=np.float32)[:, None] + .5) / rows
    strand = (np.arange(fibres) + rng.uniform(.07, .93, fibres)) / fibres
    groups = rng.integers(7, 11)
    parts = np.linspace(0, 1, groups + 1)
    parts[1:-1] += rng.uniform(-.34, .34, groups - 1) / groups
    cluster = np.searchsorted(parts, strand) - 1
    middle = (parts[cluster] + parts[cluster + 1]) / 2
    # Disperse the undersides of shorter bunches. Outer hairs curl inward as they separate.
    end = 1.001 - .013 * (2 * strand - 1) ** 2 + rng.uniform(-.047, .021, groups)[cluster]
    # Let a few filaments of each bundle finish short of their neighbours.
    # This shifts the pigment and normal paths together with the silhouette.
    short = smooth(.18, .49, np.abs(strand - middle) / (parts[cluster + 1] - parts[cluster]))
    # A few longer strands escape at the centre of each small bundle.
    # Reduce length at its outer edge without thinning the backing.
    end = np.clip(end + rng.normal(0, .036, fibres) + .013 - .088 * short, .74, 1.)
    spread = .015 + .026 * np.abs(2 * strand - 1)
    root = .5 + (strand - .5) * .98
    bend = rng.uniform(-.022, .022, groups)[cluster]
    tip = root + .744 * (middle - strand) + rng.normal(0, .583, fibres) * spread + bend
    curl = rng.uniform(-.021, .021, groups)[cluster] + rng.normal(0, .007, fibres)
    phase = rng.uniform(-np.pi, np.pi, groups)[cluster]
    u = root + (tip - root) * t**2 + curl * np.sin(t * 5.37 + phase) * np.sin(t * np.pi)
    # Release neighbouring bunches at different points along the last bend.
    # A curl offsets the whole bunch. The smaller fan crosses within it.
    loose = smooth(.572, .913, t)
    gather = np.sin(3.4 * phase + 1.2)
    u += loose * (.044 * np.sin(8.5 * t + phase) + .023 * gather * np.cos(12.7 * t + phase))
    u += loose * (.024 * np.sin(221. * strand + 8.7 * t) + .047 * np.sin(27.3 * strand + 12.1 * t))
    # The longer filaments have enough length to drift away from the
    # lock and curl back. Keep different lengths within each wisp so a
    # row of neighbouring ends cannot form a comb of rigid parallel teeth.
    turn = smooth(.576, .967, t)
    flick = np.sin(19.6 * t + 1.7 * phase)
    u += turn * (.095 * flick + .057 * np.sin(31.4 * strand + 4. * phase))
    u += turn * (.052 * np.cos(9.8 * t + 45. * strand) + .012 * np.sin(957. * strand))
    # A smaller wave runs across each bunch before the larger group
    # opens. Let a few lifted fibres cross the roll of the comb.
    lifted = np.sin(21.7 * strand + phase * .73)
    swing = np.sin(4.9 * t + 5.42 * strand + 1.2 * phase)
    fan = smooth(.118, .537, t) * smooth(.884, .701, t)
    u += fan * (.031 * lifted * swing + .013 * np.sin(123.3 * strand + 7.27 * t + phase))
    # The upper fibres brush across one another before the free ends.
    # A shared deflection keeps neighbours together, broken by longer
    # independently springing hairs. Their pigment follows the same path.
    arc = smooth(.04, .32, t) * smooth(.74, .49, t)
    lifted_tip = np.sin(17.21 * strand + phase) + .72 * np.cos(53.1 * strand + 3.46 * t)
    u += arc * (.027 * lifted_tip + .026 * np.sin(7.4 * t - 1.29 * phase))
    # A few longer filaments rise out of each bunch and cross the next
    # one. Carry them through the whole depth field so the darker hairs
    # also displace the highlight and the gap left in the underlying lock.
    upper = smooth(.112, .373, t) * smooth(.817, .589, t)
    escape = smooth(.631, .954, np.sin(441.31 * strand + 1.117 * phase))
    crossing = np.sin(7.31 * t + 3.71 * phase + 39.7 * strand)
    u += upper * (.023 * escape * crossing + .007 * np.sin(6.3 * t + phase))
    # Only the exposed ends can separate. Preserve the denser upper curtain.
    u += smooth(.755, .964, t) * (.082 * np.sin(phase + 13. * t) + .071 * short * np.cos(phase))
    # Linear splatting followed by a small transverse kernel approximates the projected fibre diameter.
    local = u * width - .5
    left = np.floor(local).astype(np.int32)
    blend = local - left
    value = smooth(0., rng.uniform(.028, ROOT_FADE_END, fibres), t) * smooth(end, end - .041, t)
    value *= rng.uniform(1.03, 2.39, fibres) * (1 - .32 * smooth(.762, .992, t))
    # Use the very same projected paths for pigment and opacity. Keep the two
    # random streams separate so a dye change cannot move a single strand.
    fleck = colour.uniform(-1., 1., fibres)
    grade = colour.uniform(-.7, .7, groups)[cluster]
    twist = colour.uniform(-np.pi, np.pi, groups)[cluster]
    polish = .26 * np.sin(8. * t + twist) + .13 * np.sin(13. * t + 2. * phase)
    # A tiny highlight distinguishes emerging bundles in the root.
    # The same shafts carry pigment, relief and changing roughness.
    shaft = np.sin(119.3 * strand + 1.14 * phase)
    polish += (.54 * shaft + .39 * lifted + .22 * swing) * fan
    # A few exposed shafts catch the key. Their bright strokes taper
    # in and out independently rather than striping an entire clump.
    polished = smooth(.41, .97, fleck) * arc
    polish += polished * (1.82 + .95 * np.cos(11.3 * t + 13.1 * fleck + 2.1 * twist))
    pigment = fleck + .66 * grade + polish
    pigment += .93 * upper * escape * np.cos(8.13 * t + phase + 3.17 * strand)
    mass = np.zeros((rows, width), dtype=np.float32)
    dye = np.zeros_like(mass)
    row = np.arange(rows)[:, None] * width
    for x, area in ((left, value * (1 - blend)), (left + 1, value * blend)):
        hit = (x >= 0) & (x < width)
        pixel = (row + x)[hit]
        weight = area[hit]
        mass += np.bincount(pixel, weight, minlength=mass.size).reshape(mass.shape)
        dye += np.bincount(pixel, weight * pigment[hit], minlength=mass.size).reshape(mass.shape)
    depth = _spread(mass)
    edge = np.abs((np.arange(width) + .5) * (2 / width) - 1)
    # Shorter fibres fill the dark inner layer and stop before the finest tips.
    core = 3.66 * smooth(.035, .148, t) * smooth(.739, .549, t)
    # Part the outer third of each lock into uneven runs of fine hair.
    # The low-frequency gaps continue down the same bent filament paths.
    tapered = smooth(.609, .788, t) * smooth(.987, .932, t)
    sparse = .413 + .556 * smooth(1.09, 3.21, depth)
    # The finest tips cover less of a pixel and spread farther from the
    # centre of the lock. Filter optical depth before converting to alpha.
    envelope = 1. - .323 * smooth(.672, .906, t) + .096 * smooth(.896, .987, t)
    fine = _spread(_spread(_spread(depth)))
    # Conserve optical depth across the fine hairs at the final turn.
    # Filter within this strip only, before converting density to opacity.
    feather = smooth(.768, .929, t)
    thickness = depth + (fine - depth) * (.21 * smooth(.66, .974, t) + .33 * feather)
    # A cluster retains its dark core until the last turn. The shallower
    # outside layers reveal the skin between neighbouring clumps.
    transmission = 1. - feather * (.085 + .596 * smooth(.14, .822, edge))
    # Part sparse, outer filaments before the final taper. Weight by the
    # underlying fibre density so the breaks follow each combed curve;
    # a purely transverse falloff cuts a straight notch into every lock.
    opening = smooth(.671, .765, t) * smooth(.887, .803, t)
    transmission *= 1. - .677 * opening * smooth(4.2, 1.25, depth)
    # Tighten the centre of the final locks, leaving airy sides. The
    # sparsely occupied tips still taper all the way to zero coverage.
    cut = smooth(.812, .89, t) * smooth(.991, .953, t)
    transmission *= 1. + .79 * cut * smooth(.791, .149, edge) * smooth(.47, 2.17, depth)
    optical_depth = thickness * (1. - (1. - sparse) * tapered) * envelope * transmission + core
    opacity = -np.expm1(-optical_depth) * smooth(1., .633 + .125 * np.cos(6.1 * t), edge)

    # Overlapping fibres scatter the reflection at the roots. A polished
    # filament catches a narrower glint halfway down the lock.
    pigment = _spread(dye)
    signal = pigment / (depth + .28)
    grain = np.tanh((.58 * dye + .42 * mass) - (.58 * pigment + .42 * depth))
    root = smooth(.345, .048, t)
    body = np.tanh(.47 * (depth - 2.3))
    # Bundles twist as a unit. Their distinct depths and polish break up the
    # specular band even where individual shafts are smaller than a pixel.
    across = (np.arange(width, dtype=np.float32) + .5) / width
    group = np.sin(28. * across + 1.76 * t + .36 * signal) * np.cos(11. * across - 2.2 * t)
    lightness = (1. + .89 * signal + .44 * grain + .182 * body + .236 * group) * (1 - .28 * edge ** 2 - .24 * root)
    lightness *= 1. + fan * np.clip(.45 * signal + .36 * grain, -.47, .88)
    # Preserve the shadow line along the part and let the thinner
    # strands flare where the tip crosses the ridge of the comb.
    lightness *= 1. + arc * np.clip(.916 * signal + .32 * grain - .431, -.77, 1.62)
    lightness = np.clip(lightness, .092, 6.43)
    relief = (.183 * grain + .156 * signal + .103 * body + .153 * group) * smooth(.992, .89, edge)
    relief *= smooth(.002, .052, t) * smooth(.998, .937, t) * (1. - .42 * feather)
    roughness = np.clip(.448 + .145 * root + .096 * feather - .099 * signal - .056 * grain - .076 * group - .042 * fan * (1. + signal), .236, .79)
    # Treat the exposed and sheltered shafts as a single registered
    # surface across the three maps, including the brightest ridges.
    underlying = np.clip((lightness - 1.) * .058, -.067, .267)
    roughness += .41 * arc * (np.clip(.46 - underlying, .22, .68) - roughness)
    relief += .52 * arc * underlying
    roll = np.tanh((.73 * signal + .41 * grain) * 1.27)
    relief += .047 * upper * roll
    roughness = np.clip(roughness - .034 * upper * roll, .229, .819)
    return Atlas(opacity, lightness, relief, roughness)


def atlas():
    """Eight independently combed locks, from their shared roots down to the parted tips."""
    rng = np.random.default_rng(712)
    colour = np.random.default_rng(1603)
    result = Atlas(*(np.empty((SIZE, SIZE), dtype=np.float32) for _ in Atlas._fields))
    for i in range(LANES):
        for output, lane in zip(result, _lock(rng, colour), strict=True):
            output[:, i * WIDTH:(i + 1) * WIDTH] = lane
    return result
