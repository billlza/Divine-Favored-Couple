"""Petal fans and stamens for winter and island peach trees."""

from math import sin, cos, tau
from mathutils import Vector


def flower(m, base, axis, radius, rng, close):
    normal = axis.normalized()
    u = normal.orthogonal().normalized()
    v = normal.cross(u)
    roll = rng.uniform(-0.43, 0.43)
    key = rng.choice(("blush", "lotus", "blush", "pinkSilk", "pinkSilk", "pinkSnow"))
    # Slender calyx, broader shoulders and the notch at the tip of each petal.
    if close:
        m.pole("reed", base - 0.36 * radius * normal, base, 0.141 * radius, 0.381 * radius, 6)
        for i in range(5):
            a = tau * i / 5 + roll
            d = u * cos(a) + v * sin(a)
            t = normal.cross(d)
            lift = rng.uniform(0.11, 0.43)
            last = None
            for reach, width, z in (
                (0.042, 0.071, 0),
                (0.438, 0.298, 0.138),
                (0.823, 0.36, 0.221),
                (1.02, 0.251, lift),
            ):
                row = []
                for s in (-1, 0, 1):
                    cut = 0.117 if reach > 1 and s == 0 else 0
                    pt = base + radius * (d * (reach - cut) + t * width * s + normal * (z + abs(s) * 0.071))
                    row.append(m.point(pt))
                if last:
                    m.band(key, last, row, smooth=True)
                last = row
        for i in range(5):
            a = tau * i / 5
            point = base + radius * (normal * 0.431 + 0.193 * (u * cos(a) + v * sin(a)))
            m.pole("pollen", base, point, radius * 0.018, radius * 0.043, 4)
    else:
        center = m.point(base)
        rim = []
        for i in range(5):
            for f, r, h in ((-0.499, 0.486, 0.138), (-0.217, 1.03, 0.266), (0.219, 0.967, 0.191)):
                a = tau * (i + f) / 5 + roll
                rim.append(m.point(base + radius * (r * (cos(a) * u + sin(a) * v) + normal * h)))
        for i in range(len(rim)):
            m.smooth.append(len(m.faces))
            m.face(key, center, rim[i - 1], rim[i])


def bough(m, point, axes, rng, *, fine=False):
    origin = Vector(point)
    side = max(0.39, axes[0])
    # Reserve the individual anthers for the reachable edge of the canopy.
    near = fine and abs(origin.x) < 6.34 and origin.z < 11.4
    count = 8 if near else (6 if abs(origin.x) < 8 else 5)
    for i in range(count - 1):
        a = i * 2.399 + rng.uniform(-0.271, 0.329)
        unit = Vector((cos(a), sin(a), rng.uniform(-0.62, 0.56)))
        across = Vector((-sin(a), cos(a), rng.uniform(-0.29, 0.29)))
        knee = origin + side * (0.513 * unit + 0.164 * across)
        end = origin + unit * side * rng.uniform(0.76, 1.09)
        m.cable("bark", [origin, knee, end], side * 0.0121, sides=4, end_radius=0.0031)
        for j in range(count):
            f = 0.091 + 0.889 * j / (count - 1)
            stem = origin.lerp(knee, f * 2) if f < 0.5 else knee.lerp(end, f * 2 - 1.0)
            b = j * 2.399 + rng.uniform(-0.349, 0.36)
            spread = Vector((0, 0, sin(b))) + across * cos(b)
            position = stem + spread * side * rng.uniform(0.069, 0.142)
            r = rng.uniform(0.049, 0.083) * min(1.42, max(0.837, side))
            close = near and j in (3, 7) and i % 2 == 0
            m.pole("reed", stem, position, 0.008, 0.005, 4)
            flower(m, position, spread + unit * 0.426, r, rng, close)
            if j % 3 == 1:
                tip = stem + unit * r * 1.941 - spread * r * 0.849
                mid = stem.lerp(tip, 0.5)
                m.face(
                    "willow",
                    m.point(stem),
                    m.point(mid + across * r * 0.334),
                    m.point(tip),
                    m.point(mid - across * r * 0.341),
                )
