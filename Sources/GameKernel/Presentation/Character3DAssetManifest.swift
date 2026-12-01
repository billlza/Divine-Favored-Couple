import CryptoKit
import Foundation

public struct Character3DAssetManifest: Codable, Sendable, Equatable {
    public let schemaVersion: Int
    public let characterId: String
    public let displayName: String
    public let assetReadiness: Character3DAssetReadiness
    public let ageProfile: Character3DAgeProfile
    public let runtime: Character3DRuntimeContract
    public let authoring: Character3DAuthoringContract
    public let files: [Character3DAssetFile]
    public let skeleton: Character3DSkeletonContract
    public let meshLODs: [Character3DMeshLOD]
    public let materials: [Character3DMaterialSlot]
    public let outfits: [Character3DOutfit]
    public let accessories: [Character3DAccessory]
    public let budgets: Character3DAssetBudgets

    public init(
        schemaVersion: Int,
        characterId: String,
        displayName: String,
        assetReadiness: Character3DAssetReadiness,
        ageProfile: Character3DAgeProfile,
        runtime: Character3DRuntimeContract,
        authoring: Character3DAuthoringContract,
        files: [Character3DAssetFile],
        skeleton: Character3DSkeletonContract,
        meshLODs: [Character3DMeshLOD],
        materials: [Character3DMaterialSlot],
        outfits: [Character3DOutfit],
        accessories: [Character3DAccessory],
        budgets: Character3DAssetBudgets
    ) {
        self.schemaVersion = schemaVersion
        self.characterId = characterId
        self.displayName = displayName
        self.assetReadiness = assetReadiness
        self.ageProfile = ageProfile
        self.runtime = runtime
        self.authoring = authoring
        self.files = files
        self.skeleton = skeleton
        self.meshLODs = meshLODs
        self.materials = materials
        self.outfits = outfits
        self.accessories = accessories
        self.budgets = budgets
    }

    public func validationIssues() -> [Character3DAssetValidationIssue] {
        var issues: [Character3DAssetValidationIssue] = []

        if schemaVersion != 1 {
            issues.append(.unsupportedSchemaVersion(schemaVersion))
        }
        if characterId.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            issues.append(.missingCharacterId)
        }
        if ageProfile != .adult {
            issues.append(.nonAdultCharacterProfile)
        }
        if runtime.baselineMetalVersion < 3 {
            issues.append(.metalBaselineTooLow(runtime.baselineMetalVersion))
        }
        if runtime.optionalMetalVersion < runtime.baselineMetalVersion {
            issues.append(.optionalMetalBelowBaseline)
        }
        if runtime.allowsProceduralFallback {
            issues.append(.proceduralFallbackNotAllowed)
        }
        if !runtime.requiresFailClosedAssets {
            issues.append(.failClosedAssetsRequired)
        }
        if runtime.targetFPSOnM1M2 < 60 {
            issues.append(.targetFPSBelowM1M2Baseline(runtime.targetFPSOnM1M2))
        }

        let requiredCaptures: Set<String> = ["front", "back", "left", "right", "faceCloseup"]
        let captures = Set(authoring.requiredPreviewCaptures)
        for capture in requiredCaptures.subtracting(captures).sorted() {
            issues.append(.missingPreviewCapture(capture))
        }
        if authoring.requiredTurntableSeconds < 10 {
            issues.append(.turntableTooShort(authoring.requiredTurntableSeconds))
        }
        let requiredPlugins: Set<String> = [
            "MetaHuman",
            "HairStrands",
            "ChaosCloth",
            "ChaosClothEditor",
            "ControlRig",
            "IKRig",
            "PythonScriptPlugin",
            "EditorScriptingUtilities",
            "GeometryScripting",
            "USDImporter",
            "InterchangeOpenUSD",
            "MovieRenderPipeline",
            "SequencerScripting",
            "LevelSequenceEditor"
        ]
        let plugins = Set(authoring.requiredPlugins)
        for plugin in requiredPlugins.subtracting(plugins).sorted() {
            issues.append(.missingAuthoringPlugin(plugin))
        }

