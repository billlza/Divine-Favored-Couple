"""Sleeve surfaces swept through shoulder, elbow and wrist frames."""

from math import cos, sin, tau, pi, exp
from mathutils import Vector


def sleeve(body, forearm, coat, trim, joint, elbow, wrist, side, phase, across, *, tied=False, layered=False,
           cuff_setback=0, turnback=0.):
    proximal = (elbow - joint).normalized()
    distal = (wrist - elbow).normalized()
    outward = Vector((1, 0, 0))
    if across.dot(outward) < 0:
        outward = -outward

    def ring(centre, axis, radius, weight, progress, *, inner=False):
        if tied and not inner:
            # A narrow band holds the lower sleeve up when taking a hand.
            roll = min(1, max(0, (progress - 0.32) / 0.49))
            radius *= 1 - 0.372 * roll
            weight *= 1 - 0.903 * roll
        # Parallel transport from the cuff avoids a half-turn at the elbow.
        normal = axis.cross(outward.lerp(across, progress)).normalized()
        tangent = normal.cross(axis)
        row = []
        count = 64 if layered else 32
        for i in range(count):
            a = tau * i / count
            direction = cos(a) * tangent + sin(a) * normal
            fold = (
                0.046 * sin(7 * a + progress * 1.72 + phase)
                + 0.023 * sin(11 * a + phase)
                + 0.018 * sin(4 * a - 1.73 * progress)
            )
            if layered:
                # Keep each section transverse to its link. Translating an
                # inclined ring down the world axis sends the inside of
                # the turnback through the outside when the hand rises.
                up = Vector((0, 0, 1)) - axis * axis.z
                if up.length < 0.001:
                    up = tangent
                # Float32 unit vectors can overshoot a unit dot product
                # by a few ulps at the highest point of the fold.
                cosine = max(-1.0, min(1.0, direction.dot(up.normalized())))
                low = (1 - cosine) * 0.5
                size = radius * (1 - 0.093 * low) + weight * (1.157 * low**1.87)
                point = centre + size * (1 + fold) * direction
            else:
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
    if layered:
        if body is forearm:
            raise ValueError("Layered sleeves require two separately posed links")
        # A short oversleeve folds back over a gathered inner sleeve. Keep
        # the throat of the lower layer inside it, including at full flexion.
        upper = upper[:-2]
        for t, r, w in (
            (0.658, 0.099, 0.033),
            (0.74, 0.106, 0.043),
            (0.801, 0.109, 0.046),
            (0.833, 0.11, 0.047),
            (0.89, 0.115, 0.051),
            (0.913, 0.114, 0.052),
            (0.928, 0.111, 0.052),
            (0.922, 0.104, 0.052),
            (0.824, 0.082, 0.042),
            (0.691, 0.051, 0.027),
        ):
            upper.append(ring(joint.lerp(elbow, t), proximal, r, w, 0.37 * t))
        for t, r, w in (
            # A bent elbow can expose the back of the inner sleeve.
            # Turn the cloth over the elbow instead of leaving a cut tube.
            (-0.541, 0.009, 0.002),
            (-0.523, 0.023, 0.007),
            (-0.495, 0.034, 0.013),
            (-0.326, 0.057, 0.025),
            (-0.213, 0.073, 0.032),
            (-0.084, 0.078, 0.039),
            (0, 0.078, 0.043),
        ):
            # A setback at the wrist must not also shorten a sleeve that
            # needs purchase under the upper layer during deep flexion.
            centre = elbow.lerp(wrist, t)
            if turnback:
                centre += distal * (t * turnback)
            lower.append(ring(centre, distal, r, w, 0.43 + 0.57 * t))
    elif body is forearm:
        upper.append(ring(elbow, bend, 0.093, 0.059, 0.407))
    else:
        # The outer and inner layers overlap through a full elbow flexion.
        upper.append(ring(elbow + proximal * 0.044, proximal, 0.076, 0.057, 0.442))
        upper.append(ring(elbow + proximal * 0.087, proximal, 0.021, 0.041, 0.44))
        lower.append(ring(elbow - distal * 0.079, distal, 0.036, 0.043, 0.411))
        lower.append(ring(elbow - distal * 0.043, distal, 0.078, 0.061, 0.427))
        lower.append(ring(elbow, distal, 0.101, 0.065, 0.437))
    centres = []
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
        if layered:
            r *= min(1, 0.794 + 0.446 * t)
            w *= min(1, 0.691 + 0.751 * t)
        centres.append(elbow.lerp(wrist, t))
        lower.append(ring(centres[-1], axis, r, w, 0.43 + 0.57 * t))
    if body is forearm:
        sew(body, upper + lower[:-2], coat)
    else:
        if layered:
            sew(body, upper[:-7], coat)
            sew(body, upper[-8:-4], "seaThread")
            sew(body, upper[-5:], "deepBand")
            for row in (upper[-8], upper[-6]):
                body.cable(trim, row, 0.00183, closed=True, sides=5)
            # The narrow inner edge returns around the wrist, not a rigid
            # plug spanning the wide mouth of the outer sleeve.
            wing = [
                ring(wrist + distal * (d - cuff_setback), distal, r, 0.003, 1.0, inner=True)
                for d, r in (
                    (-0.038, 0.036),
                    (-0.009, 0.043),
                    (0.013, 0.042),
                    (0.022, 0.037),
                    (0.041, 0.034),
                    (0.049, 0.034),
                    (0.052, 0.031),
                    (0.05, 0.023),
                )
            ]
            sew(forearm, wing[:-3], "seaThread")
            sew(forearm, wing[-4:], "deepBand")
            for row in (wing[3], wing[5]):
                forearm.cable(trim, row, 0.00124, closed=True, sides=5)
        else:
            sew(body, upper, coat)
        sew(forearm, lower[:-2], coat)
        if layered:
            # Triangulate the rolled edge radially. Nearly tangent points
            # around this 9 mm curve can be collinear after world packing.
            ring_end = lower[0]
            hub = forearm.point(sum(ring_end, Vector()) / len(ring_end) - distal * 0.002)
            cap = [forearm.point(v) for v in ring_end]
            for i, nxt in enumerate(cap):
                forearm.face(coat, hub, nxt, cap[i - 1])
    if layered:
        # Return along the *same* fold corridors so the inner hem never
        # emerges between two ripples. The binding floats inside this bell.
        inside = []
        for i, row in enumerate(reversed(lower[-6:])):
            centre = centres[-1 - i]
            inside.append([centre + (v - centre) * (0.939 - 0.049 * i) for v in row])
        sew(forearm, lower[-3:] + [inside[0]], trim)
        sew(forearm, inside, "ink")
    else:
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
    if layered:
        sew(forearm, [inside[-1], ring(wrist - distal * 0.094, distal, 0.038, 0.003, 0.871), wing[0]], coat)
    else:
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


