"""Trowelled stone, a peeling green door, laid paper and the salvaged silk from the formation banner."""

import numpy as np
from wanqing_lacquer import centre_grid, field, smooth


def chips(rng, u, v, n):
    """Chipped aggregate in a periodic cell lattice, with a different facet normal per stone."""
    k, j = np.floor(u * n).astype(int), np.floor(v * n).astype(int)
    x, y = u * n - k, v * n - j
    ox, oy, size, tone, angle = rng.uniform(0., 1., (5, n, n))
    alpha = np.zeros(np.broadcast_shapes(u.shape, v.shape), dtype=np.float32)
    shade = np.zeros_like(alpha)
    for a, b in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
        ix = ((j + b) % n, (k + a) % n)
        rx = x - (.21 + .58 * ox[ix] + a)
        ry = y - (.23 + .54 * oy[ix] + b)
        radius = size[ix] * .26 + .117
        spin = angle[ix] * 6.28
        sx, sy = np.cos(spin), np.sin(spin)
        s = (rx * sx + ry * sy) / radius
        t = (ry * sx - rx * sy) / (radius * .728)
        # Aggregate is crushed, with straight splinters and slightly blunted corners.
        d = np.maximum(np.abs(s), np.maximum(.73 * t + .536 * np.abs(s + .21), -.798 * t + .66 * np.abs(s - .13)))
        coverage = smooth((1.01 - d) * 6.4)
        shade += (tone[ix] + .048 * s - shade) * coverage
        alpha += (1 - alpha) * coverage
    return alpha, shade


def terrazzo(width=1280):
    """One .648 m chart. Water gathers in low patches between slightly proud aggregate."""
    u, v = centre_grid(width, width)
    rng = np.random.default_rng(3584)
    grit = field(rng, u, v, 347, 326)
    pebbles, tone = chips(rng, u + grit * .000446, v, 73)
    small, fine = chips(rng, u, v, 224)
    dust = rng.uniform(-1, 1, grit.shape)
    clouds = .56 * field(rng, u, v, 6, 7) + .28 * field(rng, u, v, 13, 16) + .16 * field(rng, u, v, 41, 38)
    moisture = smooth(1.22 * clouds + .739 + .056 * grit)
    cement = .432 + .053 * grit + .046 * dust + .079 * clouds
    tint = cement * (1 - small) + small * (.243 + .487 * fine)
    tint = tint * (1 - pebbles) + pebbles * (.163 + .654 * tone)
    tint = (.885 + .143 * dust) * tint * (1 - .128 * moisture)
    colour = np.clip(tint[:, :, None] * (1., .971, .938) + (tone * pebbles)[:, :, None] * (.066, .0, -.034), 0, 1)
    rough = .682 - .406 * moisture + .064 * grit - .082 * pebbles
    height = (.138 * grit + .113 * dust + .178 * pebbles + .075 * small) * (1 - .72 * moisture)
    return colour, rough, height


def green_paint(width=1024):
    rng = np.random.default_rng(7198)
    u, v = centre_grid(width, width)
    dust = rng.uniform(-1, 1, (width, width))
    age = sum(w * field(rng, u, v, n, n) for w, n in ((.39, 7), (.259, 22), (.204, 57), (.148, 128)))
    grain = field(rng, u, v, 8, 285)
    texture = field(rng, u, v, 271, 297)
    wear = age + .112 * texture + .078 * dust + .061 * grain
    broken = smooth((wear - .284) * 9.46)
    chips = smooth((wear - .374) * 14)
    gloss = .922 + .127 * dust + .317 * age + .055 * grain + .085 * texture
    colour = np.array((.24, .354, .354)) * gloss[:, :, None]
    colour += (np.array((.604, .511, .405)) - colour) * broken[:, :, None]
    exposed = np.array((.275, .184, .121)) * (1 + .23 * grain + .197 * dust)[:, :, None]
    colour += (exposed - colour) * chips[:, :, None]
    height = .119 * grain + .081 * texture + .128 * dust - .428 * chips + .125 * (broken - chips)
    return colour, .447 + .277 * broken + .092 * dust, height


def paper(width=1024):
    rng = np.random.default_rng(5163)
    u, v = centre_grid(width, width)
    drift = .057 * field(rng, u, v, 19, 19)
    clouds = sum(w * field(rng, u, v, n, n) for w, n in ((.412, 7), (.297, 17), (.195, 42), (.096, 117)))
    flecks = field(rng, u, v, 333, 352)
    grain = rng.uniform(-1, 1, flecks.shape)
    fibrils = field(rng, u + drift * .017, v + clouds * .02, 105, 517)
    ridges = np.abs(field(rng, u + drift * .061, v, 27, 29) + .36 * clouds)
    folds = np.exp(-((ridges / .082) ** 2))
    crush = np.zeros_like(clouds)
    for n, weight in ((6, 1.), (11, .74), (21, .413), (39, .281)):
        x = field(rng, u + .014 * clouds, v + .0082 * drift, n, n)
        y = field(rng, u, v + .012 * clouds, n, n)
        distance = (x - y) * (19.3 / n) ** .69
        crease = np.exp(-((distance / .094) ** 2)) + .474 * np.exp(-((distance / .239) ** 2))
        crush += crease * weight * smooth(.49 + .92 * x + .47 * clouds + .223 * flecks)
    tone = .936 + .151 * clouds + .078 * flecks + .057 * grain + .052 * fibrils - .071 * folds + .069 * crush
    colour = np.array((.697, .521, .365)) * tone[:, :, None]
    height = .594 * folds + .138 * flecks + .579 * clouds + .104 * fibrils + .069 * grain + .992 * crush
    return np.minimum(1., colour), .747 + .092 * clouds + .043 * grain - .039 * crush, height


def silk(width=1536):
    rng = np.random.default_rng(2264)
    u, v = centre_grid(width, width)
    warp = field(rng, u, v, 12, 18)
    dye = .63 * field(rng, u, v, 7, 7) + .37 * field(rng, u, v, 111, 93)
    x = np.sin(2 * np.pi * 192 * u + 2.12 * warp)
    y = np.cos(2 * np.pi * 192 * v + 1.46 * dye)
    weft = .55 * np.sin(2 * np.pi * 384 * u + .66 * dye) + .45 * np.sin(2 * np.pi * 384 * v + .46 * warp)
    grain = rng.uniform(-1, 1, x.shape)
    fibrils = field(rng, u, v, 596, 84)
    crossing = x * y + .51 * weft
    motif = np.sin(8 * np.pi * u) * np.cos(8 * np.pi * v)
    brocade = .20 * np.exp(-((abs(motif) - .387) * 13) ** 2)
    tint = .973 + .112 * crossing + .079 * fibrils + .063 * grain + .141 * dye
    colour = np.array((.613, .669, .592)) * tint[:, :, None] + brocade[:, :, None] * (.081, .061, .042)
    roughness = .619 + .084 * grain + .062 * dye - .095 * brocade
    height = .173 * crossing + .105 * fibrils + .043 * grain + .15 * brocade
    return np.minimum(1., colour), roughness, height
