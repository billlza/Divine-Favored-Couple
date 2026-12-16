"""Bream surface in the platter's local millimetres, before the oval scaling of the plate."""

import numpy as np
from wanqing_lacquer import centre_grid, field, smooth
from wanqing_pottery import base

# X along the spine, centre Y, height of the spine, width and thickness either side.
PROFILE = ((-56, 3, 19, .8, .5), (-54, 3, 19.5, 6.8, 4.), (-47, 4, 19, 9.2, 5.4),
           (-39, 3.7, 18.6, 14.8, 7.5), (-28, 2.6, 18.9, 23.6, 9.6), (-14, 1.7, 20, 33.9, 12.4),
           (1, 1.1, 20.9, 39., 13.9), (14, 1.5, 21.1, 39., 14.3), (27, 2., 20.1, 33., 12.7),
           (36, 1., 20., 29., 12.1), (44, .3, 20., 27., 11.), (53, -2., 20.8, 20., 10.4),
           (61, -5, 21.7, 12., 8.1), (64, -6.3, 22., 7.4, 5.4), (65.4, -7., 21.7, 5., 3.4),
           (67., -7.5, 22.4, 4.2, 2.2), (67.9, -7.6, 22.4, .62, .7))


def latitude(centre, span, angle):
    """The fillet is fuller below the lateral line than it is towards the back."""
    side = np.sin(angle)
    return centre + span * side * (1. - .089 * side)


def scoring(x, y, up):
    """Use the same six tapered incisions and the same gill arc in the mesh and the bake."""
    edge = np.zeros(np.broadcast_shapes(x.shape, y.shape))
    for i in range(6):
        middle = -28.9 + 11.24 * i
        distance = (x - middle - (.306 + .037 * np.sin(4.3 * i)) * y - .0022 * y ** 2) / (1.28 + .12 * np.cos(1.8 * i))
        fade = smooth((24.1 + 6.8 * np.sin(.77 * i) - abs(y)) / 9.)
        edge = np.maximum(edge, fade * np.exp(-distance ** 2))
    opening = (x - 34. - .012 * y ** 2 - .091 * y) / 1.3
    return edge * smooth(up), opening


def flank(line, count):
    """Each station has its own X coordinate, including at the neck and the lower lip."""
    x, centre, z, span, depth = line.T[:, :, None] * 1000
    theta = 2 * np.pi * np.arange(count) / count
    up = -np.cos(theta)
    y = latitude(centre, span, theta)
    mark, gill = scoring(x, y, up)
    dent = -2.24 * mark
    cheek = 1.13 * np.exp(-(gill - 1.3) ** 2) - .81 * np.exp(-gill ** 2)
    cheek += .58 * np.exp(-((x - 65.8) / .64) ** 2)
    ripples = .36 * np.cos(.129 * x + .065 * y) + .22 * np.sin(.254 * y - .092 * x)
    grid = np.stack(np.broadcast_arrays(x, y, z + depth * up + dent + (cheek + ripples) * smooth(up)), axis=2) * .001
    grid[:, :, 2] = np.maximum(grid[:, :, 2], base(grid[:, :, 0], grid[:, :, 1]) + .000095)
    return grid, (x[:, 0] + 59.) / 129.


