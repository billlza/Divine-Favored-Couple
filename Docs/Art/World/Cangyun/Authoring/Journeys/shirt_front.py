"""Fitted shirt, roll line and lapels for close views of the witnesses."""

from math import pi, sin

from mathutils.bvhtree import BVHTree

from company import sew


def suit(m, outlines, coat):
    # The same folded jacket drives both the outer lapel and the pocket.
    points = [q for row in outlines for q in row]
    w = len(outlines[0])
    faces = []
    for i in range(len(outlines) - 1):
        for j in range(w):
            a, b = i * w + j, i * w + (j + 1) % w
            faces.append((a, b, b + w, a + w))
    body = BVHTree.FromPolygons(points, faces)

    def front(x, z, allowance):
        p = body.ray_cast((x, -0.41, z), (0, 1, 0), 0.51)[0]
        if p is None:
            raise ValueError(f"Empty chest at {x:.4f}, {z:.4f}")
        return (x, p.y - allowance, z)

    def pleat(key, edges, gap, roll=0.0021):
        rows = []
        for i, (h, l, r) in enumerate(edges):
            if i:
                z0, a, b = edges[i - 1]
                count = max(2, round(abs(h - z0) * 121))
                for k in range(1, count + 1):
                    t = k / count
                    z = z0 + (h - z0) * t
                    x = a + (l - a) * t
                    y = b + (r - b) * t
                    row = []
                    for j in range(9):
                        u = j / 8
                        sample = x + (y - x) * u
                        pad = gap + roll * sin(u * pi) + 0.00071 * sin(21.13 * z + 119 * sample)
                        row.append(front(sample, z, pad))
                    rows.append(row if x < y else row[::-1])
            else:
                row = [front(l + (r - l) * j / 8, h, gap) for j in range(9)]
                rows.append(row if l < r else row[::-1])
        # Rows run from the collar down. The exterior of the shirt faces -Y.
        sew(m, key, rows[::-1], closed=False)
        return rows

    pleat(
        "whiteCloth",
        [(1.417, -0.071, 0.071), (1.34, -0.094, 0.094), (1.217, -0.047, 0.047), (1.129, -0.003, 0.003)],
        0.0037,
    )
    tie = "boundBraid" if coat == "tailoredWool" else "seaThread"
    pleat(
        tie,
        [(1.373, -0.013, 0.013), (1.271, -0.023, 0.023), (1.18, -0.031, 0.031), (1.126, -0.007, 0.007)],
        0.0083,
    )
    pleat(tie, [(1.401, -0.026, 0.026), (1.387, -0.027, 0.027), (1.359, -0.012, 0.012)], 0.0147)
    for s in (-1, 1):
        pleat(
            "linen",
            [
                (h, a * s, b * s)
                for h, a, b in ((1.419, 0.013, 0.063), (1.393, 0.023, 0.078), (1.339, 0.051, 0.059))
            ],
            0.0137,
            0.004,
        )
        lapel = pleat(
            coat,
            [
                (h, a * s, b * s)
                for h, a, b in (
                    (1.415, 0.061, 0.079),
                    (1.381, 0.073, 0.119),
                    (1.356, 0.077, 0.111),
                    (1.351, 0.073, 0.139),
                    (1.322, 0.062, 0.121),
                    (1.231, 0.033, 0.071),
                    (1.113, -0.003, 0.014),
                )
            ],
            0.0163 + 0.0017 * s,
            0.007,
        )
        seam = [row[0 if s > 0 else -1] for row in lapel]
        m.cable("fibre", seam, 0.00127, end_radius=0.00079, sides=5)
        for i in range(2):
            seam = [front(s * (0.071 + j * 0.009), 0.981 - 0.007 * i - 0.0017 * j, 0.0053) for j in range(12)]
            m.cable(coat if i else "fibre", seam, 0.00293 if i else 0.00173, sides=6)
    m.cable("fibre", [front(0.011, 1.104 - 0.009 * k, 0.0047) for k in range(26)], 0.00103, sides=6)
    m.cable(
        "fibre", [front(0.091 + 0.009 * k, 1.297 + 0.0017 * k, 0.0047) for k in range(8)], 0.00371, sides=7
    )
    for z in (1.091, 1.017, 0.939):
        x, y, h = front(-0.003, z, 0.01)
        m.cushion("ebony", (x, y, h), (0.0097, 0.0057, 0.0097), loops=7, sides=12)
        for s in (-1, 1):
            m.pole(
                "fibre",
                (x + 0.0031 * s, y - 0.0051, h - 0.0019),
                (x + 0.0031 * s, y - 0.0051, h + 0.0019),
                0.00081,
                sides=5,
            )
