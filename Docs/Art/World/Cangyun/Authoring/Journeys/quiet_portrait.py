"""Close range treatment for a seated portrait and the messenger.
All positions are local to the neck or eyelid that carries them.
"""

from math import exp, pi, sin
from random import Random

from mathutils import Vector

from felines import rigid
from fine_hair import strand
from garment import smooth
from geometry import Model


def lids(head):
    # Match the socket shadow of the cheek mesh on the independently
    # hinged skin. Preserve its dark seam and warm canthus at both ends.
    for part in head.pieces:
        if "blink_pivot" not in part:
            continue
        upper = "Upper eyelid" in part.name
        if not upper and "Lower eyelid" not in part.name:
            raise ValueError(f"{head.name}: unexpected hinge {part.name}")
        layer = part.data.color_attributes.active_color
        if not layer or layer.domain != "POINT" or len(layer.data) != 45 * 11:
            raise ValueError(f"{head.name}: unexpected eyelid topology")
        for i, colour in enumerate(layer.data):
            row, column = divmod(i, 45)
            distance = (row if upper else 10 - row) / 10
            t = column / 44
            corner = abs(2 * t - 1)
            crease = exp(-(((distance - 0.4) / 0.16) ** 2))
            # Tiny edge hairs already pass through the middle rows.
            # Reduce the stripe where the two rims meet the canthi.
            tone = (0.71 - 0.093 * crease - 0.131 * corner**3) if upper else (0.781 - 0.141 * corner**3)
            tint = 0.028 * sin(3.47 * column + 0.731 * row)
            r, g, b, a = colour.color
            colour.color = (r * (tone + tint), g * (tone + 0.011 + tint), b * (tone + 0.047 + tint), a)
        if not upper:
            continue
        edge = [v.co.copy() for v in part.data.vertices[:45]]
        s = 1 if edge[22].x > 0 else -1
        # A narrow root strip follows the curve of the upper lid. The
        # tips move with that same hinge through the whole closed hold.
        m = Model(f"{head.name} | lash line {s:+}")
        rng = Random(m.name)
        for j in range(3, 41):
            t = j / 44 if s > 0 else 1 - j / 44
            gain = smooth(0.07, 0.34, t) * (1 - smooth(0.79, 0.97, t))
            if gain < 0.057:
                continue
            centre = edge[j]
            reach = (0.00121 + 0.00311 * t) * (0.43 + 0.57 * gain)
            v = rng.uniform(0.037, 0.171)
            path = []
            for k in range(7):
                u = k / 6
                path.append(
                    centre
                    + Vector(
                        (
                            s * reach * (v + 0.331 * t) * u,
                            -reach * u * (1 - 0.23 * u),
                            -reach * u * (0.217 - 0.61 * u) + 0.00027 * gain,
                        )
                    )
                )
            strand(m, path, 0.000217 * gain + 0.000039, 0.000021, density=0.831)
        rigid(m, head.origin, 0, 1, part.parent)


def temples(m, root, rng):
    # Five locks per temple share a broad arc. The root of each lock
    # is buried in a different place on the reconstructed comb surface.
    for side in (-1, 1):
        for j in range(139):
            group = j % 5
            f = group / 4
            w = rng.uniform(-0.0027, 0.0027)
            start = root(side * (0.011 + 0.024 * f + w), -0.101 + 0.011 * f + w)
            reach = rng.uniform(0.173, 0.227) - f * 0.057
            if j % 9 == 0:
                reach *= 0.61
            tip = (0.078 + 0.006 * f + 0.0027 * side) * side
            path = []
            for k in range(29):
                t = k / 28
                u = 1 - (1 - t) ** 2.43
                drift = sin(pi * t)
                x = start.x + u * (tip - start.x) + (0.0031 * sin(7.31 * t + 0.79 * group) + w * 1.23) * drift
                y = (
                    start.y
                    + 0.066 * t**1.537
                    - 0.017 * drift
                    + 0.013 * f * drift
                    + w * t
                    + 0.0037 * sin(8 * t + group) * drift
                )
                z = start.z - 0.013 * drift - reach * t**1.731 + 0.011 * sin(5.3 * t) * drift
                path.append(Vector((x, y, z)))
            if j % 17 == 0:
                m.cable("hair", path, 0.00123, sides=5, end_radius=0.00011)
            strand(m, path, rng.uniform(0.000381, 0.000891), 0.000049, density=rng.uniform(0.6, 0.941))
    # Free hairs connect the swept temple to the finer eyebrow edge.
    for s in (-1, 1):
        for i in range(47):
            f = i / 46
            p = root(s * (0.003 + 0.037 * f), -0.103 + 0.019 * f)
            end = Vector((s * (0.023 + 0.051 * f), -0.128 + 0.051 * f**1.77, head_height(p, f, rng)))
            pts = []
            for j in range(21):
                t = j / 20
                rise = sin(pi * t)
                q = p.lerp(end, t)
                q.x += s * (0.0097 + 0.0041 * sin(f * 17)) * rise
                q.z += 0.014 * rise
                q.y -= 0.0091 * rise
                pts.append(q)
            strand(m, pts, 0.00029, 0.000031, density=0.7)


def head_height(root, f, rng):
    return root.z - rng.uniform(0.041, 0.067) - 0.071 * f * f
