"""A pair of iron-rimmed wheel tracks in packed earth. The sheet spans the full lane."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_cartway"
SPAN = (4.87, 6.94, .5)
COLOR_K = 2
GAUGE = 1.2
TREAD = .092
RELIEF = .036


def gravel(atlas, erosion, rng):
    """Scatter half-buried quartz, slate and brick chips across a periodic surface in metres."""
    from landscape import smooth

    size = len(atlas)
    dx, dy = np.array(SPAN[:2]) / size
    for _ in range(10400):
        i, j = rng.integers(size, size=2)
        radius = .0048 + .026 * rng.random()**4
        if rng.random() < erosion[j, i] * .958:
            continue
        count = int(np.ceil(1.38 * radius / min(dx, dy))) + 2
        offsets = np.arange(-count, count + 1)
        rows, cols = np.ix_((j + offsets) % size, (i + offsets) % size)
        a, ratio = rng.uniform(-np.pi, np.pi), rng.uniform(.43, .94)
        x = (offsets + rng.uniform(-.5, .5))[None, :] * (dx / radius)
        y = (offsets + rng.uniform(-.5, .5))[:, None] * (dy / radius)
        u = np.cos(a) * x - np.sin(a) * y
        v = (np.sin(a) * x + np.cos(a) * y) / ratio
        angle = np.arctan2(v, u)
        r = np.hypot(u, v) + .14 * np.cos(3 * angle + a) + .051 * np.sin(7 * angle - a)
        edge = smooth(1.06, .66, r)
        rim = smooth(1.38, .85, r) - edge
        dome = smooth(1.06, .43, r)
        quartz, rust = rng.uniform(.089, .292), rng.uniform(-.027, .048)
        mineral = np.array((quartz + rust, quartz * .86, quartz * .743 - .41 * rust))
        glare = (.86 + .145 * u + .222 * np.sin(3.6 * v + 1.4 * u) + .09 * (u + v))
        tile = atlas[rows, cols]
        coverage = edge * rng.uniform(.42, .86)
        tile[:, :, :3] *= (1 - .28 * rim - coverage)[..., None]
        tile[:, :, :3] += (coverage * glare)[..., None] * mineral
        tile[:, :, 3] += edge * (rng.uniform(.17, .53) - tile[:, :, 3])
        tile[:, :, 4] += dome * min(.326, .56 * radius / RELIEF) - .029 * rim
        atlas[rows, cols] = tile


def relief_map():
    from landscape import smooth
    from pingxi_tiles import SIZE, periodic

    rng = np.random.default_rng(26589)
    grid = (np.arange(SIZE * COLOR_K, dtype=np.float32) + .5) / (SIZE * COLOR_K)
    u, v = np.meshgrid(grid, grid)
    x = (u - .5) * SPAN[0]
    loam = periodic(u, v, 5, rng) + .49 * periodic(u, v, 14, rng)
    damp = periodic(u, v, 8, rng) + .39 * periodic(u, v, 31, rng)
    fine = periodic(u, v, 88, rng) + .62 * periodic(u, v, 219, rng) + .36 * periodic(u, v, 627, rng)
    grain = 2 * rng.random(u.shape, dtype=np.float32) - 1
    # Both wheels follow a common displacement, even where the mud
    # breaks up and one impression becomes less legible than the other.
    turn = 2 * np.pi * v
    drift = .046 * np.sin(turn) + .017 * np.sin(3 * turn) + .007 * np.sin(5 * turn)
    offset = np.abs(x + drift) - .5 * GAUGE + .014 * fine
    width = .94 * TREAD + .029 * loam
    groove = np.exp(-np.square(offset / width))
    lip = np.exp(-np.square((np.abs(offset) - 1.53 * width) / .049))
    burnish = np.exp(-np.square((offset + .015 * damp) / (.48 * TREAD)))
    trampling = smooth(1.54, .32, np.abs(x) + .14 * damp)
    wash = smooth(.14, 1.06, damp + .27 * groove - .14 * fine)
    dry = smooth(-.56, .62, loam - damp + .21 * fine)
    bars = periodic(u, v, 25, rng)
    grit = .247 * fine + .314 * grain + .19 * bars
    bands = np.cos(513 * offset + 2.45 * loam + .94 * fine) * groove
    light = .914 + grit + .265 * loam + .14 * trampling - .173 * groove - .255 * wash + .137 * lip + .048 * bands
    colour = light[..., None] * (.122, .078, .040) + dry[..., None] * (.038, .031, .022)
    roughness = .708 + .153 * grit - .225 * wash - .134 * burnish - .077 * trampling
    height = .491 + .091 * loam + .064 * fine + .028 * grain - .227 * groove + .064 * lip - .052 * burnish + .011 * bands
    atlas = np.dstack((colour, roughness, height)).astype(np.float32)
    gravel(atlas, np.clip(.113 + .79 * groove + .647 * trampling - .52 * loam + .384 * damp + .28 * bars, 0., 1.), rng)
    return np.clip(atlas, .006, .983)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from pingxi_tiles import bake

    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, relief_map(), Path(__file__).name, color_k=COLOR_K)
