public enum Character3DRuntimeMeshMaterialContractError: Error, Sendable, Equatable {
    case unknownGroup(String)
    case materialNotAllowed(group: String, materialId: String)
}

public enum Character3DRuntimeMeshMaterialContract: Sendable {
    public static let materialIDsByGroup: [String: Set<String>] = [
        "face": ["skin_base", "skin_blush", "skin_lip", "eye_white", "eye_iris"],
        "body": ["skin_base", "skin_blush"],
        "hair": ["hair_black"],
        "innerRobe": ["cloth_xianxia_white", "cloth_520_aqua"],
        "outerRobe": ["cloth_xianxia_white"],
        "ornaments": ["ornament_silver", "ornament_jade", "weapon_steel", "wood_black"],
    ]

    public static func validate(materialId: String, forGroup group: String) throws {
        guard let allowedMaterialIDs = materialIDsByGroup[group] else {
            throw Character3DRuntimeMeshMaterialContractError.unknownGroup(group)
        }
        guard allowedMaterialIDs.contains(materialId) else {
            throw Character3DRuntimeMeshMaterialContractError.materialNotAllowed(
                group: group,
                materialId: materialId
            )
        }
    }
}
