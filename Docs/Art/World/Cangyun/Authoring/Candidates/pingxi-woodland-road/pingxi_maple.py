"""Forked deciduous trees with rust and ochre leaves for the upper banks."""

import math
import random

from mathutils import Vector


def grow(profile, material, seed):
    rng = random.Random(seed)
    wood = (0.063, 0.035, 0.019)
    red = (0.364, 0.047, 0.013)
    orange = (0.566, 0.147, 0.024)
    gold = (0.617, 0.299, 0.055)

    def pole(a, b, r1, r2, sides=6):
        axis = (b - a).normalized()
        left = axis.orthogonal().normalized()
        right = axis.cross(left)
        rings = []
        for centre, width in ((a, r1), (b, r2)):
            points = []
            for j in range(sides):
                t = math.tau * j / sides
                p = centre + width * (left * math.cos(t) + right * math.sin(t))
                points.append(profile.point(*p, wood))
            rings.append(points)
        profile.strip(*rings)

    def blade(stem, angle, colour):
        radial = Vector((math.cos(angle), math.sin(angle), rng.uniform(-0.7, 0.28)))
        tangent = Vector((-radial.y, radial.x, rng.uniform(-0.77, 0.77)))
        length = rng.uniform(0.093, 0.211)
        base = profile.point(*stem, colour)
        rib = profile.point(*(stem + radial * length * 0.53 + Vector((0.0, 0.0, 0.016))), colour)
        tip = profile.point(*(stem + radial * length), colour)
        for side in (-1, 1):
            last = base
            for f, g in ((0.29, 0.44), (0.46, 0.24), (0.72, 0.408), (0.64, 0.143)):
                edge = profile.point(*(stem + length * (f * radial + g * side * tangent)), colour)
                profile.faces.append((last, rib, edge) if side > 0 else (edge, rib, last))
                last = edge
            profile.faces.append((last, rib, tip) if side > 0 else (tip, rib, last))

    def spray(start, theta):
        tint = rng.choice([red, red, orange, gold])
        for i in range(5):
            a = theta + i * 2.39996
            v = Vector((math.cos(a), math.sin(a), rng.uniform(-0.48, 0.44)))
            axis = v * rng.uniform(0.23, 0.48)
            pole(start, start + axis, 0.012, 0.004, 3)
            for j in range(8):
                branch = start + axis * (0.16 + 0.12 * j)
                pigment = tint if rng.random() < 0.69 else rng.choice([red, orange, gold])
                light = rng.uniform(0.55, 1.15) * (0.69 + 0.31 * j / 7)
                blade(branch, a + (-1) ** j * rng.uniform(0.42, 1.55), tuple(c * light for c in pigment))

    trunk = [
        Vector(p)
        for p in [
            (0, 0, -0.94),
            (0.04, 0.02, 0.78),
            (-0.14, 0.11, 1.7),
            (0.12, 0.07, 2.6),
            (0.48, 0.26, 3.23),
            (0.61, 0.12, 4.14),
            (0.96, 0.33, 5.06),
        ]
    ]
    for j, base in enumerate(trunk[:-1]):
        pole(base, trunk[j + 1], 0.231 - 0.033 * j, 0.204 - 0.033 * j, 11)
    for index in range(17):
        level = 2 + index // 5
        root = trunk[level]
        a = index * 2.39996 + rng.uniform(-0.26, 0.26)
        r = Vector((math.cos(a), math.sin(a), 0))
        offset = Vector((-r.y, r.x, 0))
        reach = rng.uniform(1.4, 2.22) - 0.151 * (level - 2)
        elbow = root + r * (reach * 0.51) + Vector((0, 0, rng.uniform(0.32, 1.32)))
        tip = elbow + r * (reach * 0.46) + Vector((0, 0, rng.uniform(0.21, 0.97)))
        pole(root, elbow, 0.083, 0.056)
        pole(elbow, tip, 0.056, 0.029)
        for sign in (-1, 1):
            for start in (elbow, tip):
                end = (
                    start
                    + offset * sign * rng.uniform(0.24, 0.71)
                    + r * 0.24
                    + Vector((0, 0, rng.uniform(-0.12, 0.54)))
                )
                pole(start, end, 0.034, 0.013, 5)
                spray(end, a + 0.9 * sign)
    return profile.mesh(f"Autumn canopy {seed}", material)