def crossed_silk(m, panels, *, unadorned=False):
    """Drape the two folded lapels on the fluted chest, in garment space.
    No floating cylindrical edges at the throat or near the sash.
    """
    from mathutils.bvhtree import BVHTree

    edge, fold_cloth, thread = ("iceSilk", "seaThread", "linen") if unadorned else ("silkHem", "moonFlax", "gold")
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
                height = min(z, 1.408)
                hit = surface.ray_cast((x, -0.29, height), (0, 1, 0), 0.324)[0]
                if hit is None:
                    raise ValueError(f"Collar detached at {x},{height}")
                fold = 0.0024 * cos(5.3 * t) * sin(2.9 * u)
                y = hit.y - fold - 0.0067 - (0.009 if s == 1 else 0)
                y += 0.009 * max(0.0, z - 1.411) / 0.025
                point = (x, y, z)
                if j in (1, 15):
                    path[int(j == 15)].append((x, y - 0.00083, z))
                grid.append(m.point(point))
            if prior:
                m.band(edge, prior[:4], grid[:4], smooth=True)
                m.band(fold_cloth, prior[3:14], grid[3:14], smooth=True)
                m.band(edge, prior[13:], grid[13:], smooth=True)
            prior = grid
        for seam in path:
            m.cable(thread, seam, 0.00124, end_radius=0.00089, sides=5)


