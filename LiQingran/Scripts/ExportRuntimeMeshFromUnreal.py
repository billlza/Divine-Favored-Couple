import argparse
import json
import math
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from RuntimeMeshContracts import (
    MANIFEST_MATERIAL_IDS,
    REQUIRED_RUNTIME_MESH_GROUPS,
    RuntimeMeshContractError,
    material_id_for_part,
    mesh_group_for_part,
    semantic_for_part,
    source_prim_path_for_part,
    validate_material_id_for_group,
    validate_production_source_asset_profile,
    validate_runtime_source_prim_path,
)


MESH_PAYLOAD_SCHEMA_VERSION = 2
DEFAULT_ASSET_ROOT = "/Game/Characters/LiQingran/Runtime/StaticMeshes"
DEFAULT_SKELETAL_ASSET_ROOT = "/Game/Characters/LiQingran/Runtime/SkeletalMeshes"
SOURCE_ASSET_PROFILE_METADATA_KEYS = (
    "LiQingran.sourceAssetProfile",
    "liqingran.sourceAssetProfile",
    "sourceAssetProfile",
)
SOURCE_PRIM_PATH_METADATA_KEYS = (
    "LiQingran.sourcePrimPath",
    "liqingran.sourcePrimPath",
    "sourcePrimPath",
)
PART_NAME_METADATA_KEYS = (
    "LiQingran.partName",
    "liqingran.partName",
    "partName",
)


class RuntimeMeshExportError(RuntimeError):
    pass


def export_runtime_mesh_payload(
    mesh_sources,
    lod_level,
    output=None,
    allowed_material_ids=None,
):
    if not isinstance(lod_level, int) or lod_level < 0:
        raise RuntimeMeshExportError("Runtime mesh export requires a non-negative integer lodLevel")
    allowed_material_ids = set(allowed_material_ids or MANIFEST_MATERIAL_IDS)

    group_builders = {
        group: {"group": group, "vertices": [], "indices": [], "submeshes": []}
        for group in REQUIRED_RUNTIME_MESH_GROUPS
    }
    mesh_count = 0
    section_count = 0

    for source in mesh_sources:
        mesh_count += 1
        part_name = _required_string(source, "name")
        _require_production_source_asset_profile(source, part_name)
        source_prim_path = _source_prim_path(source, part_name)
        try:
            group_name = mesh_group_for_part(part_name)
        except RuntimeMeshContractError as error:
            raise RuntimeMeshExportError(str(error)) from error
        group = group_builders[group_name]

        lod = _lod_payload(source, lod_level)
        sections = lod.get("sections")
        if not isinstance(sections, list) or not sections:
            raise RuntimeMeshExportError(f"Runtime mesh part {part_name} LOD {lod_level} has no sections")

        seen_submesh_ids = set()
        for section_index, section in enumerate(sections):
            section_count += 1
            section_payload = _section_payload(
                part_name=part_name,
                source_prim_path=source_prim_path,
                group_name=group_name,
                section=section,
                section_index=section_index,
                allowed_material_ids=allowed_material_ids,
            )
            submesh_id = section_payload["submeshId"]
            if submesh_id in seen_submesh_ids:
                raise RuntimeMeshExportError(
                    f"Runtime mesh part {part_name} has duplicate submesh id: {submesh_id}"
                )
            seen_submesh_ids.add(submesh_id)
            vertex_offset = len(group["vertices"])
            index_start = len(group["indices"])
            group["vertices"].extend(section_payload["vertices"])
            group["indices"].extend(index + vertex_offset for index in section_payload["indices"])
            group["submeshes"].append({
                "id": submesh_id,
                "partId": section_payload["partId"],
                "semantic": section_payload["semantic"],
                "materialId": section_payload["materialId"],
                "sourcePrimPath": source_prim_path,
                "indexStart": index_start,
                "indexCount": len(section_payload["indices"]),
            })

    missing_groups = [
        group["group"]
        for group in group_builders.values()
        if not group["vertices"] or not group["indices"] or not group["submeshes"]
    ]
    if missing_groups:
        raise RuntimeMeshExportError(f"Runtime mesh export missing required groups: {', '.join(missing_groups)}")

    payload = {
        "schemaVersion": MESH_PAYLOAD_SCHEMA_VERSION,
        "lodLevel": lod_level,
        "groups": [group_builders[name] for name in REQUIRED_RUNTIME_MESH_GROUPS],
    }
    if output is not None:
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "meshCount": mesh_count,
        "sectionCount": section_count,
        "payload": payload,
    }


