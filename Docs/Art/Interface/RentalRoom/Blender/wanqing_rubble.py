"""Daub knocked loose from the two breaches, with flat feet and broken plaster faces."""

import math

import numpy as np
from wanqing_clasts import topology
from wanqing_seepage import FLOOR, depth

NAME = "Broken daub"
COUNT = 65
SIDES = 14


def scatter():
    """Reserve the mat, posts, water and a dry seat under each chip before shaping it."""
    rng = np.random.default_rng(618)
    occupied = []
    angles = np.arange(16) * math.tau / 16
    for i in range(COUNT):
        radius = rng.uniform(.039, .061) if i < 17 else rng.uniform(.009, .033)
        for _ in range(96):
            x = rng.uniform(-1.189, -.418) if i % 3 else rng.uniform(1.67, 1.88)
            y = rng.uniform(.627, 1.412)
            if math.hypot(x + .462, y - 1.485) < .127 + radius:
                continue
            if any(math.hypot(x - a, y - b) < radius + r + .004 for a, b, r in occupied):
                continue
            margin = radius + .027
            if depth(x, y) > 0 or np.any(depth(x + margin * np.cos(angles), y + margin * np.sin(angles)) > 0):
                continue
            occupied.append((x, y, radius))
            break
        else:
            raise ValueError(f"No dry footing for clod {i}")
    return occupied


def chip(radius, rng):
    """Fourteen rays share the fracture, with two bevels and a sloping chalk face."""
    theta = np.arange(SIDES) * (math.tau / SIDES)
    r = radius * rng.uniform(.57, 1., SIDES)
    x, y = r * np.cos(theta), r * np.sin(theta) * rng.uniform(.47, .92)
    height = radius * rng.uniform(.41, 1.041)
    profile = rng.uniform(.86, 1.1, SIDES) + .24 * np.cos(theta) + .11 * np.sin(theta)
    rings = []
    for t, h in ((.731, 0.), (.932, .105), (1., .313), (.978, .79), (.888, .918), (.694, 1.)):
        rings.append(np.column_stack((x * t, y * t, profile * height * h)))
    return np.vstack([*rings, (0., 0., 0.), (0., 0., height)])


def shatter(root):
    from workshop import MAT, mesh, metric_uv

    rng = np.random.default_rng(8091)
    for x, y, radius in scatter():
        points = chip(radius, rng)
        faces = topology(len(points), SIDES)
        material = "Wet clay" if rng.random() < .45 else "Torn earthen edge"
        obj = mesh(NAME, points, faces, material, root, (x, y, FLOOR + .000052), smooth=True)
        obj.rotation_euler.z = rng.uniform(0., math.tau)
        if rng.random() < .48:
            obj.data.materials.append(MAT["Plaster"])
            for face in obj.data.polygons[-SIDES:]:
                face.material_index = 1
        metric_uv(obj)
