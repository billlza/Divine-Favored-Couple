"""Steamed rice. One atlas for the lower bed and eight wraps for the individual grains."""

import math

import numpy as np
from wanqing_kernels import PICKUP
from wanqing_lacquer import centre_grid, field, smooth

SIZE = 512
PEAK = 90.5
DOME = 72.
RISE = 22.8
CHART = 178.
ORIGIN = (.5, .43)
VARIANTS = 8
HALF_WRAP = .394
WRAP_BASE = .885
WRAP_HEIGHT = .101


def bed(x, y):
    """Height in bowl-local millimetres. The rice settles around the chopstick contact."""
    r2 = x * x + y * y
    ripples = .55 * np.sin(.21 * x - .09 * y) + .39 * np.sin(.24 * y + .22 * x)
    ripples += .27 * np.sin(.45 * y - .40 * x + .23) * np.cos(.37 * y + .08 * x)
    pressed = smooth((np.hypot(x - PICKUP[0], y - PICKUP[1]) - 7.) / 11.)
    # Unequal spoonfuls leave a broken ridge and shallower troughs. The
    # profile flattens towards the rim, where the bowl supports the rice.
    clumps = 1.08 * np.cos(.142 * x + .041 * y) * np.sin(.153 * y - .863)
    edge = smooth((DOME - np.sqrt(r2)) / 13.)
    return PEAK - RISE * r2 / (DOME * DOME) + pressed * (.66 + .57 * edge) * (clumps + ripples)


def footprint(centres, radius, half, rotation, *, lower):
    """Project a second layer below the top grains, or mark where each cooked kernel rests."""
    out = np.zeros((SIZE, SIZE), np.float32)
    for (x, y), r, length, (c, s) in zip(centres, radius, half, rotation, strict=True):
        a, b = ((x / CHART + ORIGIN[0]) * SIZE, (y / CHART + ORIGIN[1]) * SIZE)
        extent = math.ceil((length + 1.5) * SIZE / CHART)
        rows = slice(max(0, int(b) - extent), min(SIZE, int(b) + extent + 1))
        cols = slice(max(0, int(a) - extent), min(SIZE, int(a) + extent + 1))
        i, j = np.ogrid[rows, cols]
        dx, dy = (j + .5 - a) * CHART / SIZE, (i + .5 - b) * CHART / SIZE
        u, v = dx * c + dy * s, dy * c - dx * s
        if lower:
            z = 1. - np.abs(u / length) ** 2.4 - ((v + .127 * (u / length) ** 2) / r) ** 2
            value = np.sqrt(np.maximum(0., z))
        else:
            distance = np.hypot(np.maximum(0., abs(u) - (length - r)), v) - r
            value = smooth((1.14 - distance) / 1.57)
        np.maximum(out[rows, cols], value, out=out[rows, cols])
    return out


def maps(top):
    """All channels share the same grain axes, contact shadow and fine ridges."""
    rng = np.random.default_rng(1715)
    u, v = centre_grid(SIZE, SIZE)
    count = 2862
    angle = np.arange(count) * np.pi * (3 - np.sqrt(5)) + rng.uniform(-.023, .023, count)
    radius = np.sqrt((np.arange(count) + .5) / count) * 78.
    mid = radius[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))
    direction = rng.uniform(0., math.pi, count)
    shapes = footprint(mid, rng.uniform(.93, 1.56, count), rng.uniform(2.23, 3.75, count),
                       np.column_stack((np.cos(direction), np.sin(direction))), lower=True)
    shade = footprint(top.centre, top.radius, top.half, top.axis, lower=False)
    noise = field(rng, u, v, 157, 128)
    grain = .733 + .235 * shapes + .026 * noise - .138 * shade
    rough = .414 - .139 * shapes + .028 * noise + .054 * shade
    height = 1.08 * shapes + .033 * noise - .144 * shade

    # The longest axis runs across a cell. The wrap seam follows the side of the grain.
    section = (u * VARIANTS) % 1
    along = (section - .5) / HALF_WRAP
    curve = 2 * np.pi * ((v - WRAP_BASE) / WRAP_HEIGHT - .25)
    roll = .5 + .5 * np.cos(curve)
    tint = rng.uniform(-.043, .015, VARIANTS)[np.floor(u * VARIANTS).astype(int)]
    groove = np.exp(-((np.sin(curve) - .17 * along + .12 * noise) / .156) ** 2)
    ends = smooth((abs(along) - .57) / .55)
    wrap = v > .869
    grain = np.where(wrap, .799 + .184 * roll + tint - .021 * groove + .019 * noise - .048 * ends, grain)
    rough = np.where(wrap, .476 - .139 * roll + .052 * noise + .032 * ends, rough)
    height = np.where(wrap, .097 * noise - .365 * groove + .131 * np.sin(4 * curve + along), height)
    colour = np.minimum(1., grain[..., None] * (1., .976, .927) + .029 * (grain[..., None] - .70))
    return colour, rough, height