        let fileIds = Set(files.map(\.id))
        var fileById: [String: Character3DAssetFile] = [:]
        var fileKindById: [String: Character3DAssetFileKind] = [:]
        for file in files where fileKindById[file.id] == nil {
            fileById[file.id] = file
            fileKindById[file.id] = file.kind
        }
        if fileIds.count != files.count {
            issues.append(.duplicateFileIds)
        }
        for file in files {
            if file.path.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                issues.append(.emptyFilePath(file.id))
            }
            if Self.pathIsUnsafe(file.path) {
                issues.append(.unsafeAssetPath(path: file.path))
            }
            if !Self.isValidSHA256(file.sha256) {
                issues.append(.invalidSHA256(file.id))
            }
            if file.sizeBytes <= 0 {
                issues.append(.invalidFileSize(file.id))
            }
            if file.requiredAtRuntime && file.kind != .referenceImage && Self.pathLooksLikePublicityBackground(file.path) {
                issues.append(.publicityBackgroundInRuntimeAsset(path: file.path))
            }
            if file.requiredAtRuntime {
                Self.validateRuntimeFileContract(file, issues: &issues)
            }
        }

        validateFileReference(authoring.sourceStageFileId, fileIds: fileIds, issues: &issues)
        if let sourceStageKind = fileKindById[authoring.sourceStageFileId], sourceStageKind != .mesh {
            issues.append(
                .authoringSourceStageFileKindMismatch(
                    fileId: authoring.sourceStageFileId,
                    actual: sourceStageKind
                )
            )
        }
        if !authoring.sourceStagePrimPath.hasPrefix("/") {
            issues.append(.invalidAuthoringSourceStagePrimPath(authoring.sourceStagePrimPath))
        }
        if assetReadiness == .runtimePackage {
            if authoring.sourceAssetProfile == .authoringProxy {
                issues.append(.productionSourceAssetProfileRequired(authoring.sourceAssetProfile))
            }
            if !Self.isProductionDCC(authoring.primaryDCC) {
                issues.append(.productionPrimaryDCCMustBeExternal(authoring.primaryDCC))
            }
            if let sourceStageFile = fileById[authoring.sourceStageFileId],
               Self.pathLooksLikeAuthoringProxy(sourceStageFile.path)
                || Self.identifierLooksLikeAuthoringProxy(sourceStageFile.id) {
                issues.append(
                    .productionSourceStageMustNotBeAuthoringProxy(
                        fileId: sourceStageFile.id,
                        path: sourceStageFile.path
                    )
                )
            }
            validateProductionSourceContract(
                fileById: fileById,
                fileKindById: fileKindById,
                outfitIds: Set(outfits.map(\.id)),
                issues: &issues
            )
        }

        validateFileReference(skeleton.fileId, fileIds: fileIds, issues: &issues)
        validateFileReference(skeleton.inverseBindPoseFileId, fileIds: fileIds, issues: &issues)
        if skeleton.jointCount < 68 {
            issues.append(.skeletonJointCountTooLow(skeleton.jointCount))
        }

        let meshIds = Set(meshLODs.map(\.id))
        if meshIds.count != meshLODs.count {
            issues.append(.duplicateMeshLODIds)
        }
        for lod in meshLODs {
            validateFileReference(lod.fileId, fileIds: fileIds, issues: &issues)
            if assetReadiness == .runtimePackage {
                if let runtimeMeshPayloadFileId = lod.runtimeMeshPayloadFileId {
                    validateTypedMeshPayloadFileReference(
                        runtimeMeshPayloadFileId,
                        lodId: lod.id,
                        fileKindById: fileKindById,
                        issues: &issues
                    )
                } else {
                    issues.append(.missingRuntimeMeshPayload(lod.id))
                }
                if let lodLevel = lod.lodLevel {
                    if lodLevel < 0 {
                        issues.append(.invalidMeshLODLevel(lod.id))
                    }
                } else {
                    issues.append(.missingMeshLODLevel(lod.id))
                }
            } else if let runtimeMeshPayloadFileId = lod.runtimeMeshPayloadFileId {
                validateTypedMeshPayloadFileReference(
                    runtimeMeshPayloadFileId,
                    lodId: lod.id,
                    fileKindById: fileKindById,
                    issues: &issues
                )
            }
            if lod.vertexCount <= 0 || lod.triangleCount <= 0 {
                issues.append(.invalidMeshLODGeometry(lod.id))
            }
            if lod.screenCoverageThreshold < 0 || lod.screenCoverageThreshold > 1 {
                issues.append(.invalidScreenCoverage(lod.id))
            }
        }

        let materialIds = Set(materials.map(\.id))
        if materialIds.count != materials.count {
            issues.append(.duplicateMaterialIds)
        }
        if assetReadiness == .runtimePackage {
            let requiredMaterialIds: Set<String> = [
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
            ]
            for materialId in requiredMaterialIds.subtracting(materialIds).sorted() {
                issues.append(.missingRequiredMaterialSlot(materialId))
            }
        }
        for material in materials {
            validateFileReference(material.albedoFileId, fileIds: fileIds, issues: &issues)
            validateFileReference(material.normalFileId, fileIds: fileIds, issues: &issues)
            validateFileReference(material.roughnessFileId, fileIds: fileIds, issues: &issues)
            if let metallicFileId = material.metallicFileId {
                validateFileReference(metallicFileId, fileIds: fileIds, issues: &issues)
            }
            validateFileReference(material.aoFileId, fileIds: fileIds, issues: &issues)
        }

        let outfitIds = Set(outfits.map(\.id))
        let outfitRoles = Set(outfits.map(\.role))
        for requiredRole in [Character3DOutfitRole.defaultCostume, .eventSkin] where !outfitRoles.contains(requiredRole) {
            issues.append(.missingRequiredOutfitRole(requiredRole))
        }
        let previewOutfits = Set(authoring.requiredOutfitPreviews)
        for outfit in outfits where !previewOutfits.contains(outfit.id) {
            issues.append(.missingOutfitPreview(outfit.id))
        }
        for outfitId in previewOutfits where !outfitIds.contains(outfitId) {
            issues.append(.unknownOutfitPreviewReference(outfitId))
        }

        let accessoryIds = Set(accessories.map(\.id))
        for accessory in accessories {
            validateFileReference(accessory.fileId, fileIds: fileIds, issues: &issues)
        }
        for outfit in outfits {
            for meshLODId in outfit.meshLODIds where !meshIds.contains(meshLODId) {
                issues.append(.unknownMeshLODReference(meshLODId))
            }
            for materialId in outfit.materialIds where !materialIds.contains(materialId) {
                issues.append(.unknownMaterialReference(materialId))
            }
            if outfit.requiredClothFileIds.isEmpty {
                issues.append(.missingOutfitClothBinding(outfit.id))
            }
            if outfit.requiredGroomFileIds.isEmpty {
                issues.append(.missingOutfitGroomBinding(outfit.id))
            }
            for fileId in outfit.requiredClothFileIds {
                validateTypedOutfitFileReference(
                    fileId,
                    outfitId: outfit.id,
                    expectedKind: .cloth,
                    fileKindById: fileKindById,
                    issues: &issues
                )
            }
            for fileId in outfit.requiredGroomFileIds {
                validateTypedOutfitFileReference(
                    fileId,
                    outfitId: outfit.id,
                    expectedKind: .groom,
                    fileKindById: fileKindById,
                    issues: &issues
                )
            }
            for accessoryId in outfit.requiredAccessories where !accessoryIds.contains(accessoryId) {
                issues.append(.unknownAccessoryReference(accessoryId))
            }
            if outfit.role == .eventSkin && outfit.eventTag != "520" {
                issues.append(.missing520EventTag(outfit.id))
            }
        }

        if budgets.maxDownloadBytes <= 0 {
            issues.append(.invalidDownloadBudget)
        }
        if budgets.maxResidentMemoryMB <= 0 {
            issues.append(.invalidResidentMemoryBudget)
        }
        if budgets.maxResidentMemoryMB > 512 {
            issues.append(.residentMemoryBudgetTooHigh(budgets.maxResidentMemoryMB))
        }

        return issues
    }

    public func requireValidForProduction(root: URL) throws {
        try validateRequiredFiles(root: root)
    }

    private func requireValidRuntimePackageMetadata() throws {
        var issues = validationIssues()
        if assetReadiness != .runtimePackage {
            issues.append(.runtimePackageRequired(assetReadiness))
        }
        if !issues.isEmpty {
            throw Character3DAssetManifestError.invalidManifest(issues)
        }
    }

    public func validateRequiredFiles(root: URL) throws {
        try requireValidRuntimePackageMetadata()

        let fileById = Dictionary(uniqueKeysWithValues: files.map { ($0.id, $0) })
        let packageValidationFileIds = Set(files.filter(\.requiredAtRuntime).map(\.id))
            .union(productionSourceFileIdsForPackageValidation())
        for file in files where packageValidationFileIds.contains(file.id) {
            let url = root.appendingPathComponent(file.path)
            guard FileManager.default.fileExists(atPath: url.path) else {
                throw Character3DAssetManifestError.missingRequiredFile(file.path)
            }

            let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
            let actualSize = (attributes[.size] as? NSNumber)?.int64Value ?? -1
            if actualSize != file.sizeBytes {
                throw Character3DAssetManifestError.fileSizeMismatch(
                    path: file.path,
                    expected: file.sizeBytes,
                    actual: actualSize
                )
            }

            let data = try Data(contentsOf: url)
            try Self.validateRuntimeFileHeader(file, data: data)
            let digest = SHA256.hash(data: data)
                .map { String(format: "%02x", $0) }
                .joined()
            if digest != file.sha256.lowercased() {
                throw Character3DAssetManifestError.sha256Mismatch(
                    path: file.path,
                    expected: file.sha256.lowercased(),
                    actual: digest
                )
            }
        }

        var reportIssues: [Character3DAssetValidationIssue] = []
        validateProductionValidationReport(root: root, fileById: fileById, issues: &reportIssues)
        if !reportIssues.isEmpty {
            throw Character3DAssetManifestError.invalidManifest(reportIssues)
        }
    }

    private func productionSourceFileIdsForPackageValidation() -> Set<String> {
        guard assetReadiness == .runtimePackage, let productionSource = authoring.productionSource else {
            return []
        }
        return Set(
            [
                productionSource.metahumanIdentityFileId,
                productionSource.dnaFileId,
                productionSource.validationReportFileId,
            ] + productionSource.dccSceneFileIds
        )
    }

    private func validateProductionSourceContract(
        fileById: [String: Character3DAssetFile],
        fileKindById: [String: Character3DAssetFileKind],
        outfitIds: Set<String>,
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard let productionSource = authoring.productionSource else {
            issues.append(.missingProductionSourceContract)
            return
        }

        validateProductionSourceFileReference(
            productionSource.metahumanIdentityFileId,
            expectedKind: .metahumanIdentity,
            fileById: fileById,
            fileKindById: fileKindById,
            issues: &issues
        )
        validateProductionSourceFileReference(
            productionSource.dnaFileId,
            expectedKind: .dna,
            fileById: fileById,
            fileKindById: fileKindById,
            issues: &issues
        )
        validateProductionSourceFileReference(
            productionSource.validationReportFileId,
            expectedKind: .validationReport,
            fileById: fileById,
            fileKindById: fileKindById,
            issues: &issues
        )
        if productionSource.dccSceneFileIds.isEmpty {
            issues.append(.missingProductionDCCSceneFiles)
        }
        for fileId in productionSource.dccSceneFileIds {
            validateProductionSourceFileReference(
                fileId,
                expectedKind: .mesh,
                fileById: fileById,
                fileKindById: fileKindById,
                issues: &issues
            )
            if let file = fileById[fileId],
               Self.pathLooksLikeAuthoringProxy(file.path) || Self.identifierLooksLikeAuthoringProxy(file.id) {
                issues.append(.productionDCCSceneMustNotBeAuthoringProxy(fileId: file.id, path: file.path))
            }
        }
        if !productionSource.dccSceneFileIds.contains(authoring.sourceStageFileId) {
            issues.append(.productionSourceStageNotDeclaredInDCCScenes(authoring.sourceStageFileId))
        }
        if productionSource.minimumBlendShapeCount < 52 {
            issues.append(
                .productionBlendShapeCountTooLow(
                    actual: productionSource.minimumBlendShapeCount,
                    minimum: 52
                )
            )
        }

        let declaredChecks = Set(productionSource.requiredValidationChecks)
        for missingCheck in Self.requiredProductionValidationChecks.subtracting(declaredChecks).sorted() {
            issues.append(.missingProductionValidationCheck(missingCheck))
        }
        for outfitId in outfitIds.subtracting(Set(productionSource.requiredOutfitIds)).sorted() {
            issues.append(.missingProductionSourceOutfit(outfitId))
        }
        if productionSource.requiredGroomProfileIds.isEmpty {
            issues.append(.missingProductionGroomProfiles)
        }
        let requiredClothProfiles: Set<String> = ["xianxia_cultivator", "event_520_swimwear"]
        if !requiredClothProfiles.isSubset(of: Set(productionSource.requiredClothProfileIds)) {
            issues.append(.missingProductionClothProfiles)
        }
    }

    private func validateProductionSourceFileReference(
        _ fileId: String,
        expectedKind: Character3DAssetFileKind,
        fileById: [String: Character3DAssetFile],
        fileKindById: [String: Character3DAssetFileKind],
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard let actualKind = fileKindById[fileId], let file = fileById[fileId] else {
            issues.append(.unknownFileReference(fileId))
            return
        }
        if actualKind != expectedKind {
            issues.append(
                .productionSourceFileKindMismatch(
                    fileId: fileId,
                    expected: expectedKind,
                    actual: actualKind
                )
            )
        }
        if file.requiredAtRuntime {
            issues.append(.productionSourceFileMustNotBeRuntime(fileId))
        }
    }

    private func validateProductionValidationReport(
        root: URL,
        fileById: [String: Character3DAssetFile],
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard assetReadiness == .runtimePackage, let productionSource = authoring.productionSource else {
            return
        }
        guard let reportFile = fileById[productionSource.validationReportFileId] else {
            issues.append(.unknownFileReference(productionSource.validationReportFileId))
            return
        }

        let reportURL = root.appendingPathComponent(reportFile.path)
        let report: Character3DProductionValidationReport
        do {
            let reportData = try Data(contentsOf: reportURL)
            report = try JSONDecoder().decode(Character3DProductionValidationReport.self, from: reportData)
        } catch {
            issues.append(.invalidProductionValidationReport(reportFile.id))
            return
        }

        if report.schemaVersion != 1 {
            issues.append(.productionValidationReportSchemaMismatch(report.schemaVersion))
        }
        if report.result != "passed" {
            issues.append(.productionValidationReportNotPassed(report.result))
        }
        if !report.failedChecks.isEmpty {
            issues.append(.productionValidationReportFailedChecks(report.failedChecks.sorted()))
        }
        if report.auditProducer != Self.requiredProductionValidationAuditProducer {
            issues.append(.productionValidationReportAuditProducerMismatch(report.auditProducer))
        }
        if report.sourcePackageReportProducer != Self.requiredProductionSourcePackageReportProducer {
            issues.append(.productionValidationReportSourcePackageProducerMismatch(report.sourcePackageReportProducer))
        }
        if !Self.isValidSHA256(report.sourcePackageReportSha256) {
            issues.append(.productionValidationReportInvalidSourcePackageReportHash(report.sourcePackageReportSha256))
        }
        validateProductionValidationSourceBindings(report, productionSource: productionSource, issues: &issues)

        let passedChecks = Set(report.passedChecks)
        for missingCheck in Self.requiredProductionValidationChecks
            .union(productionSource.requiredValidationChecks)
            .subtracting(passedChecks)
            .sorted() {
            issues.append(.productionValidationReportMissingCheck(missingCheck))
        }

        validateProductionValidationReportDigest(
            fileId: report.sourceStageFileId,
            reportedSHA256: report.sourceStageSha256,
            expectedFileId: authoring.sourceStageFileId,
            fileById: fileById,
            issues: &issues
        )
        validateProductionValidationReportDigest(
            fileId: report.metahumanIdentityFileId,
            reportedSHA256: report.metahumanIdentitySha256,
            expectedFileId: productionSource.metahumanIdentityFileId,
            fileById: fileById,
            issues: &issues
        )
        validateProductionValidationReportDigest(
            fileId: report.dnaFileId,
            reportedSHA256: report.dnaSha256,
            expectedFileId: productionSource.dnaFileId,
            fileById: fileById,
            issues: &issues
        )

        let dccSceneDigests = Dictionary(uniqueKeysWithValues: report.dccSceneFiles.map { ($0.fileId, $0.sha256) })
        for fileId in productionSource.dccSceneFileIds {
            guard let reportedSHA256 = dccSceneDigests[fileId] else {
                issues.append(.productionValidationReportMissingDCCScene(fileId))
                continue
            }
            validateProductionValidationReportDigest(
                fileId: fileId,
                reportedSHA256: reportedSHA256,
                expectedFileId: fileId,
                fileById: fileById,
                issues: &issues
            )
        }

        let runtimeMeshPayloadDigests = Dictionary(
            uniqueKeysWithValues: report.runtimeMeshPayloads.map { ($0.fileId, $0.sha256) }
        )
        for meshLOD in meshLODs {
            guard let runtimeMeshPayloadFileId = meshLOD.runtimeMeshPayloadFileId else {
                continue
            }
            guard let reportedSHA256 = runtimeMeshPayloadDigests[runtimeMeshPayloadFileId] else {
                issues.append(.productionValidationReportMissingRuntimeMeshPayload(runtimeMeshPayloadFileId))
                continue
            }
            validateProductionValidationReportDigest(
                fileId: runtimeMeshPayloadFileId,
                reportedSHA256: reportedSHA256,
                expectedFileId: runtimeMeshPayloadFileId,
                fileById: fileById,
                issues: &issues
            )
        }

        if report.blendShapeCount < max(52, productionSource.minimumBlendShapeCount) {
            issues.append(
                .productionValidationReportBlendShapeCountTooLow(
                    actual: report.blendShapeCount,
                    minimum: max(52, productionSource.minimumBlendShapeCount)
                )
            )
        }
        if report.lodCount < max(1, meshLODs.count) {
            issues.append(
                .productionValidationReportLODCountTooLow(
                    actual: report.lodCount,
                    minimum: max(1, meshLODs.count)
                )
            )
        }
        if report.skinWeightMaxInfluences > 4 {
            issues.append(
                .productionValidationReportSkinInfluenceTooHigh(
                    actual: report.skinWeightMaxInfluences,
                    maximum: 4
                )
            )
        }
        if report.sourceAssetProfile != authoring.sourceAssetProfile.rawValue {
            issues.append(.productionValidationReportSourceAssetProfileMismatch(report.sourceAssetProfile))
        }
        if !Self.productionUEAssetRootIsAllowed(report.ueAssetRoot) {
            issues.append(.productionValidationReportInvalidUEAssetRoot(report.ueAssetRoot))
        }
        let reportAssetPaths = [
            ("skeletalMeshPath", report.skeletalMeshPath),
            ("metahumanIdentityPath", report.metahumanIdentityPath),
            ("dnaPath", report.dnaPath),
            ("controlRigPath", report.controlRigPath),
            ("ikRigPath", report.ikRigPath),
            ("physicsAssetPath", report.physicsAssetPath),
        ]
        for (field, assetPath) in reportAssetPaths where !Self.productionUEAssetPathIsAllowed(assetPath) {
            issues.append(.productionValidationReportInvalidUEAssetPath(field: field, path: assetPath))
        }

        let reportReferenceFileIds = Set(report.referenceFileIds)
        let requiredReferenceFileIds = Set(
            files
                .filter { $0.kind == .referenceImage }
                .map(\.id)
        )
        for referenceFileId in requiredReferenceFileIds.subtracting(reportReferenceFileIds).sorted() {
            issues.append(.productionValidationReportMissingReference(referenceFileId))
        }

        let reportMaterialIds = Set(report.materialIds)
        let manifestMaterialIds = Set(materials.map(\.id))
        for materialId in manifestMaterialIds.subtracting(reportMaterialIds).sorted() {
            issues.append(.productionValidationReportMissingMaterial(materialId))
        }

        var lodReportsById: [String: Character3DProductionValidationLODReport] = [:]
        for lodReport in report.meshLODReports {
            if lodReportsById[lodReport.lodId] != nil {
                issues.append(.productionValidationReportDuplicateMeshLOD(lodReport.lodId))
            } else {
                lodReportsById[lodReport.lodId] = lodReport
            }
        }
        for meshLOD in meshLODs {
            guard let lodReport = lodReportsById[meshLOD.id] else {
                issues.append(.productionValidationReportMissingMeshLOD(meshLOD.id))
                continue
            }
            if lodReport.runtimeMeshPayloadFileId != meshLOD.runtimeMeshPayloadFileId {
                issues.append(
                    .productionValidationReportMeshLODPayloadMismatch(
                        lodId: meshLOD.id,
                        expected: meshLOD.runtimeMeshPayloadFileId ?? "",
                        actual: lodReport.runtimeMeshPayloadFileId
                    )
                )
            }
            validateProductionValidationLODInteger(
                lodId: meshLOD.id,
                field: "lodLevel",
                expected: meshLOD.lodLevel ?? -1,
                actual: lodReport.lodLevel,
                issues: &issues
            )
            validateProductionValidationLODInteger(
                lodId: meshLOD.id,
                field: "vertexCount",
                expected: meshLOD.vertexCount,
                actual: lodReport.vertexCount,
                issues: &issues
            )
            validateProductionValidationLODInteger(
                lodId: meshLOD.id,
                field: "triangleCount",
                expected: meshLOD.triangleCount,
                actual: lodReport.triangleCount,
                issues: &issues
            )
            if lodReport.submeshCount < 1 {
                issues.append(
                    .productionValidationReportSubmeshCountTooLow(
                        lodId: meshLOD.id,
                        actual: lodReport.submeshCount,
                        minimum: 1
                    )
                )
            }
            let lodMaterialIds = Set(lodReport.materialIds)
            let requiredLODMaterialIds = Set(
                outfits
                    .filter { $0.meshLODIds.contains(meshLOD.id) }
                    .flatMap(\.materialIds)
            )
            for materialId in requiredLODMaterialIds.subtracting(lodMaterialIds).sorted() {
                issues.append(.productionValidationReportMissingLODMaterial(lodId: meshLOD.id, materialId: materialId))
            }
        }

        let reportedOutfitIds = Set(report.outfitIds)
        for outfitId in Set(outfits.map(\.id)).union(productionSource.requiredOutfitIds).subtracting(reportedOutfitIds).sorted() {
            issues.append(.productionValidationReportMissingOutfit(outfitId))
        }
        let reportedGroomProfiles = Set(report.groomProfileIds)
        for groomProfileId in Set(productionSource.requiredGroomProfileIds).subtracting(reportedGroomProfiles).sorted() {
            issues.append(.productionValidationReportMissingGroomProfile(groomProfileId))
        }
        validateProductionValidationProfileBindings(
            report.groomProfileBindings,
            field: "groomProfileBindings",
            requiredProfileIds: Set(productionSource.requiredGroomProfileIds),
            issues: &issues
        )
        let reportedClothProfiles = Set(report.clothProfileIds)
        for clothProfileId in Set(productionSource.requiredClothProfileIds).subtracting(reportedClothProfiles).sorted() {
            issues.append(.productionValidationReportMissingClothProfile(clothProfileId))
        }
        validateProductionValidationProfileBindings(
            report.clothProfileBindings,
            field: "clothProfileBindings",
            requiredProfileIds: Set(productionSource.requiredClothProfileIds),
            issues: &issues
        )
    }

    private func validateProductionValidationSourceBindings(
        _ report: Character3DProductionValidationReport,
        productionSource: Character3DProductionSourceContract,
        issues: inout [Character3DAssetValidationIssue]
    ) {
        var sourceFilesById: [String: Character3DProductionValidationSourcePackageFile] = [:]
        for sourceFile in report.sourcePackageFiles {
            if sourceFilesById[sourceFile.fileId] != nil {
                issues.append(.productionValidationReportDuplicateSourcePackageFile(sourceFile.fileId))
            } else {
                sourceFilesById[sourceFile.fileId] = sourceFile
            }
            if !Self.isValidSHA256(sourceFile.sha256) {
                issues.append(.productionValidationReportInvalidSourcePackageFileHash(sourceFile.fileId))
            }
        }

        var bindingsByRole: [String: Character3DProductionValidationSourceAssetBinding] = [:]
        for binding in report.sourceAssetBindings {
            if bindingsByRole[binding.assetRole] != nil {
                issues.append(.productionValidationReportDuplicateSourceAssetBinding(binding.assetRole))
            } else {
                bindingsByRole[binding.assetRole] = binding
            }
            if !Self.productionUEAssetPathIsAllowed(binding.assetPath) {
                issues.append(.productionValidationReportInvalidUEAssetPath(field: "sourceAssetBindings.\(binding.assetRole)", path: binding.assetPath))
            }
            guard let sourceFile = sourceFilesById[binding.sourceFileId] else {
                issues.append(.productionValidationReportSourceAssetBindingUnknownFile(assetRole: binding.assetRole, sourceFileId: binding.sourceFileId))
                continue
            }
            if !Self.isValidSHA256(binding.sourceSha256) || binding.sourceSha256.lowercased() != sourceFile.sha256.lowercased() {
                issues.append(
                    .productionValidationReportSourceAssetBindingHashMismatch(
                        assetRole: binding.assetRole,
                        sourceFileId: binding.sourceFileId,
                        expected: sourceFile.sha256.lowercased(),
                        actual: binding.sourceSha256.lowercased()
                    )
                )
            }
        }

        var expectedRoles: [String: (sourceFileId: String?, kind: String)] = [
            "skeletalMesh": (authoring.sourceStageFileId, "mesh"),
            "metahumanIdentity": (productionSource.metahumanIdentityFileId, "metahumanIdentity"),
            "dna": (productionSource.dnaFileId, "dna"),
            "controlRig": (authoring.sourceStageFileId, "mesh"),
            "ikRig": (authoring.sourceStageFileId, "mesh"),
            "physicsAsset": (authoring.sourceStageFileId, "mesh"),
        ]
        for profileId in productionSource.requiredGroomProfileIds {
            expectedRoles["groomProfile:\(profileId)"] = (nil, "groom")
        }
        for profileId in productionSource.requiredClothProfileIds {
            expectedRoles["clothProfile:\(profileId)"] = (nil, "cloth")
        }

        for (assetRole, expected) in expectedRoles {
            guard let binding = bindingsByRole[assetRole] else {
                issues.append(.productionValidationReportMissingSourceAssetBinding(assetRole))
                continue
            }
            if let expectedSourceFileId = expected.sourceFileId, binding.sourceFileId != expectedSourceFileId {
                issues.append(
                    .productionValidationReportSourceAssetBindingFileMismatch(
                        assetRole: assetRole,
                        expected: expectedSourceFileId,
                        actual: binding.sourceFileId
                    )
                )
            }
            guard let sourceFile = sourceFilesById[binding.sourceFileId] else {
                continue
            }
            if sourceFile.kind != expected.kind {
                issues.append(
                    .productionValidationReportSourceAssetBindingKindMismatch(
                        assetRole: assetRole,
                        expected: expected.kind,
                        actual: sourceFile.kind
                    )
                )
            }
        }
    }

    private func validateProductionValidationProfileBindings(
        _ bindings: [Character3DProductionValidationProfileBinding],
        field: String,
        requiredProfileIds: Set<String>,
        issues: inout [Character3DAssetValidationIssue]
    ) {
        var bindingIds: Set<String> = []
        for binding in bindings {
            if !bindingIds.insert(binding.profileId).inserted {
                issues.append(.productionValidationReportDuplicateProfileBinding(field: field, profileId: binding.profileId))
            }
            if !Self.productionUEAssetPathIsAllowed(binding.assetPath) {
                issues.append(.productionValidationReportInvalidUEAssetPath(field: "\(field).\(binding.profileId)", path: binding.assetPath))
            }
        }
        for missingProfileId in requiredProfileIds.subtracting(bindingIds).sorted() {
            issues.append(.productionValidationReportMissingProfileBinding(field: field, profileId: missingProfileId))
        }
    }

    private func validateProductionValidationLODInteger(
        lodId: String,
        field: String,
        expected: Int,
        actual: Int,
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard expected != actual else { return }
        issues.append(
            .productionValidationReportMeshLODFieldMismatch(
                lodId: lodId,
                field: field,
                expected: expected,
                actual: actual
            )
        )
    }

    private func validateProductionValidationReportDigest(
        fileId: String,
        reportedSHA256: String,
        expectedFileId: String,
        fileById: [String: Character3DAssetFile],
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard fileId == expectedFileId else {
            issues.append(
                .productionValidationReportFileIdMismatch(
                    expected: expectedFileId,
                    actual: fileId
                )
            )
            return
        }
        guard let file = fileById[fileId] else {
            issues.append(.unknownFileReference(fileId))
            return
        }
        guard Self.isValidSHA256(reportedSHA256) else {
            issues.append(.productionValidationReportHashMismatch(
                fileId: fileId,
                expected: file.sha256.lowercased(),
                actual: reportedSHA256
            ))
            return
        }
        if reportedSHA256.lowercased() != file.sha256.lowercased() {
            issues.append(.productionValidationReportHashMismatch(
                fileId: fileId,
                expected: file.sha256.lowercased(),
                actual: reportedSHA256.lowercased()
            ))
        }
    }

    private static func validateRuntimeFileContract(
        _ file: Character3DAssetFile,
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard let contract = runtimePayloadContract(for: file.kind) else {
            issues.append(.runtimeFileKindNotAllowed(fileId: file.id, kind: file.kind))
            return
        }

        let actualExtension = URL(fileURLWithPath: file.path).pathExtension.lowercased()
        if !contract.extensions.contains(actualExtension) {
            issues.append(
                .runtimeFileExtensionMismatch(
                    fileId: file.id,
                    path: file.path,
                    kind: file.kind,
                    expectedExtensions: contract.extensions
                )
            )
        }

        if file.sizeBytes < contract.minimumBytes {
            issues.append(
                .runtimeFileSizeBelowProductionMinimum(
                    fileId: file.id,
                    kind: file.kind,
                    minimumBytes: contract.minimumBytes,
                    actualBytes: file.sizeBytes
                )
            )
        }
    }

    private static func validateRuntimeFileHeader(
        _ file: Character3DAssetFile,
        data: Data
    ) throws {
        guard let contract = runtimePayloadContract(for: file.kind) else { return }
        guard contract.headerMatches(data) else {
            throw Character3DAssetManifestError.runtimeFileHeaderMismatch(
                path: file.path,
                kind: file.kind,
                expected: contract.expectedHeaderDescription,
                actualPrefixHex: prefixHex(data, count: 16)
            )
        }
    }

    private static func runtimePayloadContract(
        for kind: Character3DAssetFileKind
    ) -> Character3DRuntimePayloadContract? {
        switch kind {
        case .mesh, .skeleton, .cloth, .animation:
            return Character3DRuntimePayloadContract(
                extensions: ["usdc"],
                minimumBytes: 4_096,
                expectedHeaderDescription: "binary USD crate"
            ) { data in
                payload(data, hasPrefix: Data("PXR-USDC".utf8))
            }
        case .meshPayload:
            return Character3DRuntimePayloadContract(
                extensions: ["dfcmesh"],
                minimumBytes: 512,
                expectedHeaderDescription: "DFC 3D mesh payload"
            ) { data in
                payload(data, hasPrefix: Data("DFC3D-MESH-V1\n".utf8))
            }
        case .texture:
            return Character3DRuntimePayloadContract(
                extensions: ["ktx2"],
                minimumBytes: 128,
                expectedHeaderDescription: "KTX2"
            ) { data in
                payload(data, hasPrefix: Data([0xAB, 0x4B, 0x54, 0x58, 0x20, 0x32, 0x30, 0xBB, 0x0D, 0x0A, 0x1A, 0x0A]))
            }
        case .groom:
            return Character3DRuntimePayloadContract(
                extensions: ["abc"],
                minimumBytes: 4_096,
                expectedHeaderDescription: "Alembic"
            ) { data in
                payload(data, hasPrefix: Data([0x89, 0x48, 0x44, 0x46, 0x0D, 0x0A, 0x1A, 0x0A]))
                    || Data(data.prefix(128)).range(of: Data("Ogawa".utf8)) != nil
            }
        case .metahumanIdentity, .dna, .validationReport, .referenceImage:
            return nil
        }
    }

    private static func prefixHex(_ data: Data, count: Int) -> String {
        data.prefix(count).map { String(format: "%02x", $0) }.joined()
    }

    private static func payload(_ data: Data, hasPrefix prefix: Data) -> Bool {
        guard data.count >= prefix.count else { return false }
        return Data(data.prefix(prefix.count)) == prefix
    }

    private func validateFileReference(
        _ fileId: String,
        fileIds: Set<String>,
        issues: inout [Character3DAssetValidationIssue]
    ) {
        if !fileIds.contains(fileId) {
            issues.append(.unknownFileReference(fileId))
        }
    }

    private func validateTypedOutfitFileReference(
        _ fileId: String,
        outfitId: String,
        expectedKind: Character3DAssetFileKind,
        fileKindById: [String: Character3DAssetFileKind],
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard let actualKind = fileKindById[fileId] else {
            issues.append(.unknownOutfitFileReference(fileId))
            return
        }
        if actualKind != expectedKind {
            issues.append(
                .outfitFileKindMismatch(
                    outfitId: outfitId,
                    fileId: fileId,
                    expected: expectedKind,
                    actual: actualKind
                )
            )
        }
    }

    private func validateTypedMeshPayloadFileReference(
        _ fileId: String,
        lodId: String,
        fileKindById: [String: Character3DAssetFileKind],
        issues: inout [Character3DAssetValidationIssue]
    ) {
        guard let actualKind = fileKindById[fileId] else {
            issues.append(.unknownFileReference(fileId))
            return
        }
        if actualKind != .meshPayload {
            issues.append(
                .meshRuntimePayloadFileKindMismatch(
                    lodId: lodId,
                    fileId: fileId,
                    actual: actualKind
                )
            )
        }
    }

    private static func isValidSHA256(_ value: String) -> Bool {
        guard value.count == 64 else { return false }
        return value.allSatisfy { character in
            character.isNumber || ("a"..."f").contains(character.lowercased())
        }
    }

    private static func pathLooksLikePublicityBackground(_ path: String) -> Bool {
        let lowered = path.lowercased()
        return lowered.contains("background") || lowered.contains("publicity") || lowered.contains("poster")
    }

    private static func pathLooksLikeAuthoringProxy(_ path: String) -> Bool {
        let lowered = path.lowercased()
        return lowered.contains("proxy")
            || lowered.contains("preview")
            || lowered.contains("usdassets")
            || lowered.contains("authoring")
            || lowered.contains("authoringproxy")
            || lowered.contains("authoring_proxy")
            || lowered.contains("previewproxy")
            || lowered.contains("preview_proxy")
            || lowered.contains("procedural")
    }

    private static func identifierLooksLikeAuthoringProxy(_ id: String) -> Bool {
        let lowered = id.lowercased()
        return lowered.contains("proxy")
            || lowered.contains("preview")
            || lowered.contains("usdassets")
            || lowered.contains("authoring")
            || lowered.contains("authoring_proxy")
            || lowered.contains("authoringproxy")
            || lowered.contains("preview_proxy")
            || lowered.contains("procedural")
    }

    private static func isProductionDCC(_ value: String) -> Bool {
        let normalized = value
            .trimmingCharacters(in: .whitespacesAndNewlines)
            .lowercased()
        return normalized.contains("metahuman")
            || normalized.contains("maya")
            || normalized.contains("blender")
            || normalized.contains("zbrush")
    }

    private static func productionUEAssetRootIsAllowed(_ value: String) -> Bool {
        let allowedRoots = [
            "/Game/Characters/LiQingran/MetaHuman",
            "/Game/Characters/LiQingran/Runtime",
        ]
        return !pathLooksLikeAuthoringProxy(value) && allowedRoots.contains { root in
            value == root || value.hasPrefix("\(root)/")
        }
    }

    private static func productionUEAssetPathIsAllowed(_ value: String) -> Bool {
        productionUEAssetRootIsAllowed(value)
    }

    private static func pathIsUnsafe(_ path: String) -> Bool {
        if path.hasPrefix("/") { return true }
        return path.split(separator: "/").contains("..")
    }

    private static let requiredProductionValidationChecks: Set<String> = [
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
    ]

    private static let requiredProductionValidationAuditProducer = "ValidateProductionDCCAssets.unrealEditorAudit"
    private static let requiredProductionSourcePackageReportProducer = "ValidateProductionSourcePackage.py"
}

