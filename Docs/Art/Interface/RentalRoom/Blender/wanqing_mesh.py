"""Read individual mesh components and build collision surfaces in scene coordinates."""

import numpy as np


def points(mesh):
    coordinates = np.empty((len(mesh.vertices), 3), dtype="f")
    mesh.vertices.foreach_get("co", coordinates.ravel())
    return coordinates


def components(mesh):
    """Return the start of each connected piece and a final sentry in a concatenated mesh."""
    edges = np.empty((len(mesh.edges), 2), np.int32)
    mesh.edges.foreach_get("vertices", edges.ravel())
    parent = np.arange(len(mesh.vertices))
    for _ in range(32):
        before = parent.copy()
        nearest = parent[edges].min(axis=1)
        np.minimum.at(parent, edges, nearest[:, None])
        parent = parent[parent]
        if np.array_equal(before, parent):
            break
    else:
        raise ValueError(f"Unresolved topology in {mesh.name}")
    origins = np.unique(parent)
    boundaries = np.r_[origins, len(parent)]
    if not len(origins) or not np.all(parent == np.repeat(origins, np.diff(boundaries))):
        raise ValueError(f"Interleaved or missing components in {mesh.name}")
    return boundaries


def assembly(parts):
    """One surface for a set of static obstacles or a prop with several material layers."""
    from mathutils.bvhtree import BVHTree

    points, triangles = [], []
    for part in parts:
        if part.type != "MESH":
            continue
        part.data.calc_loop_triangles()
        offset = len(points)
        triangles.extend(tuple(i + offset for i in face.vertices) for face in part.data.loop_triangles)
        points.extend(part.matrix_world @ v.co for v in part.data.vertices)
    if not triangles:
        raise ValueError("No triangles in mesh assembly")
    return points, BVHTree.FromPolygons(points, triangles, all_triangles=True)
