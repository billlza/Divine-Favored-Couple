"""Grafted vines on the waterside beams, folded banners on hanging racemes."""

from math import cos, sin, tau

from mathutils import Vector


def petal(m, key, origin, heading, length, width):
    x, d, z = origin
    dx, dy = cos(heading), sin(heading)
    # A curved blade with a ridge down the centre.
    rows = []
    for t, r in ((0.0, 0.079), (0.34, 0.81), (0.74, 1.0), (1.0, 0.253)):
        row = []
        for s in (-1, 0, 1):
            side = s * width * r
            point = (
                x + dx * t * length - side * dy,
                d + dy * t * length + side * dx,
                z + length * (0.63 * t - 0.76 * t * t - 0.16 * abs(s) * r),
            )
            row.append(m.point(point))
        if rows:
            m.band(key, rows[-1], row, smooth=True)
        rows.append(row)


def vine(m, x, d, height, rng, *, inner=False):
    phase = rng.uniform(0, tau)
    for j in range(3):
        line = []
        for i in range(31):
            t = i / 30
            a = phase + 2.109 * j + 7.6 * t + 0.137 * sin(23 * t)
            r = 0.197 - 0.037 * t + 0.014 * cos(a * 3)
            line.append((x + r * cos(a), d + r * sin(a), height - 3.687 * (1.0 - t)))
        m.cable("bark", line, 0.048, end_radius=0.022, sides=7)
    for s in (-1, 1):
        branch = []
        for j in range(19):
            t = j / 18
            offset = 0.317 * sin(3.739 * t + phase) + 0.132 * cos(10 * t)
            p = Vector((x + offset, d + s * 2.393 * t, height + 0.138 * sin(11 * t + phase)))
            branch.append(p)
            angle = phase + j * 2.397
            # A pinnate leaf with pairs along a shared rachis.
            if j % 2 == 0:
                q = p + Vector((0.497 * cos(angle), 0.497 * sin(angle), 0.107 * sin(angle)))
                m.pole("culm", p, q, 0.012, 0.004, sides=5)
                for k in range(6):
                    base = p.lerp(q, 0.12 + 0.148 * k)
                    for side in (-1, 1):
                        petal(
                            m,
                            rng.choice(("willow", "spruce", "celadonLeaf")),
                            base,
                            angle + side * (1.0 - 0.1 * k),
                            0.17 - 0.011 * k,
                            0.053 - 0.003 * k,
                        )
            if j % 3 == 1:
                raceme(m, p, rng, limit=0.781 if inner else 1.291)
        m.cable("bark", branch, 0.037, end_radius=0.007)


def raceme(m, p, rng, *, limit):
    """Broad opening flowers at the shoulder, folded buds at the tip."""
    length = rng.uniform(0.447, limit)
    a = rng.uniform(0, tau)
    count = max(13, round(length * 29))
    last = p
    for j in range(1, count + 1):
        t = j / count
        q = p + Vector((0.063 * sin(t * 3 + a) - 0.063 * sin(a), 0.067 * sin(5 * t) * t, -length * t))
        m.pole("culm", last, q, 0.0041, sides=4)
        angle = 2.399 * j + a
        spread = (1.24 - 0.84 * t) * (0.83 + 0.19 * cos(angle))
        size = 0.09 * spread
        at = q + Vector((0.56 * size * cos(angle), 0.56 * size * sin(angle), -0.47 * size))
        m.pole("culm", q, at, 0.0037, 0.002, sides=4)
        tone = rng.choice(("violetBud", "violetPetal")) if t < 0.871 else "violetBud"
        m.cushion(tone, at, (size * 0.496, size * 0.35, size * 0.63), yaw=angle, sides=6, loops=3)
        if t < 0.819:
            petal(m, "violetPetal" if j % 3 else "violetLip", at, angle, size, size * 0.687)
            for s in (-1, 1):
                petal(m, tone, at, angle + 0.97 * s, size * 0.69, size * 0.419)
            m.cushion(
                "pollen",
                at + Vector((0.316 * size * cos(angle), 0.316 * size * sin(angle), 0.43 * size)),
                (0.012, 0.013, 0.013),
                sides=5,
                loops=3,
            )
        last = q