public enum Character3DAssetReadiness: String, Codable, Sendable, Equatable {
    case authoringPreview
    case runtimePackage
}

public enum Character3DAgeProfile: String, Codable, Sendable, Equatable {
    case adult
}

public struct Character3DRuntimeContract: Codable, Sendable, Equatable {
    public let baselineMetalVersion: Int
    public let optionalMetalVersion: Int
    public let allowsProceduralFallback: Bool
    public let requiresFailClosedAssets: Bool
    public let targetFPSOnM1M2: Int

    public func decision(for profile: Character3DMetalRuntimeProfile) throws -> Character3DMetalRuntimeDecision {
        guard profile.supportsMetal3Family else {
            throw Character3DMetalRuntimeIssue.metal3FamilyUnsupported
        }

        if baselineMetalVersion > 3 {
            guard profile.supportsMetal4Family, profile.operatingSystemMajorVersion >= 26 else {
                throw Character3DMetalRuntimeIssue.baselineMetalVersionUnsupported(
                    required: baselineMetalVersion,
                    operatingSystemMajorVersion: profile.operatingSystemMajorVersion
                )
            }
        }

        let metal4Available = optionalMetalVersion >= 4
            && profile.supportsMetal4Family
            && profile.operatingSystemMajorVersion >= 26

        return Character3DMetalRuntimeDecision(
            mode: metal4Available ? .metal4Enhanced : .metal3Baseline,
            baselineMetalVersion: baselineMetalVersion,
            optionalMetalVersion: optionalMetalVersion,
            optionalMetal4Enabled: metal4Available
        )
    }
}

