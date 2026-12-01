"""BuildProductionDCCAuditFromUnreal.py builds an audit from real Li Qingran Unreal assets."""

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    import unreal
except ModuleNotFoundError:
    unreal = None

from ValidateProductionDCCAssets import (
    AUDIT_PRODUCER,
    PRODUCTION_SOURCE_ASSET_PROFILE,
    PRODUCTION_UE_ASSET_ROOTS,
    ProductionDCCValidationError,
)


class ProductionUnrealAuditError(RuntimeError):
    pass


METADATA_SOURCE_PROFILE_KEYS = ("LiQingran.sourceAssetProfile", "sourceAssetProfile")
METADATA_MATERIAL_IDS_KEYS = ("LiQingran.materialIds", "materialIds")
METADATA_MATERIAL_ID_KEYS = ("LiQingran.materialId", "materialId")
METADATA_REFERENCE_FILE_IDS_KEYS = ("LiQingran.referenceFileIds", "referenceFileIds")
METADATA_OUTFIT_IDS_KEYS = ("LiQingran.outfitIds", "outfitIds")
METADATA_BLEND_SHAPE_COUNT_KEYS = ("LiQingran.blendShapeCount", "blendShapeCount")
METADATA_BLEND_SHAPE_NAMES_KEYS = ("LiQingran.blendShapeNames", "blendShapeNames")
METADATA_SKIN_WEIGHT_MAX_INFLUENCES_KEYS = ("LiQingran.skinWeightMaxInfluences", "skinWeightMaxInfluences")
METADATA_SKIN_WEIGHTS_NORMALIZED_KEYS = ("LiQingran.skinWeightsNormalized", "skinWeightsNormalized")
METADATA_MESH_LOD_REPORTS_KEYS = ("LiQingran.meshLODReports", "meshLODReports")
METADATA_SOURCE_PRIM_PATH_KEYS = ("LiQingran.sourcePrimPath", "sourcePrimPath")
METADATA_SOURCE_FILE_ID_KEYS = ("LiQingran.sourceFileId", "sourceFileId")
METADATA_SOURCE_SHA256_KEYS = ("LiQingran.sourceSha256", "sourceSha256")
METADATA_BOUND_SKELETAL_MESH_PATH_KEYS = ("LiQingran.boundSkeletalMeshPath", "boundSkeletalMeshPath")
METADATA_PROFILE_ID_KEYS = ("LiQingran.profileId", "profileId")
FORBIDDEN_PATH_TOKENS = ("authoring", "proxy", "preview", "usdassets", "procedural")
SOURCE_PACKAGE_REPORT_PRODUCER = "ValidateProductionSourcePackage.py"
ARKIT_52_BLEND_SHAPES = frozenset({
    "browDown_L",
    "browDown_R",
    "browInnerUp",
    "browOuterUp_L",
    "browOuterUp_R",
    "cheekPuff",
    "cheekSquint_L",
    "cheekSquint_R",
    "eyeBlink_L",
    "eyeBlink_R",
    "eyeLookDown_L",
    "eyeLookDown_R",
    "eyeLookIn_L",
    "eyeLookIn_R",
    "eyeLookOut_L",
    "eyeLookOut_R",
    "eyeLookUp_L",
    "eyeLookUp_R",
    "eyeSquint_L",
    "eyeSquint_R",
    "eyeWide_L",
    "eyeWide_R",
    "jawForward",
    "jawLeft",
    "jawOpen",
    "jawRight",
    "mouthClose",
    "mouthDimple_L",
    "mouthDimple_R",
    "mouthFrown_L",
    "mouthFrown_R",
    "mouthFunnel",
    "mouthLeft",
    "mouthLowerDown_L",
    "mouthLowerDown_R",
    "mouthPress_L",
    "mouthPress_R",
    "mouthPucker",
    "mouthRight",
    "mouthRollLower",
    "mouthRollUpper",
    "mouthShrugLower",
    "mouthShrugUpper",
    "mouthSmile_L",
    "mouthSmile_R",
    "mouthStretch_L",
    "mouthStretch_R",
    "mouthUpperUp_L",
    "mouthUpperUp_R",
    "noseSneer_L",
    "noseSneer_R",
    "tongueOut",
})


