"""Parametric silk yardage. No pixels from the illustrations are used in the character.

Coordinates are repeats of the cloth's pattern, u along the weft, v down the piece. The first
array row has v=1 (Blender's upper edge). All colours are linear reflectances. The same thread
field supplies the dye, the relief and the roughness. Each tile wraps along the weft.
"""
import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Silk:
    dye: tuple
    thread: tuple
    sheen: float
    scale: float
    border: bool = False


# Charcoal, celadon and pearl stay close in value on the robe. The strongest contrast is at the
# wrist, where a narrow blue-green cord turns under the cuff. Scale is the repeat width in metres.
FABRICS = {
    "Moon": Silk((.837, .829, .819), (.776, .793, .796), .479, .215),
    "Mist": Silk((.789, .82, .83), (.688, .736, .744), .487, .175),
    "Reed": Silk((.812, .82, .814), (.632, .702, .712), .476, .158, True),
    "Peacock": Silk((.0081, .111, .132), (.076, .244, .274), .394, .097),
    "Ink": Silk((.0047, .0041, .0051), (.012, .011, .0128), .423, .148),
    "River": Silk((.0039, .0033, .0043), (.0082, .0076, .0091), .544, .430, True),
}


# The river illustration has a blue inner shirt, pale facing and
# lighter silk ties. Only the dyes change. The weaves are shared.
RIVER_SILK = {
    "Mist": ((.235, .479, .583), (.436, .734, .782)),
    "Peacock": ((.094, .32, .387), (.508, .733, .741)),
    "Reed": ((.457, .671, .762), (.194, .429, .531)),
}

# Unadorned linen for the walk into Pingxi. The character still owns a comparatively new
# garment. The villagers' repairs and stains belong to the garments hanging from their eaves.
TRAVEL_DYES = {
    "Moon": (.70, .684, .604), "Mist": (.42, .506, .491), "Reed": (.556, .591, .531),
    "Peacock": (.061, .14, .142), "Ink": (.034, .041, .050), "River": (.046, .056, .066),
}


def linen(size=1024):
    """Neutral flax spun a little unevenly. A single repeat takes six dyes at runtime."""
    axis = (np.arange(size, dtype=np.float32) + .5) / size * math.tau
    u, v = axis[None, :], axis[:, None]
    run = .56 * np.sin(u * 9 + np.cos(2 * v)) + .44 * np.cos(13 * v + np.sin(9 * u))
    longitudinal = np.sin(167 * u + .51 * run + .14 * np.cos(41 * u - 6 * v))
    weft = np.cos(155 * v + .42 * np.cos(4 * u + 3 * v))
    slub = np.sin(52 * u + 2 * v) * np.cos(37 * u + 5 * v + run)
    weave = .56 * longitudinal * weft + .18 * longitudinal + .19 * weft + .26 * slub
    colour = (.796 + .084 * weave + .028 * run)[:, :, None] * (.988, .985, .967)
    return colour, .48 * weave + .064 * run, .715 + .058 * weave


