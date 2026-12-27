"""Chipped masonry, inscriptions, and relief, built in object space."""

from math import sin, cos, pi, tau

from mathutils import Vector


def boulder(m, key, xyz, radii, rng, *, sides=9, lean=0.14, fracture=0.22, floating=False):
    """Use the same silhouette up the bedding plane so cleavage reads as strata."""
    x, y, z = xyz
    rx, ry, rz = radii
    base = len(m.points)
    crown = rng.uniform(-lean, lean)
    az = rng.random() * tau
    slopes = [rng.uniform(0.78, 1.17) for _ in range(sides)]
    prev = None
    for dz, thickness in ((-0.95, 0.41), (-0.63, 0.92), (0.28, 1.0), (0.78, 0.77), (0.94, 0.42)):
        row = []
        for j in range(sides):
            a = j * tau / sides + az + 0.041 * dz
            r = thickness * slopes[j] * rng.uniform(0.9, 1.1)
            h = dz + rng.uniform(-fracture, fracture) * thickness * 0.43
            row.append(
                m.point((x + rx * (r * cos(a) + crown * h), y + ry * (r * sin(a) - 0.21 * crown * h), z + rz * h))
            )
        if prev is None:
            m.face(key, *reversed(row))
        else:
            m.join(key, prev, row)
        prev = row
    m.face(key, *prev)
    if floating is not False:
        phase = rng.uniform(0.08, 0.95), rng.random() * tau if floating is True else floating
        for i in range(base, len(m.points)):
            m.chart[i] = phase


def ring_seal(m, xyz, radius, *, key="gilt", count=12, angle=0.0, vertical=False, broken=0.0, offset=0.0):
    """Two concentric arcs and a register of individually inset seal strokes."""
    x, y, z = xyz

    def at(t, r, h=0.0):
        u, v = radius * r * cos(t + offset), radius * r * sin(t + offset)
        if vertical:
            return (x + cos(angle) * u - sin(angle) * h, y + sin(angle) * u + cos(angle) * h, z + v)
        return (x + u, y + v, z + h)

    for factor, thickness in ((0.798, 0.0047), (0.951, 0.0053), (1.0, 0.0101)):
        samples = count * 6
        end = int(samples * (1.0 - broken))
        m.cable(
            key, [at(tau * i / samples, factor) for i in range(end)], radius * thickness, sides=5, closed=not broken
        )
    for i in range(int(count * (1.0 - broken))):
        a = tau * (i + 0.5) / count
        edge = 0.11 * pi / count
        m.cable(
            key,
            [
                at(a - edge * 2.6, 0.855),
                at(a - edge, 0.855),
                at(a - edge, 0.918),
                at(a + edge, 0.918),
                at(a + edge, 0.855),
                at(a + edge * 2.6, 0.855),
            ],
            radius * 0.008,
            sides=4,
        )
        t = a - pi / count
        m.pole(key, at(t, 0.761), at(t, 0.953), radius * 0.0067, sides=4)


def blade(m, xyz, axis, scale=1.0, *, handle="ebony", guard="bronze", steel="silver", yaw=0.0):
    """The origin is at the guard. The blade points along axis."""
    pivot = Vector(xyz)
    axis = Vector(axis).normalized()
    width = axis.orthogonal().normalized()
    width = width * cos(yaw) + axis.cross(width) * sin(yaw)
    normal = axis.cross(width)

    def point(a, b=0.0, c=0.0):
        return pivot + scale * (axis * a + width * b + normal * c)

    prev = None
    for length, w in ((0.012, 0.037), (0.104, 0.035), (0.72, 0.026), (0.898, 0.019), (0.99, 0.001)):
        row = [m.point(point(length, u, v)) for u, v in ((w, 0), (0, w * 0.28), (-w, 0), (0, -w * 0.28))]
        if prev:
            m.join(steel, prev, row)
        prev = row
    m.pole(handle, point(-0.274), pivot, 0.017 * scale, 0.022 * scale, sides=10)
    for d in (-0.268, -0.214, -0.147, -0.08, -0.047, -0.012):
        m.pole(guard, point(d), point(d + 0.011), 0.023 * scale, sides=9)
    m.cable(
        guard,
        [
            point(a, b)
            for a, b in [
                (-0.055, -0.13),
                (-0.024, -0.123),
                (0.015, -0.056),
                (0.015, 0.056),
                (-0.024, 0.123),
                (-0.055, 0.13),
            ]
        ],
        0.017 * scale,
    )
    m.put(
        guard, point(-0.313), axis, [(r * scale, h * scale) for r, h in ((0.014, 0), (0.03, 0.017), (0.023, 0.048))]
    )
    m.pole("jade", point(0.002, 0, -0.027), point(0.002, 0, 0.027), 0.025 * scale, sides=8)


def cliff_path(m, p, lo, hi, rng, *, apron=1.25, depth=12.0, key="shale", spacing=2.5):
    """A continuous irregular ridge under the walking surface, with fluted buttresses."""
    for a, b in p.bands(lo, hi, spacing):
        for side in (-1, 1):
            half = (b - a) * 0.5
            x = (p.edge(a, side) + p.edge(b, side)) * 0.5 + side * apron
            y = a + half
            peak = p.elevation(y) - rng.uniform(0.08, 0.63)
            drop = depth * rng.uniform(0.41, 0.86)
            boulder(
                m,
                rng.choice((key, key, "rock")),
                (x, y, peak - drop),
                (apron * 1.26, half * 2.34, drop),
                rng,
                sides=7,
                lean=0.25,
            )
        poly = [
            (p.edge(d, side) + side * apron, d, p.elevation(d) - 0.17)
            for d, side in ((a, -1), (a, 1), (b, 1), (b, -1))
        ]
        m.slab(key, poly, min(c[2] for c in poly) - depth, bevel=0.11)


def eroded_ground(m, p, a, b, rng, *, surface="basalt", apron=2.68):
    """A connected, rutted strip. Keep the sole path within a few cm of its profile."""

    def at(y, t):
        side = -1 if t < 0.0 else 1
        distance = p.edge(y, side) - p.centre(y)
        edge = max(0.0, (abs(t) - 0.473) / 0.527)
        h = p.elevation(y)
        x = p.centre(y) + distance * t * side * 2.11 + side * edge * apron * 0.382
        ripple = 0.031 * sin(y * 2.77 + x * 3.12) + 0.017 * cos(y * 4.59 - x * 7.336) + rng.uniform(-0.019, 0.016)
        cliff = edge * edge * (0.391 * sin(y * 2.044 + side) + rng.uniform(-0.54, 0.26))
        return (x, y, h + ripple + cliff)

    last = None
    rows = [lo for lo, _ in p.bands(a, b, 0.24)] + [b]
    for i, y in enumerate(rows):
        row = []
        for j in range(47):
            u = (j - 23) * 0.043478
            if 0 < j < 46:
                u += rng.uniform(-0.013, 0.013)
            v = y
            if 0 < i < len(rows) - 1:
                v += rng.uniform(-0.27, 0.27) * min(y - rows[i - 1], rows[i + 1] - y)
            row.append(m.point(at(v, u)))
        if last:
            m.band(surface, last, row, smooth=True)
        last = row