def build_audit_from_unreal(
    manifest_path,
    asset_root,
    skeletal_mesh_path,
    metahuman_identity_path,
    dna_path,
    control_rig_path,
    ik_rig_path,
    physics_asset_path,
    groom_profiles,
    cloth_profiles,
    source_package_report_path,
):
    _require_unreal()
    manifest = _load_json(manifest_path, "manifest")
    if manifest.get("assetReadiness") != "runtimePackage":
        raise ProductionUnrealAuditError(
            f"production audit requires runtimePackage manifest: {manifest.get('assetReadiness')}"
        )
    source_package_report = _load_source_package_report(source_package_report_path, manifest)
    asset_root = _validate_production_ue_path(asset_root, "asset root")
    production_source = _production_source(manifest)

    core_asset_paths = {
        "skeletalMeshPath": skeletal_mesh_path,
        "metahumanIdentityPath": metahuman_identity_path,
        "dnaPath": dna_path,
        "controlRigPath": control_rig_path,
        "ikRigPath": ik_rig_path,
        "physicsAssetPath": physics_asset_path,
    }
    core_assets = {
        key: _load_required_production_asset(_validate_production_ue_path(path, key), key)
        for key, path in core_asset_paths.items()
    }
    for key, asset in core_assets.items():
        _require_source_profile(asset, key)
        _require_runtime_source_prim_path(asset, key)
    for key in ("metahumanIdentityPath", "dnaPath", "controlRigPath", "ikRigPath", "physicsAssetPath"):
        _require_bound_skeletal_mesh(core_assets[key], key, core_asset_paths["skeletalMeshPath"])
    source_asset_bindings = [
        _require_source_file_binding(
            core_assets["skeletalMeshPath"],
            "skeletalMesh",
            core_asset_paths["skeletalMeshPath"],
            _source_report_file_id(source_package_report, "sourceStageFileId"),
            source_package_report,
            {"mesh"},
        ),
        _require_source_file_binding(
            core_assets["metahumanIdentityPath"],
            "metahumanIdentity",
            core_asset_paths["metahumanIdentityPath"],
            production_source.get("metahumanIdentityFileId"),
            source_package_report,
            {"metahumanIdentity"},
        ),
        _require_source_file_binding(
            core_assets["dnaPath"],
            "dna",
            core_asset_paths["dnaPath"],
            production_source.get("dnaFileId"),
            source_package_report,
            {"dna"},
        ),
        _require_source_file_binding(
            core_assets["controlRigPath"],
            "controlRig",
            core_asset_paths["controlRigPath"],
            _source_report_file_id(source_package_report, "sourceStageFileId"),
            source_package_report,
            {"mesh"},
        ),
        _require_source_file_binding(
            core_assets["ikRigPath"],
            "ikRig",
            core_asset_paths["ikRigPath"],
            _source_report_file_id(source_package_report, "sourceStageFileId"),
            source_package_report,
            {"mesh"},
        ),
        _require_source_file_binding(
            core_assets["physicsAssetPath"],
            "physicsAsset",
            core_asset_paths["physicsAssetPath"],
            _source_report_file_id(source_package_report, "sourceStageFileId"),
            source_package_report,
            {"mesh"},
        ),
    ]

    material_ids = _material_ids_from_skeletal_mesh(core_assets["skeletalMeshPath"])
    manifest_material_ids = _material_ids_from_manifest(manifest)
    _require_set_coverage(material_ids, manifest_material_ids, "material")

    groom_profile_paths = _parse_profile_bindings(groom_profiles, "groom")
    cloth_profile_paths = _parse_profile_bindings(cloth_profiles, "cloth")
    _require_profile_coverage(groom_profile_paths, _production_source(manifest), "requiredGroomProfileIds", "groom")
    _require_profile_coverage(cloth_profile_paths, _production_source(manifest), "requiredClothProfileIds", "cloth")
    for profile_id, path in groom_profile_paths.items():
        asset = _load_required_production_asset(_validate_production_ue_path(path, profile_id), profile_id)
        _require_source_profile(asset, profile_id)
        _require_runtime_source_prim_path(asset, profile_id)
        _require_bound_skeletal_mesh(asset, profile_id, core_asset_paths["skeletalMeshPath"])
        _require_profile_id(asset, profile_id)
        source_asset_bindings.append(
            _require_source_file_binding(asset, f"groomProfile:{profile_id}", path, None, source_package_report, {"groom"})
        )
    for profile_id, path in cloth_profile_paths.items():
        asset = _load_required_production_asset(_validate_production_ue_path(path, profile_id), profile_id)
        _require_source_profile(asset, profile_id)
        _require_runtime_source_prim_path(asset, profile_id)
        _require_bound_skeletal_mesh(asset, profile_id, core_asset_paths["skeletalMeshPath"])
        _require_profile_id(asset, profile_id)
        source_asset_bindings.append(
            _require_source_file_binding(asset, f"clothProfile:{profile_id}", path, None, source_package_report, {"cloth"})
        )

    reference_file_ids = set(_metadata_string_list(core_assets["skeletalMeshPath"], METADATA_REFERENCE_FILE_IDS_KEYS))
    _require_set_coverage(reference_file_ids, _reference_file_ids_from_manifest(manifest), "reference file")

    outfit_ids = set(_metadata_string_list(core_assets["skeletalMeshPath"], METADATA_OUTFIT_IDS_KEYS))
    required_outfits = _outfit_ids_from_manifest(manifest) | set(_production_source(manifest).get("requiredOutfitIds", []))
    _require_set_coverage(outfit_ids, required_outfits, "outfit")

    blend_shape_names = _blend_shape_names(core_assets["skeletalMeshPath"])
    missing_blend_shape_names = sorted(ARKIT_52_BLEND_SHAPES - set(blend_shape_names))
    if missing_blend_shape_names:
        raise ProductionUnrealAuditError(
            f"missing canonical ARKit blend shapes: {', '.join(missing_blend_shape_names)}"
        )
    blend_shape_count = len(blend_shape_names)
    minimum_blend_shape_count = max(52, int(_production_source(manifest).get("minimumBlendShapeCount", 52)))
    if blend_shape_count < minimum_blend_shape_count:
        raise ProductionUnrealAuditError(
            f"blendShapeCount is below floor: {blend_shape_count} < {minimum_blend_shape_count}"
        )

    skin_weight_max_influences = _required_int_metadata(
        core_assets["skeletalMeshPath"],
        METADATA_SKIN_WEIGHT_MAX_INFLUENCES_KEYS,
        "skinWeightMaxInfluences",
    )
    if skin_weight_max_influences > 4:
        raise ProductionUnrealAuditError(f"skinWeightMaxInfluences must be <= 4: {skin_weight_max_influences}")
    if _metadata_first_string(core_assets["skeletalMeshPath"], METADATA_SKIN_WEIGHTS_NORMALIZED_KEYS) != "true":
        raise ProductionUnrealAuditError("skinWeightsNormalized metadata must be true")

    mesh_lod_reports = _mesh_lod_reports(core_assets["skeletalMeshPath"], manifest)
    return {
        "schemaVersion": 1,
        "producer": AUDIT_PRODUCER,
        "unrealVersion": _unreal_version(),
        "result": "passed",
        "failedChecks": [],
        "sourceAssetProfile": PRODUCTION_SOURCE_ASSET_PROFILE,
        "ueAssetRoot": asset_root,
        "sourcePackageReportProducer": source_package_report["producer"],
        "sourcePackageReportSha256": source_package_report["reportSha256"],
        "sourcePackageFiles": _source_package_files(source_package_report),
        "sourceAssetBindings": sorted(source_asset_bindings, key=lambda binding: (binding["assetRole"], binding["assetPath"])),
        "skeletalMeshPath": core_asset_paths["skeletalMeshPath"],
        "metahumanIdentityPath": core_asset_paths["metahumanIdentityPath"],
        "dnaPath": core_asset_paths["dnaPath"],
        "controlRigPath": core_asset_paths["controlRigPath"],
        "ikRigPath": core_asset_paths["ikRigPath"],
        "physicsAssetPath": core_asset_paths["physicsAssetPath"],
        "boundGroomProfileIds": sorted(groom_profile_paths),
        "boundClothProfileIds": sorted(cloth_profile_paths),
        "groomProfileBindings": _profile_binding_reports(groom_profile_paths),
        "clothProfileBindings": _profile_binding_reports(cloth_profile_paths),
        "materialIds": sorted(material_ids),
        "referenceFileIds": sorted(reference_file_ids),
        "blendShapeCount": blend_shape_count,
        "skinWeightMaxInfluences": skin_weight_max_influences,
        "outfitIds": sorted(outfit_ids),
        "meshLODReports": mesh_lod_reports,
    }


