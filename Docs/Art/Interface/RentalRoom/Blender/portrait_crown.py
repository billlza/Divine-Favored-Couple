"""Sculpt the combed crown into the fitted scalp and shade its finest fibres as a bundle."""

import bmesh
import bpy
import numpy as np
from mathutils.kdtree import KDTree


def crown(collection, cap, lock_material):
    mesh = cap.data
    # The editable groom was lofted between 160 azimuths and 57 hairline samples.
    rows, cols = 160, 57
    if len(mesh.vertices) != rows * cols or len(mesh.polygons) != rows * (cols - 1) + 1:
        raise ValueError("The fitted scalp no longer has its registered loft topology")
    points = np.array([v.co[:] for v in mesh.vertices]).reshape(rows, cols, 3)
    normal = np.array([v.normal[:] for v in mesh.vertices]).reshape(points.shape)
    axis = np.linspace(-np.pi, np.pi, rows, endpoint=False)[:, None]
    t = np.linspace(0, 1, cols)[None, :]
    # The grooves fan around the bun, then ease into a side part above the temple.
    flow = axis + 0.18 * np.sin(axis - 0.3) * (1 - t) ** 1.5 + 0.045 * np.sin(3 * axis + 2.6 * t)
    channels = 18 * flow + 0.68 * np.sin(4 * flow + t)
    ridges = (0.5 + 0.5 * np.cos(channels)) ** 1.8
    blend = np.sin(np.pi * t) ** 0.65
    relief = blend * (0.0003 + 0.0024 * ridges + 0.00032 * np.cos(3 * channels + 0.7 * t))
    points += normal * relief[:, :, None]
    mesh.vertices.foreach_set("co", points.astype("f").ravel())
    mesh.update()

    coat = lock_material.copy()
    coat.name = "Parted crown hair"
    bsdf = coat.node_tree.nodes["Principled BSDF"]
    for link in list(bsdf.inputs["Alpha"].links):
        coat.node_tree.links.remove(link)
    bsdf.inputs["Alpha"].default_value = 1
    bsdf.inputs["Specular IOR Level"].default_value = 0.34
    mesh.materials.clear()
    mesh.materials.append(coat)
    uv = mesh.uv_layers.get("RuntimeUV") or mesh.uv_layers.new(name="RuntimeUV")
    index = np.empty(len(mesh.loops), "i")
    mesh.loops.foreach_get("vertex_index", index)
    row, col = np.divmod(index, cols)
    u = ((flow + np.pi) * (4.0 / (2 * np.pi)))[row, col]
    # Unwrap the periodic closing strip; its neighbours differ by four full repeats.
    for face in mesh.polygons:
        if len(face.vertices) != 4:
            continue
        loops = np.array(face.loop_indices)
        if np.ptp(row[loops]) == rows - 1:
            u[loops[row[loops] == 0]] += 4
    uv.data.foreach_set("uv", np.column_stack((u, 0.08 + 0.48 * col / (cols - 1))).astype("f").ravel())

    # A radial fan keeps the little crown opening closed and gives both
    # exporters a defined tangent basis at the bun.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    pole = [face for face in bm.faces if len(face.verts) == rows]
    if len(pole) != 1:
        raise ValueError("Missing crown pole")
    target = bmesh.ops.poke(bm, faces=pole, center_mode="MEAN_WEIGHTED")["verts"][0]
    bm.verts.index_update()
    pole_index = target.index
    bm.to_mesh(mesh)
    bm.free()
    cap.vertex_groups["head"].add([pole_index], 1, "REPLACE")
    mesh.update()
    guides = sorted(
        (ob for ob in collection.objects if ob.name.startswith("Continuous scalp comb")),
        key=lambda ob: ob.name,
    )
    if len(guides) != 3:
        raise ValueError("Expected the three original comb groups")
    fibres = guides[0]
    for ob in guides[1:]:
        bpy.data.objects.remove(ob, do_unlink=True)
    # Individual silhouette fibres keep their real cross section. Across a
    # subpixel fibre the reflected light integrates toward the bundle normal.
    tree = KDTree(len(mesh.vertices))
    for v in mesh.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    normals = []
    for vertex in fibres.data.vertices:
        _, nearest, _ = tree.find(vertex.co)
        support = mesh.vertices[nearest].normal
        n = (0.27 * vertex.normal + 0.73 * support).normalized()
        normals.append(tuple(n))
    fibres.data.normals_split_custom_set_from_vertices(normals)