public struct Character3DMetalRuntimeProfile: Sendable, Equatable {
    public let supportsMetal3Family: Bool
    public let supportsMetal4Family: Bool
    public let operatingSystemMajorVersion: Int

    public init(
        supportsMetal3Family: Bool,
        supportsMetal4Family: Bool,
        operatingSystemMajorVersion: Int
    ) {
        self.supportsMetal3Family = supportsMetal3Family
        self.supportsMetal4Family = supportsMetal4Family
        self.operatingSystemMajorVersion = operatingSystemMajorVersion
    }
}

public struct Character3DMetalRuntimeDecision: Sendable, Equatable {
    public let mode: Character3DMetalRuntimeMode
    public let baselineMetalVersion: Int
    public let optionalMetalVersion: Int
    public let optionalMetal4Enabled: Bool

    public init(
        mode: Character3DMetalRuntimeMode,
        baselineMetalVersion: Int,
        optionalMetalVersion: Int,
        optionalMetal4Enabled: Bool
    ) {
        self.mode = mode
        self.baselineMetalVersion = baselineMetalVersion
        self.optionalMetalVersion = optionalMetalVersion
        self.optionalMetal4Enabled = optionalMetal4Enabled
    }
}

public enum Character3DMetalRuntimeMode: String, Sendable, Equatable {
    case metal3Baseline
    case metal4Enhanced
}