class Needle:
    """Deposit a tapered thread on a periodic tile. Distances and radii are in thousandths of a repeat."""

    def __init__(self, size):
        self.size = size
        self.relief = np.zeros((size, size), dtype=np.float32)

    def sew(self, path, radius, strength=1.0):
        points = np.asarray(path) * (self.size / 1000)
        radii = np.broadcast_to(np.asarray(radius), (len(points),)) * (self.size / 1000)
        # Sample at close enough intervals for a one-texel twist of thread to remain continuous.
        extent = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))))
        t = np.linspace(0, extent[-1], 1 + math.ceil(2.0 * extent[-1]))
        x, y, r = [np.interp(t, extent, a) for a in (*points.T, radii)]
        side = math.ceil(np.max(r) + .5)
        for j in range(-side, side + 1):
            iy = np.floor(y).astype(int) + j
            dy2 = (iy + .5 - y) ** 2
            for i in range(-side, side + 1):
                ix = np.floor(x).astype(int) + i
                width = r + .48 - np.sqrt((ix + .5 - x) ** 2 + dy2)
                high = np.maximum(0, width / (.48 + r)) ** .55
                np.maximum.at(self.relief, ((-iy - 1) % self.size, ix % self.size), high * strength)

    def spray(self, x, y, scale, direction=1):
        """A bowed stem, nodal sheaths and seven split bamboo leaves."""
        t = np.linspace(0.0, 1.0, 36)

        def branch(a):
            return np.stack((x + direction * scale * (370 * a - 150 * a ** 2),
                             y - scale * (303 * a - 35 * np.sin(math.pi * a))), axis=-1)

        self.sew(branch(t), scale * (3.8 - 2.8 * t))
        for u, dx, dy, bow in ((.21, 116, 15, -16), (.29, -49, -117, -35), (.43, 138, -44, -19),
                               (.58, 123, -8, -38), (.64, -30, -140, 40), (.74, 119, -107, 12),
                               (.89, 62, -153, -12)):
            b = branch(u)
            spread = np.stack([t * dx + 12 * np.sin(t * math.pi), dy * t + bow * np.sin(t * math.pi)], axis=1)
            leaf = b + spread * (direction * scale, scale)
            width = scale * (0.38 + 10 * np.sin(t * math.pi) ** 1.45)
            self.sew(leaf, width, .73)
            self.sew(leaf, scale * 1.3)
            self.sew([b + (-3, -4), b + (4, 3)], scale * 2)

    def scroll(self, x, y, scale):
        """A pair of returning cloud hooks with a long trailing line."""
        t = np.linspace(0, 1, 120)
        for sign, offset in ((1, 0), (-1, 135)):
            angle = 1.5 * math.pi + t * 2.55 * math.pi * sign
            radius = (1.0 - .91 * t) * 64
            around = np.stack((x + scale * (radius * np.cos(angle) - offset), y + scale * radius * np.sin(angle)), axis=1)
            self.sew(around, scale * (4.0 - 2 * t))
        self.sew([(x - 135 * scale, y - 64 * scale), (x, y - 64 * scale)], 4 * scale)
        trail = np.stack([x - scale * 398 * t, y + scale * (-83 + 16 * np.cos(1.8 * math.pi * t))], axis=1)
        self.sew(trail, scale * (3.2 - 2.7 * t))


def motif(name, size):
    stitches = Needle(size)
    if name in ("River", "Reed"):
        stitches.spray(80, 877, 1.12)
        stitches.spray(760, 846, .76, -1)
        stitches.spray(741, 846, .43)
        stitches.scroll(519, 764, .67)
        stitches.scroll(939, 516, .5)
    else:
        stitches.spray(53, 455, 1.15)
        stitches.spray(899, 917, .95, -1)
        stitches.scroll(691, 261, .79)
        stitches.scroll(381, 731, .68)
    return stitches.relief


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def periodic(rng, turns, count):
    """A smooth field around a circle, sampled in whole turns so the last sector joins the first."""
    stops = rng.uniform(-1., 1., count)
    angle = turns * count
    floor = np.floor(angle)
    i = floor.astype(np.int32)
    q = angle - floor
    return stops[i % count] + (stops[(i + 1) % count] - stops[i % count]) * q * q * (3. - 2. * q)


def ribbon(u, v):
    """Two offset picks of pale silk along each edge, with pressed lengthwise folds."""
    edge = np.minimum(v, math.tau - v) / math.tau
    twist = np.cos(90 * u - 11 * v)
    selvedge = (.59 + .15 * twist) * np.exp(-((edge - .029) / .013) ** 2)
    stitch = (.29 + .23 * np.cos(62 * u + 4 * v)) * np.exp(-((edge - .065) / .008) ** 2)
    bias = .48 * np.sin(2 * u + v) + .23 * np.cos(u + 5 * v)
    pressed = np.sin(2 * v + bias) + .53 * np.cos(5 * v + 2 * bias)
    return selvedge + stitch, pressed, twist


