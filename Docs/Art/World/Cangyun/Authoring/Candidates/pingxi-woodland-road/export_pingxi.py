"""Export the evaluated scenery, instances and matched daylight materials from Blender."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from walk_surfaces import export_sky, export_surface, oct_encode

# Blender Z-up to the game's Y-up, preserving winding.
BASIS = np.array(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)), dtype=np.float32)


def read_array(data, field, components, dtype=np.float32):
    result = np.empty(len(data) * components, dtype=dtype)
    data.foreach_get(field, result)
    return result.reshape(-1, components)


def evaluated_parts(obj, register):
    mesh = obj.to_mesh()
    try:
        mesh.calc_loop_triangles()
        triangles = mesh.loop_triangles
        vertices = read_array(triangles, "vertices", 3, np.int32)
        loops = read_array(triangles, "loops", 3, np.int32)
        slots = read_array(triangles, "material_index", 1, np.int32).ravel()
        positions = read_array(mesh.vertices, "co", 3)
        normals = read_array(mesh.corner_normals, "vector", 3)
        attribute = mesh.color_attributes.active_color
        tints = read_array(attribute.data, "color", 4) if attribute else None
        for slot in np.unique(slots):
            material = obj.material_slots[int(slot)].material
            faces = slots == slot
            vi, li = vertices[faces].ravel(), loops[faces].ravel()
            p, n = positions[vi], normals[li]
            block = np.ones((len(p), 13), dtype=np.float32)
            block[:, :3], block[:, 6:9] = p @ BASIS[:3, :3].T, n @ BASIS[:3, :3].T
            block[:, 3] = 0
            layer = mesh.uv_layers.get(material.get("scan_uv", "")) or mesh.uv_layers.active
            if layer:
                uv = read_array(layer.uv, "vector", 2)[li]
                repeat = material.get("walk_repeat", (1, 1, 1))
                block[:, 4:6] = uv / np.asarray(repeat[:2])
                block[:, 5] = 1 - block[:, 5]
            else:
                block[:, 4:6] = 0
            block[:, 12] = 0
            if attribute:
                if attribute.domain not in ("POINT", "CORNER"):
                    raise ValueError(f"Unsupported tint domain {attribute.domain}")
                block[:, 9:12] = tints[vi if attribute.domain == "POINT" else li, :3]
                block[:, 12] = .38 if material.get("walk_texture") else 1
            yield register(material), block
    finally:
        obj.to_mesh_clear()


def batch_stationary(prototypes):
    stationary, repeated = {}, []
    for parts, placements, anchor in prototypes.values():
        for mid, block in parts:
            if len(placements) == 1:
                transform = placements[0]
                block[:, :3] = block[:, :3] @ transform[:3, :3].T + transform[:3, 3]
                block[:, 6:9] = block[:, 6:9] @ np.linalg.inv(transform[:3, :3])
                stationary.setdefault((mid, anchor), []).append(block)
            else:
                repeated.append((mid, anchor, block, placements))
    merged = [(mid, anchor, np.concatenate(chunks), [np.eye(4)]) for (mid, anchor), chunks in stationary.items()]
    points, indices, parts, instances = [], [], [], []
    first, total = 0, 0
    for mid, anchor, block, transforms in (*merged, *repeated):
        packed = np.column_stack((block[:, :6], oct_encode(block[:, 6:9]), block[:, 9:13]))
        unique, lookup = np.unique(packed, axis=0, return_inverse=True)
        points.append(unique)
        indices.append(lookup.ravel() + first)
        part = len(parts)
        parts.append({"firstIndex": total, "indexCount": len(block), "material": mid})
        if anchor is not None:
            parts[-1]["anchor"] = anchor
        instances.extend({"part": part, "matrix": matrix.T.ravel().tolist()} for matrix in transforms)
        first += len(unique)
        total += len(block)
    return np.concatenate(points), np.concatenate(indices), parts, instances


def export(blend, target, *, name="pingxi", shared_sky=None):
    if target.exists():
        raise FileExistsError(target)
    target.mkdir(parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()), load_ui=False, use_scripts=False)
    materials, ids, prototypes = [], {}, {}

    def register(material):
        key = material.as_pointer()
        if key not in ids:
            ids[key] = len(materials)
            surface = export_surface(material, target)
            if material.get("horizon"):
                surface["horizon"] = True
            materials.append(surface)
        return ids[key]

    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = item.object
        if obj.type != "MESH" or obj.hide_render:
            continue
        if any(m and m.node_tree and any(n.type == "OUTPUT_MATERIAL" and n.inputs["Volume"].is_linked
               for n in m.node_tree.nodes) for m in obj.data.materials):
            continue
        placement = np.asarray(item.matrix_world)
        parent = obj.parent
        anchor = None
        while parent is not None:
            if "runtime_anchor" in parent:
                anchor = parent["runtime_anchor"]
                if name != "training_court" or anchor != "trainingDummy":
                    raise ValueError(f"Unexpected actor {anchor} in {name}")
                placement = np.asarray(parent.matrix_world.inverted()) @ placement
                break
            parent = parent.parent
        key = (obj.original.as_pointer(), obj.data.as_pointer(), anchor)
        if key not in prototypes:
            prototypes[key] = (list(evaluated_parts(obj, register)), [], anchor)
        prototypes[key][1].append(BASIS @ placement @ BASIS.T)
    vertices, indices, groups, placements = batch_stationary(prototypes)
    vertex_file, index_file = target / (name+".vertices"), target / (name+".indices")
    vertices.astype("<f4").tofile(vertex_file)
    indices.astype("<u4").tofile(index_file)
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {"version": 2, ("route" if name == "pingxi" else "scene"): name, "vertexFile": vertex_file.name, "vertexStride": 48,
                "vertexCount": len(vertices), "indexFile": index_file.name, "indexCount": len(indices),
                "sky": shared_sky or export_sky(bpy.context.scene, target),
                "materials": materials, "parts": groups, "instances": placements,
                "sourceBlendSHA256": digest(blend), "indexSHA256": digest(index_file), "sha256": digest(vertex_file)}
    (target / (name+".runtime.json")).write_text(json.dumps(manifest, separators=(",", ":")) + "\n")
    print(f"EXPORTED {len(vertices)} vertices and {len(placements)} instances")


if __name__ == "__main__":
    export(*map(Path, sys.argv[sys.argv.index("--") + 1:]))