public enum Character3DMetalRuntimeIssue: Error, Sendable, Equatable {
    case metal3FamilyUnsupported
    case baselineMetalVersionUnsupported(required: Int, operatingSystemMajorVersion: Int)
}

public struct Character3DAuthoringContract: Codable, Sendable, Equatable {
    public let primaryDCC: String
    public let sourceAssetProfile: Character3DAuthoringSourceProfile
    public let ueProjectRelativePath: String
    public let previewMap: String
    public let sourceStageFileId: String
    public let sourceStagePrimPath: String
    public let requiredTurntableSeconds: Int
    public let requiredPreviewCaptures: [String]
    public let requiredOutfitPreviews: [String]
    public let requiredPlugins: [String]
    public let productionSource: Character3DProductionSourceContract?
}

public enum Character3DAuthoringSourceProfile: String, Codable, Sendable, Equatable {
    case authoringProxy
    case metahumanDCC
}

public struct Character3DProductionSourceContract: Codable, Sendable, Equatable {
    public let metahumanIdentityFileId: String
    public let dnaFileId: String
    public let validationReportFileId: String
    public let dccSceneFileIds: [String]
    public let minimumBlendShapeCount: Int
    public let requiredValidationChecks: [String]
    public let requiredOutfitIds: [String]
    public let requiredGroomProfileIds: [String]
    public let requiredClothProfileIds: [String]
}

