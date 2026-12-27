"""Qionghua's long transverse flute. Lengths are in metres. The blow
hole is the local origin. Both hands and the six stops share this frame.
"""

from math import asin, cos, exp, pi, sin, tau
from mathutils import Vector
from geometry import Model

RADIUS = 0.012
STOPS = {1: (-0.143, -0.168, -0.193, -0.215), -1: (-0.277, -0.302, -0.327, -0.349)}


def transverse():
    m = Model("Qionghua | bamboo")
    holes = [(-0.427, 0.0036), (-0.413, 0.0036), (-0.087, 0.0044), (0, 0.0051)]
    holes.extend((x, 0.004) for group in STOPS.values() for x in group[:3])
    last = None

    def slice_at(x, cut=0):
        nonlocal last
        rows = []
        for radius in (RADIUS, 0.0089):
            gap = asin(cut / radius)
            row = []
            for i in range(49):
                angle = pi * 0.5 + gap + (tau - 2 * gap) * i / 48
                k = m.point((x, radius * cos(angle), radius * sin(angle)))
                if radius == RADIUS:
                    m.paint[k] = (
                        0.103,
                        0.043,
                        0.014,
                        0.43 + 0.096 * sin(33 * angle - 6 * x) + 0.18 * cos(50 * angle + 13 * x),
                    )
                row.append(k)
            rows.append(row)
        if last:
            m.band("ebony", last[0], rows[0], smooth=True)
            m.band("ink", rows[1], last[1], smooth=True)
        last = rows
        return rows

    first = slice_at(-0.504)
    m.band("enamel", first[0], first[1])
    for centre, width in sorted(holes):
        # Trace each drilled opening with an actual wall, retaining the
        # curved outer lip. There is no painted disk sitting on the tube.
        slices = []
        for i in range(17):
            a = pi * i / 16
            slices.append(slice_at(centre - width * cos(a), width * sin(a)))
        loops = []
        for j in range(2):
            loops.append([r[j][0] for r in slices] + [r[j][-1] for r in slices[-2:0:-1]])
        m.join("bronze" if centre == 0 else "elm", *loops)
        if centre == -0.087:
            m.face("silkHem", *reversed(loops[1]))
    end = slice_at(0.116)
    m.band("enamel", end[1], end[0])
    for x in (-0.491, -0.446, -0.397, -0.367, -0.244, -0.118, -0.059, 0.036, 0.093, 0.108):
        # Silver wire over a dark silk binding.
        for d, w, key, r in (
            (0, 0.005, "iron", 0.01249),
            (-0.0031, 0.0012, "silver", 0.01271),
            (0.0031, 0.0012, "silver", 0.01271),
        ):
            x0 = x + d
            m.cable(
                key,
                [(x0, r * cos(tau * j / 32), r * sin(tau * j / 32)) for j in range(32)],
                w * 0.259,
                sides=7,
                closed=True,
            )
    for x, sign in ((-0.504, 1), (0.116, -1)):
        for d, r in ((0.0004, 0.0108), (0.004, 0.0124), (0.007, 0.0124)):
            m.cable(
                "enamel",
                [(x + sign * d, r * cos(tau * j / 36), r * sin(tau * j / 36)) for j in range(36)],
                0.00131,
                sides=9,
                closed=True,
            )
    return m


def hand_base(side):
    near = side > 0
    x = STOPS[side][1]
    return Vector((x + (0.063 if near else -0.043), -0.094 if near else 0.087, -0.079))


def support(side):
    """Taper from the covered wrist to the four metacarpals. Fingers curl
    back over the bore from opposite sides, thumbs bear the weight below."""
    palm = Model(f"Qionghua | hand {side}")
    wrist = hand_base(side)
    centre = Vector((STOPS[side][1] - 0.009, -0.052 * side, 0.008))
    axis = (centre - wrist).normalized()
    across = Vector((1, 0, 0))
    up = axis.cross(across).normalized()
    across = up.cross(axis)
    last = None
    for t, w, h in (
        (-0.208, 0.019, 0.015),
        (-0.081, 0.026, 0.017),
        (0, 0.027, 0.017),
        (0.13, 0.028, 0.016),
        (0.316, 0.033, 0.018),
        (0.569, 0.039, 0.016),
        (0.74, 0.043, 0.014),
        (0.897, 0.043, 0.0115),
        (0.981, 0.038, 0.009),
        (1.019, 0.031, 0.004),
    ):
        row = []
        for j in range(48):
            angle = tau * j / 48
            u = w * cos(angle)
            tendons = sum(exp(-(((u - 0.022 * (i - 1.5)) / 0.005) ** 2)) for i in range(4))
            v = (h + 0.00169 * tendons * t) * sin(angle)
            k = palm.point(wrist.lerp(centre, t) + u * across + v * up)
            palm.paint[k] = (0.478, 0.199, 0.131, 0.13 * (1 + t * tendons))
            row.append(k)
        if last:
            palm.smooth.extend(range(len(palm.faces), len(palm.faces) + 48))
            palm.join("skin", last, row)
        else:
            palm.face("skin", *reversed(row))
        last = row
    palm.face("skin", *last)
    start = wrist.lerp(centre, 0.31) + across * 0.016
    thumb = [
        start,
        start + Vector((0.008, 0.013 * side, 0.007)),
        Vector((centre.x + 0.046, -0.029 * side, -0.031)),
        Vector((centre.x + 0.039, -0.011 * side, -0.024)),
        Vector((centre.x + 0.026, -0.002 * side, -0.0206)),
    ]
    palm.cable("skin", thumb, 0.013, sides=18, end_radius=0.0086)
    palm.cushion("skin", thumb[-1], (0.0095, 0.0081, 0.0087), loops=11, sides=18)
    return palm, centre, across


def finger(side, i, centre, across):
    m = Model(f"Qionghua | finger {side}.{i}")
    x = STOPS[side][i]
    root = centre + across * (0.031 - 0.0203 * i)
    top = 0.039 + (0.001, 0.004, -0.002, -0.005)[i]
    z = 0.0189 if i < 3 else 0.028
    pad = Vector((x, -0.001 * side, z))
    # Curvature and thickness change near both joints. The distal pad
    # meets the rim while the little finger is free of the closed stop.
    path = [
        root,
        root.lerp(Vector((x, -0.04 * side, top)), 0.49),
        Vector((x, -0.033 * side, top)),
        Vector((x, -0.026 * side, top + 0.001)),
        Vector((x, -0.017 * side, top - 0.002)),
        Vector((x, -0.009 * side, z + 0.008)),
        pad,
    ]
    m.cable("skin", path, 0.0093, sides=18, end_radius=0.0071)
    m.cushion("skin", root, (0.01, 0.009, 0.009), loops=10, sides=17)
    m.cushion("skin", pad, (0.0072, 0.0081, 0.0073), loops=12, sides=17)
    m.cushion("skin", pad + Vector((0, 0.0059 * side, 0.0029)), (0.0051, 0.0027, 0.0052), loops=9, sides=15)
    return m, root
