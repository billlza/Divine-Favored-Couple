"""Build a metre-scale viewing mesh from evaluated Blender geometry and instances."""

import ctypes
import math
from collections import defaultdict
from pathlib import Path

import bpy
import elm_boughs
import numpy as np
import valley_surfaces
from pxr import Sdf, Tf, UsdGeom, Vt

# The macOS Blender distribution includes meshoptimizer. Only the authoring step uses it.
_library = Path(bpy.app.binary_path).resolve().parents[1] / "Resources/lib/libmeshoptimizer.dylib"
_meshopt = ctypes.CDLL(str(_library))
_simplify = _meshopt.meshopt_simplify
_ptr, _size = ctypes.c_void_p, ctypes.c_size_t
_simplify.argtypes = [_ptr, _ptr, _size, _ptr, _size, _size, _size, ctypes.c_float, ctypes.c_uint, _ptr]
_simplify.restype = _size
_sloppy = _meshopt.meshopt_simplifySloppy
_sloppy.argtypes = [_ptr, _ptr, _size, _ptr, _size, _size, _ptr, _size, ctypes.c_float, _ptr]
_sloppy.restype = _size
BASIS = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), dtype="f")


def array(collection, name, width, dtype="f"):
    result = np.empty((len(collection), width), dtype=dtype)
    collection.foreach_get(name, result.ravel())
    return result


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def surface_parts(obj, mesh):
    mesh.calc_loop_triangles()
    tris = mesh.loop_triangles
    slots = array(tris, "material_index", 1, "i").ravel()
    face_vertices = array(tris, "vertices", 3, "i")
    face_loops = array(tris, "loops", 3, "i")
    points = array(mesh.vertices, "co", 3)
    smooth = mesh.normals_domain == "POINT"
    normals = array(mesh.vertices if smooth else mesh.corner_normals, "normal" if smooth else "vector", 3)
    attr = mesh.color_attributes.active_color
    colors = array(attr.data, "color", 4)[:, :3] if attr else None
    snow = mesh.attributes.get("Wind-packed snow")
    cover = array(snow.data, "value", 1).ravel() if snow else None

    for slot in np.unique(slots):
        mat = obj.material_slots[int(slot)].material
        if not mat or not mat.node_tree:
            raise ValueError(f"{obj.name}: missing surface for slot {slot}")
        if any(n.type == "OUTPUT_MATERIAL" and n.inputs["Volume"].is_linked for n in mat.node_tree.nodes):
            continue
        if mat.get("walk_cutout"):
            yield from elm_boughs.elm_parts(mesh, slot, points, mat)
            continue
        use = slots == slot
        vi, li = face_vertices[use].ravel(), face_loops[use].ravel()
        layer = mesh.uv_layers.get(mat.get("scan_uv", "")) or (
            mesh.uv_layers.active if mat.get("walk_cutout") else None
        )
        # Corners which share a position can still have different normals or UVs.
        if layer or not smooth or (attr and attr.domain == "CORNER"):
            columns = [vi[:, None], normals[vi if smooth else li]]
            if layer:
                columns.append(array(layer.uv, "vector", 2)[li])
            if attr and attr.domain == "CORNER":
                columns.append(colors[li])
            _, first, lookup = np.unique(
                np.column_stack(columns), axis=0, return_index=True, return_inverse=True
            )
            ids, corners = vi[first], li[first]
        else:
            ids, lookup = np.unique(vi, return_inverse=True)
            corners = None
        p = points[ids]
        n = normals[ids if smooth else corners]
        uv = array(layer.uv, "vector", 2)[corners] if layer else None
        tint = colors[ids if attr.domain == "POINT" else corners] if attr else None
        triangles = lookup.reshape(-1, 3).astype("I")
        if obj.original.get("asset_role") == "festival_lantern":
            # The cloth transmission follows height on each individual turned shell, before batching.
            v = (p[:, 2] - p[:, 2].min()) / max(0.001, np.ptp(p[:, 2]))
            uv = np.column_stack((np.full(len(p), 0.5), v))
        if mat.name == valley_surfaces.SOIL:
            exposed = n[triangles, 2].mean(axis=1) < 0.68
            for variant, mask in (("rock", exposed), ("", ~exposed)):
                if mask.any():
                    yield (mat.name, variant), p, n, uv, tint, triangles[mask]
            continue
        if cover is not None:
            # Preserve the sculpt's snow boundary when reducing the underlying moraine.
            snowy = np.mean(cover[ids[triangles]], axis=1) >= 0.49
            for label, mask in (("snow", snowy), ("", ~snowy)):
                if mask.any():
                    yield (mat.name, label), p, n, uv, tint, triangles[mask]
        else:
            yield (mat.name, obj.original.get("atlasGeometry", "")), p, n, uv, tint, triangles


