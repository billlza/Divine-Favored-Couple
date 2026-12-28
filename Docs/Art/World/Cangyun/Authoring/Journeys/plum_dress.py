"""Mei's plum pin, pendant and embroidered over-robe on the same rig."""

from math import cos, pi, sin, tau
from random import Random

from felines import rigid
from fine_hair import strand
from geometry import Model
from jasmine import flower_clip
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from movement import FPS, joint
from unbound_hair import crown


def hair(head, neck, end, reaction):
    root = crown(head)
    rng = Random(head.name + ".blossom")
    knot = Model(head.name + " | low plait")
    ornament = Model(head.name + " | silver sprig")
    pin = Vector((0.008, 0.057, 1.649))
    knot.cushion("hair", pin, (0.061, 0.061, 0.058), sides=28, loops=21)
    # Twisted loop and pin visible in the profile of the two-shot.
    for i in range(93):
        a = tau * i / 93
        path = []
        for j in range(28):
            u = j / 27
            theta = 0.193 + u * (pi - 0.333)
            b = a + 2.121 * u
            r = 0.061 + rng.uniform(-0.00071, 0.00067)
            path.append(pin + Vector((r * cos(b) * sin(theta), r * sin(b) * sin(theta), -0.058 * cos(theta))))
        knot.cable("hair", path, 0.0027, end_radius=0.00091, sides=5)
        strand(knot, path, 0.00063, 0.00012, density=0.90)

    for side in (-1, 1):
        spray = Vector((side * 0.073, 0.032, 1.662))
        ornament.pole("gold", pin, spray, 0.00183, sides=9)
        flower_clip(ornament, spray, 0.021, side)
        for i in range(3):
            point = spray + Vector((side * (0.013 + 0.011 * i), 0.018 + 0.021 * i, 0.033 - 0.016 * i))
            ornament.cable(
                "gold",
                [spray, point + Vector((-0.008 * side, 0, -0.014)), point],
                0.00139,
                end_radius=0.00073,
                sides=7,
            )
            ornament.cushion("pearl", point, (0.0031, 0.0034, 0.0046))
        for i in range(89):
            s = i / 89
            a = tau * s
            start = root(side * (0.01 + 0.036 * s), -0.018 + 0.014 * sin(a))
            length = 0.349 + rng.uniform(-0.041, 0.057)
            line = []
            for j in range(29):
                t = j / 28
                x = 0.011 * side + 0.029 * sin(a + 2.13 * t) + side * 0.021 * sin(3.187 * t) + 0.013 * sin(4.7 * t)
                y = 0.123 + 0.042 * sin(2.887 * t) + 0.027 * cos(a + 3.84 * t)
                target = Vector((x, y, start.z - 0.045 - length * t))
                line.append(start.lerp(target, sin(min(1.0, t * 2.121) * pi / 2)))
            if i % 3 == 0:
                knot.cable("hair", line, 0.0057, sides=6, end_radius=0.00077)
            strand(knot, line, rng.uniform(0.00051, 0.00147), 0.00017)
        pivot = root(0.041 * side, -0.064)
        keys = []
        for i in range(1 + round(FPS * end)):
            t = i / FPS
            tilt = reaction(t)[1]
            old = reaction(max(t - 0.183, 0.0))[1]
            lag = 0.41 * (old[0] - tilt[0]) - 0.027 * tilt[0]
            keys.append((t, (0, 0, 0), (lag, 0.017 * sin(3.06 * t + side), 0.39 * (old[2] - tilt[2]))))
        lock = joint(f"{head.name} | curl {side}", head.origin + pivot, keys, parent=neck)
        fringe = Model(f"{head.name} | temple fall {side}")
        for i in range(143):
            lane = i % 8
            w = lane / 7
            x = 0.007 + 0.034 * w + rng.uniform(-0.004, 0.004)
            start = root(side * x, -0.069 - 0.009 * (1.0 - w))
            limit = 1.504 - 0.073 * w + rng.uniform(-0.027, 0.021)
            phase = 0.84 * lane + 0.216 * side
            jitter = rng.uniform(-0.0031, 0.0031)
            path = []
            for j in range(25):
                t = j / 24
                fall = sin(0.52 * pi * t)
                edge = 0.081 + 0.0077 * sin(t * 7.62 + 0.33 * phase) + jitter
                toward = -0.038 * sin(4.13 * t) + 0.017 * t * w + 0.006 * sin(5.933 * t + phase)
                path.append(
                    Vector(
                        (
                            side * (x + (edge - x) * fall),
                            start.y + toward + 0.79 * fall * jitter,
                            start.z + 0.013 * sin(pi * t) - (start.z - limit) * t**1.497,
                        )
                    )
                )
            if i < 8:
                fringe.cable("hair", path, 0.00231, sides=5, end_radius=0.00026)
            strand(fringe, path, rng.uniform(0.00032, 0.00071), 0.000059, density=0.893)
        rigid(fringe, head.origin, 0, 1, lock)
    rigid(knot, head.origin, 0, 1, neck)
    rigid(ornament, head.origin, 0, 1, neck)


