"""Windward limestone faces above the pool."""

from math import cos, sin
from random import Random

from cliff_pines import spray
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from stonework import boulder


def bough(m, rng, k, root, scale, out, up, bend, across):
    def needle(t, lift):
        return root + scale * (t * out + (t * bend + t * t * 0.141 + lift) * up)

    tip = needle(1.037, 0.071)
    key = "pine" if k % 3 else "spruce"
    ridge = [m.point(needle(t, 0.079 * t)) for t in (0.0, 0.37, 0.691, 0.861)]
    end = m.point(tip)
    for s in (-1, 1):
        previous = ridge[0]
        for j in range(3):
            t = 0.21 + 0.241 * j
            reach = rng.uniform(0.84, 1.191) * (0.61 - 0.33 * t)
            shoulder = m.point(needle(t, 0.013) + s * across * (0.39 * reach * scale))
            twig = m.point(needle(t + 0.141, rng.uniform(-0.091, 0.193)) + s * across * (reach * scale))
            lip = m.point(needle(t + 0.311, 0.017) + s * across * (reach * 0.411 * scale))
            if j:
                m.face(key, ridge[j], previous, shoulder)
            m.face(key, ridge[j], shoulder, twig)
            m.face(key, ridge[j], twig, lip)
            m.face(key, ridge[j], lip, ridge[j + 1])
            previous = lip
        m.face("spruce", ridge[-1], previous, end)


def hanging_pine(m, foot, height, rng):
    """Open pine silhouette for a side view at 15–45 metres.

    A ridged twig with tapered forks lets the rock and sky show through
    the lower boughs. Local tangents turn each tier toward the light.
    """
    up = Vector((0, 0, 1))
    tilt = Vector((rng.uniform(-0.211, 0.21), rng.uniform(-0.17, 0.23), 0))
    foot = foot - up * (0.113 * height)
    phase = rng.random() * 6.283

    def stem(t):
        return foot + height * t * (up + tilt + Vector((0.063 * sin(4.13 * t), 0.041 * cos(4.3 * t + phase), 0.0)))

    m.cable("bark", [stem(j / 6) for j in range(7)], 0.029 * height, end_radius=0.003 * height, sides=5)
    for k in range(13):
        f = k / 12
        a = phase + 2.399 * k
        out = Vector((cos(a), sin(a), 0))
        across = Vector((-sin(a), cos(a), 0))
        scale = height * (0.367 - 0.269 * f) * rng.uniform(0.73, 1.19)
        root = stem(0.297 + 0.671 * f)
        bend = rng.uniform(-0.247, -0.047) + 0.317 * f
        bough(m, rng, k, root, scale, out, up, bend, across)


def outcrops(m, x, y, z, side, stone_start, face_start):
    """Locate bedding seams and root each spur in the actual inward face
    of this particular mountain. Keep the random sequence local so a
    change in the cliff can't move a tree into the walking path.
    """
    rng = Random(f"Inward cliff {x:.5f} {y:.5f}")
    mountain = BVHTree.FromPolygons(
        m.points[stone_start:], [[v - stone_start for v in face] for face in m.faces[face_start:]]
    )
    for i in range(19):
        mid = rng.uniform(10.713, z + 0.571)
        centre = rng.uniform(y - 7.17, y + 7.17)
        fall = rng.uniform(-0.27, 0.33)
        length = rng.uniform(3.0, 11.0)
        depth = rng.uniform(0.47, 1.713)
        for j in range(7):
            k = (j - 3) / 6
            d = centre + length * k
            h = mid + length * fall * k + 0.237 * sin(0.731 * d)
            point = mountain.ray_cast((x - 17.0 * side, d, h), (side, 0.0, 0.0), 34.0)[0]
            if point is None:
                continue
            edge = depth * (1.0 - 0.79 * k * k) * rng.uniform(0.43, 1.133)
            tone = "ridge" if j % 3 else "shale"
            if j == 3 and i % 2 == 0:
                tone = "moss"
            base = point + Vector((0.241 * edge * side, 0.0, 0.0))
            start = len(m.points)
            faces = len(m.faces)
            thick = rng.uniform(0.43, 1.31)
            boulder(m, tone, base, (edge, 0.217 * length, thick), rng, sides=8, lean=0.21)
            if j != 3 and rng.random() > 0.097:
                continue
            seam = BVHTree.FromPolygons(m.points[start:], [[v - start for v in face] for face in m.faces[faces:]])
            foot = seam.ray_cast((base.x - 0.47 * side * edge, d, h + 3.0), (0.0, 0.0, -1.0), 5.0)[0]
            if foot is None:
                continue
            if i % 3:
                hanging_pine(m, foot, rng.uniform(1.67, 4.93), rng)
            for n in range(3):
                angle = n * 2.4
                axis = Vector((cos(angle), sin(angle), 0.0))
                spray(m, rng, foot + axis * 0.31, axis, rng.uniform(0.319, 0.841), "spruce")