def collect_static_mesh_sources_from_unreal(asset_root=DEFAULT_ASSET_ROOT, mesh_names=None, lod_level=0):
    unreal = _unreal_module()
    asset_paths = _static_mesh_asset_paths(unreal, asset_root, mesh_names)
    sources = []
    for asset_path in asset_paths:
        asset = unreal.load_asset(asset_path)
        if asset is None:
            raise RuntimeMeshExportError(f"Runtime mesh StaticMesh asset is missing: {asset_path}")
        sources.append(_static_mesh_source_from_asset(asset, asset_path, lod_level))
    return sources


def collect_skeletal_mesh_sources_from_unreal(asset_root=DEFAULT_SKELETAL_ASSET_ROOT, mesh_names=None, lod_level=0):
    unreal = _unreal_module()
    asset_paths = _static_mesh_asset_paths(unreal, asset_root, mesh_names)
    sources = []
    for asset_path in asset_paths:
        asset = unreal.load_asset(asset_path)
        if asset is None:
            raise RuntimeMeshExportError(f"Runtime mesh SkeletalMesh asset is missing: {asset_path}")
        sources.append(_skeletal_mesh_source_from_asset(asset, asset_path, lod_level))
    return sources


def mesh_sources_from_json(path):
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RuntimeMeshExportError(f"Invalid runtime mesh source JSON: {path}") from error
    sources = payload.get("meshes", payload)
    if not isinstance(sources, list) or not sources:
        raise RuntimeMeshExportError("Runtime mesh source JSON requires a non-empty meshes array")
    return sources


def allowed_material_ids_from_manifest(path):
    if path is None:
        return set(MANIFEST_MATERIAL_IDS)
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RuntimeMeshExportError(f"Invalid character manifest JSON: {path}") from error
    materials = manifest.get("materials")
    if not isinstance(materials, list) or not materials:
        raise RuntimeMeshExportError("Character manifest requires material slots")
    material_ids = set()
    for material in materials:
        material_id = material.get("id") if isinstance(material, dict) else None
        if not isinstance(material_id, str) or not material_id:
            raise RuntimeMeshExportError("Character manifest material entry is missing id")
        if material_id in material_ids:
            raise RuntimeMeshExportError(f"Duplicate character manifest material id: {material_id}")
        material_ids.add(material_id)
    return material_ids


def _section_payload(part_name, source_prim_path, group_name, section, section_index, allowed_material_ids):
    if not isinstance(section, dict):
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} has a non-object section")
    vertices = section.get("vertices")
    indices = section.get("indices")
    if not isinstance(vertices, list) or not vertices:
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} section {section_index} has no vertices")
    if not isinstance(indices, list) or len(indices) < 3 or len(indices) % 3 != 0:
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} section {section_index} has invalid triangle indices")

    canonical_vertices = [_canonical_vertex(part_name, section_index, vertex) for vertex in vertices]
    canonical_indices = []
    for index in indices:
        if not isinstance(index, int) or isinstance(index, bool) or index < 0:
            raise RuntimeMeshExportError(f"Runtime mesh part {part_name} section {section_index} has invalid index")
        if index >= len(canonical_vertices):
            raise RuntimeMeshExportError(
                f"Runtime mesh part {part_name} section {section_index} index {index} exceeds vertex count {len(canonical_vertices)}"
            )
        canonical_indices.append(index)

    material_id = section.get("materialId")
    if isinstance(material_id, str) and material_id:
        material_id = material_id.strip()
    else:
        source_material = section.get("materialName")
        try:
            material_id = material_id_for_part(part_name, source_material)
        except RuntimeMeshContractError as error:
            raise RuntimeMeshExportError(str(error)) from error
    if material_id not in allowed_material_ids:
        raise RuntimeMeshExportError(
            f"Runtime mesh part {part_name} section {section_index} references unknown manifest materialId: {material_id}"
        )
    try:
        validate_material_id_for_group(group_name, material_id)
    except RuntimeMeshContractError as error:
        raise RuntimeMeshExportError(str(error)) from error

    section_name = str(section.get("name") or f"section_{section_index}").strip()
    submesh_id = _stable_id(f"{part_name}_{section_name}")
    part_id = str(section.get("partId") or f"LiQingran.{part_name}").strip()
    if not part_id:
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} section {section_index} has empty partId")
    semantic = str(section.get("semantic") or semantic_for_part(part_name, group_name)).strip()
    if not semantic:
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} section {section_index} has empty semantic")

    return {
        "vertices": canonical_vertices,
        "indices": canonical_indices,
        "materialId": material_id,
        "submeshId": submesh_id,
        "partId": part_id,
        "semantic": semantic,
        "sourcePrimPath": source_prim_path,
    }


