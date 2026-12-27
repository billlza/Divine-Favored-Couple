"""Export the evaluated scenery, instances and matched daylight materials from Blender."""
import hashlib
import json
import sys
import zlib
from pathlib import Path

import bpy
import numpy as np

# Blender Z-up to the game's Y-up, preserving winding.
BASIS = np.array(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)), dtype=np.float32)


def read_array(data, field, components, dtype=np.float32):
    result = np.empty(len(data) * components, dtype=dtype)
    data.foreach_get(field, result)
    return result.reshape(-1, components)


def evaluated_parts(obj, register, *, eyelids=None, probe=None, overlay=None):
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
            if material.get("walk_reflections"):
                if layer or material.get("walk_texture") or eyelids is not None or probe is None:
                    raise ValueError(f"Missing or ambiguous water probe on {obj.name}")
                block[:, 4:6] = probe[0]
            elif eyelids is not None:
                # These lids carry vertex pigment only. In this batch the two
                # texture coordinates hold the signed sweep and horizontal axis heading.
                sweep = mesh.attributes.get("Eyelid sweep")
                if layer or material.get("walk_texture") or not sweep or sweep.data_type != "FLOAT" or sweep.domain != "POINT":
                    raise ValueError(f"Missing sweep or ambiguous vertex data on {obj.name}")
                block[:, 4] = read_array(sweep.data, "value", 1).ravel()[vi]
                block[:, 5] = eyelids
            elif layer:
                uv = read_array(layer.uv, "vector", 2)[li]
                repeat = material.get("walk_repeat", (1, 1, 1))
                block[:, 4:6] = uv / np.asarray(repeat[:2])
                block[:, 5] = 1 - block[:, 5]
            else:
                block[:, 4:6] = 0
            block[:, 12] = 0
            if material.get("walk_attachment"):
                # Flexible blades use the otherwise empty pigment alpha for the
                # stem's weight. Old, unpainted tree crowns are free at every point.
                attachment = mesh.attributes.get(material["walk_attachment"])
                if attribute or not attachment or attachment.domain != "POINT" or attachment.data_type != "FLOAT":
                    raise ValueError(f"Missing or ambiguous leaf attachment on {obj.name}")
                block[:, 12] = read_array(attachment.data, "value", 1).ravel()[vi]
            elif attribute:
                if attribute.domain not in ("POINT", "CORNER"):
                    raise ValueError(f"Unsupported tint domain {attribute.domain}")
                pigment = tints[vi if attribute.domain == "POINT" else li]
                tint = pigment[:, :3]
                if "walk_stain" in material:
                    block[:, 9:12] = material["walk_stain"]
                    block[:, 12] = tint[:, 0]
                elif "walk_exposure" in material:
                    block[:, 9:12] = tint
                    block[:, 12] = 1 - material["walk_exposure"] * pigment[:, 3]
                elif overlay is not None and attribute.name == overlay:
                    # Sparse overlays carry the actual paint coverage. Leave
                    # unpainted corners to the material, including its scan.
                    block[:, 9:13] = pigment
                else:
                    block[:, 9:12] = tint
                    block[:, 12] = .38 if material.get("walk_texture") else 1
            elif "walk_stain" in material or "walk_exposure" in material:
                raise ValueError(f"Missing wear or exposure mask on {obj.name}")
            yield register(material), block
    finally:
        obj.to_mesh_clear()


