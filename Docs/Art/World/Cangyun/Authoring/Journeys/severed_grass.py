"""Only the stubble stays rooted. The cut tips turn about each local
windrow, travel away from the ring, then settle on the stone shelf.
"""

from math import cos, pi, sin, tau
from random import Random

from array_mark import MARK, TIME
from garment import smooth
from geometry import Model
from mathutils import Quaternion, Vector
from movement import bind, joint

HEIGHT = 0.051
UP = Vector((0, 0, 1))


def selvedge(k):
    a = tau * (k + 0.147) / 12
    outward = Vector((cos(a), sin(a), 0))
    along = UP.cross(outward)
    centre = MARK + 2.703 * outward
    return centre, along, outward


def stroke(k):
    centre, _, away = selvedge(k)
    if away.x < -0.651:
        away = -away
    start = 2.338 + 0.397 * sin(0.813 * k + 0.211) + 0.079 * k
    origin = centre + UP * HEIGHT
    keys = []
    for t in TIME:
        opened = smooth(start, start + 0.29, t)
        rest = smooth(start + 0.27, start + 0.717, t)
        peel = smooth(start, start + 0.61, t)
        rebound = (
            0.089
            * sin(19.1 * (t - start - 0.67))
            * smooth(start + 0.67, start + 0.771, t)
            * (1 - smooth(start + 0.771, start + 1.077, t))
        )
        pitch = 1.193 * opened + (0.357 + 0.017 * sin(k * 4.71)) * rest - max(0, rebound)
        offset = away * ((0.073 + 0.057 * sin(k * 5.1)) * peel) + UP * (
            (0.161 + 0.046 * sin(k)) * sin(peel * pi) - 0.007 * rest
        )
        keys.append(
            (
                t,
                offset,
                (Quaternion(UP, 0.237 * sin(k * 4.71) * peel) @ Quaternion(UP.cross(away), pitch)).to_euler(),
            )
        )
    return joint(f"Rush | cut {k:02d}", origin, keys)


def grasses():
    rng = Random("first cut")
    bed = Model("Rush | stubble")
    for k in range(12):
        control = stroke(k)
        cut = Model(f"Rush | stems {k:02d}")
        centre, along, _ = selvedge(k)
        out = along.cross(UP)
        # The approach and the two descending paths through the ring
        # were already trampled when the party reached the formation.
        first_stem = True
        for j in range(114):
            root = centre + along * rng.uniform(-0.693, 0.693) + out * rng.uniform(-0.021, 0.021)
            x, y, _ = root
            if y < -2.0 and min(abs(x - 3.871), abs(x - 6.574)) < 0.51:
                continue
            if y > 0.186 and 2.737 < x < 3.977:
                continue
            height = rng.uniform(0.527, 1.017)
            # Retain a full seed head even in sparse rows beside the tracks.
            h = max(height, 0.993) if first_stem else height
            first_stem = False
            key = rng.choice(("reed", "spruce", "willow", "willow", "reed"))
            width = rng.uniform(0.0027, 0.0091)
            tangent = along * width
            cap = root + UP * HEIGHT
            a = cap - tangent
            b = cap + tangent
            foot = root - UP * 0.037
            bed.face("willow", *(bed.point(q) for q in (foot - tangent, foot + tangent, b, a)))
            edge = [cut.point(q) for q in (a, cap + out * 0.0027, b)]
            sway = rng.uniform(-0.373, 0.373)
            phase = rng.uniform(0.13, 4.71)
            for i in range(1, 8):
                u = i / 7
                lean = 0.071 * sin(pi * 1.1 * u) * sin(phase + u)
                p = (
                    cap
                    + along * (sway * u * u + lean)
                    + UP * (h - HEIGHT) * u
                    + out * (0.0043 * sin(phase + 11.0 * u))
                )
                r = tangent * (1.0 - 0.979 * u * u)
                row = [cut.point(q) for q in (p - r, p + out * 0.0023, p + r)]
                value = (0.59 + 0.37 * sin(3.81 * phase)) * (0.269 + 0.749 * u)
                for point in row:
                    cut.paint[point] = (0.177 * value, 0.329 * value, 0.046 * value, 0.897)
                cut.band(key, edge, row, smooth=True)
                edge = row
            if j % 7 == 0:
                for s in (-1, 1):
                    cut.cable(
                        "wheat",
                        [p - pi * 0.019 * UP, p + s * along * 0.011 - UP * 0.023, p + UP * 0.012],
                        0.0043,
                        sides=4,
                        end_radius=0.0013,
                    )
        if not cut.faces:
            raise ValueError(f"Empty grass row {k}")
        bind(cut.build(), control)
    bed.build()