def skin(line):
    """Overlapping scale margins, a dark back, the paler belly, and small breaks in the lacquer."""
    rng = np.random.default_rng(6392)
    u, v = centre_grid(512, 512)
    x = u * 129. - 59.
    station = line * 1000
    centre, span = (np.interp(x, station[:, 0], station[:, col]) for col in (1, 3))
    angle = 2 * np.pi * v
    up = -np.cos(angle)
    y = latitude(centre, span, angle)
    cut, gill = scoring(x, y, up)
    cloud = field(rng, u, v, 21, 18)
    grain = field(rng, u, v, 71, 67)
    fine = field(rng, u, v, 244, 202)
    rows = 36. * v + .18 * np.sin(13.2 * u) + .084 * grain
    across = 2. * (rows % 1) - 1.
    ridge = .5 * np.floor(rows) + x / 3.68 + .77 * np.cos(angle) + .14 * grain
    scallop = (ridge + .43 * (1 - across ** 2)) % 1
    scale = np.exp(-((scallop - .70) / .101) ** 2) - .59 * np.exp(-((scallop - .54) / .125) ** 2)
    scale *= smooth((33.5 - x) / 4.) * smooth((x + 53.) / 11.) * (1. - cut)
    belly = smooth(.43 - .71 * np.sin(angle))
    glaze = .5 + .32 * cloud + .36 * grain + .13 * fine
    gilt = smooth((glaze - .37) * 1.85)
    gold = np.array([.261, .119, .034]) + np.array([.356, .255, .134]) * gilt[..., None]
    silver = np.array([.171, .146, .102]) + np.array([.207, .213, .185]) * glaze[..., None]
    lacquer = .74 + .23 * np.cos(3.16 * cloud + 1.28 * grain)
    colour = silver + (gold - silver) * lacquer[..., None]
    edge = np.exp(-gill ** 2)
    colour += (.062 * scale + .096 * belly - .086 * edge + .032 * fine)[..., None]
    seam = smooth((cut - .42 + .15 * fine + .14 * grain) * 1.94)
    flesh = np.array([.72, .515, .323]) + .146 * (cloud + grain)[..., None]
    colour += seam[..., None] * (flesh - colour)
    roughness = .306 - .093 * gilt + .078 * seam + .05 * fine - .046 * scale
    relief = .318 * scale + .089 * fine + .185 * grain - .79 * cut - .56 * edge
    return np.clip(colour, .023, .975), np.clip(roughness, .18, .61), relief


def rays(s, across):
    """A rib becomes two finer branches as the membrane widens towards the rim."""
    distance = across * 16.
    spread = .249 * smooth((s - .45) * 2.3)
    width = .143 - .041 * s
    a = np.sin(np.pi * (distance - spread))
    b = np.sin(np.pi * (distance + spread))
    return np.exp(-np.minimum(a * a, b * b) / (np.pi * width) ** 2)


def fin():
    u, v = centre_grid(256, 256)
    rng = np.random.default_rng(5567)
    s, t = (u - .03) / .94, (v - .03) / .94
    rib = rays(s, t)
    marbling = field(rng, s, t, 9, 31) + .41 * field(rng, s, t, 163, 144)
    roast = .53 + .31 * marbling + .093 * np.sin(84 * t) - .45 * smooth((s - .86) / .18)
    colour = np.array([.15, .069, .025]) + np.array([.279, .142, .057]) * roast[..., None]
    colour += np.array([.22, .146, .08]) * rib[..., None]
    return np.clip(colour, .015, .9), .389 + .064 * marbling - .121 * rib, .44 * rib + .059 * marbling


# Ginger, the outside of a spring onion, chilli and the pale inner stem.
AROMATICS = ((.91, .703, .308), (.258, .511, .164), (.804, .126, .041), (.65, .724, .323))


def slivers():
    """The blade leaves a pale rim. The outer skin holds narrower, oilier streaks along the cut."""
    u, v = centre_grid(256, 256)
    rng = np.random.default_rng(628)
    lane = np.floor(v * len(AROMATICS)).astype(int)
    axis = (v * len(AROMATICS) % 1 - .1) / .8
    noise = field(rng, u, v, 68, 114)
    lengthwise = field(rng, u, v, 7, 182)
    vein = .5 + .5 * np.cos((axis + .01 * noise + .014 * np.sin(7 * u)) * np.pi * 31.)
    # The cross section visits the pith, a cut edge, the outer skin and the second edge.
    rind = smooth((axis - .37) / .157) * smooth((.99 - axis) / .187)
    pith = (1 - rind) * (.37 + .16 * np.cos(5.14 * u + 1.1 * lane))
    tip = smooth((abs(u - .5) - .36) / .12)
    pigment = np.asarray(AROMATICS)[lane]
    colour = pigment + (np.array([1., .864, .494]) - pigment) * pith[..., None]
    multiplier = .857 + .057 * vein + .103 * lengthwise + .049 * noise + .092 * tip
    colour = np.minimum(1., colour * multiplier[..., None])
    roughness = .452 - .192 * rind + .056 * noise
    return colour, roughness, .151 * vein + .133 * lengthwise + .051 * noise