def batch_stationary(prototypes, *, small_props=frozenset()):
    from walk_surfaces import oct_encode

    stationary, repeated = {}, []
    for key, (parts, placements, anchor, gaze, lids) in prototypes.items():
        for mid, block in parts:
            # Combine small village fittings by material. Keep repeated crops,
            # distant trees and rocks instanced so the frustum can cull them.
            compact = key in small_props and len(placements) <= 18
            if len(placements) == 1 or compact:
                for transform in placements:
                    copy = block if len(placements) == 1 else block.copy()
                    copy[:, :3] = block[:, :3] @ transform[:3, :3].T + transform[:3, 3]
                    copy[:, 6:9] = block[:, 6:9] @ np.linalg.inv(transform[:3, :3])
                    stationary.setdefault((mid, anchor, gaze, lids), []).append(copy)
            else:
                if gaze is not None:
                    raise ValueError("A neck pivot cannot be shared across world placements")
                repeated.append((mid, anchor, gaze, lids, block, placements))
    merged = [(mid, anchor, gaze, lids, np.concatenate(chunks), [np.eye(4)])
              for (mid, anchor, gaze, lids), chunks in stationary.items()]
    points, indices, parts, instances = [], [], [], []
    first, total = 0, 0
    for mid, anchor, gaze, lids, block, transforms in (*merged, *repeated):
        packed = np.column_stack((block[:, :6], oct_encode(block[:, 6:9]), block[:, 9:13]))
        unique, lookup = np.unique(packed, axis=0, return_inverse=True)
        points.append(unique)
        indices.append(lookup.ravel() + first)
        part = len(parts)
        parts.append({"firstIndex": total, "indexCount": len(block), "material": mid})
        if anchor is not None:
            parts[-1]["anchor"] = anchor
        if gaze is not None:
            parts[-1]["glance"] = gaze
        if lids is not None:
            parts[-1]["blink"] = lids
        instances.extend({"part": part, "matrix": matrix.T.ravel().tolist()} for matrix in transforms)
        first += len(unique)
        total += len(block)
    return np.concatenate(points), np.concatenate(indices), parts, instances


