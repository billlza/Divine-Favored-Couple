"""Procedure for the rental furniture. Units on the writing surface are metres, +X along the grain.

These operations generate new material fields. Coordinates at each pixel refer to the same point
on the model for the pigment, damaged varnish and surface relief.
"""

import math

import numpy as np


def centre_grid(width, height):
    return ((np.arange(width) + .5) / width)[None, :], ((np.arange(height) + .5) / height)[:, None]


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def field(rng, u, v, columns, rows):
    """Periodic value noise with separate spatial frequencies for the grain and cross grain."""
    samples = rng.uniform(-1., 1., (rows, columns))
    x, y = u * columns, v * rows
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = smooth(x - i), smooth(y - j)
    p, q = i % columns, (i + 1) % columns
    low, high = samples[j % rows, p], samples[(j + 1) % rows, p]
    low += (samples[j % rows, q] - low) * a
    high += (samples[(j + 1) % rows, q] - high) * a
    return low + (high - low) * b


def scratches(rng, u, v):
    """Broken, tapered cuts of varying depth. Restrict evaluation to each scratch's footprint."""
    x, y = u[0], v[:, 0]
    cuts = np.zeros((len(y), len(x)))
    for _ in range(740):
        cx, cy = rng.uniform((0, 0), (1, 1))
        angle = rng.normal(0, .42)
        length = rng.uniform(.002, .034) * rng.uniform(.34, 1.4)
        slope = math.sin(angle)
        dx = length + .002
        dy = abs(2 * length * slope) + .003
        x0, x1 = np.searchsorted(x, (cx - dx, cx + dx))
        y0, y1 = np.searchsorted(y, (cy - dy, cy + dy))
        rx = x[None, x0:x1] - cx
        ry = (y[y0:y1, None] - cy) / 2
        along = (rx * math.cos(angle) + ry * slope) / length
        across = (rx * slope - ry * math.cos(angle)) / rng.uniform(.00021, .00075)
        cuts[y0:y1, x0:x1] += rng.uniform(.35, 1.) * smooth(1 - across ** 2 - along ** 2)
    return np.minimum(cuts, 1)


