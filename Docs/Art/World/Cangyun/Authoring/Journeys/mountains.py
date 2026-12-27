"""Encircling watershed meshes. Elevation and shadows survive arbitrary camera turns."""

from math import tau

import numpy as np

from geometry import Model


def value_noise(x, y, lattice):
    def fetch(i, j):
        return lattice[j % len(lattice), i % len(lattice)]

    ix = np.floor(x).astype("i")
    iy = np.floor(y).astype("i")
    a, b = x - ix, y - iy
    u, v = a * a * (3.0 - 2.0 * a), b * b * (3.0 - 2.0 * b)
    first = (1.0 - u) * fetch(ix, iy) + u * fetch(ix + 1, iy)
    last = (1.0 - u) * fetch(ix, iy + 1) + u * fetch(ix + 1, iy + 1)
    return first * (1.0 - v) + last * v


def watershed(
    rng,
    *,
    centre=(0.0, 0.0),
    base=-4.0,
    radii=(74.0, 142.0, 251.0),
    heights=(49.0, 96.0, 171.0),
    surface="ridge",
    terrain="forest",
    window=0.0,
    columns=354,
    rows=33,
    fill=True,
):
    """Loft overlapping ranges instead of camera-aligned backdrops.

    Increasing window opens the first ridges only on the positive Y (forward)
    side. This preserves existing terrain and the sightline of a waterfall.
    """
    generator = np.random.default_rng(rng.randrange(2**31))
    table = generator.uniform(-1.0, 1.0, (128, 128))
    hills = Model("Catchment | " + terrain)
    for layer, (radius, relief) in enumerate(zip(radii, heights, strict=True)):
        # Work in Cartesian coordinates on the ring, continuous across north.
        a = np.arange(columns, dtype=float)[None, :] * tau / columns
        d = np.linspace(0.0, 1.0, rows)[:, None]
        dx, dy = np.sin(a), np.cos(a)
        x, y = dx * (1.0 + 0.85 * d) * 8.0 + 27 * layer, dy * (1.0 + 0.85 * d) * 8.0

        def noise(f, t=0.0):
            return value_noise(x * f + t, y * f - t, table)

        phase = (layer + 0.1) * 3.3
        offset = 0.27 * noise(0.53, phase) + 0.052 * noise(1.79) + 0.017 * noise(4.19)
        shift = a + 0.026 * noise(0.41) + 0.009 * noise(1.12, phase)
        ridge = d + 0.18 * noise(0.514, 8.0) + 0.10 * noise(0.73) + 0.039 * noise(1.374)
        taper = np.maximum(0.0, 1.0 - np.abs(2.0 * (ridge - 0.56))) ** 0.68
        crown = 0.743 + 0.31 * noise(0.321, phase) + 0.34 * noise(0.833) + 0.08 * noise(1.917, phase)
        ribs = 1.0 - abs(noise(1.51) + 0.306 * noise(2.67, phase))
        cut = abs(noise(0.834, 6.1) + 0.18 * noise(2.91, 2.0))
        edge = abs(np.sin(4.13 * x + 1.48 * y + noise(0.91)))
        rock = (0.539 + 0.27 * crown + 0.327 * ribs - 0.083 * edge) * np.maximum(0.36, crown)
        rock -= 0.34 * np.exp(-cut * cut * 33.0)
        rock += 0.117 * noise(2.08) + 0.046 * noise(3.84) + 0.022 * noise(7.6)
        # Several talus passes distribute single-cell spires into a broken ridge.
        h = taper * np.maximum(0.01, rock)
        for _ in range(3):
            h = 0.51 * h + 0.18 * (np.roll(h, 1, axis=1) + np.roll(h, -1, axis=1)) + 0.13 * taper
        h = 0.78 * h + 0.11 * (np.roll(h, 1, axis=0) + np.roll(h, -1, axis=0))
        if terrain == "gorge":
            h *= 0.66 + 0.63 * np.minimum(1.0, h * 2.5)
        if terrain == "spires":
            h = np.power(h, 1.55)
        incise = (0.6 + 0.332 * noise(0.497, 13.0)) * np.clip((0.28 - d) / 0.26, 0.0, 1.0)
        z = base + relief * (h - incise - 0.41 * np.maximum(0.0, (d - 0.904) * 10.0))
        reach = radius * (0.853 + 0.861 * d + 0.484 * offset + 0.024 * ribs)
        open_side = np.clip((dy - 0.69) / 0.29, 0.0, 1.0)
        reach += window * open_side
        u = reach * np.sin(shift) + centre[0]
        v = reach * np.cos(shift) + centre[1]
        prev = None
        for k in range(rows):
            ring = [hills.point(pt) for pt in zip(u[k], v[k], z[k])]
            if prev:
                hills.smooth.extend(range(len(hills.faces), len(hills.faces) + len(ring)))
                hills.join(surface, prev, ring)
            prev = ring
    if fill:
        hills.box(surface, (*centre, base - heights[0] - 0.263), (radii[0] * 2.25, radii[0] * 2.25, 0.42))
    hills.build()
