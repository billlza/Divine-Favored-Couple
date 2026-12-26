"""Wind on the exposed ridge, with sheltered fruit trees at lower elevations."""

import math
import random
from itertools import pairwise

from harvest_mesh import Mesh


def scree():
    rng = random.Random(70)
    m = Mesh()
    for x, y, r, h in (
        (0.0, 0.0, 0.61, 0.63),
        (-0.22, 0.58, 0.29, 0.26),
        (0.11, -0.7, 0.32, 0.33),
        (-0.33, -0.41, 0.26, 0.15),
        (0.4, 0.42, 0.32, 0.22),
    ):
        rings = []
        for width, level in ((0.96, -1.83), (1.0, 0.19), (0.87, 0.78), (0.47, 1.0)):
            ring = []
            for j in range(9):
                a = j * math.tau / 9
                b = width * r * rng.uniform(0.87, 1.16)
                ring.append(
                    m.point(
                        (
                            x + b * 0.82 * math.cos(a) + r * 0.28 * level,
                            y + b * math.sin(a),
                            h * (level + rng.uniform(-0.084, 0.084)),
                        )
                    )
                )
            rings.append(ring)
        for low, high in pairwise(rings):
            m.join("stone", low, high)
        m.face("stone", *rings[-1])
        m.face("stone", *reversed(rings[0]))
    return m.finish("Outcrop at the side of the climb")


def plumes():
    rng = random.Random(591)
    m = Mesh()
    # Narrow folded leaves, bent downwind. Only the intact seed heads catch the sun.
    for i in range(52):
        x, y = rng.uniform(-0.142, 0.142), rng.uniform(-0.392, 0.392)
        a = rng.uniform(0, math.tau)
        u, v = math.cos(a), math.sin(a)
        h = rng.uniform(0.36, 0.87)
        if i % 6 == 0:
            end = (x + u * 0.146, y + v * 0.125, h + 0.16)
            m.pole("reed", (x, y, -0.34), end, 0.009, 0.005, 3, pins=(1.0, 0.362))
            tip = (end[0] + u * 0.079 + 0.049, end[1] + v * 0.058, h + 0.397)
            for j in range(9):
                theta = j * 2.4
                t = j / 11.0
                a = tuple((1.0 - t) * q + t * r for q, r in zip(end, tip))
                u, v = math.cos(theta), math.sin(theta)
                b = (a[0] + 0.014 * u, a[1] + 0.014 * v, a[2] + 0.048)
                c = (a[0] + 0.031 * u + 0.032, a[1] + 0.031 * v, a[2] + rng.uniform(0.096, 0.143))
                m.face("silk", m.point(a, 0.362 * (1.0 - t)), m.point(b, 0.26 * (1.0 - t)), m.point(c, 0.0))
            m.pole("silk", end, tip, 0.007, 0.002, 3, pins=(0.362, 0.0))
        else:
            w = rng.uniform(0.018, 0.034)
            root = m.point((x, y, -0.33))
            fold = m.point((x + 0.11 * u, y + 0.11 * v, 0.59 * h), 0.42)
            left = m.point((x + 0.11 * u - w * v, y + 0.11 * v + w * u, 0.53 * h), 0.4)
            right = m.point((x + 0.11 * u + w * v, y + 0.11 * v - w * u, 0.53 * h), 0.4)
            tip = m.point((x + 0.271 * u, y + 0.31 * v, rng.uniform(0.39, 1.0) * h), 0.055)
            for a, b in ((left, fold), (fold, right)):
                m.face("reed", root, a, b)
                m.face("reed", a, tip, b)
    return m.finish("Silver grass at the crest")