def _canonical_vertex(part_name, section_index, vertex):
    if not isinstance(vertex, dict):
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} section {section_index} has a non-object vertex")
    canonical = {}
    for field, width in (
        ("position", 3),
        ("normal", 3),
        ("tangent", 4),
        ("uv", 2),
        ("boneWeights", 4),
    ):
        values = vertex.get(field)
        if values is None:
            raise RuntimeMeshExportError(
                f"Runtime mesh part {part_name} section {section_index} vertex is missing {field}"
            )
        canonical[field] = _float_vector(part_name, section_index, values, field, width)
    bone_indices = vertex.get("boneIndices")
    if bone_indices is None:
        raise RuntimeMeshExportError(
            f"Runtime mesh part {part_name} section {section_index} vertex is missing boneIndices"
        )
    canonical["boneIndices"] = _uint_vector(part_name, section_index, bone_indices, "boneIndices", 4)
    _require_normalized_bone_weights(part_name, section_index, canonical["boneWeights"])
    return canonical


def _float_vector(part_name, section_index, values, field, width):
    if not isinstance(values, list) or len(values) != width:
        raise RuntimeMeshExportError(
            f"Runtime mesh part {part_name} section {section_index} vertex field {field} must have width {width}"
        )
    result = []
    for value in values:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise RuntimeMeshExportError(
                f"Runtime mesh part {part_name} section {section_index} vertex field {field} must be numeric"
            )
        number = float(value)
        if not math.isfinite(number):
            raise RuntimeMeshExportError(
                f"Runtime mesh part {part_name} section {section_index} vertex field {field} must be finite"
            )
        result.append(number)
    return result


def _uint_vector(part_name, section_index, values, field, width):
    if not isinstance(values, list) or len(values) != width:
        raise RuntimeMeshExportError(
            f"Runtime mesh part {part_name} section {section_index} vertex field {field} must have width {width}"
        )
    result = []
    for value in values:
        if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > 0xFFFFFFFF:
            raise RuntimeMeshExportError(
                f"Runtime mesh part {part_name} section {section_index} vertex field {field} must be UInt32-compatible"
            )
        result.append(value)
    return result


def _require_normalized_bone_weights(part_name, section_index, weights):
    if any(weight < 0.0 or weight > 1.0 for weight in weights):
        raise RuntimeMeshExportError(
            f"Runtime mesh part {part_name} section {section_index} vertex boneWeights must be in [0, 1]"
        )
    total = sum(weights)
    if abs(total - 1.0) > 0.001:
        raise RuntimeMeshExportError(
            f"Runtime mesh part {part_name} section {section_index} vertex boneWeights must sum to 1.0"
        )


def _lod_payload(source, lod_level):
    lods = source.get("lods")
    if not isinstance(lods, dict):
        raise RuntimeMeshExportError(f"Runtime mesh part {_required_string(source, 'name')} requires lods object")
    lod = lods.get(str(lod_level))
    if lod is None:
        lod = lods.get(lod_level)
    if not isinstance(lod, dict):
        raise RuntimeMeshExportError(f"Runtime mesh part {_required_string(source, 'name')} missing LOD {lod_level}")
    return lod


def _require_production_source_asset_profile(source, part_name):
    try:
        return validate_production_source_asset_profile(source.get("sourceAssetProfile"))
    except RuntimeMeshContractError as error:
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} {error}") from error


def _source_prim_path(source, part_name):
    source_prim_path = source.get("sourcePrimPath") or source_prim_path_for_part(part_name)
    try:
        return validate_runtime_source_prim_path(source_prim_path)
    except RuntimeMeshContractError as error:
        raise RuntimeMeshExportError(f"Runtime mesh part {part_name} {error}") from error


