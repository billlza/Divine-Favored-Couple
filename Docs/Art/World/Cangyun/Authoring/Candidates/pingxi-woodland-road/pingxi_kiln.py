"""Wheel-thrown storage jars. The neck, return over the lip and inside wall share a single continuous chart."""

import sys
from pathlib import Path

import numpy as np

NAME = "pingxi_iron_glaze"
UV = "Turned clay"
SPAN = (2.36, 1.24, 1.)
SIDES = 96
LEVEL = .693
BODY = 132


def profile():
    """A continuous tangent down the belly and across the shoulder. The rim rolls back into the jar."""
    knots = ((0, .25), (.035, .29), (.115, .34), (.23, .41), (.35, .445),
             (.49, .422), (.60, .35), (.69, .252), (.73, .223))
    heights, radii = np.array(knots).T
    derivative = np.gradient(radii, heights)
    derivative[radii.argmax()] = 0.
    h = np.linspace(0, .73, BODY)
    j = np.clip(np.searchsorted(heights, h) - 1, 0, len(heights) - 2)
    step = heights[j + 1] - heights[j]
    u = (h - heights[j]) / step
    wheel = (1 - u)**2 * ((1 + 2 * u) * radii[j] + step * u * derivative[j])
    wheel += u**2 * ((3 - 2 * u) * radii[j + 1] + step * (u - 1) * derivative[j + 1])
    wheel += .0019 * np.sin(164 * h) + .00053 * np.sin(407 * h)
    rim = ((.734, .223), (.738, .226), (.742, .245), (.744, .263), (.747, .272),
           (.752, .277), (.758, .279), (.765, .278), (.771, .274), (.776, .267),
           (.779, .255), (.7794, .245), (.777, .230), (.773, .217), (.766, .208),
           (.756, .201), (.739, .199), (.720, .201), (LEVEL, .209), (.61, .232))
    return np.vstack((np.column_stack((h, wheel)), rim))


def meridian(section):
    run = np.r_[0., np.cumsum(np.linalg.norm(np.diff(section, axis=0), axis=1))]
    return .02 + .96 * run / run[-1]


def map_clay(obj, section, seed):
    """Walk all the way around before cutting a seam. Rotate the glaze on each vessel."""
    row = meridian(section)
    coords = np.empty((len(section), SIDES + 1, 2), np.float32)
    shift = (seed * .61803398875) % 1.
    coords[..., 0] = SPAN[0] * (np.linspace(0, 1, SIDES + 1) + shift)
    coords[..., 1] = SPAN[1] * row[:, None]
    faces = np.stack((coords[:-1, :-1], coords[:-1, 1:], coords[1:, 1:], coords[1:, :-1]), axis=2)
    # The two hidden caps are flat. Keep their UV triangles non-degenerate.
    t = np.arange(SIDES) * (2 * np.pi / SIDES)
    caps = np.column_stack((.5 + .009 * np.cos(t), .5 + .009 * np.sin(t))) * SPAN[:2]
    chart = np.vstack((faces.reshape(-1, 2), caps[::-1], caps))
    if len(chart) != len(obj.data.loops):
        raise ValueError("Invalid jar topology")
    obj.data.uv_layers.new(name=UV).uv.foreach_set("vector", chart.astype(np.float32).ravel())


def crazing(u, v, warp):
    """Thin glaze fractures along the boundaries of adjacent cooling cells."""
    cols, rows = 79, 43
    x, y = u * cols + .13 * warp, v * rows + .11 * warp
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    dots = np.random.default_rng(931).uniform(.12, .88, (rows, cols, 2))
    first = second = np.full_like(warp, np.inf)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cells = dots[(j + dy) % rows, (i + dx) % cols]
            ds = (x - i - dx - cells[..., 0])**2 + (y - j - dy - cells[..., 1])**2
            second = np.minimum(second, np.maximum(first, ds))
            first = np.minimum(first, ds)
    return np.exp(-((np.sqrt(second) - np.sqrt(first)) / .027)**2)


def kiln():
    from landscape import mix, noise, smooth
    from pingxi_tiles import SIZE

    unit = (np.arange(SIZE) + .5) / SIZE
    u, v = np.meshgrid(unit, unit)
    section = profile()
    h = np.interp(v, meridian(section), section[:, 0])
    x = SPAN[0] * u

    def fired(scale, seed, stretch=1.):
        # Both sides of the seam see identical value noise, including its first derivative.
        z = h / stretch
        return mix(noise(x, z, scale, seed), noise(x - SPAN[0], z, scale, seed), smooth(.2, .8, u))

    fire = fired(.126, 94)
    grain = fired(.008, 931)
    pores = fired(.0029, 371)
    runs = fired(.019, 192, 10) + .38 * fired(.0064, 717, 14)
    crack = crazing(u, v, .36 * grain + .71 * fire)
    clay = smooth(.107, .049, h - .028 * runs - .013 * fire)
    iron = smooth(.08, .88, runs + .38 * fire) * smooth(.101, .497, h)
    fleck = smooth(.47, .94, pores + .17 * grain)
    salt = smooth(.795, .889, v) * smooth(.918, .84, v)
    # Double bands of pale slip and a combed, undulating line below the lashings.
    phase = 2 * np.pi * 19 * u
    z = h + .0019 * fire + .00054 * grain
    line = np.exp(-((z - .55 - .011 * np.cos(phase + .23 * fire)) / .0027)**2)
    line += np.exp(-((abs(z - .55) - .019) / .0017)**2) + .61 * np.exp(-((z - .523) / .0017)**2)
    slip = np.minimum(1., line) * smooth(-.81, .3, .35 * fire + .45 * pores + .16 * grain)
    pigment = (.94 + .37 * fire + .11 * grain + .055 * pores - .19 * crack)[..., None] * (.063, .031, .021)
    pigment += (iron + .29 * fleck)[..., None] * (.107, .066, .032)
    pigment += (clay + .66 * salt + .96 * slip)[..., None] * (.207, .117, .051)
    unglazed = clay + .53 * salt
    roughness = .14 + .8 * unglazed + .081 * grain + .24 * crack + .064 * pores + .21 * slip
    relief = .48 + .072 * pores + .055 * grain + .117 * slip - .15 * crack + .074 * iron
    relief += .044 * np.sin(730 * h + fire) + .048 * runs
    return np.clip(np.dstack((pigment, roughness, relief)), .004, .99)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_pingxi import configure_paths

    configure_paths()
    from pingxi_tiles import bake

    bake(Path(sys.argv[sys.argv.index("--") + 1]).resolve(), NAME, kiln(), Path(__file__).name)