def fruit_tree():
    m = Mesh()
    rng = random.Random(623)
    trunk = [(0, 0, -0.93), (-0.087, 0, 0.83), (0.157, 0.057, 1.58), (0.07, 0.219, 2.33), (0.35, 0.12, 2.98)]
    for i, (a, b) in enumerate(pairwise(trunk)):
        m.pole("beam", a, b, 0.139 - 0.027 * i, 0.113 - 0.027 * i, 8)
    for j in range(12):
        angle = 2.4 * j
        u, v = math.cos(angle), math.sin(angle)
        base = trunk[1 + j // 4]
        run = rng.uniform(0.77, 1.54) - 0.023 * j
        joint = (base[0] + u * run * 0.51, base[1] + v * run * 0.51, base[2] + rng.uniform(0.41, 0.85))
        m.pole("beam", base, joint, 0.063, 0.039)
        for d in (-1.0, 1.0):
            tip = (
                joint[0] + u * run * 0.53 + 0.31 * d * v,
                joint[1] + v * run * 0.53 - 0.31 * d * u,
                joint[2] + rng.uniform(0.12, 0.58),
            )
            m.pole("beam", joint, tip, 0.035, 0.013, 5)
            if rng.random() < 0.79:
                x, y, z = tip
                m.pole("beam", tip, (x, y, z - 0.136), 0.008, sides=4)
                m.lathe(
                    "fruit",
                    (x, y, z - 0.178),
                    [(0.024, -0.037), (0.043, -0.026), (0.051, -0.008), (0.043, 0.022), (0.026, 0.044)],
                    sides=9,
                )
            for i in range(33):
                t = rng.uniform(0.45, 1.0)
                center = tuple(a + (b - a) * t for a, b in zip(joint, tip))
                a = rng.uniform(0.0, math.tau)
                dx, dy = math.cos(a), math.sin(a)
                leng = rng.uniform(0.17, 0.465)
                w = rng.uniform(0.037, 0.079)
                x, y, z = center
                h = rng.uniform(-0.156, 0.24)
                first = m.point(center)
                mid = m.point((x + 0.57 * leng * dx, y + 0.57 * leng * dy, z + 0.63 * h + 0.043), 0.56)
                end = m.point((x + leng * dx, y + leng * dy, z + h), 0.19)
                key = "leaf" if rng.random() < 0.77 else "ochre"
                for sign in (-1, 1):
                    edge = m.point(
                        (
                            x + 0.56 * leng * dx + sign * w * dy,
                            y + 0.56 * leng * dy - sign * w * dx,
                            z + 0.45 * h + 0.015,
                        ),
                        0.54,
                    )
                    shoulder = m.point(
                        (
                            x + 0.251 * leng * dx + sign * w * 0.64 * dy,
                            y + 0.251 * leng * dy - sign * w * 0.64 * dx,
                            z + 0.25 * h + 0.024,
                        ),
                        0.8,
                    )
                    tip_edge = m.point(
                        (
                            x + 0.801 * leng * dx + sign * w * 0.67 * dy,
                            y + 0.801 * leng * dy - sign * w * 0.67 * dx,
                            z + 0.82 * h + 0.016,
                        ),
                        0.3,
                    )
                    m.smooth.extend(range(len(m.faces), len(m.faces) + 4))
                    m.face(key, first, mid, shoulder)
                    m.face(key, shoulder, mid, edge)
                    m.face(key, edge, mid, tip_edge)
                    m.face(key, tip_edge, mid, end)
                    if sign < 0:
                        m.faces[-4:] = [face[::-1] for face in m.faces[-4:]]
    return m.finish("Persimmon on the sunward bank")


def plant(farm):
    rng = random.Random(609)
    # Cut gaps through the grass at the bends and keep the lookout's view open.
    for sign, edge in ((-1, 0), (1, 1)):
        y = 67.0
        while y < farm.route["stations"][-1]["distance"] - 3.5:
            verge = farm.limits(y)[edge]
            if rng.random() < 0.55:
                farm.put(
                    scree,
                    verge + sign * rng.uniform(1.1, 1.49),
                    y,
                    scale=rng.uniform(0.63, 1.17),
                    yaw=rng.uniform(-0.38, 0.38),
                )
            for j in range(rng.randint(2, 6)):
                d = y + j * 0.54
                x = farm.limits(d)[edge] + sign * rng.uniform(0.646, 1.005)
                farm.put(plumes, x, d, scale=rng.uniform(0.76, 1.23), yaw=rng.uniform(-0.385, 0.385))
            y += rng.uniform(2.2, 6.1)
        sites = (
            (75.0, 85.1, 95.2, 107.2, 116.0, 138.6, 145.0, 162.0)
            if sign < 0
            else (69.3, 82.6, 90.2, 101.0, 111.0, 129.8, 148.4, 160.0)
        )
        for y in sites:
            x = farm.limits(y)[edge] + sign * rng.uniform(2.69, 2.93)
            farm.put(fruit_tree, x, y, scale=rng.uniform(1.08, 1.36), yaw=rng.random() * math.tau)
        for y in (84, 101, 120, 139):
            for _ in range(6):
                d = y + rng.uniform(-5.0, 5.0)
                x = farm.limits(d)[edge] + sign * rng.uniform(7.0, 18.0)
                farm.put(fruit_tree, x, d, scale=rng.uniform(0.72, 1.39), yaw=rng.random() * math.tau)
