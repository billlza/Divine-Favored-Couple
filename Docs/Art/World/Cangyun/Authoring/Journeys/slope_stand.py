"""Windswept pines on the near terraces, with needles on exposed twigs."""

from math import cos, sin, tau

from cliff_pines import UP, spray
from mathutils import Vector


def slope_stand(m, surface, x, d, h, rng):
    root = surface.ray_cast((x, d, 51.0), (0, 0, -1))[0]
    if root is None:
        raise ValueError(f"Missing bank beneath tree {x}/{d}")
    drift = rng.uniform(-0.179, 0.17)
    twist = rng.uniform(-0.21, 0.173)
    root -= UP * 0.097 * h
    start = rng.uniform(0.0, tau)

    def trunk(t):
        return root + h * Vector((drift * t + 0.041 * sin(9 * t), twist * t - 0.043 * sin(6 * t), t))

    m.cable("bark", [trunk(i / 12) for i in range(13)], 0.029 * h, end_radius=0.004 * h, sides=6)

    def tip(p, dir, length):
        cross = Vector((-dir.y, dir.x, 0.0))
        # Separate spray clusters and sharp needles with pockets of sky.
        shade = rng.choice(("spruce", "pine"))
        spray(m, rng, p, dir, length, shade)
        for _ in range(11):
            u = rng.uniform(-0.9, 0.9)
            shoot = dir + u * cross
            begin = p + 0.17 * shoot * length
            end = p + length * (shoot * rng.uniform(0.739, 1.243) + UP * rng.uniform(-0.171, 0.641))
            width = length * rng.uniform(0.06, 0.11) * cross
            m.face(shade, m.point(begin - width), m.point(begin + width), m.point(end))

    for i in range(12):
        t = 0.181 + 0.071 * i
        a = start + i * 2.394 + rng.uniform(-0.131, 0.131)
        direction = Vector((cos(a), sin(a), 0.0))
        cross = Vector((-sin(a), cos(a), 0.0))
        size = h * (0.291 - 0.21 * t) * rng.uniform(0.74, 1.21)
        shoot = trunk(t)
        toward = shoot + size * (0.45 * direction - 0.041 * UP)
        end = shoot + size * (direction + 0.171 * UP)
        m.cable("bark", [shoot, toward, end], h * 0.0091, end_radius=h * 0.0027, sides=4)
        if i == 0:
            continue
        tip(end, direction, size * 0.573)
        edge = toward + size * (0.283 * direction + 0.39 * cross + 0.221 * UP)
        m.pole("bark", toward, edge, 0.0053 * h, 0.0017 * h, sides=4)
        tip(edge, (direction + cross).normalized(), size * 0.47)
    tip(trunk(1.0), Vector((cos(start), sin(start), 0.0)), h * 0.113)
