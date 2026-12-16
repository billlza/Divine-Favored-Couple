"""Seamless worn flagstones. The colour, roughness and relief share one joint field."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_paving"
SPAN = (3.73, 4.17, .5)
COLOR_K = 2


def flagstones(u, v, rng):
    """Warp a staggered bond, retaining the two closest seeds for bevel width."""
    from pingxi_tiles import periodic

    cols, rows = 9, 14
    nodes = 2 * rng.random((rows, cols, 4), dtype=np.float32) - 1
    nodes[:, :, 0] *= .212
    nodes[::2, :, 0] -= .165
    nodes[1::2, :, 0] += .165
    nodes[:, :, 1] *= .252
    x, y = u * cols, v * rows
    for n, amount in ((8, .073), (37, .039), (113, .019), (339, .011)):
        x += amount * periodic(u, v, n, rng)
        y += amount * periodic(u, v, n, rng)
    col, row = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    x -= col + .5
    y -= row + .5
    near, far = np.full_like(u, np.inf), np.full_like(u, np.inf)
    tint, warmth = np.zeros_like(u), np.zeros_like(u)
    for j in range(-1, 2):
        for i in range(-1, 2):
            seed = nodes[(row + j) % rows, (col + i) % cols]
            dx, dy = x - i - seed[:, :, 0], y - j - seed[:, :, 1]
            # A rounded square metric keeps a suggestion of straight, hand-split edges.
            d = np.sqrt(np.square(dx * dx) + np.square(dy * dy))
            tint = np.where(d < near, seed[:, :, 2], tint)
            warmth = np.where(d < near, seed[:, :, 3], warmth)
            far = np.minimum(far, np.maximum(near, d))
            near = np.minimum(near, d)
    return .16 * (np.sqrt(far) - np.sqrt(near)), tint, warmth


def relief_map():
    from landscape import smooth
    from pingxi_tiles import SIZE, periodic

    rng = np.random.default_rng(15417)
    grid = (np.arange(SIZE * COLOR_K, dtype=np.float32) + .5) / (SIZE * COLOR_K)
    u, v = np.meshgrid(grid, grid)
    distance, tone, iron = flagstones(u, v, rng)
    dust = periodic(u, v, 10, rng) + .47 * periodic(u, v, 35, rng)
    grit = 2 * rng.random(u.shape, dtype=np.float32) - 1
    mineral = periodic(u, v, 58, rng) + .67 * periodic(u, v, 172, rng) + .46 * periodic(u, v, 407, rng)
    # Splinters break off the leading edges. Lichen collects in damp joints
    # while calcite and chisel marks stay on the face of each individual slab.
    chips = smooth(.24, 1.27, mineral - .28 * grit)
    erosion = periodic(u, v, 24, rng) + .63 * periodic(u, v, 61, rng)
    edge = distance - .016 * chips - .0021 * grit - .011 * smooth(.42, 1.1, erosion)
    slab = smooth(.0003, .007, edge)
    worn = smooth(.001, .029, edge + .004 * dust)
    moss = smooth(-.046, .96, erosion - .24 * mineral + .44 * dust) * (1 - worn)
    streak = np.cos(np.pi * 2 * (8 * u + 13 * v) + 2.41 * iron + .742 * erosion + .49 * mineral)
    vein = smooth(.953, 1., streak) * smooth(.11, .77, tone - .29 * dust)
    flecks = smooth(.57, .83, .45 * grit + .35 * mineral + .47 * erosion)
    light = 1.03 + .31 * tone + .188 * dust + .18 * mineral + .21 * grit + .142 * vein + .319 * flecks
    light -= .14 * chips + .261 * (1 - worn)
    rock = light[..., None] * (.112, .107, .098) + iron[..., None] * (.024, .004, -.014)
    soil = (.88 + .29 * grit + .22 * mineral + .3 * dust)[..., None] * (.042, .028, .017)
    color = soil + slab[..., None] * (rock - soil)
    color += moss[..., None] * (.036, .054, .011)
    wax = .708 - .346 * worn + .117 * mineral + .074 * grit + .082 * dust + .081 * moss - .062 * vein
    height = .19 + .186 * slab + .323 * worn + .068 * tone + .037 * dust + .031 * mineral + .017 * grit
    height += .056 * moss + .021 * vein - .085 * chips
    return np.dstack((np.clip(color, .005, .7), np.clip(wax, .08, .91), np.clip(height, .01, .99)))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from pingxi_tiles import bake

    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, relief_map(), Path(__file__).name, color_k=COLOR_K)
