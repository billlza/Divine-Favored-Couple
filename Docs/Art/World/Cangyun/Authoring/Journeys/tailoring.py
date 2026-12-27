"""Sleeve surfaces swept through shoulder, elbow and wrist frames."""

from math import cos, sin, tau, pi
from mathutils import Vector


def sleeve(body, forearm, coat, trim, joint, elbow, wrist, side, phase, across):
    proximal = (elbow - joint).normalized()
    distal = (wrist - elbow).normalized()
    outward = Vector((1, 0, 0))
    if across.dot(outward) < 0:
        outward = -outward

    def ring(centre, axis, radius, weight, progress):
        # Parallel transport from the cuff avoids a half-turn at the elbow.
        normal = axis.cross(outward.lerp(across, progress)).normalized()
        tangent = normal.cross(axis)
        row = []
        for i in range(32):
            a = tau * i / 32
            direction = cos(a) * tangent + sin(a) * normal
            fold = (
                0.046 * sin(7 * a + progress * 1.72 + phase)
                + 0.023 * sin(11 * a + phase)
                + 0.018 * sin(4 * a - 1.73 * progress)
            )
            point = centre + radius * (1 + fold) * direction
            point.z -= weight * (1 - 0.74 * direction.z + 0.103 * sin(a * 4 + phase))
            row.append(point)
        return row

    def sew(m, rows, facing):
        prev = None
        for row in rows:
            curr = [m.point(p) for p in row]
            if prev is not None:
                m.smooth.extend(range(len(m.faces), len(m.faces) + len(curr)))
                m.join(facing, prev, curr)
            prev = curr

    upper = []
    for t, r, w in (
        (-0.17, 0.029, 0.002),
        (-0.079, 0.061, 0.003),
        (0.047, 0.082, 0.006),
        (0.24, 0.088, 0.011),
        (0.49, 0.091, 0.027),
        (0.721, 0.097, 0.043),
        (0.879, 0.098, 0.052),
    ):
        axis = proximal.lerp(distal, 0.317 * max(0, t) ** 3).normalized()
        upper.append(ring(joint.lerp(elbow, t), axis, r, w, 0.37 * max(0, t)))
    bend = proximal.lerp(distal, 0.5).normalized()
    lower = []
    if body is forearm:
        upper.append(ring(elbow, bend, 0.093, 0.059, 0.407))
    else:
        # The outer and inner layers overlap through a full elbow flexion.
        upper.append(ring(elbow + proximal * 0.044, proximal, 0.076, 0.057, 0.442))
        upper.append(ring(elbow + proximal * 0.087, proximal, 0.021, 0.041, 0.44))
        lower.append(ring(elbow - distal * 0.079, distal, 0.036, 0.043, 0.411))
        lower.append(ring(elbow - distal * 0.043, distal, 0.078, 0.061, 0.427))
        lower.append(ring(elbow, distal, 0.101, 0.065, 0.437))
    for t, r, w in (
        (0.127, 0.095, 0.069),
        (0.264, 0.088, 0.074),
        (0.449, 0.087, 0.081),
        (0.632, 0.091, 0.091),
        (0.79, 0.095, 0.113),
        (0.891, 0.096, 0.129),
        (0.936, 0.098, 0.139),
        (0.966, 0.097, 0.143),
    ):
        axis = bend.lerp(distal, min(1, t * 4.1)).normalized() if body is forearm else distal
        lower.append(ring(elbow.lerp(wrist, t), axis, r, w, 0.43 + 0.57 * t))
    if body is forearm:
        sew(body, upper + lower[:-2], coat)
    else:
        sew(body, upper, coat)
        sew(forearm, lower[:-2], coat)
    rim = ring(wrist - distal * 0.016, distal, 0.089, 0.14, 1.0)
    sew(forearm, lower[-3:] + [rim], trim)
    sew(
        forearm,
        [
            rim,
            ring(wrist - distal * 0.057, distal, 0.079, 0.106, 0.9),
            ring(wrist - distal * 0.109, distal, 0.052, 0.023, 0.816),
        ],
        "ink",
    )
    for row in (lower[-3], lower[-1]):
        forearm.cable("gold" if trim == "gold" else trim, row, 0.0024, closed=True, sides=4)
    forearm.pole(coat, wrist - distal * 0.111, wrist - distal * 0.021, 0.056, 0.052, sides=13)
    forearm.pole("linen", wrist - distal * 0.028, wrist - distal * 0.003, 0.052, 0.046, sides=13)


