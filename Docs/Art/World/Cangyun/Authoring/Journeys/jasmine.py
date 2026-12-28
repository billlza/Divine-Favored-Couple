"""The two alchemists share the same small five-petal ornament. The
braids and flyaway hairs follow the actual scalp of the current sitter.
"""

from math import cos, sin, tau, pi
from random import Random
from mathutils import Vector
from felines import rigid
from fine_hair import strand
from geometry import Model
from garment import smooth
from unbound_hair import crown


def flower_clip(clip, centre, scale, side):
    for j in range(5):
        theta = j * tau / 5 + 0.343
        stem = Vector((cos(theta), -0.07, sin(theta)))
        across = Vector((-sin(theta), 0, cos(theta)))
        rim = []
        for i in range(17):
            u = i / 16
            body = scale * sin(pi * u)
            tip = centre + body * stem + scale * 0.181 * sin(2 * pi * u) * across
            rim.append(tip + Vector((0, side * 0.004 * body / scale, 0)))
        clip.cable("gold", rim, 0.00096, sides=6)
        p = centre + stem * (scale * 0.646)
        clip.cushion("pearl", p, (0.217 * scale, 0.251 * scale, 0.219 * scale), loops=6, sides=10)
    clip.cushion("jade", centre, (scale * 0.216, scale * 0.194, scale * 0.217), loops=8, sides=12)


def jasmine(head, neck, *, formal=False, tucked=None):
    root = crown(head)
    rng = Random(head.name + " | tied jasmine")
    m = Model(head.name + " | paired plaits")
    trim = Model(head.name + " | five petals")
    for side in (-1, 1):
        h = 1.671 if formal else 1.658
        centre = Vector((side * 0.046, -0.006, h))
        m.cushion("hair", centre, (0.052, 0.061, 0.048), sides=23, loops=14)
        for j in range(47):
            a = tau * j / 47
            arc = []
            for k in range(21):
                u = k / 20
                t = 0.137 + u * (pi - 0.272)
                b = a + side * 2.314 * u
                arc.append(centre + Vector((0.052 * sin(t) * cos(b), 0.061 * sin(t) * sin(b), -0.048 * cos(t))))
            m.cable("hair", arc, 0.00361, sides=5, end_radius=0.00109)
        spray = Vector((0.093 * side, -0.049, h + 0.012))
        clip = Vector((side * 0.063, -0.011, h - 0.036))
        trim.pole("gold", clip, spray, 0.0027, 0.00161, sides=9)
        flower_clip(trim, spray, 0.0237, side)
        for j in range(3):
            q = spray + Vector((side * (0.011 + 0.011 * j), 0.027 + 0.019 * j, 0.017 + 0.014 * j))
            trim.cable(
                "jade", [spray, q + Vector((0.004 * side, 0, -0.017)), q], 0.00161, sides=6, end_radius=0.00111
            )
            trim.cushion("pearl", q, (0.0047, 0.0052, 0.0056), sides=12)
        # The braided loops fall behind the ear and pin back up at the
        # crown. A separate fine fringe sits lightly over each brow.
        for j in range(127):
            a = tau * j / 127
            w = rng.uniform(-0.014, 0.014)
            at = root(0.041 * side + w, 0.006 + 0.014 * sin(a))
            # Pin the individual ends along the inside of the knot. A
            # shared tip would fold distinct normals onto a single vertex.
            pin = centre + Vector((side * 0.013 + 0.006 * cos(a), 0.019 + 0.005 * sin(a), 0.004 + 0.31 * w))
            rope = []
            for k in range(26):
                t = k / 25
                back = sin(pi * t)
                twist = a + 19.721 * t
                drop = 0.243 if formal else 0.186
                p = at.lerp(pin, t)
                rope.append(
                    p
                    + back
                    * Vector(
                        (
                            side * (0.017 + 0.036 * sin(tau * t)) + w + 0.004 * cos(twist),
                            0.109 - 0.032 * sin(tau * t) + 0.004 * sin(twist),
                            -drop + 0.006 * sin(tau * t),
                        )
                    )
                )
            if j < 16:
                m.cable("hair", rope, 0.0097, sides=5, end_radius=0.0026)
            strand(m, rope, rng.uniform(0.00072, 0.00146), 0.00017)
        for j in range(142):
            root_x = side * rng.uniform(0.012, 0.043)
            at = root(root_x, rng.uniform(-0.084, -0.072))
            limit = rng.uniform(0.148, 0.234)
            phase = rng.uniform(-0.07, 0.07)
            points = []
            for k in range(20):
                t = k / 19
                w = sin(t * pi / 2)
                edge = 0.078 + 0.0037 * sin(j * 0.27) + 0.011 * sin(4.941 * t + phase)
                if side == tucked:
                    # Sweep the forelock over the ear. The root still shares
                    # its neighbours' direction and the tip drops behind it.
                    ear = smooth(.153, .731, t)
                    edge += .027 * sin(pi * ear) + .011 * ear
                    back = .161 * ear
                    rise = .031 * sin(pi*ear)
                else:
                    back = rise = 0.
                points.append(
                    at
                    + Vector(
                        (
                            (side * edge - root_x) * w,
                            -0.043 * sin(3.071 * t) + 0.009 * sin(t * 6.87) + 0.113 * phase * w + back,
                            0.017 * sin(t * pi * 1.117) - limit * t**1.46 + rise,
                        )
                    )
                )
            if j < 11:
                m.cable("hair", points, 0.004, sides=5, end_radius=0.00054)
            strand(m, points, rng.uniform(0.00046, 0.00116), 0.000089)
    rigid(m, head.origin, 0, 1, neck)
    rigid(trim, head.origin, 0, 1, neck)
