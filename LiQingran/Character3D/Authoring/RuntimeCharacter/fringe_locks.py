"""Solid tapered locks under the sub-pixel fibres of the reviewed fringe."""
import math

import numpy as np


def major_axis(points):
    _, _, vectors = np.linalg.svd(points - np.mean(points, axis=0), full_matrices=False)
    return vectors[0]


def append_locks(paths, vertices, faces, directions):
    cloud = np.asarray(paths, dtype=np.float64)
    middle = cloud[:, len(cloud[0]) // 2]
    order = np.argsort(middle @ major_axis(middle))
    for cluster in np.array_split(order, 3):
        samples = cloud[cluster]
        centers = np.median(samples, axis=0)
        flow = np.gradient(centers, axis=0)
        start = len(vertices)
        previous_axis = None
        sides = 6
        for i, (center, tangent) in enumerate(zip(centers, flow)):
            t = i / (len(centers) - 1)
            tangent = tangent / max(1e-9, np.linalg.norm(tangent))
            offsets = samples[:, i] - center
            cross_section = offsets - (offsets @ tangent)[:, None] * tangent
            axis = major_axis(cross_section)
            if previous_axis is not None and np.dot(previous_axis, axis) < 0:
                axis = -axis
            previous_axis = axis
            thickness_axis = np.cross(tangent, axis)
            width = np.quantile(np.abs(cross_section @ axis), .90)
            taper = max(.035, min(1, (1 - t) / .25))
            width *= taper * taper
            thickness = min(width * .32, .00085)
            # The volume sits below the surface fibres and narrows before their tips.
            center = center + np.array([0, .00065, 0])
            for side in range(sides):
                angle = 2 * math.pi * side / sides
                vertices.append(center + width * math.cos(angle) * axis + thickness * math.sin(angle) * thickness_axis)
                directions.append(tangent)
                if i:
                    a = start + (i - 1) * sides + side
                    b = start + (i - 1) * sides + (side + 1) % sides
                    faces.append((a, b, b + sides, a + sides))