def _required_string(owner, field):
    value = owner.get(field) if isinstance(owner, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise RuntimeMeshExportError(f"Runtime mesh source requires non-empty {field}")
    return value.strip()


def _stable_id(value):
    sanitized = []
    for character in str(value):
        if character.isalnum() or character == "_":
            sanitized.append(character)
        else:
            sanitized.append("_")
    result = "".join(sanitized).strip("_")
    if not result:
        raise RuntimeMeshExportError("Runtime mesh submesh id is empty")
    return result


def _unreal_module():
    try:
        import unreal
    except ImportError as error:
        raise RuntimeMeshExportError("Unreal Python module is required unless --source-json is provided") from error
    return unreal


def _static_mesh_asset_paths(unreal, asset_root, mesh_names):
    if mesh_names:
        return [f"{asset_root.rstrip('/')}/{name}" for name in mesh_names]
    editor_asset_library = getattr(unreal, "EditorAssetLibrary", None)
    list_assets = getattr(editor_asset_library, "list_assets", None)
    if not callable(list_assets):
        raise RuntimeMeshExportError("Unreal EditorAssetLibrary.list_assets API is unavailable")
    paths = list_assets(asset_root, recursive=True, include_folder=False)
    if not paths:
        raise RuntimeMeshExportError(f"No StaticMesh assets found under {asset_root}")
    return sorted(str(path).split(".")[0] for path in paths)


def _static_mesh_source_from_asset(asset, asset_path, lod_level):
    custom_export = getattr(asset, "get_runtime_mesh_export", None)
    if callable(custom_export):
        payload = custom_export(lod_level)
        if not isinstance(payload, dict):
            raise RuntimeMeshExportError(f"StaticMesh custom runtime export returned non-object payload: {asset_path}")
        return payload

    return _geometry_script_mesh_source_from_asset(
        asset=asset,
        asset_path=asset_path,
        lod_level=lod_level,
        asset_kind="StaticMesh",
    )


def _skeletal_mesh_source_from_asset(asset, asset_path, lod_level):
    custom_export = getattr(asset, "get_runtime_mesh_export", None)
    if callable(custom_export):
        payload = custom_export(lod_level)
        if not isinstance(payload, dict):
            raise RuntimeMeshExportError(f"SkeletalMesh custom runtime export returned non-object payload: {asset_path}")
        return payload

    return _geometry_script_mesh_source_from_asset(
        asset=asset,
        asset_path=asset_path,
        lod_level=lod_level,
        asset_kind="SkeletalMesh",
    )


def _geometry_script_mesh_source_from_asset(asset, asset_path, lod_level, asset_kind):
    unreal = _unreal_module()
    metadata = _production_metadata_from_asset(unreal, asset, asset_path)
    part_name = metadata.get("partName") or _asset_name(asset, asset_path)
    if not isinstance(part_name, str) or not part_name.strip():
        raise RuntimeMeshExportError(f"{asset_kind} production metadata is missing partName: {asset_path}")
    part_name = part_name.strip()
    try:
        validate_production_source_asset_profile(metadata.get("sourceAssetProfile"))
        source_prim_path = validate_runtime_source_prim_path(metadata.get("sourcePrimPath"))
    except RuntimeMeshContractError as error:
        raise RuntimeMeshExportError(f"{asset_kind} {asset_path} has invalid production metadata: {error}") from error

    dynamic_mesh = _copy_unreal_asset_to_dynamic_mesh(unreal, asset, asset_path, lod_level, asset_kind)
    section_material_names = _section_material_names(unreal, asset, asset_path, lod_level, asset_kind)
    sections = _dynamic_mesh_sections(
        unreal=unreal,
        dynamic_mesh=dynamic_mesh,
        asset_path=asset_path,
        part_name=part_name,
        section_material_names=section_material_names,
    )
    return {
        "name": part_name,
        "sourceAssetProfile": metadata["sourceAssetProfile"],
        "sourcePrimPath": source_prim_path,
        "assetPath": asset_path,
        "lods": {
            str(lod_level): {
                "sections": sections,
            },
        },
    }


def _copy_unreal_asset_to_dynamic_mesh(unreal, asset, asset_path, lod_level, asset_kind):
    asset_utils = _required_unreal_class(unreal, "GeometryScript_AssetUtils")
    dynamic_mesh_class = _required_unreal_class(unreal, "DynamicMesh")
    options_class = _required_unreal_class(unreal, "GeometryScriptCopyMeshFromAssetOptions")
    dynamic_mesh = dynamic_mesh_class()
    options = options_class()
    requested_lod = _requested_lod(unreal, lod_level)
    if asset_kind == "StaticMesh":
        _require_static_mesh_lod(asset, asset_path, lod_level)
        copy_method = getattr(asset_utils, "copy_mesh_from_static_mesh_v2", None)
        if not callable(copy_method):
            raise RuntimeMeshExportError("Unreal GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2 API is unavailable")
        result = copy_method(asset, dynamic_mesh, options, requested_lod, True)
    elif asset_kind == "SkeletalMesh":
        _require_skeletal_mesh_lod(asset, asset_path, lod_level)
        copy_method = getattr(asset_utils, "copy_mesh_from_skeletal_mesh", None)
        if not callable(copy_method):
            raise RuntimeMeshExportError("Unreal GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh API is unavailable")
        result = copy_method(asset, dynamic_mesh, options, requested_lod)
    else:
        raise RuntimeMeshExportError(f"Unsupported Unreal mesh asset kind: {asset_kind}")
    copied_mesh, outcome = _unpack_outcome(result, f"{asset_kind} GeometryScript mesh copy")
    if "SUCCESS" not in str(outcome).upper():
        raise RuntimeMeshExportError(f"{asset_kind} GeometryScript mesh copy failed for {asset_path}: {outcome}")
    return copied_mesh


def _section_material_names(unreal, asset, asset_path, lod_level, asset_kind):
    asset_utils = _required_unreal_class(unreal, "GeometryScript_AssetUtils")
    requested_lod = _requested_lod(unreal, lod_level)
    if asset_kind == "StaticMesh":
        method = getattr(asset_utils, "get_section_material_list_from_static_mesh", None)
        label = "get_section_material_list_from_static_mesh"
    else:
        method = getattr(asset_utils, "get_lod_material_list_from_skeletal_mesh", None)
        label = "get_lod_material_list_from_skeletal_mesh"
    if not callable(method):
        raise RuntimeMeshExportError(f"Unreal GeometryScript_AssetUtils.{label} API is unavailable")
    result = method(asset, requested_lod)
    if not isinstance(result, tuple) or len(result) != 4:
        raise RuntimeMeshExportError(f"{asset_kind} {label} returned unexpected payload for {asset_path}")
    material_list, _material_indices, slot_names, outcome = result
    if "SUCCESS" not in str(outcome).upper():
        raise RuntimeMeshExportError(f"{asset_kind} material list extraction failed for {asset_path}: {outcome}")
    materials = list(material_list)
    slots = list(slot_names)
    if not materials and not slots:
        raise RuntimeMeshExportError(f"{asset_kind} has no LOD material sections for runtime export: {asset_path}")
    names = []
    count = max(len(materials), len(slots))
    for index in range(count):
        material = materials[index] if index < len(materials) else None
        slot_name = slots[index] if index < len(slots) else None
        names.append(_material_source_name(material, slot_name, asset_path, index))
    return names


def _dynamic_mesh_sections(unreal, dynamic_mesh, asset_path, part_name, section_material_names):
    mesh_queries = _required_unreal_class(unreal, "GeometryScript_MeshQueries")
    bone_weights = _required_unreal_class(unreal, "GeometryScript_BoneWeights")
    triangle_count = dynamic_mesh.get_triangle_count()
    vertex_count = dynamic_mesh.get_vertex_count()
    if triangle_count <= 0 or vertex_count <= 0:
        raise RuntimeMeshExportError(f"Unreal DynamicMesh is empty for runtime export: {asset_path}")

    has_bone_weights = _unpack_bool_result(
        bone_weights.mesh_has_bone_weights(dynamic_mesh),
        f"bone weight availability for {asset_path}",
    )
    if not has_bone_weights:
        raise RuntimeMeshExportError(f"Unreal DynamicMesh has no authored bone weights: {asset_path}")

    sections_by_material = {}
    for triangle_id in _triangle_ids(mesh_queries, dynamic_mesh, asset_path):
        material_index = _triangle_material_id(dynamic_mesh, triangle_id, asset_path)
        if material_index < 0 or material_index >= len(section_material_names):
            raise RuntimeMeshExportError(
                f"Unreal triangle {triangle_id} material id {material_index} has no section material in {asset_path}"
            )
        material_name = section_material_names[material_index]
        section = sections_by_material.setdefault(
            material_index,
            {
                "name": _stable_id(f"section_{material_index}_{material_name}"),
                "materialName": material_name,
                "vertices": [],
                "indices": [],
            },
        )
        vertices = _triangle_vertices(
            mesh_queries=mesh_queries,
            bone_weights=bone_weights,
            dynamic_mesh=dynamic_mesh,
            triangle_id=triangle_id,
            asset_path=asset_path,
        )
        vertex_offset = len(section["vertices"])
        section["vertices"].extend(vertices)
        section["indices"].extend((vertex_offset, vertex_offset + 1, vertex_offset + 2))

    if not sections_by_material:
        raise RuntimeMeshExportError(f"Unreal DynamicMesh produced no runtime sections: {asset_path}")
    return [sections_by_material[index] for index in sorted(sections_by_material)]


def _triangle_vertices(mesh_queries, bone_weights, dynamic_mesh, triangle_id, asset_path):
    index_vector, valid_indices = _expect_tuple(
        mesh_queries.get_triangle_indices(dynamic_mesh, triangle_id),
        2,
        f"triangle {triangle_id} indices for {asset_path}",
    )
    if not valid_indices:
        raise RuntimeMeshExportError(f"Unreal triangle id is invalid for runtime export: {asset_path} triangle {triangle_id}")
    vertex_ids = _int_vector3(index_vector, f"triangle {triangle_id} vertex ids for {asset_path}")

    uv1, uv2, uv3, valid_uvs = _expect_tuple(
        mesh_queries.get_triangle_u_vs(dynamic_mesh, 0, triangle_id),
        4,
        f"triangle {triangle_id} UVs for {asset_path}",
    )
    if not valid_uvs:
        raise RuntimeMeshExportError(f"Unreal triangle has no authored UV0 data: {asset_path} triangle {triangle_id}")

    _mesh, valid_normals, normals, tangents, bitangents = _expect_tuple(
        mesh_queries.get_triangle_normal_tangents(dynamic_mesh, triangle_id),
        5,
        f"triangle {triangle_id} normal/tangent data for {asset_path}",
    )
    if not valid_normals:
        raise RuntimeMeshExportError(
            f"Unreal triangle has no authored normal/tangent data: {asset_path} triangle {triangle_id}"
        )

    normal_vectors = _triangle_vector_payloads(normals, f"triangle {triangle_id} normals for {asset_path}")
    tangent_vectors = _triangle_vector_payloads(tangents, f"triangle {triangle_id} tangents for {asset_path}")
    bitangent_vectors = _triangle_vector_payloads(bitangents, f"triangle {triangle_id} bitangents for {asset_path}")
    uvs = [
        _vector2(uv1, f"triangle {triangle_id} uv0 for {asset_path}"),
        _vector2(uv2, f"triangle {triangle_id} uv1 for {asset_path}"),
        _vector2(uv3, f"triangle {triangle_id} uv2 for {asset_path}"),
    ]

    vertices = []
    for corner, vertex_id in enumerate(vertex_ids):
        position = _vector3(
            dynamic_mesh.get_vertex_position(vertex_id),
            f"vertex {vertex_id} position for {asset_path}",
        )
        bone_indices, weights = _bone_weights_for_vertex(bone_weights, dynamic_mesh, vertex_id, asset_path)
        tangent = tangent_vectors[corner]
        normal = normal_vectors[corner]
        bitangent = bitangent_vectors[corner]
        vertices.append({
            "position": position,
            "normal": normal,
            "tangent": tangent + [_tangent_sign(normal, tangent, bitangent)],
            "uv": uvs[corner],
            "boneIndices": bone_indices,
            "boneWeights": weights,
        })
    return vertices


def _bone_weights_for_vertex(bone_weights, dynamic_mesh, vertex_id, asset_path):
    _mesh, weight_entries, valid = _expect_tuple(
        bone_weights.get_vertex_bone_weights(dynamic_mesh, vertex_id),
        3,
        f"vertex {vertex_id} bone weights for {asset_path}",
    )
    if not valid:
        raise RuntimeMeshExportError(f"Unreal vertex has no authored bone weights: {asset_path} vertex {vertex_id}")
    influences = []
    for entry in list(weight_entries):
        bone_index = _int_property(entry, "bone_index", f"vertex {vertex_id} bone index for {asset_path}")
        weight = _float_property(entry, "weight", f"vertex {vertex_id} bone weight for {asset_path}")
        if weight < 0.0 or weight > 1.0:
            raise RuntimeMeshExportError(f"Unreal vertex bone weight is outside [0, 1]: {asset_path} vertex {vertex_id}")
        if weight > 0.0:
            influences.append((bone_index, weight))
    if not influences:
        raise RuntimeMeshExportError(f"Unreal vertex has no positive bone weights: {asset_path} vertex {vertex_id}")
    if len(influences) > 4:
        raise RuntimeMeshExportError(
            f"Unreal vertex has more than four positive bone influences: {asset_path} vertex {vertex_id}"
        )
    influences.sort(key=lambda item: (-item[1], item[0]))
    bone_indices = [bone_index for bone_index, _weight in influences]
    weights = [weight for _bone_index, weight in influences]
    while len(bone_indices) < 4:
        bone_indices.append(0)
        weights.append(0.0)
    return bone_indices, weights


def _triangle_ids(mesh_queries, dynamic_mesh, asset_path):
    _mesh, index_list, has_gaps = _expect_tuple(
        mesh_queries.get_all_triangle_i_ds(dynamic_mesh),
        3,
        f"triangle id list for {asset_path}",
    )
    if has_gaps:
        raise RuntimeMeshExportError(f"Unreal DynamicMesh triangle IDs must be compact for runtime export: {asset_path}")
    length = index_list.get_index_list_length()
    return [index_list.get_index_list_item(index) for index in range(length)]


def _triangle_material_id(dynamic_mesh, triangle_id, asset_path):
    get_triangle_material_id = getattr(dynamic_mesh, "get_triangle_material_id", None)
    if not callable(get_triangle_material_id):
        raise RuntimeMeshExportError("Unreal DynamicMesh.get_triangle_material_id API is unavailable")
    material_id = get_triangle_material_id(triangle_id)
    if not isinstance(material_id, int) or isinstance(material_id, bool):
        raise RuntimeMeshExportError(f"Unreal triangle material id is invalid in {asset_path}: {material_id}")
    return material_id


def _production_metadata_from_asset(unreal, asset, asset_path):
    metadata = _asset_runtime_metadata(asset)
    source_asset_profile = _metadata_value(unreal, asset, metadata, SOURCE_ASSET_PROFILE_METADATA_KEYS)
    source_prim_path = _metadata_value(unreal, asset, metadata, SOURCE_PRIM_PATH_METADATA_KEYS)
    part_name = _metadata_value(unreal, asset, metadata, PART_NAME_METADATA_KEYS)
    if not source_asset_profile:
        raise RuntimeMeshExportError(f"Unreal runtime mesh asset missing sourceAssetProfile metadata: {asset_path}")
    if not source_prim_path:
        raise RuntimeMeshExportError(f"Unreal runtime mesh asset missing sourcePrimPath metadata: {asset_path}")
    result = {
        "sourceAssetProfile": str(source_asset_profile).strip(),
        "sourcePrimPath": str(source_prim_path).strip(),
    }
    if part_name:
        result["partName"] = str(part_name).strip()
    return result


def _asset_runtime_metadata(asset):
    metadata_provider = getattr(asset, "get_runtime_mesh_metadata", None)
    if not callable(metadata_provider):
        return {}
    metadata = metadata_provider()
    if not isinstance(metadata, dict):
        raise RuntimeMeshExportError("Unreal runtime mesh metadata provider must return an object")
    return metadata


def _metadata_value(unreal, asset, metadata, keys):
    for key in keys:
        value = metadata.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    editor_asset_library = getattr(unreal, "EditorAssetLibrary", None)
    get_metadata_tag_value = getattr(editor_asset_library, "get_metadata_tag_value", None)
    if callable(get_metadata_tag_value):
        for key in keys:
            try:
                value = get_metadata_tag_value(asset, key)
            except Exception:
                continue
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _asset_name(asset, asset_path):
    get_name = getattr(asset, "get_name", None)
    if callable(get_name):
        return str(get_name()).strip()
    return str(asset_path).rstrip("/").split("/")[-1].split(".")[0]


def _requested_lod(unreal, lod_level):
    read_lod_class = _required_unreal_class(unreal, "GeometryScriptMeshReadLOD")
    requested_lod = read_lod_class()
    for field in ("lod_index", "lodIndex"):
        try:
            requested_lod.set_editor_property(field, int(lod_level))
            return requested_lod
        except Exception:
            pass
    raise RuntimeMeshExportError("Unreal GeometryScriptMeshReadLOD.lod_index property is unavailable")


def _require_static_mesh_lod(asset, asset_path, lod_level):
    get_num_lods = getattr(asset, "get_num_lods", None)
    if not callable(get_num_lods):
        raise RuntimeMeshExportError(f"StaticMesh.get_num_lods API is unavailable for {asset_path}")
    lod_count = get_num_lods()
    if not isinstance(lod_count, int) or lod_level >= lod_count:
        raise RuntimeMeshExportError(f"StaticMesh missing requested LOD {lod_level}: {asset_path}")


def _require_skeletal_mesh_lod(asset, asset_path, lod_level):
    for method_name in ("get_lod_num", "get_num_lods"):
        method = getattr(asset, method_name, None)
        if callable(method):
            lod_count = method()
            if isinstance(lod_count, int) and lod_level < lod_count:
                return
            raise RuntimeMeshExportError(f"SkeletalMesh missing requested LOD {lod_level}: {asset_path}")
    raise RuntimeMeshExportError(f"SkeletalMesh LOD count API is unavailable for {asset_path}")


def _required_unreal_class(unreal, name):
    value = getattr(unreal, name, None)
    if value is None:
        raise RuntimeMeshExportError(f"Unreal {name} API is unavailable")
    return value


def _unpack_outcome(result, label):
    if not isinstance(result, tuple) or len(result) != 2:
        raise RuntimeMeshExportError(f"Unreal {label} returned unexpected payload")
    return result


def _unpack_bool_result(result, label):
    if not isinstance(result, tuple) or len(result) != 2:
        raise RuntimeMeshExportError(f"Unreal {label} returned unexpected payload")
    _mesh, value = result
    if not isinstance(value, bool):
        raise RuntimeMeshExportError(f"Unreal {label} did not return a boolean")
    return value


def _expect_tuple(result, width, label):
    if not isinstance(result, tuple) or len(result) != width:
        raise RuntimeMeshExportError(f"Unreal {label} returned unexpected payload")
    return result


def _material_source_name(material, slot_name, asset_path, section_index):
    slot = str(slot_name or "").strip()
    if slot and slot.lower() != "none":
        return slot
    if material is not None:
        get_name = getattr(material, "get_name", None)
        if callable(get_name):
            name = str(get_name()).strip()
            if name:
                return name
        get_path_name = getattr(material, "get_path_name", None)
        if callable(get_path_name):
            name = str(get_path_name()).rstrip("/").split("/")[-1].split(".")[0].strip()
            if name:
                return name
    raise RuntimeMeshExportError(f"Unreal material section {section_index} has no source material name: {asset_path}")


def _triangle_vector_payloads(value, label):
    return [
        _vector3(_editor_property(value, f"vector{index}", label), f"{label} vector{index}")
        for index in range(3)
    ]


def _vector3(value, label):
    try:
        result = [float(value.x), float(value.y), float(value.z)]
    except AttributeError as error:
        raise RuntimeMeshExportError(f"Unreal {label} is not a Vector") from error
    if not all(math.isfinite(component) for component in result):
        raise RuntimeMeshExportError(f"Unreal {label} has non-finite components")
    return result


def _vector2(value, label):
    try:
        result = [float(value.x), float(value.y)]
    except AttributeError as error:
        raise RuntimeMeshExportError(f"Unreal {label} is not a Vector2D") from error
    if not all(math.isfinite(component) for component in result):
        raise RuntimeMeshExportError(f"Unreal {label} has non-finite components")
    return result


def _int_vector3(value, label):
    try:
        raw = (value.x, value.y, value.z)
    except AttributeError as error:
        raise RuntimeMeshExportError(f"Unreal {label} is not an IntVector") from error
    result = []
    for component in raw:
        number = int(component)
        if number < 0:
            raise RuntimeMeshExportError(f"Unreal {label} has a negative vertex id")
        result.append(number)
    return result


def _editor_property(value, property_name, label):
    get_editor_property = getattr(value, "get_editor_property", None)
    if not callable(get_editor_property):
        raise RuntimeMeshExportError(f"Unreal {label} has no editor property API")
    try:
        return get_editor_property(property_name)
    except Exception as error:
        raise RuntimeMeshExportError(f"Unreal {label} missing property {property_name}") from error


def _int_property(value, property_name, label):
    raw = _editor_property(value, property_name, label)
    if not isinstance(raw, int) or isinstance(raw, bool) or raw < 0:
        raise RuntimeMeshExportError(f"Unreal {label} is not a non-negative integer")
    return raw


def _float_property(value, property_name, label):
    raw = _editor_property(value, property_name, label)
    if not isinstance(raw, (int, float)) or isinstance(raw, bool):
        raise RuntimeMeshExportError(f"Unreal {label} is not numeric")
    number = float(raw)
    if not math.isfinite(number):
        raise RuntimeMeshExportError(f"Unreal {label} is not finite")
    return number


def _tangent_sign(normal, tangent, bitangent):
    cross = (
        normal[1] * tangent[2] - normal[2] * tangent[1],
        normal[2] * tangent[0] - normal[0] * tangent[2],
        normal[0] * tangent[1] - normal[1] * tangent[0],
    )
    dot = cross[0] * bitangent[0] + cross[1] * bitangent[1] + cross[2] * bitangent[2]
    return 1.0 if dot >= 0.0 else -1.0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Export UE Li Qingran meshes to DFC3D-MESH-V2 JSON.")
    parser.add_argument("--source-json", default=None)
    parser.add_argument("--manifest", default=None)
    parser.add_argument("--asset-kind", choices=("static", "skeletal"), default="static")
    parser.add_argument("--asset-root", default=DEFAULT_ASSET_ROOT)
    parser.add_argument("--mesh", action="append", dest="mesh_names")
    parser.add_argument("--lod-level", type=int, required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)

    material_ids = allowed_material_ids_from_manifest(args.manifest)
    if args.source_json:
        mesh_sources = mesh_sources_from_json(args.source_json)
    elif args.asset_kind == "skeletal":
        asset_root = args.asset_root
        if asset_root == DEFAULT_ASSET_ROOT:
            asset_root = DEFAULT_SKELETAL_ASSET_ROOT
        mesh_sources = collect_skeletal_mesh_sources_from_unreal(
            asset_root=asset_root,
            mesh_names=args.mesh_names,
            lod_level=args.lod_level,
        )
    else:
        mesh_sources = collect_static_mesh_sources_from_unreal(
            asset_root=args.asset_root,
            mesh_names=args.mesh_names,
            lod_level=args.lod_level,
        )
    export_runtime_mesh_payload(
        mesh_sources=mesh_sources,
        lod_level=args.lod_level,
        output=args.output,
        allowed_material_ids=material_ids,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