def reduce_part(part, pixels, repeated, near_field):
    key, points, normals, uv, tint, indices = part
    # Preserve narrow beams and disconnected details. Small bevels and distant ridges
    # have a subpixel error allowance; the source mesh and all its UV seams stay editable.
    target = max(12, round(pixels * (0.24 if repeated else 1.9)))
    if not repeated and len(indices) > 6000:
        # A cliff or a continuous terrain tile spans much more of the view than a roof bracket.
        target = max(target, min(18000, round(pixels * 11)))
    locked = None
    if near_field is not None and len(indices) > 5000:
        matrix, eye, radius = near_field
        world = points @ matrix[:3, :3].T + matrix[:3, 3]
        if np.ptp(world, axis=0).max() > 45:
            near = np.sum((world - eye) ** 2, axis=1) < radius**2
            mask = near[indices].any(axis=1)
            if mask.any():
                # Keep close terrain at its authored height under flagstones, bridge feet and thresholds.
                locked = indices[mask]
                indices = indices[~mask]
    if "lettering" in key[0].lower() or (key[0] == "Vermilion lantern silk" and pixels >= 64):
        target = len(indices)
    if len(indices) > target:
        result = np.empty_like(indices)
        count = _simplify(
            result.ctypes.data,
            indices.ctypes.data,
            indices.size,
            points.ctypes.data,
            len(points),
            points.strides[0],
            target * 3,
            min(0.065, 1.3 / max(8, pixels)),
            1 if locked is not None else 0,
            None,
        )
        # Split normal and UV seams limit topological collapses on roof tiles and foliage.
        # For dense submeshes, cluster within the same material in object space.
        if locked is None and count > max(54, target * 4):
            clustered = np.empty_like(indices)
            new_count = _sloppy(
                clustered.ctypes.data,
                indices.ctypes.data,
                indices.size,
                points.ctypes.data,
                len(points),
                points.strides[0],
                None,
                target * 3,
                (0.008 if not repeated and len(indices) > 6000 else 1.0),
                None,
            )
            if 0 < new_count < count:
                result, count = clustered, new_count
        if count:
            indices = result.ravel()[:count].reshape(-1, 3)
    if locked is not None:
        indices = np.concatenate((locked, indices))
    ids, local = np.unique(indices, return_inverse=True)
    return (
        key,
        points[ids],
        normals[ids],
        uv[ids] if uv is not None else None,
        tint[ids] if tint is not None else None,
        local.reshape(-1, 3),
    )


