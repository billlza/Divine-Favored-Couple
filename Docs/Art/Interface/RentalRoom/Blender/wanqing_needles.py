"""Eight little sprays for the hillside pines. Texture coordinates start at the base of the twig."""

import math

import numpy as np

COLUMNS = 4
ROWS = 2
SIZE = 256
BASE = 12 / SIZE
JOINT = .49


def stroke(colour, alpha, start, end, radius, tone, taper=.8):
    """Overpaint a tapered segment inside its footprint. Preserve subpixel needle tips."""
    low = np.maximum(0, np.floor(np.minimum(start, end) - radius - 1)).astype(int)
    high = np.minimum(SIZE, np.ceil(np.maximum(start, end) + radius + 1)).astype(int)
    if np.any(low >= high):
        return
    window = np.s_[low[1]:high[1], low[0]:high[0]]
    dx = np.arange(low[0], high[0])[None, :] + .5 - start[0]
    dy = np.arange(low[1], high[1])[:, None] + .5 - start[1]
    a, b = end - start
    at = np.clip((a * dx + b * dy) / (a * a + b * b), 0., 1.)
    distance = np.hypot(dx - at * a, dy - at * b)
    half_width = radius * (1 - taper * at)
    # Integrate both edges of a subpixel tip. Counting the near edge alone
    # leaves isolated half-opaque specks on diagonal needles.
    cover = np.clip(.5 + half_width - distance, 0., 1.) - np.maximum(.5 - half_width - distance, 0.)
    ink = alpha[window]
    ink += cover * (1 - ink)
    mix = cover / np.maximum(ink, 1.e-8)
    colour[window] += mix[:, :, None] * (tone - colour[window])


def fan(index):
    """Paint the stem, then paired needles along the year's growth, with lighter terminal buds."""
    rng = np.random.default_rng(2470 + index)
    umber = np.array((.327, .251, .163))
    sage = np.array((.24, .345, .252)) * (.883 + .041 * index)
    gold = np.array((.051, .026, .003))
    paper = np.broadcast_to(sage, (SIZE, SIZE, 3)).copy()
    mask = np.zeros((SIZE, SIZE))
    offset = rng.uniform(-19., 19.)
    root = np.array((SIZE / 2, SIZE * BASE))
    leader = root + (offset, 192.)
    stroke(paper, mask, root, leader, 4.2, umber)
    for i in range(12):
        y = i / 12
        side = 1 if i % 2 else -1
        branch = root + (leader - root) * (.12 + y * .784)
        span = rng.uniform(57., 78.) * (1 - y ** 2.1)
        tip = branch + (side * span, rng.uniform(34., 59.) * (1 - .26 * y))
        stroke(paper, mask, branch, tip, 2., umber)
        opening = math.atan2(*(tip - branch)[::-1])
        for k in range(46):
            t = (k + rng.random()) / 46
            seed = branch + t * (tip - branch)
            turn = rng.uniform(-1.22, 1.22)
            length = rng.uniform(14., 36.) * (1.11 - .23 * y)
            aim = np.array((math.cos(turn + opening), math.sin(turn + opening)))
            sun = .73 + .26 * y + .31 * t + rng.uniform(-.096, .096)
            colour = sage * sun + gold * t ** 4
            stroke(paper, mask, seed, seed + aim * length, rng.uniform(1.04, 1.84), colour, .95)
    return paper, mask


def atlas():
    field = np.empty((ROWS * SIZE, COLUMNS * SIZE, 3), np.float32)
    alpha = np.empty(field.shape[:2], np.float32)
    for i in range(ROWS * COLUMNS):
        y, x = divmod(i, COLUMNS)
        tile = np.s_[y * SIZE:(y + 1) * SIZE, x * SIZE:(x + 1) * SIZE]
        field[tile], alpha[tile] = fan(i)
    return field, alpha


def sprays(shoots, near, rng):
    """Turn each fan about its own stem. The spine starts at the root of the painted shoot."""
    buds, arms = (4, 4) if near else (2, 3)
    base, tip = np.moveaxis(np.asarray(shoots), 1, 0)
    heading = tip - base
    count = len(shoots) * buds * arms
    phase = np.linspace(.19, .94, buds) + rng.uniform(-.039, .039, (len(shoots), buds))
    roots = base[:, None] + phase[:, :, None] * heading[:, None]
    roots = np.repeat(roots.reshape(-1, 3), arms, axis=0)
    angle = np.arctan2(heading[:, 1], heading[:, 0])
    azimuth = np.repeat(angle, buds * arms) + np.tile(np.linspace(-1.49, 1.49, arms), len(shoots) * buds)
    azimuth += rng.uniform(-.43, .43, count)
    pitch = rng.uniform(-.31, .81, count)
    across = np.stack((-np.sin(azimuth), np.cos(azimuth), np.zeros(count)), axis=1)
    axis = np.stack((np.cos(azimuth) * np.cos(pitch), np.sin(azimuth) * np.cos(pitch), np.sin(pitch)), axis=1)
    roll = rng.uniform(-1.39, 1.39, (count, 1))
    side = across * np.cos(roll) + np.cross(axis, across) * np.sin(roll)
    up = np.cross(side, axis)
    length = rng.uniform(.786, 1.34, (count, 1)) * (.76 if near else 1.)
    span = length * rng.uniform(.39, .58, (count, 1))
    x, y = np.meshgrid((-1., 0., 1.), (0., JOINT, 1.))
    u = (x.ravel() + 1) / 2
    v = y.ravel()
    t = v - BASE
    reach = (length * axis)[:, None] * t[:, None]
    spread = (span * side)[:, None] * x.ravel()[:, None]
    # Keep the first span straight so the visible stalk crosses its twig at BASE, even on the narrowest tip.
    arch = .29 * np.maximum(0., v - JOINT) - .108 * np.abs(x.ravel())
    points = roots[:, None] + reach + spread + (length * up)[:, None] * arch[:, None]
    facets = np.array(((0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7)))
    indices = np.arange(0, 9 * count, 9)[:, None, None] + facets
    lane = rng.integers(COLUMNS * ROWS, size=(count, 1))
    row, col = np.divmod(lane, COLUMNS)
    uv = np.stack(((u + col) / COLUMNS, (v + row) / ROWS), axis=2)
    return points.reshape(-1, 3), indices.reshape(-1, 4), uv.reshape(-1, 2)