def timber(width=2048):
    rng = np.random.default_rng(230721)
    u, v = centre_grid(width, width // 2)
    # Intermittent wavy grain around a handful of buried branch collars.
    warp = v + .019 * field(rng, u, v, 3, 4) + .004 * field(rng, u, v, 9, 19)
    warp += .0015 * np.sin(8 * math.tau * u + .6 * np.cos(6 * math.tau * v))
    knots = np.zeros_like(warp)
    for x, y, radius in ((.147, .21, .029), (.609, .79, .033), (.697, .32, .019), (.226, .65, .043),
                         (.832, .56, .032), (.416, .463, .018), (.505, .915, .021)):
        d = ((u - x) / (radius * 1.7)) ** 2 + ((v - y) / radius) ** 2
        warp += (v - y) * .79 * np.exp(-d)
        knots += np.exp(-d * 4) * (.63 + .37 * np.cos(24 * d))
    rings = np.sin(math.tau * 76 * warp + 2.93 * field(rng, u, warp, 4, 51))
    latewood = np.maximum(.0, rings) ** 4
    grain = field(rng, u, warp, 12, 284)
    rays = field(rng, u, warp, 78, 573)
    pores = smooth((-rays - .43) * 2.62)
    rub = field(rng, u, v, 17, 12) * .44 + field(rng, u, v, 64, 39) * .22 + field(rng, u, v, 146, 87) * .20
    dust = rng.uniform(-1, 1, warp.shape)
    edge = np.maximum(np.exp(-v * 53), np.exp((v - 1) * 53))
    strokes = scratches(rng, u, v)
    wear = smooth((rub + .083 * dust + edge * .73 - .416) * 4.08)
    rubbed = np.minimum(wear + strokes + .23 * edge, 1.)
    tint = 1.04 + .124 * field(rng, u, warp, 3, 8) + .09 * rub
    tint += .062 * dust + .084 * grain - .085 * latewood + .04 * rays - .133 * pores - .42 * knots
    # A few old cup rings interrupt the finish without painting a shadow underneath a removable object.
    stain = np.zeros_like(warp)
    for x, y, r in ((.334, .352, .017), (.315, .346, .017), (.759, .336, .021)):
        radius = np.hypot((u - x) * 2, v - y)
        stain += np.exp(-((radius - r * 2) / .00151) ** 2) * smooth(.64 + 2 * rub + .23 * dust)
    albedo = np.array([.367, .238, .155]) * (tint - .16 * stain)[:, :, None]
    albedo += np.array([.247, .227, .193]) * (rubbed * (.91 + .16 * dust))[:, :, None]
    height = .068 * dust + .056 * grain + .045 * rays - .081 * latewood - .117 * pores - .46 * knots
    height -= .333 * strokes + .141 * wear + .077 * stain
    roughness = np.clip(.388 + .091 * rub + .046 * dust + .067 * pores + .093 * stain + .275 * rubbed, .27, .82)
    return albedo, roughness, height


def enamel(width=512):
    rng = np.random.default_rng(15480)
    u, v = centre_grid(width, width)
    patina = .52 * field(rng, u, v, 7, 7) + .26 * field(rng, u, v, 33, 30) + .22 * field(rng, u, v, 68, 71)
    dust = field(rng, u, v, 229, 241)
    edge = np.maximum(np.exp(-v * 64), np.exp((v - 1) * 64))
    rust = smooth((patina + .24 * dust + .27 * edge - .445) * 10)
    chip = smooth((patina + .24 * dust + .37 * edge - .581) * 11)
    s = .959 + .061 * patina + .037 * dust - .123 * edge
    albedo = np.array((.847, .775, .633)) * s[:, :, None]
    for rgb, alpha in (((.487, .291, .188), rust), ((.251, .207, .183), chip)):
        albedo += (rgb - albedo) * alpha[:, :, None]
    return albedo, .294 + .335 * rust + .043 * dust, .044 * dust - .33 * chip + .07 * patina


def leaf(u, v, start, end, width, bend):
    """Taper a brush stroke at both ends around a curved centreline."""
    ax, ay = start
    dx, dy = end[0] - ax, end[1] - ay
    length = math.hypot(dx, dy)
    t = ((u - ax) * dx + (v - ay) * dy) / length ** 2
    r = ((u - ax) * dy - (v - ay) * dx) / length
    shape = np.maximum(0, t * (1 - t))
    boundary = width * np.sqrt(4 * shape) * (1.3 - .7 * t)
    return smooth((boundary - np.abs(r - bend * shape)) * 680)


def bamboo(u, v):
    """Ink motif for the ceramic mug and the much quieter jacquard on the curtain."""
    stems = ((.19, -.15, .57, .76), (.56, .73, .60, 1.19), (.466, .51, .83, .79),
             (.533, .68, .224, .847), (.436, .45, .225, .513), (.736, .717, .90, .702))
    ink = np.zeros(np.broadcast_shapes(u.shape, v.shape))
    for index, (x, y, xx, yy) in enumerate(stems):
        width = .014 if index < 2 else .008
        ink = np.maximum(ink, .9 * leaf(u, v, (x, y), (xx, yy), width, .025))
    for x, y, angle, length, bend in (
        (.22, .845, 2.8, .16, .047), (.22, .845, -2.4, .203, .153), (.22, .845, -1.9, .237, .116),
        (.37, .776, 1.85, .218, -.114), (.37, .776, -2.1, .177, .106), (.53, .684, 1.97, .313, -.124),
        (.27, .499, -2.9, .232, .091), (.35, .48, -2., .267, .171), (.236, .51, -2.336, .252, .114),
        (.619, .62, -.93, .342, -.14), (.683, .66, -1.34, .44, -.22), (.807, .773, 1.08, .174, .07),
        (.836, .796, .16, .172, .077), (.879, .71, -.99, .21, -.13), (.756, .719, -.69, .227, -.16),
    ):
        tip = (x + math.cos(angle) * length, y + math.sin(angle) * length)
        ink = np.maximum(ink, leaf(u, v, (x, y), tip, .036, bend))
    return ink


def willow_print(width=1024, *, cup=False):
    rng = np.random.default_rng(7225)
    u, v = centre_grid(width, width // 2 if cup else width)
    if cup:
        ink = bamboo((u * 3 + .14) % 1, (v - .104) * 1.20) * smooth((v - .103) * 61) * smooth((.934 - v) * 61)
    else:
        ink = bamboo((u * 3 + .139 * np.sin(v * math.tau)) % 1, (v * 3 + .214 * np.cos(math.tau * u)) % 1)
    mottle = .50 * field(rng, u, v, 10, 10) + .22 * field(rng, u, v, 59, 56) + .28 * field(rng, u, v, 181, 193)
    if cup:
        tea = smooth((.10 - v + .095 * mottle) * 14) * .44 + .042 * mottle
        tone = np.array([.873, .842, .72]) * (1 - tea)[:, :, None]
        tone += (np.array([.149, .287, .366]) - tone) * ink[:, :, None]
        return tone, .241, .031 * mottle + .027 * ink
    cross = np.sin(math.tau * 309 * u) * np.cos(math.tau * 251 * v)
    base = np.array((.46, .432, .346)) * (1 + .18 * mottle + .064 * cross)[:, :, None]
    base += (np.array([.188, .219, .186]) - base) * (.72 * ink)[:, :, None]
    return base, .81, .127 * cross + .22 * mottle + .063 * ink