def street_vertices(vertices):
    """Keep position, occlusion, UV and octahedral normals in binary32.

    Metal can fetch the four linear dyes as a half4 directly. Check the
    normalised range before conversion so out-of-range values cannot round in.
    """
    if vertices.ndim != 2 or vertices.shape[1] != 12 or not np.isfinite(vertices).all():
        raise ValueError("Expected finite street vertices")
    tint = vertices[:, 8:]
    if np.any(tint < 0) or np.any(tint > 1):
        raise ValueError("Street tint must be in [0, 1]")
    packed = np.empty(len(vertices), dtype=[("shape", "<f4", 8), ("tint", "<f2", 4)])
    packed["shape"] = vertices[:, :8]
    packed["tint"] = tint
    # Canonical +0 keeps the unsigned half-word validation identical on Intel and Apple Silicon.
    packed["tint"][packed["tint"] == 0] = 0.
    return packed


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def export(blend, target, *, name="pingxi", shared_sky=None):
    from pingxi_reflections import ATLAS, locations, reflect
    from walk_surfaces import export_sky, export_surface

    if target.exists():
        raise FileExistsError(target)
    target.mkdir(parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()), load_ui=False, use_scripts=False)
    source_hash = digest(blend)
    harvest = set()
    valley = set()
    if name == "pingxi":
        import pingxi_valley
        from harvest_mesh import connect, shade_prop, verify_clearance
        from pingxi_layout import ROUTE, ROUTE_PATH

        companion = blend.with_name("Pingxi_Harvest.blend")
        group = connect(companion, bpy.context.scene)
        route_hash = digest(ROUTE_PATH)
        if group["base"] != source_hash or group["route"] != route_hash:
            raise ValueError("Rebuild the harvest layer for this terrain and route")
        harvest = verify_clearance(group, ROUTE)
        valley = pingxi_valley.verify(group.children[pingxi_valley.LAYER], ROUTE)
    probes = locations(bpy.context.scene) if name == "pingxi" else {}
    materials, ids, prototypes = [], {}, {}
    fine_materials = set()
    small_props = set()

    def register(material):
        key = material.as_pointer()
        if key not in ids:
            ids[key] = len(materials)
            if material.get("fine_occlusion"):
                fine_materials.add(ids[key])
            surface = export_surface(material, target)
            if name == "pingxi":
                if style := material.get("valley_surface"):
                    surface["valleySurface"] = style
                elif surface["texture"] == "worn_plaster_wall_diff_2k.jpg":
                    surface["valleySurface"] = "plaster"
            if material.get("walk_reflections"):
                surface["reflection"] = ATLAS
            if material.get("walk_cornea"):
                surface["cornea"] = True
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
        gaze = None
        if obj.get("looks_at_road"):
            home = obj.parent
            if name != "pingxi" or not home or "resident" not in home or anchor is not None:
                raise ValueError(f"Missing placement of {obj.name}")
            neck = BASIS @ np.asarray(home.matrix_world) @ np.array((*home["neck"], 1.))
            gaze = (*neck[:3].tolist(), home.rotation_euler.z + home["face_yaw"])
        lids = None
        if "blink_pivot" in obj:
            if gaze is None or "blink_timing" not in obj:
                raise ValueError(f"Missing head or blink timing on {obj.name}")
            hinge = BASIS @ placement @ np.array((*obj["blink_pivot"], 1.))
            lids = (*hinge[:3].tolist(), *obj["blink_timing"])
        # Linked cliffs and pines have one immutable data-block per design.
        # Each placement contributes a transform, never a second copy of the mesh.
        if obj.original in valley:
            key = ("valley", obj.original.data.as_pointer())
        else:
            key = (obj.original.as_pointer(), obj.data.as_pointer(), anchor, gaze, lids)
        if key not in prototypes:
            axis = gaze[3] if lids is not None else None
            parts = list(evaluated_parts(obj, register, eyelids=axis, probe=probes.get(obj.original.name)))
            if obj.original in harvest:
                shade_prop(parts)
                small_props.add(key)
            prototypes[key] = (parts, [], anchor, gaze, lids)
        prototypes[key][1].append(BASIS @ placement @ BASIS.T)
    vertices, indices, groups, placements = batch_stationary(prototypes, small_props=small_props)
    del prototypes
    if name == "pingxi":
        if len(vertices) > 4_000_000 or len(indices) > 12_000_000 or len(placements) > 12000:
            raise ValueError(f"Street exceeds buffer or instance budget: {len(vertices)}, {len(placements)}")
        from pingxi_occlusion import bake
        reflect(bpy.context.scene, probes, target)
        bake(vertices, indices, groups, placements, fine_materials)
        points = street_vertices(vertices)
    else:
        points = vertices.astype("<f4", copy=False)
    vertex_file, index_file = target / (name+".vertices"), target / (name+".indices")
    payloads = ((vertex_file, points), (index_file, indices.astype("<u4")))
    for path, array in payloads:
        if name == "pingxi":
            raw = memoryview(array).cast("B")
            packed = zlib.compress(raw, level=6)
            if len(packed) >= 100 * 1024 * 1024 or zlib.decompress(packed) != raw:
                raise ValueError(f"Buffer too large or failed round trip: {path}")
            path.write_bytes(packed)
        else:
            array.tofile(path)

    manifest = {"version": 3 if name == "pingxi" else 2, ("route" if name == "pingxi" else "scene"): name,
                "vertexFile": vertex_file.name, "vertexStride": points.strides[0],
                "vertexCount": len(vertices), "indexFile": index_file.name, "indexCount": len(indices),
                "sky": shared_sky or export_sky(bpy.context.scene, target),
                "materials": materials, "parts": groups, "instances": placements,
                "sourceBlendSHA256": source_hash, "indexSHA256": digest(index_file), "sha256": digest(vertex_file)}
    if name == "pingxi":
        manifest.update(sourceHarvestSHA256=digest(companion), sourceRouteSHA256=route_hash,
                        bufferEncoding="zlib", vertexContentSHA256=hashlib.sha256(payloads[0][1]).hexdigest(),
                        indexContentSHA256=hashlib.sha256(payloads[1][1]).hexdigest())
    (target / (name+".runtime.json")).write_text(json.dumps(manifest, separators=(",", ":")) + "\n")
    print(f"EXPORTED {len(vertices)} vertices and {len(placements)} instances")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[6] / "Scripts")]
    export(*map(Path, sys.argv[sys.argv.index("--") + 1:]))