def _require_unreal():
    if unreal is None:
        raise ProductionUnrealAuditError("Unreal Python API is required to build a production DCC audit")


def _load_json(path, label):
    path = Path(path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ProductionUnrealAuditError(f"{label} is not valid JSON: {path}") from error
    if not isinstance(payload, dict):
        raise ProductionUnrealAuditError(f"{label} must be a JSON object: {path}")
    return payload


def _load_source_package_report(path, manifest):
    report_path = Path(path)
    try:
        report_bytes = report_path.read_bytes()
        report = json.loads(report_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProductionUnrealAuditError(f"source package report is not valid JSON: {report_path}") from error
    if not isinstance(report, dict):
        raise ProductionUnrealAuditError(f"source package report must be a JSON object: {report_path}")
    if report.get("producer") != SOURCE_PACKAGE_REPORT_PRODUCER:
        raise ProductionUnrealAuditError(
            f"source package report producer must be {SOURCE_PACKAGE_REPORT_PRODUCER}: {report.get('producer')}"
        )
    if report.get("result") != "passed":
        raise ProductionUnrealAuditError(f"source package report result is not passed: {report.get('result')}")
    if report.get("sourceAssetProfile") != PRODUCTION_SOURCE_ASSET_PROFILE:
        raise ProductionUnrealAuditError(
            f"source package report sourceAssetProfile must be {PRODUCTION_SOURCE_ASSET_PROFILE}: "
            f"{report.get('sourceAssetProfile')}"
        )
    production_source = _production_source(manifest)
    _require_report_field_match(report, "sourceStageFileId", manifest.get("authoring", {}).get("sourceStageFileId"))
    _require_report_field_match(report, "metahumanIdentityFileId", production_source.get("metahumanIdentityFileId"))
    _require_report_field_match(report, "dnaFileId", production_source.get("dnaFileId"))
    report_dcc_scene_file_ids = set(_require_report_string_list(report, "dccSceneFileIds"))
    manifest_dcc_scene_file_ids = set(production_source.get("dccSceneFileIds") or [])
    missing_dcc_scene_file_ids = sorted(manifest_dcc_scene_file_ids - report_dcc_scene_file_ids)
    if missing_dcc_scene_file_ids:
        raise ProductionUnrealAuditError(
            f"source package report is missing DCC scene files: {', '.join(missing_dcc_scene_file_ids)}"
        )
    source_files = report.get("sourceFiles")
    if not isinstance(source_files, list) or not source_files:
        raise ProductionUnrealAuditError("source package report requires sourceFiles")
    source_files_by_id = {}
    for entry in source_files:
        if not isinstance(entry, dict):
            raise ProductionUnrealAuditError("source package report sourceFiles entries must be objects")
        file_id = entry.get("fileId")
        sha256 = str(entry.get("sha256") or "").lower()
        kind = entry.get("kind")
        if not isinstance(file_id, str) or not file_id:
            raise ProductionUnrealAuditError("source package report sourceFiles fileId is invalid")
        if file_id in source_files_by_id:
            raise ProductionUnrealAuditError(f"source package report duplicates source file: {file_id}")
        if not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise ProductionUnrealAuditError(f"source package report source file sha256 is invalid: {file_id}")
        if not isinstance(kind, str) or not kind:
            raise ProductionUnrealAuditError(f"source package report source file kind is invalid: {file_id}")
        source_files_by_id[file_id] = {**entry, "sha256": sha256}
    report["sourceFilesById"] = source_files_by_id
    report["reportSha256"] = _sha256_bytes(report_bytes)
    return report


def _require_report_field_match(report, field, expected):
    actual = report.get(field)
    if actual != expected:
        raise ProductionUnrealAuditError(f"source package report {field} mismatch: {actual} != {expected}")


def _require_report_string_list(report, field):
    value = report.get(field)
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and item for item in value):
        raise ProductionUnrealAuditError(f"source package report {field} must be a non-empty string list")
    return value


def _source_report_file_id(source_package_report, field):
    file_id = source_package_report.get(field)
    if not isinstance(file_id, str) or not file_id:
        raise ProductionUnrealAuditError(f"source package report {field} is invalid")
    return file_id


def _source_package_files(source_package_report):
    return [
        {
            "fileId": file_id,
            "kind": entry["kind"],
            "sha256": entry["sha256"],
        }
        for file_id, entry in sorted(source_package_report["sourceFilesById"].items())
    ]


def _require_source_file_binding(asset, asset_role, asset_path, expected_file_id, source_package_report, allowed_kinds):
    source_file_id = _metadata_first_string(asset, METADATA_SOURCE_FILE_ID_KEYS)
    if not source_file_id:
        raise ProductionUnrealAuditError(f"{asset_role} sourceFileId metadata is required")
    if expected_file_id is not None and source_file_id != expected_file_id:
        raise ProductionUnrealAuditError(f"{asset_role} sourceFileId mismatch: {source_file_id} != {expected_file_id}")
    source_file = source_package_report["sourceFilesById"].get(source_file_id)
    if source_file is None:
        raise ProductionUnrealAuditError(f"{asset_role} sourceFileId is not in source package report: {source_file_id}")
    source_kind = source_file["kind"]
    if source_kind not in allowed_kinds:
        raise ProductionUnrealAuditError(
            f"{asset_role} sourceFileId kind mismatch: {source_kind} not in {', '.join(sorted(allowed_kinds))}"
        )
    source_sha256 = _metadata_first_string(asset, METADATA_SOURCE_SHA256_KEYS).lower()
    if source_sha256 != source_file["sha256"]:
        raise ProductionUnrealAuditError(
            f"{asset_role} sourceSha256 mismatch: {source_sha256} != {source_file['sha256']}"
        )
    return {
        "assetRole": asset_role,
        "assetPath": asset_path,
        "sourceFileId": source_file_id,
        "sourceSha256": source_sha256,
    }


def _sha256_bytes(data):
    import hashlib

    return hashlib.sha256(data).hexdigest()


def _validate_production_ue_path(path, label):
    value = str(path or "").strip()
    if not any(value == root or value.startswith(f"{root}/") for root in PRODUCTION_UE_ASSET_ROOTS):
        raise ProductionUnrealAuditError(
            f"{label} must be under one of {', '.join(PRODUCTION_UE_ASSET_ROOTS)}: {value}"
        )
    lowered = re.sub(r"[^a-z0-9]", "", value.lower())
    for token in FORBIDDEN_PATH_TOKENS:
        if token in lowered:
            raise ProductionUnrealAuditError(f"{label} must not reference {token} provenance: {value}")
    return value


def _load_required_production_asset(path, label):
    editor_asset_library = getattr(unreal, "EditorAssetLibrary", None)
    if editor_asset_library is None:
        raise ProductionUnrealAuditError("Unreal EditorAssetLibrary is required")
    if not editor_asset_library.does_asset_exist(path):
        raise ProductionUnrealAuditError(f"missing production {label}: {path}")
    asset = editor_asset_library.load_asset(path)
    if asset is None:
        raise ProductionUnrealAuditError(f"failed to load production {label}: {path}")
    return asset


def _require_source_profile(asset, label):
    profile = _metadata_first_string(asset, METADATA_SOURCE_PROFILE_KEYS)
    if profile != PRODUCTION_SOURCE_ASSET_PROFILE:
        raise ProductionUnrealAuditError(
            f"{label} sourceAssetProfile must be {PRODUCTION_SOURCE_ASSET_PROFILE}: {profile}"
        )


def _require_runtime_source_prim_path(asset, label):
    source_prim_path = _metadata_first_string(asset, METADATA_SOURCE_PRIM_PATH_KEYS)
    if not source_prim_path.startswith("/LiQingran/Runtime/"):
        raise ProductionUnrealAuditError(
            f"{label} sourcePrimPath must be under /LiQingran/Runtime: {source_prim_path}"
        )
    lowered = re.sub(r"[^a-z0-9]", "", source_prim_path.lower())
    for token in FORBIDDEN_PATH_TOKENS:
        if token in lowered:
            raise ProductionUnrealAuditError(f"{label} sourcePrimPath must not reference {token}: {source_prim_path}")


def _require_bound_skeletal_mesh(asset, label, skeletal_mesh_path):
    bound_path = _metadata_first_string(asset, METADATA_BOUND_SKELETAL_MESH_PATH_KEYS)
    if bound_path != skeletal_mesh_path:
        raise ProductionUnrealAuditError(
            f"{label} boundSkeletalMeshPath mismatch: {bound_path} != {skeletal_mesh_path}"
        )


def _require_profile_id(asset, profile_id):
    actual_profile_id = _metadata_first_string(asset, METADATA_PROFILE_ID_KEYS)
    if actual_profile_id != profile_id:
        raise ProductionUnrealAuditError(f"profileId mismatch: {actual_profile_id} != {profile_id}")


def _material_ids_from_skeletal_mesh(skeletal_mesh):
    material_ids = set(_metadata_string_list(skeletal_mesh, METADATA_MATERIAL_IDS_KEYS))
    material_slots = _editor_property(skeletal_mesh, "materials", default=[])
    for slot in material_slots or []:
        slot_material = _slot_material(slot)
        if slot_material is not None:
            material_id = _metadata_first_string(slot_material, METADATA_MATERIAL_ID_KEYS)
            if material_id:
                material_ids.add(material_id)
        slot_name = _slot_name(slot)
        if slot_name.startswith("liqingran_"):
            material_ids.add(slot_name.removeprefix("liqingran_"))
    if not material_ids:
        raise ProductionUnrealAuditError("skeletal mesh has no Li Qingran materialId metadata")
    return material_ids


def _slot_material(slot):
    value = getattr(slot, "material_interface", None)
    if value is not None:
        return value
    return _editor_property(slot, "material_interface", default=None)


def _slot_name(slot):
    value = getattr(slot, "material_slot_name", "")
    if value:
        return str(value)
    return str(_editor_property(slot, "material_slot_name", default=""))


def _blend_shape_names(skeletal_mesh):
    morph_targets = _editor_property(skeletal_mesh, "morph_targets", default=None)
    if isinstance(morph_targets, (list, tuple)):
        names = [_morph_target_name(target) for target in morph_targets]
        if all(names):
            return names
    for method_name in ("get_all_morph_target_names", "get_morph_target_names"):
        method = getattr(skeletal_mesh, method_name, None)
        if callable(method):
            targets = method()
            if isinstance(targets, (list, tuple)):
                names = [_morph_target_name(target) for target in targets]
                if all(names):
                    return names
    names = _metadata_string_list(skeletal_mesh, METADATA_BLEND_SHAPE_NAMES_KEYS)
    if names:
        return names
    blend_shape_count = _required_int_metadata(skeletal_mesh, METADATA_BLEND_SHAPE_COUNT_KEYS, "blendShapeCount")
    raise ProductionUnrealAuditError(
        f"blendShapeNames metadata is required for ARKit 52 validation; count-only value was {blend_shape_count}"
    )


def _morph_target_name(target):
    if isinstance(target, str):
        return target
    for attribute in ("name", "morph_name"):
        value = getattr(target, attribute, None)
        if isinstance(value, str) and value:
            return value
    get_name = getattr(target, "get_name", None)
    if callable(get_name):
        value = get_name()
        if isinstance(value, str) and value:
            return value
    return ""


def _mesh_lod_reports(skeletal_mesh, manifest):
    reports = _metadata_json_list(skeletal_mesh, METADATA_MESH_LOD_REPORTS_KEYS, "meshLODReports")
    report_by_lod_id = {}
    for report in reports:
        if not isinstance(report, dict):
            raise ProductionUnrealAuditError("meshLODReports entries must be objects")
        lod_id = str(report.get("lodId") or "")
        if not lod_id:
            raise ProductionUnrealAuditError("meshLODReports entry is missing lodId")
        if lod_id in report_by_lod_id:
            raise ProductionUnrealAuditError(f"duplicate meshLODReports entry: {lod_id}")
        report_by_lod_id[lod_id] = report

    material_ids_by_lod = _outfit_material_ids_by_lod(manifest)
    canonical_reports = []
    for manifest_lod in manifest.get("meshLODs", []):
        lod_id = str(manifest_lod.get("id") or "")
        report = report_by_lod_id.get(lod_id)
        if report is None:
            raise ProductionUnrealAuditError(f"missing meshLODReports entry: {lod_id}")
        canonical = {
            "lodId": lod_id,
            "runtimeMeshPayloadFileId": _require_report_match(report, "runtimeMeshPayloadFileId", manifest_lod.get("runtimeMeshPayloadFileId"), lod_id),
            "lodLevel": _require_report_match(report, "lodLevel", manifest_lod.get("lodLevel"), lod_id),
            "vertexCount": _require_report_match(report, "vertexCount", manifest_lod.get("vertexCount"), lod_id),
            "triangleCount": _require_report_match(report, "triangleCount", manifest_lod.get("triangleCount"), lod_id),
            "submeshCount": _require_positive_int(report.get("submeshCount"), f"{lod_id}.submeshCount"),
            "materialIds": sorted(set(_require_string_list_value(report.get("materialIds"), f"{lod_id}.materialIds"))),
        }
        missing_materials = sorted(material_ids_by_lod.get(lod_id, set()) - set(canonical["materialIds"]))
        if missing_materials:
            raise ProductionUnrealAuditError(f"mesh LOD {lod_id} is missing material coverage: {', '.join(missing_materials)}")
        canonical_reports.append(canonical)
    return canonical_reports


def _require_report_match(report, key, expected, lod_id):
    actual = report.get(key)
    if actual != expected:
        raise ProductionUnrealAuditError(f"mesh LOD {lod_id} {key} mismatch: {actual} != {expected}")
    return actual


def _require_positive_int(value, label):
    if not isinstance(value, int) or value < 1:
        raise ProductionUnrealAuditError(f"{label} must be a positive integer: {value}")
    return value


def _parse_profile_bindings(values, label):
    result = {}
    for value in values:
        if "=" not in value:
            raise ProductionUnrealAuditError(f"{label} profile binding must be id=/Game/path: {value}")
        profile_id, path = value.split("=", 1)
        profile_id = profile_id.strip()
        path = path.strip()
        if not profile_id or not path:
            raise ProductionUnrealAuditError(f"{label} profile binding must be id=/Game/path: {value}")
        if profile_id in result:
            raise ProductionUnrealAuditError(f"duplicate {label} profile binding: {profile_id}")
        result[profile_id] = path
    return result


def _require_profile_coverage(profile_paths, production_source, key, label):
    missing = sorted(set(production_source.get(key, [])) - set(profile_paths))
    if missing:
        raise ProductionUnrealAuditError(f"missing {label} profile bindings: {', '.join(missing)}")


def _profile_binding_reports(profile_paths):
    return [
        {"profileId": profile_id, "assetPath": profile_paths[profile_id]}
        for profile_id in sorted(profile_paths)
    ]


def _production_source(manifest):
    authoring = manifest.get("authoring")
    if not isinstance(authoring, dict):
        raise ProductionUnrealAuditError("manifest authoring must be an object")
    production_source = authoring.get("productionSource")
    if not isinstance(production_source, dict):
        raise ProductionUnrealAuditError("manifest authoring.productionSource must be an object")
    return production_source


def _material_ids_from_manifest(manifest):
    materials = manifest.get("materials")
    if not isinstance(materials, list) or not materials:
        raise ProductionUnrealAuditError("manifest materials must be a non-empty list")
    return {str(material.get("id")) for material in materials if isinstance(material, dict) and material.get("id")}


def _reference_file_ids_from_manifest(manifest):
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ProductionUnrealAuditError("manifest files must be a list")
    return {
        file_entry.get("id")
        for file_entry in files
        if isinstance(file_entry, dict) and file_entry.get("kind") == "referenceImage" and isinstance(file_entry.get("id"), str)
    }


def _outfit_ids_from_manifest(manifest):
    outfits = manifest.get("outfits")
    if not isinstance(outfits, list) or not outfits:
        raise ProductionUnrealAuditError("manifest outfits must be a non-empty list")
    return {str(outfit.get("id")) for outfit in outfits if isinstance(outfit, dict) and outfit.get("id")}


def _outfit_material_ids_by_lod(manifest):
    result = {}
    for outfit in manifest.get("outfits", []):
        if not isinstance(outfit, dict):
            continue
        material_ids = {str(material_id) for material_id in outfit.get("materialIds", []) if isinstance(material_id, str)}
        for lod_id in outfit.get("meshLODIds", []):
            if isinstance(lod_id, str) and lod_id:
                result.setdefault(lod_id, set()).update(material_ids)
    return result


def _require_set_coverage(actual, expected, label):
    missing = sorted(set(expected) - set(actual))
    if missing:
        raise ProductionUnrealAuditError(f"missing {label} coverage: {', '.join(missing)}")


def _metadata_first_string(asset, keys):
    for key in keys:
        value = _metadata_value(asset, key)
        if isinstance(value, str) and value:
            return value
    return ""


def _metadata_string_list(asset, keys):
    for key in keys:
        value = _metadata_value(asset, key)
        parsed = _parse_string_list(value)
        if parsed is not None:
            return parsed
    return []


def _metadata_json_list(asset, keys, label):
    for key in keys:
        value = _metadata_value(asset, key)
        if value in (None, ""):
            continue
        try:
            parsed = json.loads(value) if isinstance(value, str) else value
        except json.JSONDecodeError as error:
            raise ProductionUnrealAuditError(f"{label} metadata is invalid JSON") from error
        if isinstance(parsed, list):
            return parsed
    raise ProductionUnrealAuditError(f"{label} metadata is required")


def _required_int_metadata(asset, keys, label):
    for key in keys:
        value = _metadata_value(asset, key)
        if value in (None, ""):
            continue
        try:
            return int(value)
        except (TypeError, ValueError) as error:
            raise ProductionUnrealAuditError(f"{label} metadata must be an integer: {value}") from error
    raise ProductionUnrealAuditError(f"{label} metadata is required")


def _metadata_value(asset, key):
    editor_asset_library = getattr(unreal, "EditorAssetLibrary", None)
    get_metadata_tag = getattr(editor_asset_library, "get_metadata_tag", None)
    if callable(get_metadata_tag):
        value = get_metadata_tag(asset, key)
        if value not in (None, ""):
            return value
    metadata = getattr(asset, "metadata", None)
    if isinstance(metadata, dict):
        return metadata.get(key)
    return None


def _parse_string_list(value):
    if value in (None, ""):
        return None
    if isinstance(value, list) and all(isinstance(item, str) and item for item in value):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("["):
            parsed = json.loads(stripped)
            return _require_string_list_value(parsed, "metadata list")
        return [item.strip() for item in stripped.split(",") if item.strip()]
    return None


def _require_string_list_value(value, label):
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ProductionUnrealAuditError(f"{label} must be a string list")
    return value


def _editor_property(obj, name, default=None):
    getter = getattr(obj, "get_editor_property", None)
    if callable(getter):
        try:
            return getter(name)
        except Exception as error:
            raise ProductionUnrealAuditError(f"failed to read Unreal editor property {name}") from error
    return getattr(obj, name, default)


def _unreal_version():
    system_library = getattr(unreal, "SystemLibrary", None)
    get_engine_version = getattr(system_library, "get_engine_version", None)
    if callable(get_engine_version):
        version = get_engine_version()
        if isinstance(version, str) and version:
            return version
    return "unknown"


def write_audit(audit, output_path):
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build Li Qingran production DCC audit JSON from Unreal assets.")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--asset-root", default="/Game/Characters/LiQingran/Runtime")
    parser.add_argument("--skeletal-mesh", required=True)
    parser.add_argument("--metahuman-identity", required=True)
    parser.add_argument("--dna", required=True)
    parser.add_argument("--control-rig", required=True)
    parser.add_argument("--ik-rig", required=True)
    parser.add_argument("--physics-asset", required=True)
    parser.add_argument("--groom-profile", action="append", default=[])
    parser.add_argument("--cloth-profile", action="append", default=[])
    parser.add_argument("--source-package-report", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)

    audit = build_audit_from_unreal(
        manifest_path=args.manifest,
        asset_root=args.asset_root,
        skeletal_mesh_path=args.skeletal_mesh,
        metahuman_identity_path=args.metahuman_identity,
        dna_path=args.dna,
        control_rig_path=args.control_rig,
        ik_rig_path=args.ik_rig,
        physics_asset_path=args.physics_asset,
        groom_profiles=args.groom_profile,
        cloth_profiles=args.cloth_profile,
        source_package_report_path=args.source_package_report,
    )
    write_audit(audit, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
