"""Bake short-range ambient occlusion on the static street in game coordinates (Y up).

The merged stationary buffers have a single world placement. Instanced crowns and the sky
stay out of the bake. Townsfolk have a second, much shorter range for folds and fingers
in the authored rest pose. The weight of each ray falls to zero at a radius in metres.
"""
import numpy as np
from blender_occlusion import occlusion
from mathutils.bvhtree import BVHTree

RADIUS = 1.45
SAMPLES = 28
OFFSET = .005
FINE_RADIUS = .21
FINE_OFFSET = .00072
FINE_STRENGTH = .84


def normals(octaves):
    z = 1 - np.abs(octaves).sum(axis=1)
    xy = octaves.copy()
    below = z < 0
    xy[below] = (1 - np.abs(octaves[below, ::-1])) * np.where(octaves[below] >= 0, 1, -1)
    axes = np.column_stack((xy, z))
    return axes / np.linalg.norm(axes, axis=1)[:, None]


def static_indices(groups, placements, indices):
    counts = np.bincount([p["part"] for p in placements], minlength=len(groups))
    static = [p["part"] for p in placements if counts[p["part"]] == 1 and np.array_equal(p["matrix"], np.eye(4).ravel())]
    return np.concatenate([indices[groups[i]["firstIndex"]:groups[i]["firstIndex"] + groups[i]["indexCount"]] for i in static])


def coverage(tree, receivers, radius, offset):
    # Adjacent triangles sharing normals but split at a UV or material seam see the same amount of sky.
    positions, remap = np.unique(receivers[:, [0, 1, 2, 6, 7]], axis=0, return_inverse=True)
    axes = normals(positions[:, 3:])
    values = occlusion(tree, positions[:, :3], axes, radius=radius, offset=offset, count=SAMPLES)
    if values.max() < .2:
        raise ValueError("Invalid or empty street occlusion")
    print(f"Ambient occlusion at {radius} m: {len(values):,} samples of {SAMPLES} rays, {len(receivers):,} vertices", flush=True)
    return values[remap.ravel()]


def closed_lids(vertices, indices, groups, ids, faces, street):
    """Hidden skin emerges from the socket. Bake its exposed pose on the actual head.

    The lid batch has no image or stain layer. Its tint is opaque and the last
    half word holds the second visibility sample. Open-pose AO stays in XYZ.w.
    """
    points = vertices[ids, :3].copy()
    positions, directions, all_lids = [], [], []
    for group in groups:
        if "blink" not in group:
            continue
        start = group["firstIndex"]
        eyelids = np.unique(indices[start:start + group["indexCount"]])
        where = np.searchsorted(ids, eyelids)
        if np.any(where == len(ids)) or not np.array_equal(eyelids, ids[where]) or np.any(vertices[eyelids, 11] != 1.):
            raise ValueError("Lid surface outside the opaque portrait")
        pivot = np.asarray(group["blink"][:3])
        sweep = vertices[eyelids, 4:5]
        yaw = group["glance"][3]
        axis = np.array([np.cos(yaw), 0., -np.sin(yaw)])
        points[where] = pivot + rotated(points[where] - pivot, axis, sweep)
        positions.append(points[where])
        directions.append(rotated(normals(vertices[eyelids, 6:8]), axis, sweep))
        all_lids.append(eyelids)
    tree = BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)
    p, n = np.concatenate(positions), np.concatenate(directions)
    outer = occlusion(street, p, n, radius=RADIUS, offset=OFFSET, count=SAMPLES)
    inner = occlusion(tree, p, n, radius=FINE_RADIUS, offset=FINE_OFFSET, count=SAMPLES * 3)
    vertices[np.concatenate(all_lids), 11] = outer + (1 - outer) * inner * FINE_STRENGTH


def rotated(vectors, axis, angles):
    radial = vectors - (vectors @ axis)[:, None] * axis
    return vectors + (np.cos(angles) - 1) * radial + np.sin(angles) * np.cross(axis, radial)


def bake(vertices, indices, groups, placements, fine_materials):
    """Write 0 for clear vertices and 1 for total occlusion in the fourth float of the position block."""
    faces = static_indices(groups, placements, indices).reshape(-1, 3)
    points = vertices[:, :3]
    low = np.asarray((-7, -2, -52))
    high = np.asarray((13, 5.2, 14))

    def contains(margin):
        return np.logical_and(points >= low - margin, points <= high + margin).all(axis=1)

    triangles = faces[contains(RADIUS)[faces].any(axis=1)]
    used, local = np.unique(triangles.ravel(), return_inverse=True)
    # The receiver grid on the street is 10 cm across. Triangles covering less
    # than a tenth of a cell can leave a large dark spot under a single curled leaf.
    a, b, c = points[triangles].transpose(1, 0, 2)
    doubled_area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    fine = np.zeros(len(points), dtype=bool)
    for group in groups:
        if group["material"] in fine_materials:
            start = group["firstIndex"]
            fine[indices[start:start + group["indexCount"]]] = True
    # Batches have disjoint vertex ranges, including at material boundaries.
    clothes = fine[triangles[:, 0]]
    blockers = local.reshape(-1, 3)[(doubled_area > .002) & ~clothes]
    street = BVHTree.FromPolygons(points[used].tolist(), blockers.tolist(), all_triangles=True)
    receivers = used[contains(0)[used]]
    vertices[receivers, 3] = coverage(street, vertices[receivers], RADIUS, OFFSET)

    # Compute additional coverage only on and near the figures. This also
    # lets the soles shade the ground immediately underneath their feet.
    ids, local = np.unique(triangles[clothes].ravel(), return_inverse=True)
    if len(ids) != fine.sum() or not len(ids):
        raise ValueError("Fine occluders are missing or outside the bake volume")
    closed_lids(vertices, indices, groups, ids, local.reshape(-1, 3), street)
    tree = BVHTree.FromPolygons(points[ids].tolist(), local.reshape(-1, 3).tolist(), all_triangles=True)
    minimum, maximum = points[ids].min(0) - FINE_RADIUS, points[ids].max(0) + FINE_RADIUS
    near = receivers[np.logical_and(points[receivers] >= minimum, points[receivers] <= maximum).all(axis=1)]
    shade = coverage(tree, vertices[near], FINE_RADIUS, FINE_OFFSET)
    vertices[near, 3] += (1 - vertices[near, 3]) * shade * FINE_STRENGTH
