"""Jointed culms and lance-shaped leaves for the near bank, in Blender metres."""

from math import cos, sin, pi
from mathutils import Vector

UP = Vector((0, 0, 1))


def lance(m, key, base, direction, side, length, dip, *, fine):
    """A folded leaf tapering at both ends. Keep the middle vein off the plane."""
    root = m.mapped(base, 0, 0.5)
    width = length * 0.08
    previous = None
    for distance, spread in ((0.18, 0.62), (0.48, 1), (0.81, 0.48)) if fine else ((0.39, 1),):
        at = (
            base
            + direction * (distance * length)
            + UP * (length * (0.087 * sin(pi * distance) - dip * distance**2))
        )
        row = [
            m.mapped(
                at + side * (t * width * spread) + UP * (0.33 * width if t == 0 else 0), distance, (t + 1) * 0.5
            )
            for t in (-1, 0, 1)
        ]
        if previous:
            m.band(key, previous, row, smooth=True)
        else:
            m.face(key, root, row[1], row[0])
            m.face(key, root, row[2], row[1])
        previous = row
    tip = m.mapped(base + length * (direction - UP * dip), 1, 0.5)
    m.face(key, previous[0], previous[1], tip)
    m.face(key, previous[1], previous[2], tip)


def bamboo(m, base, height, rng, *, fine=True, facing=0):
    """Two alternate sprays grow just above each node, outward and downhill."""
    start = Vector(base)
    turn = rng.uniform(-0.53, 0.53) + facing
    slope = Vector((cos(turn), sin(turn), 0)) * rng.uniform(0.047, 0.19)

    def at(t):
        return start + height * (UP * t + slope * (0.16 * t + 0.841 * t * t))

    radius = rng.uniform(0.036, 0.063) if fine else 0.049
    n = max(11, int(2.5 * height))
    levels = [i / n for i in range(n + 1)]
    splits = 9 if fine else 6
    tone = rng.uniform(0.83, 1.19)
    for i, t in enumerate(levels[:-1]):
        bottom, top = at(t), at(levels[i + 1])
        r = radius * (1 - 0.664 * t)
        leaf = Vector(top - bottom)
        axis = leaf.normalized()
        # Pale scars and a slight dark ring where the sheath has fallen.
        first = len(m.points)
        m.pole("culm", bottom, top, r, r * 0.978, sides=splits)
        for j in range(first, len(m.points)):
            value = (0.058 + 0.017 * t, 0.117 + 0.051 * t, 0.027 + 0.018 * t)
            m.paint[j] = (*[x * tone for x in value], 0.47)
        m.pole(
            "culmNode", bottom - axis * (0.088 * r), bottom + axis * (0.374 * r), r * 1.18, r * 1.091, sides=splits
        )
        if t < 0.251 or (i % 2 == 1 and t < 0.47):
            continue
        a = 2.39996 * i + turn
        for k in range(2 if fine else 1):
            theta = a + k * 1.79
            radial = Vector((cos(theta), sin(theta), 0))
            tangent = Vector((-sin(theta), cos(theta), 0))
            span = rng.uniform(0.69, 1.21) * (1.0 - 0.62 * t)
            spans = (0, 0.46, 0.87, 1.0)
            branch = [
                bottom
                + axis * (0.27 * r)
                + span * (radial * u + UP * (0.71 * u - 0.587 * u * u) + tangent * (0.127 * sin(3 * u)))
                for u in spans
            ]
            m.cable("culm", branch, 0.0096, end_radius=0.0023, sides=4)
            for j in range(9 if fine else 6):
                u = (j + 1) / 10
                segment = next(j for j in range(3) if u <= spans[j + 1])
                t0, t1 = spans[segment : segment + 2]
                joint = branch[segment].lerp(branch[segment + 1], (u - t0) / (t1 - t0))
                shift = rng.uniform(0.27, 1.26) * (-1 if j % 2 else 1)
                axis_leaf = (radial * cos(shift) + tangent * sin(shift) + UP * rng.uniform(0.02, 0.5)).normalized()
                edge = UP.cross(axis_leaf).normalized()
                key = rng.choice(("willowSprig", "spruce", "willow", "willowSprig"))
                lance(
                    m, key, joint, axis_leaf, edge, rng.uniform(0.117, 0.324), rng.uniform(0.093, 0.41), fine=fine
                )