private struct Character3DProductionValidationReport: Decodable {
    let schemaVersion: Int
    let auditProducer: String
    let sourcePackageReportProducer: String
    let sourcePackageReportSha256: String
    let sourcePackageFiles: [Character3DProductionValidationSourcePackageFile]
    let sourceAssetBindings: [Character3DProductionValidationSourceAssetBinding]
    let result: String
    let sourceAssetProfile: String
    let ueAssetRoot: String
    let skeletalMeshPath: String
    let metahumanIdentityPath: String
    let dnaPath: String
    let controlRigPath: String
    let ikRigPath: String
    let physicsAssetPath: String
    let sourceStageFileId: String
    let sourceStageSha256: String
    let metahumanIdentityFileId: String
    let metahumanIdentitySha256: String
    let dnaFileId: String
    let dnaSha256: String
    let dccSceneFiles: [Character3DProductionValidationReportFileDigest]
    let runtimeMeshPayloads: [Character3DProductionValidationReportFileDigest]
    let referenceFileIds: [String]
    let materialIds: [String]
    let meshLODReports: [Character3DProductionValidationLODReport]
    let passedChecks: [String]
    let failedChecks: [String]
    let blendShapeCount: Int
    let lodCount: Int
    let skinWeightMaxInfluences: Int
    let outfitIds: [String]
    let groomProfileIds: [String]
    let clothProfileIds: [String]
    let groomProfileBindings: [Character3DProductionValidationProfileBinding]
    let clothProfileBindings: [Character3DProductionValidationProfileBinding]
}

