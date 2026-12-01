"""Replace the Pingxi branch-spray guides with twigs and folded elm laminae in 3D."""

import bpy
import numpy as np


def elm_parts(mesh, slot, points, material):
    guides = [list(f.vertices) for f in mesh.polygons if f.material_index == slot]
    wood, blades = ([], []), ([], [])
    rng = np.random.default_rng(7243)

    def twig(start, end, radius):
        along = end - start
        side = np.cross(along, (0, 0, 1))
        if np.linalg.norm(side) < 1e-7:
            side = np.cross(along, (1, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(along, side) / np.linalg.norm(along)
        pos, faces = wood
        base = len(pos)
        for center, r in ((start, radius), (end, radius * 0.38)):
            pos.extend(center + d * r for d in (side, up, -side, -up))
        for i in range(4):
            j = (i + 1) % 4
            faces.extend(((base + i, base + j, base + 4 + j), (base + i, base + 4 + j, base + 4 + i)))

    for a, b in zip(guides[::2], guides[1::2], strict=True):
        middle = set(a).intersection(b)
        if len(a) != 4 or len(b) != 4 or len(middle) != 2:
            raise ValueError("Elm guides must be two quads joined at the middle of each twig")
        start = points[[i for i in a if i not in middle]].mean(axis=0)
        tip = points[[i for i in b if i not in middle]].mean(axis=0)
        axis = tip - start
        width = (points[a[1]] - points[a[0]]) * 0.5
        twig(start, tip, np.linalg.norm(axis) * 0.008)
        for j in range(1, 8):
            t = j / 8
            root = start + axis * (t - 0.08)
            reach = 1 - abs(t - 0.38) * 0.73
            for s in (-1, 1):
                root = start + axis * (t - 0.08 + rng.uniform(-0.025, 0.025))
                end = (
                    root + width * (s * reach * rng.uniform(0.63, 0.94)) + axis * rng.uniform(0.10, 0.23)
                )
                twig(root, end, np.linalg.norm(axis) * 0.0033)
                for k in range(3):
                    stem = root + (end - root) * (0.26 + 0.28 * k)
                    midrib = axis * rng.uniform(0.10, 0.20) + width * s * rng.uniform(0.08, 0.26)
                    midrib[2] += rng.uniform(-0.055, 0.07) * np.linalg.norm(axis)
                    lateral = np.cross(midrib, (0, 0, 1))
                    lateral *= np.linalg.norm(midrib) * 0.26 / max(1e-8, np.linalg.norm(lateral))
                    crease = np.cross(lateral, midrib)
                    crease *= np.linalg.norm(midrib) * 0.085 / max(1e-8, np.linalg.norm(crease))
                    pos, faces = blades
                    n = len(pos)
                    pos.extend(
                        (
                            stem,
                            stem + 0.40 * midrib + lateral,
                            stem + 0.48 * midrib + crease,
                            stem + midrib,
                            stem + 0.52 * midrib - lateral,
                        )
                    )
                    faces.extend(
                        (
                            (n, n + 2, n + 1),
                            (n + 1, n + 2, n + 3),
                            (n + 3, n + 2, n + 4),
                            (n + 4, n + 2, n),
                        )
                    )
    for key, (pts, tris) in (
        (("Rain-scored bark of the landing trees", "twig"), wood),
        ((material.name, "leaves"), blades),
    ):
        vertices, faces = np.asarray(pts, dtype="f"), np.asarray(tris, dtype="I")
        normals = np.zeros_like(vertices)
        fn = np.cross(
            vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]]
        )
        for i in range(3):
            np.add.at(normals, faces[:, i], fn)
        normals /= np.maximum(1e-12, np.linalg.norm(normals, axis=1, keepdims=True))
        yield key, vertices, normals, None, None, faces


def model_landing_boughs(guide, bark, shades):
    """Keep the old branch layout, replacing its near-camera cards with editable meshes."""
    points = np.empty((len(guide.data.vertices), 3), dtype="f")
    guide.data.vertices.foreach_get("co", points.ravel())
    pieces = list(elm_parts(guide.data, 0, points, guide.data.materials[0]))
    collection, name = guide.users_collection[0], guide.name
    matrix = guide.matrix_world.copy()
    old_mesh = guide.data
    bpy.data.objects.remove(guide, do_unlink=True)
    if not old_mesh.users:
        bpy.data.meshes.remove(old_mesh)
    for (_, kind), vertices, normals, _, _, faces in pieces:
        title = name if kind == "leaves" else name + " supporting twigs"
        mesh = bpy.data.meshes.new(title)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(title, mesh)
        collection.objects.link(obj)
        obj.matrix_world = matrix
        obj["asset_role"] = "leaf_sprays" if kind == "leaves" else "elm_twigs"
        obj["atlasGeometry"] = kind
        if kind == "twig":
            mesh.materials.append(bark)
        else:
            for surface in shades:
                mesh.materials.append(surface)
            rng = np.random.default_rng(628)
            per_leaf = rng.integers(0, len(shades), size=len(faces) // 4, dtype=np.int32)
            mesh.polygons.foreach_set("material_index", np.repeat(per_leaf, 4))
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
        mesh.normals_split_custom_set_from_vertices(normals)
