"""Lin Lingling at the briefing and on the mountain."""

from dataclasses import replace
from math import cos, sin, tau
from random import Random

from mathutils import Vector

from court_dress import lashes, lip_colour
from felines import rigid
from fine_hair import strand
from geometry import Model
from jiange_house import eyes
from seated_portrait import Portrait, heads
from unbound_hair import crown

SCALE = 0.791


def lin_face(name, base, neck, end, blinks, *, words=(), brows=()):
    head = Portrait(name, "dyer", base, 1.568, iris="irisGlaze")
    head.pattern = replace(head.pattern, skin=(0.587, 0.317, 0.216))
    heads.build(head, beard=False, headwear=False)
    lip_colour(head)
    hairline = crown(head)
    if words:
        from speaking import act

        act(head, neck, end, name, words, brows, astonished=True)
    head.attach(neck, eyes(blinks, end))
    lashes(head)
    m = Model(name + " | tied hair")
    tie = Vector((0, 0.078, 1.59))
    m.cushion("hair", tie, (0.046, 0.037, 0.041), loops=13, sides=21)
    m.hoop("ink", (0, 0.091, 1.561), 0.032, 0.007, sides=24)
    for k in range(51):
        a = tau * k / 51
        line = [tie + Vector((0.029 * cos(a), 0.029 * sin(a), 0))]
        for j in range(1, 17):
            u = j / 16
            x = 0.029 * cos(a + 2.14 * u) + 0.031 * sin(4.73 * u)
            y = 0.021 * sin(a + 2.14 * u) + 0.047 * sin(2.97 * u) + 0.084 * u
            line.append(tie + Vector((x, y, -u * (0.281 + 0.029 * sin(23.16 * a)))))
        m.cable("hair", line, 0.0043, end_radius=0.00073, sides=5)
    rigid(m, base, 0, 1, neck)
    locks = Model(name + " | loose fringe")
    rng = Random(name + ".fringe")
    for side in (-1, 1):
        for k in range(77):
            slot = k / 76
            x = (0.007 + 0.048 * slot) * side
            p = hairline(x, -0.063 + 0.011 * slot)
            b = Vector((0.057 * side, -0.163 + 0.059 * slot, 1.667))
            end_point = Vector(
                (
                    (0.069 + 0.01 * slot) * side,
                    -0.107 + 0.051 * slot,
                    1.609 - 0.089 * slot + rng.uniform(-0.013, 0.013),
                )
            )
            line = []
            for i in range(16):
                u = i / 15
                q = p.lerp(b, u).lerp(b.lerp(end_point, u), u)
                line.append(q + Vector((0.0021 * sin(u * 5.3 + k), 0.0031 * cos(u * 3.747 + k), 0)))
            strand(locks, line, rng.uniform(0.00021, 0.00041), 0.000043, density=0.89)
    rigid(locks, base, 0, 1, neck)
