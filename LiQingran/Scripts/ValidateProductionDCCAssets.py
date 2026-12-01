import argparse
import hashlib
import json
import re
from pathlib import Path


class ProductionDCCValidationError(RuntimeError):
    pass


SCRIPT_PRODUCER = "ValidateProductionDCCAssets.py"
AUDIT_PRODUCER = "ValidateProductionDCCAssets.unrealEditorAudit"
SOURCE_PACKAGE_REPORT_PRODUCER = "ValidateProductionSourcePackage.py"
PRODUCTION_SOURCE_ASSET_PROFILE = "metahumanDCC"
PRODUCTION_UE_ASSET_ROOTS = (
    "/Game/Characters/LiQingran/MetaHuman",
    "/Game/Characters/LiQingran/Runtime",
)
PRODUCTION_REQUIRED_CHECKS = {
    "metahuman_identity_bound",
    "dna_calibrated",
    "skin_weights_4_influences",
    "blend_shapes_arkit_52",
    "authored_lod_chain",
    "pbr_texture_sets",
    "groom_binding",
    "chaos_cloth_profiles",
    "xianxia_and_520_outfits",
    "reference_match",
}


def load_json(path, label):
    path = Path(path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ProductionDCCValidationError(f"{label} is not valid JSON: {path}") from error
    if not isinstance(payload, dict):
        raise ProductionDCCValidationError(f"{label} must be a JSON object: {path}")
    return payload


def generate_validation_report(manifest, audit):
    validate_audit_envelope(audit)
    authoring = require_object(manifest, "authoring", "manifest")
    production_source = require_object(authoring, "productionSource", "manifest authoring")
    files_by_id = files_by_id_from_manifest(manifest)
    mesh_lods = require_list(manifest, "meshLODs", "manifest")

    required_checks = set(PRODUCTION_REQUIRED_CHECKS)
    for check in require_string_list(production_source, "requiredValidationChecks", "productionSource"):
        required_checks.add(check)

    if authoring.get("sourceAssetProfile") != PRODUCTION_SOURCE_ASSET_PROFILE:
        raise ProductionDCCValidationError(
            f"manifest sourceAssetProfile must be {PRODUCTION_SOURCE_ASSET_PROFILE}: {authoring.get('sourceAssetProfile')}"
        )
    if audit.get("sourceAssetProfile") != PRODUCTION_SOURCE_ASSET_PROFILE:
        raise ProductionDCCValidationError(
            f"audit sourceAssetProfile must be {PRODUCTION_SOURCE_ASSET_PROFILE}: {audit.get('sourceAssetProfile')}"
        )
    ue_asset_root = require_string(audit, "ueAssetRoot", "audit")
    validate_production_ue_path(ue_asset_root, "ueAssetRoot")

    required_asset_path_fields = (
        "skeletalMeshPath",
        "metahumanIdentityPath",
        "dnaPath",
        "controlRigPath",
        "ikRigPath",
        "physicsAssetPath",
    )
    for field in required_asset_path_fields:
        validate_production_ue_path(require_string(audit, field, "audit"), field)
    production_asset_paths = {
        field: require_string(audit, field, "audit")
        for field in required_asset_path_fields
    }
    source_package_report_producer = require_string(audit, "sourcePackageReportProducer", "audit")
    if source_package_report_producer != SOURCE_PACKAGE_REPORT_PRODUCER:
        raise ProductionDCCValidationError(
            f"audit sourcePackageReportProducer must be {SOURCE_PACKAGE_REPORT_PRODUCER}: {source_package_report_producer}"
        )
    source_package_report_sha256 = require_sha256_value(
        require_string(audit, "sourcePackageReportSha256", "audit"),
        "audit.sourcePackageReportSha256",
    )
    source_package_files = validate_source_package_files(audit)
    source_asset_bindings = validate_source_asset_bindings(
        audit,
        source_package_files,
        production_asset_paths,
        source_stage_file_id=require_string(authoring, "sourceStageFileId", "authoring"),
        production_source=production_source,
    )

    groom_profiles = set(require_string_list(audit, "boundGroomProfileIds", "audit"))
    for profile_id in set(require_string_list(production_source, "requiredGroomProfileIds", "productionSource")) - groom_profiles:
        raise ProductionDCCValidationError(f"audit is missing groom profile binding: {profile_id}")
    groom_profile_bindings = validate_profile_bindings(
        audit,
        "groomProfileBindings",
        set(require_string_list(production_source, "requiredGroomProfileIds", "productionSource")),
    )

    cloth_profiles = set(require_string_list(audit, "boundClothProfileIds", "audit"))
    for profile_id in set(require_string_list(production_source, "requiredClothProfileIds", "productionSource")) - cloth_profiles:
        raise ProductionDCCValidationError(f"audit is missing cloth profile binding: {profile_id}")
    cloth_profile_bindings = validate_profile_bindings(
        audit,
        "clothProfileBindings",
        set(require_string_list(production_source, "requiredClothProfileIds", "productionSource")),
    )

    material_ids = material_ids_from_manifest(manifest)
    audited_material_ids = set(require_string_list(audit, "materialIds", "audit"))
    missing_materials = sorted(material_ids - audited_material_ids)
    if missing_materials:
        raise ProductionDCCValidationError(f"audit is missing material coverage: {', '.join(missing_materials)}")

    reference_file_ids = reference_file_ids_from_manifest(manifest)
    audited_reference_file_ids = set(require_string_list(audit, "referenceFileIds", "audit", allow_empty=True))
    missing_references = sorted(reference_file_ids - audited_reference_file_ids)
    if missing_references:
        raise ProductionDCCValidationError(f"audit is missing reference coverage: {', '.join(missing_references)}")

    blend_shape_count = require_int(audit, "blendShapeCount", "audit")
    minimum_blend_shapes = max(52, require_int(production_source, "minimumBlendShapeCount", "productionSource"))
    if blend_shape_count < minimum_blend_shapes:
        raise ProductionDCCValidationError(
            f"audit blendShapeCount is below floor: {blend_shape_count} < {minimum_blend_shapes}"
        )

    skin_weight_max_influences = require_int(audit, "skinWeightMaxInfluences", "audit")
    if skin_weight_max_influences > 4:
        raise ProductionDCCValidationError(
            f"audit skinWeightMaxInfluences must be <= 4: {skin_weight_max_influences}"
        )

    audited_outfits = set(require_string_list(audit, "outfitIds", "audit"))
    required_outfits = outfit_ids_from_manifest(manifest) | set(
        require_string_list(production_source, "requiredOutfitIds", "productionSource")
    )
    missing_outfits = sorted(required_outfits - audited_outfits)
    if missing_outfits:
        raise ProductionDCCValidationError(f"audit is missing outfit coverage: {', '.join(missing_outfits)}")

    mesh_lod_reports = validate_lod_reports(manifest, audit, mesh_lods)
    runtime_mesh_payloads = [
        file_digest(payload_file_id, files_by_id, "runtime mesh payload")
        for payload_file_id in runtime_mesh_payload_file_ids(mesh_lods)
    ]
    dcc_scene_file_ids = require_string_list(production_source, "dccSceneFileIds", "productionSource")
    source_stage_file_id = require_string(authoring, "sourceStageFileId", "authoring")
    if source_stage_file_id not in dcc_scene_file_ids:
        raise ProductionDCCValidationError("authoring.sourceStageFileId must be declared in productionSource.dccSceneFileIds")

    return {
        "schemaVersion": 1,
        "producer": SCRIPT_PRODUCER,
        "auditProducer": audit.get("producer"),
        "unrealVersion": require_string(audit, "unrealVersion", "audit"),
        "result": "passed",
        "sourceAssetProfile": PRODUCTION_SOURCE_ASSET_PROFILE,
        "ueAssetRoot": ue_asset_root,
        "sourcePackageReportProducer": source_package_report_producer,
        "sourcePackageReportSha256": source_package_report_sha256,
        "sourcePackageFiles": source_package_files,
        "sourceAssetBindings": source_asset_bindings,
        **production_asset_paths,
        "sourceStageFileId": source_stage_file_id,
        "sourceStageSha256": sha256_for_file_id(source_stage_file_id, files_by_id),
        "metahumanIdentityFileId": require_string(production_source, "metahumanIdentityFileId", "productionSource"),
        "metahumanIdentitySha256": sha256_for_file_id(production_source["metahumanIdentityFileId"], files_by_id),
        "dnaFileId": require_string(production_source, "dnaFileId", "productionSource"),
        "dnaSha256": sha256_for_file_id(production_source["dnaFileId"], files_by_id),
        "dccSceneFiles": [file_digest(file_id, files_by_id, "DCC scene") for file_id in dcc_scene_file_ids],
        "runtimeMeshPayloads": runtime_mesh_payloads,
        "referenceFileIds": sorted(reference_file_ids),
        "materialIds": sorted(material_ids),
        "meshLODReports": mesh_lod_reports,
        "passedChecks": sorted(required_checks),
        "failedChecks": [],
        "blendShapeCount": blend_shape_count,
        "lodCount": len(mesh_lod_reports),
        "skinWeightMaxInfluences": skin_weight_max_influences,
        "outfitIds": sorted(required_outfits),
        "groomProfileIds": sorted(groom_profiles),
        "clothProfileIds": sorted(cloth_profiles),
        "groomProfileBindings": groom_profile_bindings,
        "clothProfileBindings": cloth_profile_bindings,
    }


def validate_audit_envelope(audit):
    if audit.get("schemaVersion") != 1:
        raise ProductionDCCValidationError(f"audit schemaVersion must be 1: {audit.get('schemaVersion')}")
    if audit.get("producer") != AUDIT_PRODUCER:
        raise ProductionDCCValidationError(f"audit producer must be {AUDIT_PRODUCER}: {audit.get('producer')}")
    if audit.get("result") != "passed":
        raise ProductionDCCValidationError(f"audit result is not passed: {audit.get('result')}")
    failures = require_string_list(audit, "failedChecks", "audit", allow_empty=True)
    if failures:
        raise ProductionDCCValidationError(f"audit has failed checks: {', '.join(sorted(failures))}")


def validate_lod_reports(manifest, audit, mesh_lods):
    audit_lods = require_list(audit, "meshLODReports", "audit")
    audit_by_lod_id = {}
    for entry in audit_lods:
        if not isinstance(entry, dict):
            raise ProductionDCCValidationError("audit meshLODReports entries must be objects")
        lod_id = require_string(entry, "lodId", "audit meshLODReports")
        if lod_id in audit_by_lod_id:
            raise ProductionDCCValidationError(f"audit duplicates mesh LOD report: {lod_id}")
        audit_by_lod_id[lod_id] = entry

    material_ids_by_lod = outfit_material_ids_by_lod(manifest)
    reports = []
    for lod in mesh_lods:
        if not isinstance(lod, dict):
            raise ProductionDCCValidationError("manifest meshLODs entries must be objects")
        lod_id = require_string(lod, "id", "manifest meshLODs")
        audit_lod = audit_by_lod_id.get(lod_id)
        if audit_lod is None:
            raise ProductionDCCValidationError(f"audit is missing mesh LOD report: {lod_id}")
        report = {
            "lodId": lod_id,
            "runtimeMeshPayloadFileId": require_matching_string(
                audit_lod,
                "runtimeMeshPayloadFileId",
                lod.get("runtimeMeshPayloadFileId"),
                lod_id,
            ),
            "lodLevel": require_matching_int(audit_lod, "lodLevel", lod.get("lodLevel"), lod_id),
            "vertexCount": require_matching_int(audit_lod, "vertexCount", lod.get("vertexCount"), lod_id),
            "triangleCount": require_matching_int(audit_lod, "triangleCount", lod.get("triangleCount"), lod_id),
            "submeshCount": require_int(audit_lod, "submeshCount", f"audit mesh LOD {lod_id}"),
            "materialIds": sorted(set(require_string_list(audit_lod, "materialIds", f"audit mesh LOD {lod_id}"))),
        }
        if report["submeshCount"] < 1:
            raise ProductionDCCValidationError(f"audit mesh LOD {lod_id} submeshCount must be positive")
        missing_materials = sorted(material_ids_by_lod.get(lod_id, set()) - set(report["materialIds"]))
        if missing_materials:
            raise ProductionDCCValidationError(
                f"audit mesh LOD {lod_id} is missing material coverage: {', '.join(missing_materials)}"
            )
        reports.append(report)
    return reports


def validate_profile_bindings(audit, key, required_profile_ids):
    entries = require_list(audit, key, "audit")
    binding_by_id = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ProductionDCCValidationError(f"audit {key} entries must be objects")
        profile_id = require_string(entry, "profileId", f"audit {key}")
        asset_path = require_string(entry, "assetPath", f"audit {key}")
        validate_production_ue_path(asset_path, f"{key}.{profile_id}.assetPath")
        if profile_id in binding_by_id:
            raise ProductionDCCValidationError(f"audit {key} duplicates profile binding: {profile_id}")
        binding_by_id[profile_id] = asset_path
    missing = sorted(set(required_profile_ids) - set(binding_by_id))
    if missing:
        raise ProductionDCCValidationError(f"audit {key} is missing profile bindings: {', '.join(missing)}")
    return [
        {"profileId": profile_id, "assetPath": binding_by_id[profile_id]}
        for profile_id in sorted(binding_by_id)
    ]


def validate_source_package_files(audit):
    entries = require_list(audit, "sourcePackageFiles", "audit")
    result = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ProductionDCCValidationError("audit sourcePackageFiles entries must be objects")
        file_id = require_string(entry, "fileId", "audit sourcePackageFiles")
        kind = require_string(entry, "kind", "audit sourcePackageFiles")
        sha256 = require_sha256_value(
            require_string(entry, "sha256", "audit sourcePackageFiles"),
            f"audit sourcePackageFiles.{file_id}.sha256",
        )
        if file_id in result:
            raise ProductionDCCValidationError(f"audit sourcePackageFiles duplicates source file: {file_id}")
        result[file_id] = {"fileId": file_id, "kind": kind, "sha256": sha256}
    return [result[file_id] for file_id in sorted(result)]


def validate_source_asset_bindings(
    audit,
    source_package_files,
    production_asset_paths,
    source_stage_file_id,
    production_source,
):
    entries = require_list(audit, "sourceAssetBindings", "audit")
    source_files_by_id = {entry["fileId"]: entry for entry in source_package_files}
    binding_by_role = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ProductionDCCValidationError("audit sourceAssetBindings entries must be objects")
        asset_role = require_string(entry, "assetRole", "audit sourceAssetBindings")
        asset_path = require_string(entry, "assetPath", "audit sourceAssetBindings")
        source_file_id = require_string(entry, "sourceFileId", "audit sourceAssetBindings")
        source_sha256 = require_sha256_value(
            require_string(entry, "sourceSha256", "audit sourceAssetBindings"),
            f"audit sourceAssetBindings.{asset_role}.sourceSha256",
        )
        validate_production_ue_path(asset_path, f"sourceAssetBindings.{asset_role}.assetPath")
        if asset_role in binding_by_role:
            raise ProductionDCCValidationError(f"audit sourceAssetBindings duplicates asset role: {asset_role}")
        source_file = source_files_by_id.get(source_file_id)
        if source_file is None:
            raise ProductionDCCValidationError(
                f"audit sourceAssetBindings {asset_role} references unknown source file: {source_file_id}"
            )
        if source_file["sha256"] != source_sha256:
            raise ProductionDCCValidationError(
                f"audit sourceAssetBindings {asset_role} sourceSha256 mismatch: {source_sha256} != {source_file['sha256']}"
            )
        binding_by_role[asset_role] = {
            "assetRole": asset_role,
            "assetPath": asset_path,
            "sourceFileId": source_file_id,
            "sourceSha256": source_sha256,
        }

    expected_roles = {
        "skeletalMesh": (production_asset_paths["skeletalMeshPath"], source_stage_file_id, "mesh"),
        "metahumanIdentity": (
            production_asset_paths["metahumanIdentityPath"],
            require_string(production_source, "metahumanIdentityFileId", "productionSource"),
            "metahumanIdentity",
        ),
        "dna": (
            production_asset_paths["dnaPath"],
            require_string(production_source, "dnaFileId", "productionSource"),
            "dna",
        ),
        "controlRig": (production_asset_paths["controlRigPath"], source_stage_file_id, "mesh"),
        "ikRig": (production_asset_paths["ikRigPath"], source_stage_file_id, "mesh"),
        "physicsAsset": (production_asset_paths["physicsAssetPath"], source_stage_file_id, "mesh"),
    }
    for profile_id in require_string_list(production_source, "requiredGroomProfileIds", "productionSource"):
        expected_roles[f"groomProfile:{profile_id}"] = (None, None, "groom")
    for profile_id in require_string_list(production_source, "requiredClothProfileIds", "productionSource"):
        expected_roles[f"clothProfile:{profile_id}"] = (None, None, "cloth")

    for asset_role, (expected_asset_path, expected_source_file_id, expected_kind) in expected_roles.items():
        binding = binding_by_role.get(asset_role)
        if binding is None:
            raise ProductionDCCValidationError(f"audit sourceAssetBindings is missing asset role: {asset_role}")
        if expected_asset_path is not None and binding["assetPath"] != expected_asset_path:
            raise ProductionDCCValidationError(
                f"audit sourceAssetBindings {asset_role} assetPath mismatch: {binding['assetPath']} != {expected_asset_path}"
            )
        if expected_source_file_id is not None and binding["sourceFileId"] != expected_source_file_id:
            raise ProductionDCCValidationError(
                f"audit sourceAssetBindings {asset_role} sourceFileId mismatch: "
                f"{binding['sourceFileId']} != {expected_source_file_id}"
            )
        source_kind = source_files_by_id[binding["sourceFileId"]]["kind"]
        if source_kind != expected_kind:
            raise ProductionDCCValidationError(
                f"audit sourceAssetBindings {asset_role} source kind mismatch: {source_kind} != {expected_kind}"
            )

    return [binding_by_role[asset_role] for asset_role in sorted(binding_by_role)]


def require_matching_string(source, key, expected, lod_id):
    actual = require_string(source, key, f"audit mesh LOD {lod_id}")
    if actual != expected:
        raise ProductionDCCValidationError(f"audit mesh LOD {lod_id} {key} mismatch: {actual} != {expected}")
    return actual


def require_matching_int(source, key, expected, lod_id):
    actual = require_int(source, key, f"audit mesh LOD {lod_id}")
    if actual != expected:
        raise ProductionDCCValidationError(f"audit mesh LOD {lod_id} {key} mismatch: {actual} != {expected}")
    return actual


def validate_production_ue_path(path, label):
    if not any(path == root or path.startswith(f"{root}/") for root in PRODUCTION_UE_ASSET_ROOTS):
        raise ProductionDCCValidationError(
            f"{label} must be under one of {', '.join(PRODUCTION_UE_ASSET_ROOTS)}: {path}"
        )
    lowered = re.sub(r"[^a-z0-9]", "", path.lower())
    for token in ("authoring", "proxy", "preview", "usdassets", "procedural"):
        if token in lowered:
            raise ProductionDCCValidationError(f"{label} must not reference {token} provenance: {path}")


def files_by_id_from_manifest(manifest):
    result = {}
    for entry in require_list(manifest, "files", "manifest"):
        if not isinstance(entry, dict):
            raise ProductionDCCValidationError("manifest files entries must be objects")
        file_id = require_string(entry, "id", "manifest files")
        if file_id in result:
            raise ProductionDCCValidationError(f"manifest duplicates file id: {file_id}")
        result[file_id] = entry
    return result


def material_ids_from_manifest(manifest):
    return {
        require_string(material, "id", "manifest materials")
        for material in require_list(manifest, "materials", "manifest")
        if isinstance(material, dict)
    }


def reference_file_ids_from_manifest(manifest):
    return {
        entry.get("id")
        for entry in require_list(manifest, "files", "manifest")
        if isinstance(entry, dict) and entry.get("kind") == "referenceImage" and isinstance(entry.get("id"), str)
    }


def outfit_ids_from_manifest(manifest):
    return {
        require_string(outfit, "id", "manifest outfits")
        for outfit in require_list(manifest, "outfits", "manifest")
        if isinstance(outfit, dict)
    }


def outfit_material_ids_by_lod(manifest):
    result = {}
    for outfit in require_list(manifest, "outfits", "manifest"):
        if not isinstance(outfit, dict):
            continue
        material_ids = set(require_string_list(outfit, "materialIds", "manifest outfit"))
        for lod_id in require_string_list(outfit, "meshLODIds", "manifest outfit"):
            result.setdefault(lod_id, set()).update(material_ids)
    return result


def runtime_mesh_payload_file_ids(mesh_lods):
    result = []
    for lod in mesh_lods:
        if isinstance(lod, dict):
            result.append(require_string(lod, "runtimeMeshPayloadFileId", "manifest meshLODs"))
    return result


def file_digest(file_id, files_by_id, label):
    return {"fileId": file_id, "sha256": sha256_for_file_id(file_id, files_by_id, label)}


def sha256_for_file_id(file_id, files_by_id, label="file"):
    file_entry = files_by_id.get(file_id)
    if not isinstance(file_entry, dict):
        raise ProductionDCCValidationError(f"{label} is unknown in manifest files: {file_id}")
    sha256 = require_string(file_entry, "sha256", f"manifest file {file_id}")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
        raise ProductionDCCValidationError(f"manifest file {file_id} sha256 is invalid")
    return sha256.lower()


def require_sha256_value(value, label):
    if not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ProductionDCCValidationError(f"{label} sha256 is invalid")
    return value.lower()


def require_object(source, key, label):
    value = source.get(key)
    if not isinstance(value, dict):
        raise ProductionDCCValidationError(f"{label}.{key} must be an object")
    return value


def require_list(source, key, label):
    value = source.get(key)
    if not isinstance(value, list):
        raise ProductionDCCValidationError(f"{label}.{key} must be a list")
    return value


def require_string(source, key, label):
    value = source.get(key)
    if not isinstance(value, str) or not value:
        raise ProductionDCCValidationError(f"{label}.{key} must be a non-empty string")
    return value


def require_string_list(source, key, label, allow_empty=False):
    value = source.get(key)
    if (
        not isinstance(value, list)
        or (not allow_empty and not value)
        or not all(isinstance(item, str) and item for item in value)
    ):
        raise ProductionDCCValidationError(f"{label}.{key} must be a string list")
    return value


def require_int(source, key, label):
    value = source.get(key)
    if not isinstance(value, int):
        raise ProductionDCCValidationError(f"{label}.{key} must be an integer")
    return value


def write_report(report, output_path):
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output


def update_report_file_entry_digest(manifest, report_path):
    authoring = require_object(manifest, "authoring", "manifest")
    production_source = require_object(authoring, "productionSource", "manifest authoring")
    report_file_id = require_string(production_source, "validationReportFileId", "productionSource")
    data = Path(report_path).read_bytes()
    for entry in require_list(manifest, "files", "manifest"):
        if isinstance(entry, dict) and entry.get("id") == report_file_id:
            entry["sizeBytes"] = len(data)
            entry["sha256"] = hashlib.sha256(data).hexdigest()
            return manifest
    raise ProductionDCCValidationError(f"manifest files is missing validation report entry: {report_file_id}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate Li Qingran production MetaHuman/DCC audit output.")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--audit-json", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--manifest-output")
    args = parser.parse_args(argv)

    manifest = load_json(args.manifest, "manifest")
    audit = load_json(args.audit_json, "audit")
    report = generate_validation_report(manifest, audit)
    report_path = write_report(report, args.output)
    if args.manifest_output:
        update_report_file_entry_digest(manifest, report_path)
        write_report(manifest, args.manifest_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