def lap(angles, phase, scale):
    """Contour seated cloth around knees and stool rather than stretching
    the upright hem across the edge of a chair. Rows are specified in the
    posed actor frame and brought back to the common seat deformation.
    """
    result = []
    for level, width, centre, depth, fold in (
        (0.037, 0.321, -0.314, 0.271, 0.024),
        (0.067, 0.32, -0.316, 0.267, 0.023),
        (0.174, 0.302, -0.309, 0.242, 0.021),
        (0.331, 0.282, -0.299, 0.231, 0.023),
        (0.419, 0.276, -0.261, 0.241, 0.018),
        (0.467, 0.274, -0.201, 0.263, 0.013),
        (0.493, 0.259, -0.151, 0.281, 0.012),
        (0.507, 0.24, -0.09, 0.254, 0.009),
        (0.519, 0.198, -0.041, 0.196, 0.006),
    ):
        row = []
        for a in angles:
            ripple = sin(15 * a + level * 2.1 + phase) + 0.31 * cos(19 * a + phase)
            h = level + 0.43 * fold * cos(7 * a + phase)
            z = h / (1 - 0.416 / 0.967)
            f = min(1, max(0, (z - 0.386) / 0.553))
            x = scale * (width + fold * ripple) * sin(a)
            y = centre - (depth + fold * ripple) * cos(a)
            # Keep the rear fall outside the round foot of the stool.
            if cos(a) < 0:
                y += (-cos(a)) ** 0.56 * max(0, 0.312 - centre - depth) * min(1, (0.535 - h) * 27)
            row.append((x, y + 0.392 * (1 - f), z))
        result.append(row)
    return result


def crossed_silk(m, panels):
    """Drape the two folded lapels on the fluted chest, in garment space.
    No floating cylindrical edges at the throat or near the sash.
    """
    from mathutils.bvhtree import BVHTree

    rows = panels[-8:]
    count = len(rows[0])
    wrap = [(i, (i + 1) % count) for i in range(count)]
    surface = BVHTree.FromPolygons(
        [v for row in rows for v in row],
        [
            (a + k * count, b + k * count, b + (k + 1) * count, a + (k + 1) * count)
            for k in range(len(rows) - 1)
            for a, b in wrap
        ],
    )
    for s in (-1, 1):
        prior = None
        path = [[], []]
        for i in range(72):
            u = i / 71
            z = 1.436 - 0.414 * u
            centre = s * (0.061 + 0.029 * sin(1.7 * pi * u) - 0.136 * u**1.37)
            w = 0.018 + 0.014 * sin(pi * u)
            grid = []
            for j in range(17):
                t = (j - 8) / 8
                x = centre + t * w
                height = min(z, 1.391)
                hit = surface.ray_cast((x, -0.29, height), (0, 1, 0), 0.324)[0]
                if hit is None:
                    raise ValueError(f"Collar detached at {x},{height}")
                fold = 0.0024 * cos(5.3 * t) * sin(2.9 * u)
                y = hit.y - fold - 0.0043 - (0.009 if s == 1 else 0)
                y += 0.019 * max(0.0, z - 1.392) / 0.044
                point = (x, y, z)
                if j in (1, 15):
                    path[int(j == 15)].append((x, y - 0.00083, z))
                grid.append(m.point(point))
            if prior:
                m.band("silkHem", prior[:4], grid[:4], smooth=True)
                m.band("moonFlax", prior[3:14], grid[3:14], smooth=True)
                m.band("silkHem", prior[13:], grid[13:], smooth=True)
            prior = grid
        for seam in path:
            m.cable("gold", seam, 0.00124, end_radius=0.00089, sides=5)
