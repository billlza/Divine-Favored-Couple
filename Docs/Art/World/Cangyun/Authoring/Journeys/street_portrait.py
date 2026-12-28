"""Contemporary portrait fitting. The same surface, eyelids and iris as the valley actors."""

import random
from dataclasses import replace
from math import cos, pi, sin, tau

from mathutils import Euler, Quaternion, Vector

from geometry import Model
from seated_portrait import Portrait, heads


def glasses(m, h):
    """Thin frames, open lenses, nose pads and curved temples."""
    for s in (-1, 1):
        rim = []
        for i in range(40):
            a = i * tau / 40
            u, v = cos(a), sin(a)
            x = s * (0.035 + 0.0267 * u)
            y = -0.135 + 0.0067 * u
            z = h + 0.0187 * v * (1 - 0.134 * cos(2 * a)) - 0.0007
            rim.append((x, y, z))
        m.cable("iron", rim, 0.00143, closed=True, sides=7)
        m.cable(
            "bronze",
            [
                rim[0],
                (s * 0.071, -0.122, h + 0.001),
                (s * 0.083, -0.072, h + 0.001),
                (s * 0.084, -0.018, h + 0.007),
                (s * 0.081, 0.014, h + 0.005),
                (s * 0.075, 0.026, h - 0.017),
            ],
            0.00144,
            sides=7,
        )
        m.cushion("silver", (s * 0.012, -0.13, h - 0.006), (0.002, 0.004, 0.005), loops=5)
    m.cable(
        "iron",
        [(-0.009, -0.141, h), (-0.006, -0.143, h + 0.003), (0.006, -0.143, h + 0.003), (0.009, -0.141, h)],
        0.0013,
        sides=7,
    )


def cropped(m, h, reverse, *, flyaways=None):
    """Whorls over the cropped scalp. Break up the hairline with tapered locks."""
    rng = random.Random(146 if reverse else 103)
    sign = -1 if reverse else 1
    for i in range(67):
        t = (i - 33) / 33
        reach = 0.039 + 0.013 * cos(t * 5.48) + rng.uniform(-0.008, 0.012)
        if reverse:
            reach -= 0.018
        root = Vector((sign * (0.058 * t - 0.011), -0.021 + 0.021 * t * t, h + 0.109))
        tip = Vector(
            (sign * (0.074 * t + 0.009), -0.116 + 0.063 * t * t, h + 0.064 - reach + 0.006 * sin(i * 1.83))
        )
        control = Vector((sign * (0.094 * t + 0.024), -0.131 + 0.03 * t * t, h + 0.111 - 0.031 * t * t))
        line = []
        for j in range(10):
            u = j / 9
            pt = root.lerp(control, u).lerp(control.lerp(tip, u), u)
            pt.y -= 0.016 * sin(pi * u)
            pt.x += 0.0047 * sin(4.886 * u + t * 3.74)
            line.append(pt)
        m.cable("hair", line, rng.uniform(0.00134, 0.00354), end_radius=0.00029, sides=5)
        if flyaways is not None:
            from fine_hair import strand

            for n in range(3):
                trail = []
                phase = i * 2.39 + n * 1.17
                for j, q in enumerate(line):
                    f = j / 9
                    trail.append(
                        q
                        + Vector(
                            (
                                0.0043 * sin(phase + f * 3.73) * f,
                                -0.0071 * sin(pi * f) - 0.003 * abs(sin(phase)) * f,
                                0.0031 * sin(pi * f) - 0.0073 * f * f * cos(phase),
                            )
                        )
                    )
                strand(flyaways, trail, 0.00026, 0.000041, density=0.63 + 0.177 * sin(phase))


def untrimmed(name, base, eye_height, *, spectacles, iris):
    head = Portrait(name, "porter", base, eye_height, iris=iris)
    head.pattern = replace(head.pattern, skin=(0.44, 0.235, 0.141) if spectacles else (0.547, 0.30, 0.187))
    heads.build(head, beard=False, headwear=False)
    return head


def contemporary(name, base, eye_height, *, spectacles=False, iris="eyeStone", flyaways=None):
    head = untrimmed(name, base, eye_height, spectacles=spectacles, iris=iris)
    m = Model(name + " | fringe")
    cropped(m, eye_height, spectacles, flyaways=flyaways)
    if spectacles:
        glasses(m, eye_height)
    detail = m.build()
    detail.location = base
    head.pieces.append(detail)
    return head


def seated_head(name, base, yaw, drop, look, glazed):
    h = 1.568 - drop
    head = contemporary(name, base, h, spectacles=glazed)
    pivot = Vector((0, -0.022, h - 0.107))
    turn = Euler(look).to_quaternion()
    body = Quaternion((0, 0, 1), yaw)
    for piece in head.pieces:
        piece.location = Vector(base) + body @ (pivot - turn @ pivot)
        piece.rotation_euler = (body @ turn).to_euler()
