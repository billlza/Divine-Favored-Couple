"""Loose and swept-back locks following the captive's actual scalp."""

from math import sin, cos, tau
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geometry import Model
from fine_hair import strand
from movement import FPS, joint
from felines import rigid
from garment import smooth

ZERO = (0, 0, 0)


def crown(head):
    mesh = next(piece.data for piece in head.pieces if piece.name.endswith("Combed hair"))
    surface = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons])

    def root(x, y):
        hit = surface.ray_cast((x, y, head.h + 0.18), (0, 0, -1), 0.223)[0]
        if hit is None:
            raise ValueError(f"No hairline at {x},{y}")
        return hit - Vector((0, 0, 0.0024))

    return root


def unpinned(origin, head, neck, end, pose):
    root = crown(head)
    for s in (-1, 1):
        pivot = root(0.053 * s, -0.067)
        keys = []
        for i in range(1 + round(end * FPS)):
            t = i / FPS
            recent = pose(max(0, t - (0.156 + 0.03 * s)))[1]
            now = pose(t)[1]
            sway = 0.371 * (recent.x - now.x) - 0.113 * now.x + 0.019 * sin(2.61 * t + s)
            keys.append((t, ZERO, (sway, 0.013 * sin(3.71 * t + s), 0.251 * (recent.z - now.z))))
        controller = joint(f"Danyun | lock {s:+}", origin + pivot, keys, parent=neck)
        locks = Model(f"Danyun | temple {s:+}")
        rng = Random(f"Yaochi.temple.{s}")
        for k in range(123):
            # Fan each sheaf along the curve of the skull, down past the
            # ear, then back in towards a different spot on the shoulder.
            phase = rng.random() * tau
            gap = rng.uniform(-0.005, 0.009)
            length = rng.uniform(0.131, 0.29) if k < 96 else rng.uniform(0.281, 0.356)
            side = k % 5
            start = root((0.051 + gap) * s, -0.066 + 0.007 * cos(phase))
            depth = -0.104 + 0.008 * side + 0.003 * sin(phase)
            way = []
            for i in range(15):
                u = i / 14
                reach = 1 - (1 - min(1, 3.1 * u)) ** 2
                tip = Vector(
                    (
                        s
                        * (
                            0.071 + 0.0087 * sin(5.62 * u + side * 0.17) + 0.698 * gap + 0.0037 * sin(5 * u + phase)
                        ),
                        depth - 0.053 * u + 0.011 * sin(7.973 * u + 0.711 * side) + 0.0051 * sin(4.81 * u + k),
                        start.z - length * u + 0.007 * sin(8.817 * u + phase),
                    )
                )
                p = start.lerp(tip, reach)
                p.z = start.z - length * u * (0.531 + 0.469 * reach) + 0.0061 * sin(10.03 * u) * (1 - reach)
                way.append(p)
            strand(
                locks,
                way,
                rng.uniform(0.000267, 0.000668),
                0.000061,
                pigment="inkHair" if k % 8 else "tawnyHair",
                density=0.851,
            )
        rigid(locks, origin, 0, 1, controller)
        fringe = Model(f"Danyun | fallen hairs {s:+}")
        for k in range(179):
            w = rng.uniform(-0.004, 0.006)
            start = root(s * (0.014 + 0.037 * (k % 7) / 6 + w), -0.066 + 0.012 * sin(k))
            reach = rng.uniform(0.056, 0.099) + (0.039 if k % 14 == 0 else 0)
            stop = (0.014, 0.031, 0.049, 0.057, 0.037)[k % 5] + 0.005 * sin(k * 1.37) + 0.0027 * s
            way = []
            for i in range(14):
                u = i / 13
                arc = 1 - (1 - u) ** 3.137
                dx = 0.009 * sin(3.713 * u + 0.427 * (k % 5)) * sin(u * 3.14)
                point = Vector(
                    (
                        start.x * (1 - u) + s * ((stop + w) * u + dx),
                        start.y - arc * (0.069 + 0.009 * cos(k * 0.26)) + 0.017 * smooth(0.026, 0.06, stop) * u,
                        start.z + 0.012 * sin(5.147 * u) * (1 - u) - reach * u**1.67,
                    )
                )
                way.append(point)
            strand(
                fringe,
                way,
                rng.uniform(0.000197, 0.000496),
                0.000068,
                pigment="inkHair" if k % 7 else "tawnyHair",
                density=0.764,
            )
        rigid(fringe, origin, 0, 1, neck)
    back = Model("Danyun | loose tail")
    rng = Random("Yaochi.loose")
    for k in range(284):
        r = rng.random()
        width = rng.uniform(-0.057, 0.057)
        start = root(width * 0.711, rng.uniform(-0.036, -0.009))
        length = 0.349 + 0.199 * r + 0.071 * cos(k * 0.713)
        path = []
        for j in range(21):
            u = j / 20
            t = max(0, u - 0.127) / 0.873
            x = (
                start.x
                + (width - start.x) * sin(1.614 * u)
                + 0.543 * width * t
                + 0.0114 * sin(8 * u + 0.037 * k) * sin(3.14 * u)
            )
            y = start.y + (1 - (1 - u) ** 4.97) * (0.148 + 0.029 * cos(k + 0.317 * u)) - 0.013 * t
            path.append((x, y, start.z + 0.012 * sin(15 * u) * (1 - u) ** 4 - length * t**1.267))
        back.cable("hair" if k % 9 else "ashHair", path, rng.uniform(0.0011, 0.00316), sides=5, end_radius=0.000277)
    rigid(back, origin, 0, 1, neck)
