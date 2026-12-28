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
    sculpt=None,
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
        if sculpt is not None:
            u, v, z = sculpt(u, v, z, layer)
        prev = None
        for k in range(rows):
            ring = [hills.point(pt) for pt in zip(u[k], v[k], z[k])]
            if prev:
                hills.smooth.extend(range(len(hills.faces), len(hills.faces) + len(ring)))
                hills.join(surface, prev, ring)
            prev = ring
    if fill:
        hills.box(surface, (*centre, base - heights[0] - 0.263), (radii[0] * 2.25, radii[0] * 2.25, 0.42))
    return hills.build()


def mesa(m, xyz, axes, rng, *, key="ridge", floating=False, resolution=32):
    """A weathered crown at xyz, with lobed ridges, ledges and a tapered foot."""
    from math import pi, sin, cos, tau

    x, y, z = xyz
    rx, ry, drop = axes
    phase = rng.random() * tau
    lean = rng.uniform(-0.43, 0.43)
    channels = [(rng.uniform(0, tau), rng.uniform(4, 17), rng.uniform(0.07, 0.27)) for _ in range(5)]
    rows = max(13, int(0.66 * resolution))
    prev = None
    for i in range(rows + 1):
        t = i / rows
        top = max(0.0, (t - 0.71) / 0.29)
        span = (0.843 + 0.166 * (1 - t) + 0.12 * sin(11.31 * t + phase)) * (1.0 - 0.731 * top**1.81)
        if floating:
            span *= 0.041 + 0.97 * sin(0.5 * pi * t) ** 1.273
        ring = []
        for j in range(resolution):
            a = tau * j / resolution
            ridge = (
                0.94
                + 0.149 * cos(5 * a + 0.791 * phase)
                + 0.093 * cos(11 * a - 1.32 * t + phase)
                + 0.036 * sin(21 * a + 0.417 * t)
            )
            for direction, narrow, gain in channels:
                gap = 1 - cos(a - direction - 0.171 * sin(4.1 * t + a))
                ridge -= gain * np.exp(-gap * narrow)
            band = 0.067 * sin(47 * t + 0.87 * sin(4 * a)) + 0.057 * sin(17 * t + 2.169 * a)
            r = span * max(0.33, ridge + band + rng.uniform(-0.017, 0.017))
            u = x + rx * (r * cos(a) + (1 - t) * lean)
            v = y + ry * (r * sin(a) + 0.147 * sin(6.0 * t) * sin(pi * t))
            h = (
                z
                - drop * (1.0 - t)
                + min(rx * 0.23, drop * 0.076)
                * (0.173 * sin(a + phase) + 0.417 * cos(3 * a - 0.31 * t) + 0.117 * cos(12 * a))
            )
            ring.append(m.point((u, v, h)))
        if prev:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(ring)))
            m.join(key, prev, ring)
        else:
            low = m.point((x + rx * lean, y, z - drop - ry * 0.17))
            for j in range(resolution):
                m.face(key, low, ring[j], ring[j - 1])
        prev = ring
    top = m.point((x, y, z + 0.077 * rx))
    for j in range(resolution):
        m.face(key, top, prev[j - 1], prev[j])


def ridge_pines(m, xyz, height, rng, count):
    """Compact mid-ground silhouettes on the sheltered side of a summit."""
    from math import cos, sin
    from garden import tree

    for i in range(count):
        a = i * 2.4
        scale = height * rng.uniform(0.431, 1.07)
        x, y, z = xyz
        tree(
            m,
            (x + height * 0.21 * sin(a), y + height * 0.24 * cos(a), z - height * 0.359),
            scale,
            rng,
            species="pine",
            full=False,
        )


def wooded_peak(m, summit, axes, height, rng, count, *, resolution=24):
    """A mesa is measured down from its crown. Root each tree on the
    actual upper face of the new rock, including the eroded channels."""
    from mathutils.bvhtree import BVHTree
    start, faces = len(m.points), len(m.faces)
    mesa(m,summit,axes,rng,resolution=resolution)
    hull=BVHTree.FromPolygons(m.points[start:], [[i-start for i in f] for f in m.faces[faces:]])
    distant_grove(m, summit, height, rng, count, ground=hull)


def distant_grove(m, xyz, height, rng, count, *, ground=None):
    """Distant pine silhouettes with overlapping, wind-swept whorls.

    At 100 metres the individual needles and bark splinters of a foreground
    pine project to much less than one pixel. Keep trunk, crown and gaps.
    """
    from math import cos, sin
    from mathutils import Vector

    x, y, z = xyz
    for tree_id in range(count):
        size = height * rng.uniform(0.619, 1.271)
        angle = tree_id * 2.399
        base = Vector((x + 0.349 * height * sin(angle), y + 0.349 * height * cos(angle), z - height * 0.21))
        if ground is not None:
            point=ground.ray_cast((base.x, base.y, z+height),(0,0,-1))[0]
            if point is None:
                raise ValueError(f"Missing ledge under grove at {xyz}")
            base.z=point.z-.089*size
        tilt = rng.uniform(-0.157, 0.191)

        def trunk(v):
            return base + size * Vector((tilt * v + 0.054 * sin(v * 4), 0.091 * v, v))

        m.cable(
            "bark", [trunk(0), trunk(0.42), trunk(0.86), trunk(1.0)], 0.03 * size, end_radius=0.006 * size, sides=6
        )
        for j in range(13):
            a = j * 2.399 + angle
            t = j / 13.0
            d = Vector((cos(a), sin(a), 0))
            r = (0.279 - 0.207 * t) * size
            centre = trunk(0.241 + 0.703 * t)
            tip = centre + r * d + Vector((0, 0, 0.12 * r))
            m.pole("bark", centre, tip, 0.027 * r, 0.011 * r, 4)
            m.cushion(
                "pine" if (j + tree_id) % 3 else "spruce",
                tip - 0.277 * r * d + Vector((0, 0, 0.14 * r)),
                (0.921 * r, 0.637 * r, 0.414 * r),
                loops=3,
                sides=7,
                yaw=a,
            )
