"""Set frost-heaved flagstones and graded scree into the moraine."""

import math
import random

import numpy as np

from glacial_surfaces import tarn_distance
from landscape import ground_at, mesh_object, smooth, stone_fragments
from north_basin import drift_pattern, moraine_snow, route_x
from north_ruins import STAIR_START
from north_surfaces import SNOW_ATTR, point_weights


def flagstone(ground, collection, material, rng, center, width, length):
    """Follow the ground under each edge and leave an uneven, closed top."""
    x, y = center
    theta = rng.uniform(-.36, .36)
    vx, vy = math.cos(theta), math.sin(theta)
    rim, elevations = [], []
    for i in range(14):
        angle = i * math.tau / 14 + rng.uniform(-.15, .15)
        u, v = math.cos(angle), math.sin(angle)
        u = math.copysign(abs(u) ** .61, u) * width * .5 * rng.uniform(.75, 1.09)
        v = math.copysign(abs(v) ** .61, v) * length * .5 * rng.uniform(.78, 1.11)
        px, py = x + vx * u - vy * v, y + vy * u + vx * v
        rim.append((px, py))
        elevations.append(ground_at(ground, px, py) + rng.uniform(.025, .119))
    count = len(rim)
    vertices = [(x + (u - x) * scale, y + (v - y) * scale, z + inset)
                for scale, inset in ((.87, -.28), (1, -.041), (.89, 0), (.52, -.016))
                for (u, v), z in zip(rim, elevations, strict=True)]
    summit = len(vertices)
    center_z = ground_at(ground, x, y) + rng.uniform(.045, .119)
    vertices.append((x, y, center_z))
    faces = [tuple(reversed(range(count)))]
    faces.extend((i + ring, ring + (i + 1) % count, ring + (i + 1) % count + count, i + ring + count)
                 for ring in (0, count, 2 * count) for i in range(count))
    faces.extend((i + 3 * count, (i + 1) % count + 3 * count, summit) for i in range(count))
    obj = mesh_object("Half-buried split flagstone", vertices, faces, collection, material, "trail_flagstone")
    points = np.array(vertices)
    packed = moraine_snow(points[:, 0], points[:, 1])
    # Thin drifts creep over the low outside edges of slabs.
    drift = np.append(np.repeat((-.17, .016, .095, -.016), count), -.082)
    point_weights(obj, SNOW_ATTR, np.clip(packed + drift, 0, 1))


def pave(ground, collection, material, rng):
    y = -43.6
    while y < STAIR_START - .70:
        step = rng.uniform(.55, 1.39)
        middle = float(route_x(y)) + rng.uniform(-.29, .27)
        width = rng.uniform(3.3, 4.5)
        sections = rng.choice((1, 1, 2, 2, 2, 3))
        limits = np.linspace(-width / 2, width / 2, sections + 1)
        limits[1:-1] += [rng.uniform(-.47, .48) for _ in limits[1:-1]]
        for left, right in zip(limits, limits[1:]):
            if rng.random() < .16:
                continue
            x = middle + (left + right) * .5 + rng.uniform(-.17, .16)
            length = step * rng.uniform(.77, 1.14)
            flagstone(ground, collection, material, rng, (x, y + rng.uniform(-.19, .19)),
                      (right - left) * rng.uniform(.76, 1.03), length)
        y += step


def scatter_scree(ground, collection, materials, rng):
    sites = []
    for _ in range(5300):
        y = rng.uniform(-44.4, STAIR_START - .46)
        setback = rng.triangular(-10.1, 10.6, 0)
        x = float(route_x(y)) + setback
        if tarn_distance(x, y) < 1.02:
            continue
        trickle = float(drift_pattern(x, y))
        scatter = float(smooth(-.43, .32, -trickle))
        if rng.random() > .09 + .65 * scatter:
            continue
        edge = float(smooth(.40, 3.64, abs(setback)))
        size = .031 + (.080 + .207 * edge) * rng.random() ** 2.8
        z = ground_at(ground, x, y)
        sites.append((x, y, z - size * (.27 + .14 * scatter), size))
    obj = stone_fragments("Trail scree sorted by meltwater and prevailing wind", sites, collection, materials, rng)
    coords = np.array([tuple(v.co) for v in obj.data.vertices])
    snow = .86 * moraine_snow(coords[:, 0], coords[:, 1]) - .16
    point_weights(obj, SNOW_ATTR, snow)


def build_path(ground, collection, materials):
    rng = random.Random(5718)
    pave(ground, collection, materials["trail"], rng)
    scatter_scree(ground, collection, [materials["trail"], materials["broken"]], rng)