def press_lines(u, v):
    """Transfer short bias creases between the longer gathered folds.

    Both axes use whole turns so light, height and roughness meet across
    the repeat. A narrow hollow sits alongside the shallower returned lip.
    """
    bias = .62 * np.sin(2 * u - 2 * v) + .23 * np.cos(3 * u + 2 * v)
    pressure = .5 + .5 * np.sin(3 * u - v + bias) * np.cos(2 * v - bias)
    lift = np.zeros(np.broadcast(u, v).shape, dtype=np.float32)
    trough = np.zeros_like(lift)
    for phase, tension in (
        (6 * u + 2 * v + .987 * bias, pressure),
        (5 * u - 2 * v + .51 * np.sin(4 * u - v), 1. - pressure),
    ):
        lift += tension * np.exp(4.7 * (np.cos(phase + .58) - 1.))
        trough += tension * np.exp(11.8 * (np.cos(phase) - 1.))
    return lift, trough


def ripples(u, v):
    """Short ridges between the folds of plain silk. Both axes close over one turn."""
    # The slight shifts separate neighbouring yarns without losing the bias of the cut.
    slant = np.sin(3 * v + 2 * u + .55 * np.cos(u - 2 * v))
    tension = .5 + .5 * np.sin(2 * u + v) * np.cos(5 * u - 3 * v + .92 * slant)
    crests = np.zeros(np.broadcast(u, v).shape, dtype=np.float32)
    troughs = np.zeros_like(crests)
    for path, weight in (
        (11 * u + v + 1.05 * slant, tension),
        (9 * u - 2 * v + .96 * np.sin(6 * u + v), 1. - tension),
        (17 * u + 2 * v + .51 * np.cos(2 * v - 7 * u) + .47 * slant, .42 * tension),
    ):
        crests += weight * np.exp(2.19 * (np.cos(path + .946) - 1.))
        troughs += weight * np.exp(5.85 * (np.cos(path) - 1.))
    return crests, troughs


def pleated_edge(u, v):
    """Fold one edge under the return, keeping the woven binding free of the crease."""
    folded = v - .47 * np.sin(u + .31) * np.sin(.5 * v) ** 2
    groove = 2. * folded - .52 * np.cos(u + v) + .18 * np.cos(2. * u)
    free = smooth(.0, .74, v) * smooth(math.tau, math.tau - .74, v)
    hollow = np.exp(6.6 * (np.cos(groove + .37) - 1.))
    return free * np.exp(6.3 * (np.cos(groove - .48) - 1.)), free * hollow


def turned_edge(u, v):
    """Raised binding and narrow seam in the last 2 mm of a 25 mm silk tie.

    Length follows U on both loops and every free end. Pinches between
    the stitches vary along that length, never across the centre of the tie.
    """
    edge = np.minimum(v, math.tau - v) / math.tau
    tension = .5 + .5 * np.cos(7. * u + .7 * np.sin(2. * u))
    stitch = .5 + .5 * np.cos(62. * u + 4. * v)
    shift = .0024 * (tension - .5) + .0018 * (stitch - .5)
    bead = np.exp(-((edge - .030 - shift) / .017) ** 2)
    seam = np.exp(-((edge - .066 - shift) / .011) ** 2)
    return bead * (.77 + .23 * tension), seam * (.38 + .62 * stitch)


def wrapped_satin(u, v):
    """Return the crest, shadow and lower return of a folded length of dark silk."""
    height = v - .47 * np.sin(u + .66) - .26 * np.cos(2. * u - .23)
    height += .33 * np.sin(2. * u + .45) * np.sin(v)
    fold = height - 1.69
    light = np.exp(13. * (np.cos(fold) - 1.))
    hollow = np.exp(24. * (np.cos(fold - .414) - 1.))
    wave = 2. * v - .75 * np.sin(u) - .36 * np.cos(3. * u + .41)
    returns = np.exp(19. * (np.cos(wave - .502) - 1.))
    return light, hollow, returns