private struct Character3DProductionValidationReportFileDigest: Decodable {
    let fileId: String
    let sha256: String
}

private struct Character3DProductionValidationSourcePackageFile: Decodable {
    let fileId: String
    let kind: String
    let sha256: String
}

private struct Character3DProductionValidationSourceAssetBinding: Decodable {
    let assetRole: String
    let assetPath: String
    let sourceFileId: String
    let sourceSha256: String
}

private struct Character3DProductionValidationProfileBinding: Decodable {
    let profileId: String
    let assetPath: String
}

private struct Character3DProductionValidationLODReport: Decodable {
    let lodId: String
    let runtimeMeshPayloadFileId: String
    let lodLevel: Int
    let vertexCount: Int
    let triangleCount: Int
    let submeshCount: Int
    let materialIds: [String]
}

public struct Character3DAssetFile: Codable, Sendable, Equatable {
    public let id: String
    public let path: String
    public let sha256: String
    public let sizeBytes: Int64
    public let kind: Character3DAssetFileKind
    public let requiredAtRuntime: Bool
}

public enum Character3DAssetFileKind: String, Codable, Sendable, Equatable {
    case mesh
    case meshPayload
    case skeleton
    case texture
    case groom
    case cloth
    case animation
    case metahumanIdentity
    case dna
    case validationReport
    case referenceImage
}

public struct Character3DSkeletonContract: Codable, Sendable, Equatable {
    public let fileId: String
    public let rootJoint: String
    public let jointCount: Int
    public let inverseBindPoseFileId: String
}

public struct Character3DMeshLOD: Codable, Sendable, Equatable {
    public let id: String
    public let fileId: String
    public let runtimeMeshPayloadFileId: String?
    public let lodLevel: Int?
    public let vertexCount: Int
    public let triangleCount: Int
    public let screenCoverageThreshold: Float

    public init(
        id: String,
        fileId: String,
        runtimeMeshPayloadFileId: String? = nil,
        lodLevel: Int? = nil,
        vertexCount: Int,
        triangleCount: Int,
        screenCoverageThreshold: Float
    ) {
        self.id = id
        self.fileId = fileId
        self.runtimeMeshPayloadFileId = runtimeMeshPayloadFileId
        self.lodLevel = lodLevel
        self.vertexCount = vertexCount
        self.triangleCount = triangleCount
        self.screenCoverageThreshold = screenCoverageThreshold
    }
}

public struct Character3DMaterialSlot: Codable, Sendable, Equatable {
    public let id: String
    public let surface: Character3DMaterialSurface
    public let albedoFileId: String
    public let normalFileId: String
    public let roughnessFileId: String
    public let metallicFileId: String?
    public let aoFileId: String
}

public enum Character3DMaterialSurface: String, Codable, Sendable, Equatable {
    case skin
    case lip
    case eye
    case hair
    case cloth
    case metal
    case jade
    case weapon
    case wood
}

public struct Character3DOutfit: Codable, Sendable, Equatable {
    public let id: String
    public let displayName: String
    public let role: Character3DOutfitRole
    public let eventTag: String?
    public let meshLODIds: [String]
    public let materialIds: [String]
    public let requiredClothFileIds: [String]
    public let requiredGroomFileIds: [String]
    public let requiredAccessories: [String]
}

public enum Character3DOutfitRole: String, Codable, Sendable, Equatable {
    case defaultCostume
    case eventSkin
}

public struct Character3DAccessory: Codable, Sendable, Equatable {
    public let id: String
    public let kind: Character3DAccessoryKind
    public let fileId: String
}

