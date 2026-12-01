import re
from dataclasses import dataclass


REQUIRED_RUNTIME_MESH_GROUPS = ("face", "body", "hair", "innerRobe", "outerRobe", "ornaments")
FORBIDDEN_RUNTIME_SOURCE_TOKENS = ("authoring", "proxy", "preview", "usdassets")
PRODUCTION_SOURCE_ASSET_PROFILE = "metahumanDCC"

MANIFEST_MATERIAL_IDS = frozenset({
    "skin_base",
    "skin_blush",
    "skin_lip",
    "eye_white",
    "eye_iris",
    "hair_black",
    "cloth_xianxia_white",
    "cloth_520_aqua",
    "ornament_silver",
    "ornament_jade",
    "weapon_steel",
    "wood_black",
})
MATERIAL_IDS_BY_GROUP = {
    "face": frozenset({"skin_base", "skin_blush", "skin_lip", "eye_white", "eye_iris"}),
    "body": frozenset({"skin_base", "skin_blush"}),
    "hair": frozenset({"hair_black"}),
    "innerRobe": frozenset({"cloth_xianxia_white", "cloth_520_aqua"}),
    "outerRobe": frozenset({"cloth_xianxia_white"}),
    "ornaments": frozenset({"ornament_silver", "ornament_jade", "weapon_steel", "wood_black"}),
}


class RuntimeMeshContractError(RuntimeError):
    pass


@dataclass(frozen=True)
class RuntimePartContract:
    group: str
    semantic: str


def mesh_group_for_part(part_name):
    name = _normalized(part_name)
    tokens = set(_name_tokens(part_name))
    if not tokens:
        raise RuntimeMeshContractError("Runtime mesh part name is empty")

    if tokens.intersection({"sword", "flute", "hairpin", "earring", "jade", "silver"}):
        return "ornaments"
    if tokens.intersection({"eye", "lip", "nose", "cheek", "brow", "eyelid", "face"}):
        return "face"
    if tokens.intersection({"hair", "bun", "strand"}) or {"temple", "lock"}.issubset(tokens):
        return "hair"
    if name.startswith("swimwear_520") or {"swimwear", "520"}.issubset(tokens):
        return "innerRobe"
    if name.startswith("xianxia") or "xianxia" in tokens:
        if tokens.intersection({"sleeve", "robe", "hem", "cuff", "ribbon"}):
            return "outerRobe"
        return "innerRobe"
    if tokens.intersection({"torso", "neck", "arm", "hand", "finger", "leg", "thigh", "calf", "foot", "skin"}):
        return "body"

    raise RuntimeMeshContractError(f"Runtime mesh part cannot be assigned to a group: {part_name}")


def semantic_for_part(part_name, group=None):
    resolved_group = group or mesh_group_for_part(part_name)
    return f"liqingran.{resolved_group}.{_normalized(part_name).replace('_', '.')}"


def material_id_for_part(part_name, source_material):
    part = _normalized(part_name)
    material = _normalized_material(source_material)
    if not material:
        raise RuntimeMeshContractError(f"Runtime mesh part {part_name} has no source material")

    if material == "skin":
        return "skin_base"
    if material == "skinblush":
        return "skin_blush"
    if material == "lip":
        return "skin_lip"
    if material == "eyewhite":
        return "eye_white"
    if material == "eye":
        return "eye_iris"
    if material in {"hairblack", "hairhighlight"}:
        return "hair_black"
    if material in {"clothwhite", "clothink", "ribbonred", "clothaqua"}:
        if part.startswith("swimwear_520"):
            return "cloth_520_aqua"
        return "cloth_xianxia_white"
    if material == "silver":
        return "ornament_silver"
    if material == "jade":
        return "ornament_jade"
    if material == "swordsteel":
        return "weapon_steel"
    if material == "woodblack":
        return "wood_black"

    raise RuntimeMeshContractError(
        f"Runtime mesh part {part_name} uses unmapped source material: {source_material}"
    )


def source_prim_path_for_part(part_name):
    name = str(part_name or "").strip()
    if not name:
        raise RuntimeMeshContractError("Runtime mesh part name is empty")
    return validate_runtime_source_prim_path(f"/LiQingran/Runtime/{name}")


def validate_runtime_source_prim_path(source_prim_path):
    path = str(source_prim_path or "").strip()
    if not path or not path.startswith("/"):
        raise RuntimeMeshContractError(f"Runtime mesh sourcePrimPath must be absolute: {source_prim_path}")
    lowered = path.lower()
    for token in FORBIDDEN_RUNTIME_SOURCE_TOKENS:
        if token in lowered:
            raise RuntimeMeshContractError(
                f"Runtime mesh sourcePrimPath must not reference {token} provenance: {path}"
            )
    return path


def validate_production_source_asset_profile(source_asset_profile):
    profile = str(source_asset_profile or "").strip()
    if profile != PRODUCTION_SOURCE_ASSET_PROFILE:
        raise RuntimeMeshContractError(
            "Runtime mesh sourceAssetProfile must be "
            f"{PRODUCTION_SOURCE_ASSET_PROFILE}: {source_asset_profile}"
        )
    return profile


def validate_material_id_for_group(group, material_id):
    group_material_ids = MATERIAL_IDS_BY_GROUP.get(group)
    if group_material_ids is None:
        raise RuntimeMeshContractError(f"Runtime mesh group is unknown: {group}")
    if material_id not in group_material_ids:
        raise RuntimeMeshContractError(
            f"Runtime mesh group {group} cannot use materialId {material_id}"
        )
    return material_id


def required_material_ids_for_runtime():
    return set(MANIFEST_MATERIAL_IDS)


def _normalized(value):
    return str(value or "").strip().lower()


def _name_tokens(value):
    return tuple(token for token in re.split(r"[^a-z0-9]+", _normalized(value)) if token)


def _normalized_material(value):
    return str(value or "").strip().replace("_", "").replace("-", "").lower()