def crown_lod(parts):
    """Build a closed, tiered crown from sections through the actual foliage of a distant tree."""
    leaves = [
        p
        for p in parts
        if any(w in p[0][0].lower() for w in ("needle", "leaf", "leaves", "spray", "maple", "treetop"))
    ]
    if not leaves:
        return None
    canopy = np.vstack([p[1] for p in leaves])
    low, high = canopy[:, 2].min(), canopy[:, 2].max()
    if high - low < 0.12:
        return None
    angles = np.arange(8) * math.tau / 8
    points, triangles = [], []
    for j, t in enumerate((0.035, 0.22, 0.44, 0.63, 0.81, 0.965)):
        z = low + (high - low) * t
        ring = canopy[abs(canopy[:, 2] - z) < (high - low) * 0.10]
        if not len(ring):
            ring = canopy[np.argsort(abs(canopy[:, 2] - z))[:12]]
        center = ring[:, :2].mean(axis=0)
        for i, a in enumerate(angles + (j % 2) * 0.11):
            direction = np.array([math.cos(a), math.sin(a)])
            radius = max(0.003, np.quantile((ring[:, :2] - center) @ direction, 0.96))
            points.append([*(center + radius * direction), z])
            if j:
                h = (j - 1) * 8 + i
                k = (j - 1) * 8 + (i + 1) % 8
                triangles.extend(((h, k, k + 8), (h, k + 8, h + 8)))
    for i in range(1, 7):
        triangles.extend(((0, i + 1, i), (40, 40 + i, 41 + i)))
    p = np.array(points, dtype="f")
    tri = np.array(triangles, dtype="I")
    n = np.zeros_like(p)
    face = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    for i in range(3):
        np.add.at(n, tri[:, i], face)
    leaf = leaves[len(leaves) // 2][0][0]
    result = [((leaf, "crown"), p, unit(n), None, None, tri)]
    bark = next((part for part in parts if "bark" in part[0][0].lower()), None)
    if bark is not None:
        # Keep a root and a tapered trunk between the terrain and the first bough.
        wood = bark[1]
        z0 = wood[:, 2].min()
        root = wood[wood[:, 2] < z0 + max(0.05, (high - z0) * 0.04), :2].mean(axis=0)
        rings, sides, ns = [], [], []
        for j, z in enumerate((z0, z0 + (low - z0) * 0.5, max(low + 0.15, z0 + 0.2))):
            for i in range(6):
                a = math.tau * i / 6
                radius = (high - z0) * (0.029, 0.019, 0.014)[j]
                rings.append((root[0] + radius * math.cos(a), root[1] + radius * math.sin(a), z))
                ns.append((math.cos(a), math.sin(a), 0))
                if j:
                    h = (j - 1) * 6 + i
                    k = (j - 1) * 6 + (i + 1) % 6
                    sides.extend(((h, k, k + 6), (h, k + 6, h + 6)))
        result.append(
            (
                bark[0],
                np.asarray(rings, dtype="f"),
                np.asarray(ns, dtype="f"),
                None,
                None,
                np.asarray(sides, dtype="I"),
            )
        )
    return result


def visible_instances(camera, arm):
    """Consume each evaluated object before advancing the Blender instance iterator."""
    view = np.asarray(camera.matrix_world.inverted())
    tangent = math.tan(camera.data.angle_x / 2)
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = item.object
        if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT") or obj.hide_render:
            continue
        matrix = np.array(item.matrix_world, dtype="f")
        box = np.asarray(obj.bound_box)
        camera_space = view @ matrix
        corners = box @ camera_space[:3, :3].T + camera_space[:3, 3]
        depth = -corners[:, 2]
        # Reserve the full bounded orbit, both landscape and taller windows, plus edge shadows.
        margin = arm * 0.42 + 1
        if depth.max() < -margin or depth.min() > camera.data.clip_end + margin:
            continue
        if any(
            np.all(sign * corners[:, axis] > np.maximum(0, depth) * tangent * 1.85 + margin)
            for axis in (0, 1)
            for sign in (-1, 1)
        ):
            continue
        diameter = max(0.001, np.linalg.norm(np.ptp(corners, axis=0)))
        pixels = min(1600, 825 * diameter / (tangent * max(diameter * 0.38, float(np.mean(depth)), 0.1)))
        if pixels < 1.15:
            continue
        yield obj, matrix, pixels


def visible_placements(camera, arm):
    groups = {}
    for obj, matrix, pixels in visible_instances(camera, arm):
        key = (obj.original.as_pointer(), obj.data.as_pointer())
        if key not in groups:
            # Blender invalidates an instance object as soon as the iterator advances.
            mesh = obj.data if obj.type == "MESH" else obj.to_mesh()
            try:
                parts = list(surface_parts(obj, mesh)) if mesh and len(mesh.polygons) else []
                groups[key] = (parts, [], obj.original.get("asset_role"))
            finally:
                if obj.type != "MESH":
                    obj.to_mesh_clear()
        groups[key][1].append((matrix, pixels))
    return groups


def renderable_chunk(world, normal, uv, tint, faces):
    """Remove collapsed corners in the final float32 metre coordinates and preserve valid split normals."""
    world = np.ascontiguousarray(world, dtype="f")
    if not np.isfinite(world).all() or not np.isfinite(normal).all():
        raise ValueError("Non-finite transformed geometry")
    cross = np.cross(world[faces[:, 1]] - world[faces[:, 0]], world[faces[:, 2]] - world[faces[:, 0]])
    area = np.linalg.norm(cross, axis=1)
    valid = area > 1e-11
    missing = np.linalg.norm(normal, axis=1) < 1e-5
    if valid.all() and not missing.any():
        return world, normal, uv, tint, faces
    faces, cross, area = faces[valid], cross[valid], area[valid]
    ids, local = np.unique(faces, return_inverse=True)
    normal = normal[ids].copy()
    for index in np.flatnonzero(missing[ids]):
        adjacent = np.flatnonzero((faces == ids[index]).any(axis=1))
        # A split corner inherits the dominant surviving surface at this position.
        best = adjacent[np.argmax(area[adjacent])]
        normal[index] = cross[best] / area[best]
    return (
        world[ids],
        normal,
        uv[ids] if uv is not None else None,
        tint[ids] if tint is not None else None,
        local.reshape(-1, 3),
    )


def build_geometry(stage, camera, arm, site):
    batches = defaultdict(list)
    collapsed = 0
    for parts, placements, role in visible_placements(camera, arm).values():
        lods = {}
        repeated = len(placements) > 6
        grove = site == "pingxi" and role in elm_boughs.ROLES
        crowns = crown_lod(parts) if repeated and not grove else None
        for matrix, pixels in placements:
            level = 2 ** round(math.log2(max(4, pixels)))
            if site == "pingxi" and role == "townsfolk":
                # A small portrait still needs an unbroken jaw, nose, fingers and a fitted pair of lids.
                level = max(128, level * 2)
            crown = (grove or crowns is not None) and pixels < 310
            key = (level, crown)
            if key not in lods:
                near_field = (
                    (matrix, np.asarray(camera.matrix_world.translation), min(100, max(32, arm * 4)))
                    if len(placements) == 1
                    else None
                )
                if grove:
                    lods[key] = elm_boughs.grove(parts, role, level, crown)
                else:
                    lods[key] = crowns if crown else [reduce_part(p, level, repeated, near_field) for p in parts]
            rotation = matrix[:3, :3]
            normal_matrix = np.linalg.inv(rotation)
            for material, p, n, uv, tint, faces in lods[key]:
                world = p @ rotation.T + matrix[:3, 3]
                normal = unit(n @ normal_matrix)
                oriented = faces if np.linalg.det(rotation) > 0 else faces[:, ::-1]
                chunk = renderable_chunk(world, normal, uv, tint, oriented)
                collapsed += len(faces) - len(chunk[4])
                if len(chunk[4]):
                    batches[material].append(chunk)
    stage.GetDefaultPrim().SetCustomDataByKey("collapsedTrianglesRemoved", collapsed)
    total = 0
    for (name, variant), chunks in sorted(batches.items()):
        path = "/Landmarks/" + Tf.MakeValidIdentifier(name + ("_" + variant if variant else ""))
        if stage.GetPrimAtPath(path):
            raise ValueError(f"Duplicate USD mesh name {path}")
        mesh = UsdGeom.Mesh.Define(stage, path)
        mesh.GetPrim().SetCustomDataByKey("sourceMaterial", name)
        mesh.GetPrim().SetCustomDataByKey("variant", variant)
        points = np.concatenate([c[0] for c in chunks])
        normals = np.concatenate([c[1] for c in chunks])
        offsets = np.cumsum([0] + [len(c[0]) for c in chunks[:-1]])
        faces = np.concatenate([c[4] + offset for c, offset in zip(chunks, offsets)]).astype("i")
        mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(points @ BASIS.T, dtype="f")))
        mesh.CreateNormalsAttr(
            Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(normals @ BASIS.T, dtype="f"))
        )
        mesh.SetNormalsInterpolation("vertex")
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateDoubleSidedAttr(True)
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(faces), 3, dtype="i")))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(faces.ravel()))
        mat = bpy.data.materials[name]
        texture = next((n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
        # Metre-space box projection is split per face to keep cliff walls and horizontal ledges distinct.
        if (
            (texture and variant not in ("crown", "leaves"))
            or variant == "snow"
            or name in valley_surfaces.METRES
            or name == "Vermilion lantern silk"
        ):
            scale = next(
                (
                    np.array(n.inputs[1].default_value)
                    for n in mat.node_tree.nodes
                    if n.label == "Texture repeat in metres"
                ),
                np.ones(3),
            )
            if variant == "snow":
                scale = np.full(3, 0.52)
            if name in valley_surfaces.METRES:
                scale = 1 / np.asarray(
                    valley_surfaces.METRES[valley_surfaces.ROCK if variant == "rock" else name]
                )
            uv_chunks = []
            for (p, n, uv, _, tri), offset in zip(chunks, offsets):
                if uv is not None:
                    uv = uv if mat.get("walk_cutout") else uv * scale[:2]
                    uv_chunks.append(uv[tri].reshape(-1, 2))
                else:
                    xyz = (p * scale)[tri]
                    axes = np.argmax(abs(n[tri].mean(axis=1)), axis=1)
                    u = np.where(axes[:, None] == 0, xyz[:, :, 1], xyz[:, :, 0])
                    v = np.where(axes[:, None] == 2, xyz[:, :, 1], xyz[:, :, 2])
                    uv_chunks.append(np.stack((u, v), axis=-1).reshape(-1, 2))
            st = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar(
                "st", Sdf.ValueTypeNames.TexCoord2fArray, "faceVarying"
            )
            packed = np.ascontiguousarray(np.concatenate(uv_chunks), dtype="f")
            values, lookup = np.unique(packed, axis=0, return_inverse=True)
            st.Set(Vt.Vec2fArray.FromNumpy(values))
            st.SetIndices(Vt.IntArray.FromNumpy(lookup.ravel().astype("i")))
        if any(c[3] is not None for c in chunks):
            base = np.asarray(mat.diffuse_color[:3])
            values = np.concatenate(
                [c[3] if c[3] is not None else np.tile(base, (len(c[0]), 1)) for c in chunks]
            )
            mesh.CreateDisplayColorPrimvar("vertex").Set(
                Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(values, dtype="f"))
            )
        total += len(faces)
    if total < 1000 or not batches:
        raise ValueError("The Blender source did not produce a landscape")
    print(f"GEOMETRY {total:,} triangles, {len(batches)} material groups", flush=True)
