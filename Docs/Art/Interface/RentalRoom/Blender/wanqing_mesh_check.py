"""Checks shared by the supper props and the damaged house."""

import bmesh
import numpy as np
from lib.paths import require
from mathutils.bvhtree import BVHTree
from wanqing_mesh import components


def children(root, prefix, count):
    matches = sorted((o for o in root.children if o.name.startswith(prefix)), key=lambda o: o.name)
    require(len(matches) == count, f"{root.name}: expected {count} {prefix}, got {len(matches)}")
    return matches


def closed(part, *, euler=None):
    topology = bmesh.new()
    try:
        topology.from_mesh(part.data)
        require(all(edge.is_contiguous for edge in topology.edges) and topology.calc_volume(signed=True) > 0,
                f"Open or inverted shell: {part.name}")
        if euler is not None:
            require(all(v.is_manifold for v in topology.verts), f"Pinched or unused vertex in {part.name}")
            characteristic = len(topology.verts) - len(topology.edges) + len(topology.faces)
            require(characteristic == euler, f"Wrong number of openings on {part.name}")
    finally:
        topology.free()


def surface(obj, graph, euler=2):
    """One closed component with a finite chart, no inverted triangles and no crossings."""
    evaluated = obj.evaluated_get(graph)
    closed(evaluated, euler=euler)
    mesh = evaluated.data
    require(len(components(mesh)) == 2, f"Separate shells in {obj.name}")
    require(len(mesh.uv_layers) == 1, f"Missing surface chart on {obj.name}")
    mesh.calc_loop_triangles()
    xyz = [evaluated.matrix_world @ v.co for v in mesh.vertices]
    faces = [t.vertices[:] for t in mesh.loop_triangles]
    tree = BVHTree.FromPolygons(xyz, faces, all_triangles=True)
    require(not any(i < j and set(faces[i]).isdisjoint(faces[j]) for i, j in tree.overlap(tree)), f"Fold in {obj.name}")
    require(all(t.area > 1.e-10 and t.normal.dot(mesh.polygons[t.polygon_index].normal) > 0 for t in mesh.loop_triangles),
            f"Flipped or collapsed triangle in {obj.name}")
    uv = np.empty((len(mesh.loops), 2), np.float32)
    mesh.uv_layers.active.uv.foreach_get("vector", uv.ravel())
    a, b, c = uv[[t.loops[:] for t in mesh.loop_triangles]].transpose(1, 0, 2)
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    require(np.isfinite(uv).all() and np.min(np.abs(area)) > 1.e-10, f"Collapsed texture on {obj.name}")
    return tree, xyz
