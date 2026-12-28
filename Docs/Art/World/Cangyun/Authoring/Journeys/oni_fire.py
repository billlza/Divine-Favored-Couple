"""Roots of the flame are sampled on the same three rotating bones as
the growing arm. Each mica flake has one pair of ballistic coordinates."""

from math import cos, pi, sin, tau
from random import Random

from garment import smooth
from geometry import light
from mathutils import Vector
from movement import joint
from oni_arms import BICEPS, GLOVE, ULNA
from oni_rig import DIGITS, DROP, LOWER, PALM, UPPER, VANISH, ZERO, model


def invert_ramp(y):
    lo, hi = 0.0, 1.0
    for _ in range(18):
        t = (lo + hi) * 0.5
        if t * t * (3 - 2 * t) < y:
            lo = t
        else:
            hi = t
    return (lo + hi) * 0.5


def fire(rig, bones):
    rng = Random("Gauntlet | flame")
    light(
        "Regrowth | travelling flame",
        rig.person.point(-0.437, -0.29, 0.67),
        1.913,
        color=(1.0, 0.217, 0.047),
        landmark=True,
    )
    for i, (parent, length, radius, window) in enumerate(
        zip(
            bones,
            (BICEPS, ULNA, GLOVE + 0.097),
            (0.149, 0.113, 0.079),
            (UPPER, LOWER, (PALM[0], DIGITS[1])),
            strict=True,
        )
    ):
        # A fully formed root already exists when its plate starts to
        # appear. Let the fire cross a seam before it lights the next root.
        pivot = Vector(parent["chapter_pivot"])
        mount = joint(
            f"Heat | {i}",
            pivot,
            [(t, ZERO, ZERO) for t in (0.0, rig.end)],
            parent=parent,
            appearance=(0.0, 0.0, *VANISH),
        )
        m = model(f"ignition {i}")
        for k in range(113):
            u = (k + rng.random()) / 113
            angle = 2.399963 * k
            outward = Vector((cos(angle), sin(angle), 0.0))
            tangent = Vector((-outward.y, outward.x, 0.0))
            axis = (outward * 0.83 + tangent * rng.uniform(-0.7, 0.7)).normalized()
            r = radius * (1.0 - (0.173 + 0.19 * i) * u) * rng.uniform(0.89, 1.217)
            ignition = window[0] + (window[1] - window[0]) * invert_ramp(u) - rng.uniform(0.13, 0.45)
            if i == 0 and k < 19:
                ignition *= 0.37
            centre = u * length * DROP + r * outward
            side = rng.uniform(0.017, 0.049)
            last = None
            for j in range(14):
                h = j / 13
                w = side * (0.121 + sin(pi * (0.213 + 0.781 * h)) ** 0.77)
                c = centre + h * (axis * 0.073 - DROP * 0.057) + side * 0.637 * tangent * sin(5.73 * h + angle)
                ring = []
                for l in range(7):
                    a = tau * l / 7
                    pt = c + w * (cos(a) * tangent + 0.67 * sin(a) * outward)
                    # Blender V points up. Packing converts to Metal's
                    # upper-left origin. Height must still start at zero.
                    ring.append(m.mapped(pt, ignition, 1.0 - h))
                if last:
                    m.smooth.extend(range(len(m.faces), len(m.faces) + len(last)))
                    m.join("birthFire", last, ring)
                last = ring
        rig.bind(m, mount)
        frontier(rig, mount, i, length, window)


def frontier(rig, mount, i, length, window):
    """Seal each advancing cut with a white-hot, closed cross-section.
    Its centre follows the same eased clock as the growing surface."""
    m = model(f"seal {i}")
    pivot = Vector(mount["chapter_pivot"])
    a, b = window
    radius = (0.163, 0.121, 0.093)[i]
    m.cushion("emberCore", (0.0, 0.0, 0.0), (radius, radius, 0.079), sides=47, loops=27)
    for j, p in enumerate(m.points):
        x, y, z = p
        r = 1.0 + 0.063 * sin(53 * x - 71 * y + 11.0 * z) + 0.029 * cos(91 * x + 17.0 * y + 113 * z)
        m.points[j] = (r * x, r * y, r * z)
        m.chart[j] = (a, 1.0 - b)
    keys = [(t, DROP * (length * smooth(a, b, t)), ZERO) for t in rig.clock]
    cap = joint(f"Heat front | {i}", pivot, keys, parent=mount)
    rig.bind(m, cap)


def flake_cloud(person):
    rng = Random("Fractured apparition")
    m = model("facets")
    for j in range(733):
        seed = rng.random()
        angle = rng.random() * tau
        h = rng.uniform(-0.613, 1.191)
        width = (0.17 + 0.13 * sin(h * 3.71)) * rng.uniform(0.371, 0.991)
        a = angle - person.yaw
        origin = person.point(width * cos(a), 0.81 * width * sin(a) - 0.071, h)
        r = 0.007 + 0.047 * rng.random() ** 2.317
        axis = Vector((cos(angle), sin(angle), rng.uniform(-1.0, 1.1))).normalized()
        across = axis.orthogonal().normalized()
        rise = axis.cross(across)
        uv = (angle / tau, 1.0 - seed)
        tip = m.mapped(origin + r * axis, *uv)
        heel = m.mapped(origin - 0.63 * r * axis, *uv)
        ring = []
        for t in range(4):
            q = pi * 0.5 * t + angle
            p = origin + r * (across * (0.71 * sin(q)) + 0.373 * rise * cos(q))
            ring.append(m.mapped(p, *uv))
        for k, index in enumerate(ring):
            m.face("mirrorFlake", tip, index, ring[k - 1])
            m.face("mirrorFlake", heel, ring[k - 1], index)
    m.build()
