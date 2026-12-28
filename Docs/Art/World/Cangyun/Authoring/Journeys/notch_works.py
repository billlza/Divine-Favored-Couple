"""Suspended crossing and the broken escarpment east of the path."""

from math import atan2, cos, sin, tau

from mathutils import Vector

from cliff_pines import ledges
from craft import hall, lantern
from mountains import mesa
from rosy_cliff import pavilion_foot

UP = Vector((0, 0, 1))


def crossing(m, start, end, sag):
    """Each plank and stay samples the same hanging curve."""
    a, b = Vector(start), Vector(end)
    tangent = (b - a).xy.normalized()
    normal = Vector((-tangent.y, tangent.x, 0))
    length = (b - a).xy.length
    heading = atan2(tangent.y, tangent.x)
    n = round(length / 0.294)

    def point(t):
        return a.lerp(b, t) - UP * (4 * t * (1 - t) * sag)

    for k in range(n):
        p = point((k + 0.5) / n)
        m.box("cedar" if k % 3 else "elm", p, (length / n - 0.031, 1.513, 0.117), heading)
    for side in (-1, 1):
        foot = [point(i / n) + normal * side * 0.617 for i in range(n + 1)]
        m.cable("ebony", [p - 0.061 * UP for p in foot], 0.069, sides=6)
        for high in (0.32, 1.09):
            m.cable("bark", [p + high * UP for p in foot], 0.036 if high > 0.6 else 0.017, sides=6)
        for j, p in enumerate(foot):
            if j in (0, n):
                m.pole("elm", p - UP * 1.71, p + 1.71 * UP, 0.137, sides=9)
                m.hoop("bronze", p + UP * 1.637, 0.147, 0.031, sides=13)
                lantern(m, p + UP * 1.977, 1.03, "redlamp")
            elif not j % 3:
                m.pole("bark", p - 0.17 * UP, p + 1.147 * UP, 0.041, sides=6)
                if j >= 3:
                    m.pole("bark", foot[j - 3] + UP * 0.347, p + UP * 1.077, 0.017, sides=5)


def spurs(m, rng):
    """The eastern range steps down towards the hanging galleries.
    Leave a notch behind the first seal for a distant band of blue.
    """
    for j in range(17):
        a = (j + rng.uniform(-0.317, 0.317)) * tau / 17
        radius = rng.uniform(47, 91)
        sign = 1 if cos(a) > 0 else -1
        x = sign * max(33, abs(radius * cos(a)))
        y = radius * sin(a)
        w = rng.uniform(6.17, 13.31)
        h = rng.uniform(4.71, 37.17)
        if x > 0 and abs(y + 7) < 18:
            h = 5.3
        ledges(m, x, y, h, w, w * rng.uniform(0.47, 1.23), rng)
        for _ in range(2 + j % 2):
            offset = (0.31 + rng.random()) * w
            rise = rng.uniform(-0.717, 0.317) * h
            mesa(
                m,
                (x + offset * sign, y + rng.uniform(-0.91, 0.91) * w, h + rise),
                (w * rng.uniform(0.31, 0.73), w * rng.uniform(0.41, 0.87), h + rise + 18.31),
                rng,
                key=rng.choice(("ridge", "shale")),
                resolution=31,
            )
    for i, (x, y, z, w, d) in enumerate(
        (
            (22.71, -19.31, 15.371, 7.31, 9.741),
            (28.17, 8.74, 9.947, 8.313, 7.841),
            (-29.71, 33.317, 14.31, 8.31, 9.477),
        )
    ):
        ledges(m, x, y, z, w, d, rng)
        for shift in (-1, 1):
            xx = x + shift * 3.413
            mesa(m, (xx, y - 2.39, z - 0.917), (2.67, 4.191, z + 29), rng, resolution=39)
            ledges(m, x + shift * 2.817, y + 2.77, z - 3.17, 3.367, 4.67, rng)
        pavilion_foot(m, x, y, z + 0.53, 7.1, 6.7, rng)
        m.box("grey", (x, y, z + 0.37), (7.377, 6.971, 0.533))
        hall(
            m, (x, y, z + 0.631), 6.91, 6.31, 3.49 if i == 1 else 4.11, roof_key="celadon", gate=True, lit=True
        )
    crossing(m, (22.71, -15.897, 16.001), (28.17, 5.327, 10.577), 3.41)
    crossing(m, (-29.71, 29.947, 14.941), (-17.71, 18.637, 17.021), 2.71)


def rail(m, points):
    """Loose chain and mortised bronze eyes, with lighter marble shoulders."""
    prev = None
    for i, p in enumerate(points):
        m.lathe(
            "grey",
            p,
            [
                (0.183, -0.371),
                (0.213, -0.017),
                (0.194, 0.087),
                (0.111, 0.111),
                (0.089, 0.343),
                (0.116, 0.411),
                (0.091, 0.431),
            ],
            sides=11,
        )
        m.hoop("bronze", p + UP * 0.376, 0.111, 0.023, sides=17)
        cap = p + UP * 0.413
        m.lathe("bronze", cap, [(0.098, -0.037), (0.112, 0.001), (0.071, 0.043), (0.061, 0.069)], sides=11)
        loop = cap + 0.129 * UP
        m.rim("bronze", loop, 0.083, 0.021, angle=0.37 * (i - 4), sides=21)
        if prev is not None:
            c = prev.lerp(loop, 0.5)
            c.z -= 0.431
            strand = []
            for j in range(43):
                u = j / 42
                strand.append(prev.lerp(c, u).lerp(c.lerp(loop, u), u))
            m.cable("bronze", strand, 0.019, sides=5)
            for j in range(0, 41, 3):
                m.pole("ebony", strand[j], strand[j + 1], 0.023, sides=6)
        prev = loop