def embroidery(body, belt, coat, trim):
    """Trace the branch and stitch the petals directly on the fluted chest."""
    ground = BVHTree.FromPolygons(body.points, body.faces)

    def stitch(x, z):
        p = ground.ray_cast((x, -0.391, z), (0, 1, 0), 0.373)[0]
        if p is None:
            raise ValueError(f"Unsupported embroidery {x},{z}")
        return p + Vector((0, -0.0012, 0))

    for side in (-1, 1):

        def point(u, side=side):
            return (side * (0.073 + 0.051 * u + 0.011 * sin(8.231 * u + 0.31 * side)), 1.142 + 0.221 * u)

        branch = [stitch(*point(i / 65)) for i in range(66)]
        body.cable("plumStem", branch, 0.0016, sides=5, end_radius=0.00059)
        for i, u in enumerate((0.232, 0.317, 0.513, 0.711, 0.873)):
            x, z = point(u)
            length = 0.016 + 0.0037 * sin(i * 5.3)
            sign = side * (1 if i % 2 else -1)
            px = x + sign * length
            pz = z + 0.019 + 0.011 * cos(4.27 * i)
            twig = [stitch(x + (px - x) * v, z + (pz - z) * v**1.31) for v in (0.0, 0.21, 0.43, 0.68, 0.853, 1.0)]
            body.cable("plumStem", twig, 0.00093, sides=5, end_radius=0.00043)
            radius = 0.009 + 0.0023 * cos(i * 3.87)
            for j in range(5):
                a = tau * j / 5 + 0.013 + i * 0.317
                prev = None
                for k in range(1, 8):
                    v = k / 8
                    row = []
                    for h in (-1, 0, 1):
                        w = h * 0.324 * sin(pi * 0.903 * v)
                        here = stitch(
                            px + radius * (v * cos(a) - w * sin(a)), pz + radius * (v * sin(a) + w * cos(a))
                        )
                        here.y -= 0.00054 * (1 - abs(h))
                        row.append(body.point(here))
                    if prev:
                        body.band("plumPetal" if j % 2 else "pearl", prev, row, smooth=True)
                    prev = row
            body.cushion("gold", stitch(px, pz), (0.0021, 0.0022, 0.0023), sides=8, loops=5)
    # Keep the lower beads and braid on the belt as she leans forward.
    belt.cable("silver", [(0.097, -0.093, 0.981), (0.112, -0.127, 0.927), (0.139, -0.161, 0.781)], 0.0021, sides=7)
    belt.rim("jade", (0.139, -0.161, 0.761), 0.023, 0.0052, sides=21)
    for j in range(12):
        u = tau * j / 12
        belt.cable(
            trim,
            [
                (0.139 + 0.009 * sin(u) * v, -0.161 - 0.061 * v + 0.013 * v * cos(u), 0.741 - 0.157 * v)
                for v in (0.0, 0.37, 0.67, 1.0)
            ],
            0.0029,
            end_radius=0.00091,
            sides=5,
        )