def brocade_skirt(m, coat, widths, point):
    """Hem to sash on a single woven strip. Carry the UV chart over the
    folds, varying their phase toward the knee. The border is sewn into
    the same surface so it cannot lift or slide when the garment spreads.
    """
    from bisect import bisect_right

    heights = [row[0] for row in widths]
    # Two narrow silver seams, a band of lozenges, and a fine upper piping.
    levels = [
        0.087,
        0.094,
        0.101,
        0.107,
        0.114,
        0.121,
        0.128,
        0.135,
        0.142,
        0.149,
        0.156,
        0.161,
        0.172,
        0.178,
        0.201,
        0.229,
        0.269,
        0.311,
        0.353,
        0.383,
        0.416,
        0.469,
        0.512,
        0.576,
        0.641,
        0.72,
        0.786,
        0.846,
        0.905,
        0.927,
        0.978,
    ]
    prev = None
    count = 160
    for i, h in enumerate(levels):
        index = min(len(widths) - 2, bisect_right(heights, h) - 1)
        lo, hi = widths[index : index + 2]
        t = (h - lo[0]) / (hi[0] - lo[0])
        w, d, f = (a + (b - a) * t for a, b in zip(lo[1:], hi[1:], strict=True))
        row = []
        for j in range(count + 1):
            a = tau * (j % count) / count + pi
            slow = 0.018 * sin(3 * a + 8 * h) + 0.011 * sin(7 * a - 12 * h)
            bell = max(0, 1 - h / 0.9)
            x, y, z = point(a + slow * bell, h, w, d, f)
            curl = bell * (0.0062 * cos(13 * a + 17 * h) + 0.005 * sin(8 * a - 21 * h))
            x += curl * sin(a)
            y -= curl * cos(a)
            z += bell * bell * (0.009 * sin(3 * a + 0.6) + 0.006 * sin(9 * a + 1.1))
            v = m.mapped((x, y, z), j * 6 / count, h / 0.297)
            row.append(v)
            if i in range(2, 11):
                # Small two-tone lozenges with a single bright centre.
                radius = abs(j % 8 - 4) + abs(i - 6)
                if radius in (0, 3, 4):
                    m.paint[v] = (0.419, 0.397, 0.278, 0.96) if radius == 0 else (0.178, 0.271, 0.232, 0.72)
        if prev:
            facing = {1: "silkHem", 2: "deepBand", 11: "silkHem", 12: "deepBand", 13: "gold"}.get(i, coat)
            m.band(facing, prev, row, smooth=True)
        prev = row


# Standing hip pivot at .983. The knees below the double fold are the
# weight-bearing edge. The feet carry only the toes of the turned shoes.
KNEEL_DROP = 0.491


def kneeling_fold(angles, phase, scale, *, train=False):
    """Bell-shaped skirt breaks over both knees and pools at the sides.
    Return to the original garment at the waist rather than moving the sash."""
    rows = []
    for z, width, front, rear, fold in (
        (0.003, 0.321, 0.391, 0.259, 0.016),
        (0.012, 0.313, 0.382, 0.251, 0.021),
        (0.023, 0.306, 0.379, 0.237, 0.014),
        (0.041, 0.271, 0.361, 0.206, 0.026),
        (0.076, 0.242, 0.341, 0.167, 0.014),
        (0.112, 0.224, 0.324, 0.15, 0.012),
        (0.161, 0.212, 0.301, 0.131, 0.013),
        (0.239, 0.204, 0.259, 0.119, 0.019),
        (0.331, 0.204, 0.204, 0.126, 0.013),
        (0.392, 0.183, 0.151, 0.121, 0.011),
    ):
        row = []
        for a in angles:
            u = cos(a)
            pleat = fold * (
                0.663 * sin(13 * a + phase + z * 3.941) + 0.459 * sin(21 * a - 1.774 * z + 0.813 * phase)
            )
            if train:
                # The long back breadth has to clear the folded shins. Keep
                # the front profile over the kneecaps and gather at the sash.
                loose = max(0, min(1, (.31-z)/.151))
                loose = loose*loose*(3-2*loose)
                spread = max(0, min(1, (.161-u)/.351))
                width_at_hem = .353 - .247*z
                extra_width = loose * (width_at_hem-width) * (.63+.37*spread)
                tail = loose * (.523-.311*z-rear)*spread
            else:
                extra_width = tail = 0
            x = scale * (width + extra_width + pleat) * sin(a)
            knee = 0.079 * exp(-(((abs(x) - 0.121) / 0.069) ** 2) - ((z - 0.189) / 0.127) ** 2) * max(0, u)
            depth = (front if u > 0 else rear+tail) + pleat + knee
            level = (
                KNEEL_DROP
                + z
                + min(z * 0.41, 0.013) * (0.614 * cos(a * 9 + 0.71 * phase) + 0.381 * sin(a * 17 - z))
            )
            row.append((x, -u * depth + 0.009, level))
        rows.append(row)
    return rows


def kneeling_boot(leg, x, s):
    """The heel points up and the shoe extends behind the folded shin."""
    floor = KNEEL_DROP
    m = Vector((x, 0.237, floor + 0.067))
    leg.cushion("ink", m, (0.061, 0.133, 0.062), loops=9, sides=19, yaw=-0.117 * s)
    leg.cushion("ebony", (x, 0.276, floor + 0.019), (0.059, 0.111, 0.016), sides=19, loops=6)
    leg.pole("ink", (x, -0.191, floor + 0.097), (x, 0.232, floor + 0.074), 0.076, 0.061, sides=19)
    for j in range(3):
        leg.pole(
            "deepBand",
            (x, 0.159 - j * 0.022, floor + 0.079),
            (x, 0.148 - j * 0.022, floor + 0.079),
            0.0641 + j * 0.0007,
            sides=19,
        )