public enum Character3DAccessoryKind: String, Codable, Sendable, Equatable {
    case hairpin
    case earring
    case weapon
    case instrument
}

public struct Character3DAssetBudgets: Codable, Sendable, Equatable {
    public let maxDownloadBytes: Int64
    public let maxResidentMemoryMB: Int
}

public enum Character3DAssetValidationIssue: Sendable, Equatable {
    case unsupportedSchemaVersion(Int)
    case missingCharacterId
    case nonAdultCharacterProfile
    case metalBaselineTooLow(Int)
    case optionalMetalBelowBaseline
    case proceduralFallbackNotAllowed
    case failClosedAssetsRequired
    case targetFPSBelowM1M2Baseline(Int)
    case runtimePackageRequired(Character3DAssetReadiness)
    case missingPreviewCapture(String)
    case missingOutfitPreview(String)
    case unknownOutfitPreviewReference(String)
    case turntableTooShort(Int)
    case missingAuthoringPlugin(String)
    case duplicateFileIds
    case emptyFilePath(String)
    case invalidSHA256(String)
    case invalidFileSize(String)
    case unsafeAssetPath(path: String)
    case publicityBackgroundInRuntimeAsset(path: String)
    case runtimeFileKindNotAllowed(fileId: String, kind: Character3DAssetFileKind)
    case runtimeFileExtensionMismatch(
        fileId: String,
        path: String,
        kind: Character3DAssetFileKind,
        expectedExtensions: [String]
    )
    case runtimeFileSizeBelowProductionMinimum(
        fileId: String,
        kind: Character3DAssetFileKind,
        minimumBytes: Int64,
        actualBytes: Int64
    )
    case unknownFileReference(String)
    case authoringSourceStageFileKindMismatch(fileId: String, actual: Character3DAssetFileKind)
    case invalidAuthoringSourceStagePrimPath(String)
    case productionSourceAssetProfileRequired(Character3DAuthoringSourceProfile)
    case productionPrimaryDCCMustBeExternal(String)
    case productionSourceStageMustNotBeAuthoringProxy(fileId: String, path: String)
    case missingProductionSourceContract
    case productionSourceFileKindMismatch(
        fileId: String,
        expected: Character3DAssetFileKind,
        actual: Character3DAssetFileKind
    )
    case productionSourceFileMustNotBeRuntime(String)
    case missingProductionDCCSceneFiles
    case productionDCCSceneMustNotBeAuthoringProxy(fileId: String, path: String)
    case productionSourceStageNotDeclaredInDCCScenes(String)
    case productionBlendShapeCountTooLow(actual: Int, minimum: Int)
    case missingProductionValidationCheck(String)
    case missingProductionSourceOutfit(String)
    case missingProductionGroomProfiles
    case missingProductionClothProfiles
    case invalidProductionValidationReport(String)
    case productionValidationReportSchemaMismatch(Int)
    case productionValidationReportNotPassed(String)
    case productionValidationReportFailedChecks([String])
    case productionValidationReportAuditProducerMismatch(String)
    case productionValidationReportSourcePackageProducerMismatch(String)
    case productionValidationReportInvalidSourcePackageReportHash(String)
    case productionValidationReportDuplicateSourcePackageFile(String)
    case productionValidationReportInvalidSourcePackageFileHash(String)
    case productionValidationReportMissingSourceAssetBinding(String)
    case productionValidationReportDuplicateSourceAssetBinding(String)
    case productionValidationReportSourceAssetBindingUnknownFile(assetRole: String, sourceFileId: String)
    case productionValidationReportSourceAssetBindingFileMismatch(assetRole: String, expected: String, actual: String)
    case productionValidationReportSourceAssetBindingHashMismatch(assetRole: String, sourceFileId: String, expected: String, actual: String)
    case productionValidationReportSourceAssetBindingKindMismatch(assetRole: String, expected: String, actual: String)
    case productionValidationReportMissingCheck(String)
    case productionValidationReportFileIdMismatch(expected: String, actual: String)
    case productionValidationReportHashMismatch(fileId: String, expected: String, actual: String)
    case productionValidationReportMissingDCCScene(String)
    case productionValidationReportMissingRuntimeMeshPayload(String)
    case productionValidationReportBlendShapeCountTooLow(actual: Int, minimum: Int)
    case productionValidationReportLODCountTooLow(actual: Int, minimum: Int)
    case productionValidationReportSkinInfluenceTooHigh(actual: Int, maximum: Int)
    case productionValidationReportSourceAssetProfileMismatch(String)
    case productionValidationReportInvalidUEAssetRoot(String)
    case productionValidationReportInvalidUEAssetPath(field: String, path: String)
    case productionValidationReportMissingReference(String)
    case productionValidationReportMissingMaterial(String)
    case productionValidationReportMissingMeshLOD(String)
    case productionValidationReportDuplicateMeshLOD(String)
    case productionValidationReportMeshLODPayloadMismatch(lodId: String, expected: String, actual: String)
    case productionValidationReportMeshLODFieldMismatch(lodId: String, field: String, expected: Int, actual: Int)
    case productionValidationReportSubmeshCountTooLow(lodId: String, actual: Int, minimum: Int)
    case productionValidationReportMissingLODMaterial(lodId: String, materialId: String)
    case productionValidationReportMissingOutfit(String)
    case productionValidationReportMissingGroomProfile(String)
    case productionValidationReportMissingClothProfile(String)
    case productionValidationReportMissingProfileBinding(field: String, profileId: String)
    case productionValidationReportDuplicateProfileBinding(field: String, profileId: String)
    case skeletonJointCountTooLow(Int)
    case duplicateMeshLODIds
    case missingRuntimeMeshPayload(String)
    case missingMeshLODLevel(String)
    case invalidMeshLODLevel(String)
    case meshRuntimePayloadFileKindMismatch(lodId: String, fileId: String, actual: Character3DAssetFileKind)
    case invalidMeshLODGeometry(String)
    case invalidScreenCoverage(String)
    case duplicateMaterialIds
    case missingRequiredMaterialSlot(String)
    case missingRequiredOutfitRole(Character3DOutfitRole)
    case unknownMeshLODReference(String)
    case unknownMaterialReference(String)
    case missingOutfitClothBinding(String)
    case missingOutfitGroomBinding(String)
    case unknownOutfitFileReference(String)
    case outfitFileKindMismatch(
        outfitId: String,
        fileId: String,
        expected: Character3DAssetFileKind,
        actual: Character3DAssetFileKind
    )
    case unknownAccessoryReference(String)
    case missing520EventTag(String)
    case invalidDownloadBudget
    case invalidResidentMemoryBudget
    case residentMemoryBudgetTooHigh(Int)
}

public enum Character3DAssetManifestError: Error, Sendable, Equatable {
    case invalidManifest([Character3DAssetValidationIssue])
    case missingRequiredFile(String)
    case fileSizeMismatch(path: String, expected: Int64, actual: Int64)
    case runtimeFileHeaderMismatch(
        path: String,
        kind: Character3DAssetFileKind,
        expected: String,
        actualPrefixHex: String
    )
    case sha256Mismatch(path: String, expected: String, actual: String)
}

private struct Character3DRuntimePayloadContract {
    let extensions: [String]
    let minimumBytes: Int64
    let expectedHeaderDescription: String
    let headerMatches: (Data) -> Bool
}
