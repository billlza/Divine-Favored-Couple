"""Fractured flagstones with a protected centre and three safe foot lanes."""

from math import cos, sin, tau

from geometry import Model, light
from mathutils import Vector
from rite_marks import BASE, Z
from rite_recoil import GUARDS


def half_plane(poly, normal, mid):
    """Clip one Voronoi cell by the bisector between neighbouring seeds."""
    result = []
    previous = poly[-1]
    d0 = (previous - mid).dot(normal)
    for p in poly:
        d1 = (p - mid).dot(normal)
        if (d0 <= 0.0) != (d1 <= 0.0):
            result.append(previous.lerp(p, d0 / (d0 - d1)))
        if d1 <= 0.0:
            result.append(p)
        previous, d0 = p, d1
    return result


def split_field(rng):
    # Unequal seed spacing avoids rows of bricks. Continue the field
    # beyond the exposed rim so every visible cell has neighbours.
    seeds = []
    for i in range(1797):
        a = rng.random() * tau
        r = 4.413 * rng.random() ** 0.63
        point = Vector((r * cos(a), r * sin(a)))
        if r < 0.471 or any((v - point).length_squared < 0.017 for v in seeds):
            continue
        seeds.append(point)
    for p in seeds:
        if p.length < 0.957 or p.length > 2.61 + 0.311 * sin(3.77 * p.x) + 0.413 * cos(4.3 * p.y):
            continue
        if any((p + BASE.xy - Vector(xy)).length < 1.29 for xy, _, _, _ in GUARDS):
            continue
        poly = [p + Vector((x, y)) for x, y in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))]
        for v in seeds:
            if v == p or (v - p).length_squared > 1.0:
                continue
            poly = half_plane(poly, v - p, (v + p) * 0.5)
        # Favour the front of the platform. Do not raise any slab on
        # the walkway or below the central kneeling figure.
        if (
            min(q.x + BASE.x for q in poly) < 2.417
            or min(q.length for q in poly) < 0.837
            or any((q + BASE.xy - Vector(xy)).length < 0.837 for q in poly for xy, _, _, _ in GUARDS)
        ):
            continue
        yield p, poly


def stone_fragment(m, rng, pivot, outline):
    # Pack a pivot relative to the event in the two unused pigment
    # lanes. Keep the original, surveyed stone UVs on every triangle.
    centre = (0.5 + pivot.x / 8.0, 0.5 - pivot.y / 8.0, 0.0, 0.0)

    def vertex(q, h):
        v = BASE.xy + q
        index = m.point((v.x, v.y, Z + h))
        m.paint[index] = centre
        return index

    # Several planes meet at the spalled rim. Both sides of a crack
    # follow the same edge, yet each has a different broken bevel.
    upper = []
    middle = []
    lower = []
    h = rng.uniform(0.0031, 0.0061)
    bevel = rng.uniform(0.73, 1.37)
    for q in outline:
        middle.append(vertex(q.lerp(pivot, 0.017), h - 0.0091))
        lower.append(vertex(q.lerp(pivot, 0.047), -0.133))
        upper.append(vertex(q.lerp(pivot, bevel * rng.uniform(0.061, 0.113)), h))
    m.face("pressureSlate", *upper)
    m.join("pressureSlate", middle, upper)
    m.join("pressureSlate", lower, middle)
    m.face("pressureSlate", *reversed(lower))


def splinters(rng):
    m = Model("Rite | fractured stone")
    for pivot, outline in split_field(rng):
        stone_fragment(m, rng, pivot, outline)
    m.build()


def updraft(rng):
    m = Model("Rite | scarlet updraft")
    # The bulk of the smoke is volumetric. These fine, broken threads
    # carry sparks above the crack without drawing a full shell.
    for i in range(173):
        bearing = 2.399 * i
        height = rng.uniform(0.391, 15.713)
        span = rng.uniform(0.183, 3.031)
        reach = rng.uniform(1.19, 2.17)
        turn = rng.uniform(0.31, 1.33)
        width = rng.uniform(0.009, 0.071)
        last = None
        for j in range(23):
            t = j / 22
            h = height + t * span
            a = bearing + t * turn
            r = reach * (0.913 + 0.091 * sin(5.0 * t + 1.311 * i))
            drift = 0.041 * h
            row = []
            for k in range(3):
                u = k / 2
                b = a + (u - 0.5) * width
                p = BASE + Vector((r * cos(b) + drift, r * sin(b), h))
                row.append(m.mapped(p, u, 1.0 - t))
            if last:
                m.band("scarletBreath", last, row, smooth=True)
            last = row
    m.build()
    light(
        "Rite | central flame",
        BASE + Vector((0.647, 0.171, 0.873)),
        4.317,
        color=(1.31, 0.097, 0.017),
        landmark=True,
    )