def gauze(size):
    """Coverage of the outer black panel. V runs down to the turned hem.

    The lining is opaque. The longest folds of the over-skirt part slightly
    below the knee. A narrow row of doubled silk closes the hem.
    """
    sample = (np.arange(size, dtype=np.float32) + .5) / size
    u, v = math.tau * sample[None, :], 1 - sample[:, None]
    warp = .5 * np.sin(29 * u) + .35 * np.sin(51 * u + .7) + .15 * np.sin(121 * u)
    grain = .52 * np.cos(9 * u + .69 * np.sin(v * 15.)) + .48 * np.sin(4 * u + 6.1 * v)
    free = smooth(.438, .869, v) * smooth(.998, .976, v)
    return 1. - free * (.197 + .046 * grain + .023 * warp)


def yardage(name, size=1024, *, dyes=None):
    """Return linear RGB, a height field and roughness for a physical repeat."""
    silk = FABRICS[name]
    coordinate = (np.arange(size, dtype=np.float32) + .5) / size
    x, y = coordinate[None, :], 1 - coordinate[:, None]
    u, v = math.tau * x, math.tau * y
    slub = np.sin(14 * u + 4 * v + .88 * np.sin(7 * v)) * np.cos(3 * v - 22 * u)
    # Stagger adjacent picks. The band of crinkles is broad enough to survive the first two mips.
    warp = np.sin(212 * u + .55 * np.sin(17 * v) + .32 * slub)
    weft = np.sin(186 * v + .37 * np.sin(8 * u))
    twill = np.sin(64 * u + 54 * v + .34 * slub)
    fold = np.cos(21 * u - 2 * v + 1.2 * np.sin(8 * u + v) + .67 * np.sin(9 * u - 6 * v))
    ridge = np.exp(-12 * (fold + .20) ** 2)
    raw = .16 * warp + .24 * weft + .15 * twill + .29 * ridge + .16 * slub
    if name == "Peacock":
        thread, fold, twist = ribbon(u, v)
        # The narrow sash is woven lengthways, with selvedges at
        # V=0 and V=1. Let the long filaments overlie the short picks.
        lengthwise = np.sin(113 * v + .35 * np.sin(7 * u) + .48 * slub)
        raw = .095 * warp + .318 * lengthwise + .121 * twist + .189 * fold
    else:
        thread = motif(name, size)
    if name == "River":
        # A skirt chart is more than a metre long. A full-width horizontal
        # weft stretched to this scale would read as bands across every pleat.
        cross = np.cos(387 * v + 1.38 * slub + .97 * np.sin(43 * u + 11 * v))
        raw = .29 * warp + .11 * cross + .08 * twill + .38 * ridge + .14 * slub
    if silk.border:
        border = np.zeros((size, 1), dtype=np.float32)
        for at, width in ((.88, .002), (.915, .005), (.93, .002), (.978, .002)):
            border += np.exp(-((y - at) / width) ** 2)
        # A double wave parallel to the rolled edge, with finer broken lines beneath.
        wave = .844 + .019 * np.cos(5 * u + .22 * np.sin(10 * u))
        thread = np.maximum(thread, border)
        for n in range(3):
            thread = np.maximum(thread, (.88 - .13 * n) * np.exp(-((y - wave + n * .009) / .0027) ** 2))
    shade = 1 + .104 * raw + .022 * fold + .013 * np.sin(2 * u + v)
    if name == "Peacock":
        shade += .041 * fold
    if name == "Ink":
        # Finer satin creases lie across the broad folds pulled into the knot.
        gather = np.sin(5 * v + .67 * np.sin(u + 2 * v) + .49 * np.cos(2 * u))
        shade += .088 * gather
        raw += .22 * gather
    if name == "River":
        shade *= .84 + .36 * smooth(.38, .97, y)
        # Layered ridges above the waterline. The dyes darken through the troughs of the pleats.
        for n in range(3):
            hill = .57 + n * .108 + .115 * np.cos(2 * u + n) + .042 * np.sin(5 * u + .7 * n) + .009 * slub
            thread = np.maximum(thread, (.09 + .043 * n) * smooth(hill, hill + .03, y))
        # Ink on ink. The outer gauze shows its border only in raking
        # light, with the more closely woven hem silhouetted at the edge.
        thread *= .236
    if name == "Reed":
        thread = np.maximum(thread, .86 * smooth(.94, .943, y))
    pair = (silk.dye, silk.thread) if dyes is None else dyes
    ground, accent = np.asarray(pair, dtype=np.float32)
    ink = thread[:, :, None]
    base = (ground + ink * (accent - ground)) * shade[:, :, None]
    lift = {"Moon": .46, "Mist": .46, "River": .41, "Ink": .395}.get(name, .58)
    height = raw * (.19 if name == "River" else .34) + thread * (lift + .10 * twill)
    variation = .043 if name == "River" else .071
    roughness = silk.sheen + variation * raw - .122 * thread
    if name == "River":
        ridge, trough = ripples(u, v)
        height += (size / 1024.) * (1.56 * ridge - 1.45 * trough)
        roughness += .071 * trough - .061 * ridge
        base *= (1. + .09 * ridge - .213 * trough)[..., None]
    if name == "Peacock":
        ridge, valley = pleated_edge(u, v)
        # The satin picks sit on the raised fold. Give the returning
        # edge the same fine thread in colour, relief and reflection.
        height += (size / 1024.) * (2.44 * ridge - 1.91 * valley)
        roughness += .104 * valley - .059 * ridge + .013 * thread
        bead, seam = turned_edge(u, v)
        height += (size / 1024.) * (2.1 * bead - 1.34 * seam)
        roughness += .091 * seam - .077 * bead
        base *= (1. + .22 * bead - .365 * seam)[..., None]
        base *= (1. + .239 * ridge - .39 * valley + .052 * fold)[..., None]
    if name == "Ink":
        # A long bias crease on the wrapped satin. Its return turns below
        # the teal ribbon. Both the diagonal and the trough tile in U and V.
        ridges, valley, returns = wrapped_satin(u, v)
        height += (size / 1024.) * (10.1 * ridges - 8.1 * valley + 3.87 * returns)
        roughness += .119 * valley - .078 * ridges - .041 * returns
        base *= (1. + .355 * ridges - .658 * valley + .184 * returns)[..., None]
    if name in ("Moon", "Mist", "Reed"):
        raised, hollow = press_lines(u, v)
        # At 1024 texels per repeat the pressed edge is roughly .18 mm deep.
        # Store the relief in texels so a rebake at a different size keeps it.
        height += (size / 1024.) * (.73 * raised - .85 * hollow)
        base *= (1. - .057 * hollow - .017 * raised)[..., None]
        roughness += .049 * hollow - .035 * raised
        crest, trough = ripples(u, v)
        reach = {"Moon": .536, "Mist": .811, "Reed": .283}[name]
        height += (size / 1024.) * reach * (1.8 * crest - 1.79 * trough)
        base *= (1. - reach * (.118 * trough + .005 * crest))[..., None]
        roughness += reach * (.065 * trough - .059 * crest)
    if name == "Reed":
        # Model the turned binding between the two woven stripes. Both
        # facing and dropped hem use this same repeat in physical metres.
        seam = np.exp(-((y - .896) / .0036)**2)
        bead = np.exp(-((y - .905) / .0032)**2)
        stitches = np.exp(-((y - .924) / .0021)**2) * smooth(-.9, .25, np.cos(73 * u))
        height += (size / 1024.) * (1.77 * bead + .79 * stitches - 1.27 * seam)
        roughness += .111 * seam - .065 * bead - .057 * stitches
        base *= 1. - seam[..., None] * (.27, .187, .142)
        base += ((.91, .945, .928) - base) * (.52 * bead + .78 * stitches)[..., None]
    return base, height, roughness


def slope(height):
    """A centred, wrapped gradient in the material's right-handed UV basis."""
    x = np.roll(height, 1, axis=1) - np.roll(height, -1, axis=1)
    y = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    vector = np.stack((x, y, np.ones_like(y)), axis=-1)
    return vector / np.linalg.norm(vector, axis=-1, keepdims=True)
