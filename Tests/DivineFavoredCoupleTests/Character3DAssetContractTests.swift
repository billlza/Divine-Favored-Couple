import CryptoKit
import Metal
import XCTest
@testable import DivineFavoredCoupleApp
@testable import GameKernel

final class Character3DAssetContractTests: XCTestCase {
    func testCheckedInLiQingranManifestDefinesDefaultAnd520SkinContract() throws {
        let manifestURL = checkedInManifestURL()
        let data = try Data(contentsOf: manifestURL)
        let manifest = try JSONDecoder().decode(Character3DAssetManifest.self, from: data)

        XCTAssertEqual(manifest.characterId, "li_qingran")
        XCTAssertEqual(manifest.assetReadiness, .authoringPreview)
        XCTAssertEqual(Set(manifest.outfits.map(\.role)), [.defaultCostume, .eventSkin])
        XCTAssertEqual(manifest.authoring.ueProjectRelativePath, "LiQingran/LiQingran.uproject")
        XCTAssertTrue(manifest.authoring.previewMap.contains("Turntable"))
        XCTAssertEqual(manifest.authoring.sourceAssetProfile, .authoringProxy)
        XCTAssertEqual(manifest.authoring.sourceStageFileId, "authoring_proxy_usda")
        XCTAssertEqual(manifest.authoring.sourceStagePrimPath, "/LiQingran")
        XCTAssertTrue(Set(manifest.materials.map(\.id)).isSuperset(of: Self.requiredFineMaterialIds))
        XCTAssertTrue(manifest.files.contains { $0.id == "authoring_proxy_usda" && !$0.requiredAtRuntime })
        XCTAssertTrue(manifest.validationIssues().isEmpty)
        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: temporaryRuntimeRoot())) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid manifest, got \(error)")
            }
            XCTAssertTrue(issues.contains(.runtimePackageRequired(.authoringPreview)))
        }
    }

    func testRuntimePackageGateRejectsCheckedInAuthoringPreview() throws {
        let gate = Character3DRuntimePackageGate()

        XCTAssertThrowsError(
            try gate.loadValidatedPackage(
                manifestURL: checkedInManifestURL(),
                assetRoot: repoRoot()
            )
        ) { error in
            guard case Character3DRuntimePackageGateError.invalidRuntimePackage(.invalidManifest(let issues)) = error else {
                return XCTFail("Expected invalid runtime package, got \(error)")
            }
            XCTAssertTrue(issues.contains(.runtimePackageRequired(.authoringPreview)))
        }
    }

    func testLiQingranProductionManifestAcceptsAdultBaseAndIndependent520Skin() throws {
        let manifest = try decodeManifest(validManifestJSON())

        XCTAssertEqual(manifest.characterId, "li_qingran")
        XCTAssertEqual(manifest.ageProfile, .adult)
        XCTAssertEqual(manifest.runtime.baselineMetalVersion, 3)
        XCTAssertEqual(manifest.runtime.optionalMetalVersion, 4)
        XCTAssertFalse(manifest.runtime.allowsProceduralFallback)
        XCTAssertTrue(manifest.runtime.requiresFailClosedAssets)
        XCTAssertEqual(manifest.authoring.sourceAssetProfile, .metahumanDCC)
        XCTAssertEqual(manifest.authoring.sourceStageFileId, "source_metahuman_usdc")
        XCTAssertTrue(Set(manifest.materials.map(\.id)).isSuperset(of: Self.requiredFineMaterialIds))
        XCTAssertTrue(manifest.validationIssues().isEmpty)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        try writeRequiredRuntimeFiles(for: manifest, root: root)
        XCTAssertNoThrow(try manifest.requireValidForProduction(root: root))
    }

    func testRuntimePackageGateAcceptsOnlyVerifiedRuntimeFiles() throws {
        let manifest = try decodeManifest(validManifestJSON())
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root.appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let manifestData = Data(validManifestJSON().utf8)
        try manifestData.write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root)

        let descriptor = try Character3DRuntimePackageGate().loadValidatedPackage(
            manifestURL: manifestURL,
            assetRoot: root
        )

        XCTAssertEqual(descriptor.characterId, "li_qingran")
        XCTAssertEqual(descriptor.manifestSHA256, Self.sha256Hex(manifestData))
        XCTAssertEqual(descriptor.outfitIds, ["xianxia_cultivator", "event_520_swimwear"])
        XCTAssertEqual(descriptor.runtimeFiles.map(\.id), [
            "body_lod0_usd",
            "body_lod0_mesh_payload",
            "skeleton_usd",
            "skin_albedo",
            "hair_groom",
            "cloth_xianxia",
            "cloth_520"
        ])
        XCTAssertEqual(descriptor.requiredRuntimeFileCount, 7)
        XCTAssertGreaterThan(descriptor.requiredRuntimeBytes, 0)
    }

    func testRuntimePackageGateRejectsMissingProductionSourceFileEvenWhenRuntimeFilesExist() throws {
        let manifest = try decodeManifest(validManifestJSON())
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root.appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try Data(validManifestJSON().utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root, excludingFileIds: ["metahuman_dna"])

        XCTAssertThrowsError(
            try Character3DRuntimePackageGate().loadValidatedPackage(
                manifestURL: manifestURL,
                assetRoot: root
            )
        ) { error in
            guard case Character3DRuntimePackageGateError.invalidRuntimePackage(
                .missingRequiredFile(let path)
            ) = error else {
                return XCTFail("Expected missing production source file rejection, got \(error)")
            }
            XCTAssertEqual(path, "Characters/LiQingran/Source/MetaHuman/LiQingran.dna")
        }
    }

    func testRuntimePackageGateRejectsTinyPlaceholderRuntimePayloadEvenWhenManifestMatches() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        let placeholderPayload = Data("li-qingran-body-lod0".utf8)
        runtimeFixtureData["body_lod0_usd"] = placeholderPayload
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root.appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try Data(manifestJSON.utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(
            try Character3DRuntimePackageGate().loadValidatedPackage(
                manifestURL: manifestURL,
                assetRoot: root
            )
        ) { error in
            guard case Character3DRuntimePackageGateError.invalidRuntimePackage(
                .invalidManifest(let issues)
            ) = error else {
                return XCTFail("Expected tiny payload rejection, got \(error)")
            }
            XCTAssertTrue(
                issues.contains(
                    .runtimeFileSizeBelowProductionMinimum(
                        fileId: "body_lod0_usd",
                        kind: .mesh,
                        minimumBytes: 4_096,
                        actualBytes: Int64(placeholderPayload.count)
                    )
                )
            )
        }
    }

    func testRuntimePackageGateRejectsTexturePayloadWithInvalidKTX2Identifier() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        runtimeFixtureData["skin_albedo"] = Self.runtimePayload(
            header: Data("not-a-ktx2-texture".utf8),
            fillByte: 0x54
        )
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root.appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try Data(manifestJSON.utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(
            try Character3DRuntimePackageGate().loadValidatedPackage(
                manifestURL: manifestURL,
                assetRoot: root
            )
        ) { error in
            guard case Character3DRuntimePackageGateError.invalidRuntimePackage(
                .runtimeFileHeaderMismatch(
                    path: let path,
                    kind: let kind,
                    expected: let expected,
                    actualPrefixHex: let actualPrefixHex
                )
            ) = error else {
                return XCTFail("Expected KTX2 magic rejection, got \(error)")
            }
            XCTAssertEqual(path, "Characters/LiQingran/Textures/skin_base_albedo.ktx2")
            XCTAssertEqual(kind, .texture)
            XCTAssertEqual(expected, "KTX2")
            XCTAssertEqual(actualPrefixHex, "6e6f742d612d6b7478322d7465787475")
        }
    }

    func testRuntimePackageGateRejectsMeshPayloadWithInvalidMagic() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        runtimeFixtureData["body_lod0_mesh_payload"] = Self.runtimePayload(
            header: Data("not-a-dfc-mesh".utf8),
            fillByte: 0x4D,
            minimumSize: 512
        )
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root.appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try Data(manifestJSON.utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(
            try Character3DRuntimePackageGate().loadValidatedPackage(
                manifestURL: manifestURL,
                assetRoot: root
            )
        ) { error in
            guard case Character3DRuntimePackageGateError.invalidRuntimePackage(
                .runtimeFileHeaderMismatch(
                    path: let path,
                    kind: let kind,
                    expected: let expected,
                    actualPrefixHex: let actualPrefixHex
                )
            ) = error else {
                return XCTFail("Expected DFC mesh payload magic rejection, got \(error)")
            }
            XCTAssertEqual(path, "Characters/LiQingran/Meshes/body_lod0.dfcmesh")
            XCTAssertEqual(kind, .meshPayload)
            XCTAssertEqual(expected, "DFC 3D mesh payload")
            XCTAssertEqual(actualPrefixHex, "6e6f742d612d6466632d6d6573684d4d")
        }
    }

    func testRuntimePackageGateRecordsMetal3BaselineDecision() throws {
        let manifest = try decodeManifest(validManifestJSON())
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root.appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try Data(validManifestJSON().utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root)

        let descriptor = try Character3DRuntimePackageGate().loadValidatedPackage(
            manifestURL: manifestURL,
            assetRoot: root,
            metalProfile: Character3DMetalRuntimeProfile(
                supportsMetal3Family: true,
                supportsMetal4Family: false,
                operatingSystemMajorVersion: 15
            )
        )

        XCTAssertEqual(descriptor.metalRuntimeDecision?.mode, .metal3Baseline)
        XCTAssertEqual(descriptor.metalRuntimeDecision?.optionalMetal4Enabled, false)
    }

    func testMetal4EnhancementRequiresMacOS26AndMetal4Family() throws {
        let manifest = try decodeManifest(validManifestJSON())

        let preTahoeDecision = try manifest.runtime.decision(
            for: Character3DMetalRuntimeProfile(
                supportsMetal3Family: true,
                supportsMetal4Family: true,
                operatingSystemMajorVersion: 25
            )
        )
        XCTAssertEqual(preTahoeDecision.mode, .metal3Baseline)
        XCTAssertFalse(preTahoeDecision.optionalMetal4Enabled)

        let tahoeDecision = try manifest.runtime.decision(
            for: Character3DMetalRuntimeProfile(
                supportsMetal3Family: true,
                supportsMetal4Family: true,
                operatingSystemMajorVersion: 26
            )
        )
        XCTAssertEqual(tahoeDecision.mode, .metal4Enhanced)
        XCTAssertTrue(tahoeDecision.optionalMetal4Enabled)
    }

    func testRuntimePackageGateRejectsDeviceWithoutMetal3Family() throws {
        let manifest = try decodeManifest(validManifestJSON())
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root.appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        try Data(validManifestJSON().utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root)

        XCTAssertThrowsError(
            try Character3DRuntimePackageGate().loadValidatedPackage(
                manifestURL: manifestURL,
                assetRoot: root,
                metalProfile: Character3DMetalRuntimeProfile(
                    supportsMetal3Family: false,
                    supportsMetal4Family: false,
                    operatingSystemMajorVersion: 15
                )
            )
        ) { error in
            guard case Character3DRuntimePackageGateError.unsupportedMetalRuntime(.metal3FamilyUnsupported) = error else {
                return XCTFail("Expected Metal 3 family rejection, got \(error)")
            }
        }
    }

    func testProductionRendererDoesNotUseProceduralLiQingran3DSource() throws {
        let root = repoRoot()
        let rendererSource = try String(contentsOf: root
            .appendingPathComponent("Sources")
            .appendingPathComponent("DivineFavoredCoupleApp")
            .appendingPathComponent("Rendering")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Character3DRenderer.swift"), encoding: .utf8)
        let metalViewSource = try String(contentsOf: root
            .appendingPathComponent("Sources")
            .appendingPathComponent("DivineFavoredCoupleApp")
            .appendingPathComponent("Rendering")
            .appendingPathComponent("MetalView.swift"), encoding: .utf8)

        XCTAssertFalse(rendererSource.contains("ProceduralMeshGenerator"))
        XCTAssertFalse(rendererSource.contains("regenerateMeshes"))
        XCTAssertFalse(metalViewSource.contains("LiQingranWorldMeshFactory"))
        XCTAssertFalse(metalViewSource.contains("liQingranWorldMeshParts"))
        XCTAssertFalse(metalViewSource.contains("liQingranReferenceRelief"))
        XCTAssertFalse(metalViewSource.contains("realistic-proportioned silhouette"))
    }

    func testRenderStateMarksLiQingranReadyOnlyAfterRuntimeLoaderAndRendererConstruction() throws {
        let source = try String(contentsOf: repoRoot()
            .appendingPathComponent("Sources")
            .appendingPathComponent("DivineFavoredCoupleApp")
            .appendingPathComponent("Rendering")
            .appendingPathComponent("RenderState.swift"), encoding: .utf8)

        let loaderCall = "Character3DRuntimeAssetLoader(device: device).loadVerifiedAsset"
        let rendererCall = "Character3DRenderer(device: device, asset: asset)"
        let readyCall = "character3DRuntimeAssetStatus = .ready(descriptor)"
        let enableCall = "use3DCharacter = true"

        guard
            let externalBranch = source.range(of: "switch Self.locateLiQingranRuntimePackage()"),
            let loaderRange = source.range(of: loaderCall, range: externalBranch.lowerBound..<source.endIndex),
            let rendererRange = source.range(of: rendererCall, range: externalBranch.lowerBound..<source.endIndex),
            let readyRange = source.range(of: readyCall, range: externalBranch.lowerBound..<source.endIndex),
            let enableRange = source.range(of: enableCall, range: externalBranch.lowerBound..<source.endIndex)
        else {
            return XCTFail("RenderState must load a verified CharacterAsset, construct Character3DRenderer, and enable rendering only after ready status")
        }

        XCTAssertLessThan(loaderRange.lowerBound, rendererRange.lowerBound)
        XCTAssertLessThan(rendererRange.lowerBound, readyRange.lowerBound)
        XCTAssertLessThan(readyRange.lowerBound, enableRange.lowerBound)
        XCTAssertFalse(source.contains("no verified GPU CharacterAsset ingestion path"))
        XCTAssertFalse(source.contains("validated runtime-package loader is not implemented"))
    }

    func testRuntimePackageDiscoveryDoesNotProbeUserDirectoriesImplicitly() throws {
        let source = try String(contentsOf: repoRoot()
            .appendingPathComponent("Sources")
            .appendingPathComponent("DivineFavoredCoupleApp")
            .appendingPathComponent("Rendering")
            .appendingPathComponent("RenderState.swift"), encoding: .utf8)

        XCTAssertFalse(source.contains("FileManager.default.currentDirectoryPath"))
        XCTAssertFalse(source.contains("ancestorURLs(startingAt:"))
        XCTAssertTrue(source.contains("DFC_LIQINGRAN_RUNTIME_ROOT"))
    }

    func testRuntimeMeshPayloadLoaderRequiresAuthoredVertexAttributes() throws {
        let source = try String(contentsOf: repoRoot()
            .appendingPathComponent("Sources")
            .appendingPathComponent("DivineFavoredCoupleApp")
            .appendingPathComponent("Rendering")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Character3DRuntimeAssetLoader.swift"), encoding: .utf8)

        XCTAssertFalse(source.contains("vertexPayload.normal ??"))
        XCTAssertFalse(source.contains("vertexPayload.tangent ??"))
        XCTAssertFalse(source.contains("vertexPayload.uv ??"))
        XCTAssertFalse(source.contains("vertexPayload.boneIndices ??"))
        XCTAssertFalse(source.contains("vertexPayload.boneWeights ??"))
        XCTAssertTrue(source.contains("let normal: [Float]"))
        XCTAssertTrue(source.contains("let tangent: [Float]"))
        XCTAssertTrue(source.contains("let uv: [Float]"))
        XCTAssertTrue(source.contains("let boneIndices: [UInt32]"))
        XCTAssertTrue(source.contains("let boneWeights: [Float]"))
        XCTAssertTrue(source.contains("invalidVectorComponent"))
        XCTAssertTrue(source.contains("invalidBoneWeightSum"))
        XCTAssertTrue(source.contains("components.allSatisfy({ $0 >= 0.0 && $0 <= 1.0 })"))
        XCTAssertTrue(source.contains("abs(sum - 1.0) <= 0.001"))
    }

    func testRuntimeMeshPayloadLoaderRejectsAuthoringProxyProvenance() throws {
        let source = try String(contentsOf: repoRoot()
            .appendingPathComponent("Sources")
            .appendingPathComponent("DivineFavoredCoupleApp")
            .appendingPathComponent("Rendering")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Character3DRuntimeAssetLoader.swift"), encoding: .utf8)

        XCTAssertTrue(source.contains("forbiddenRuntimeSourcePrimPathTokens"))
        XCTAssertTrue(source.contains(#""authoring""#))
        XCTAssertTrue(source.contains(#""proxy""#))
        XCTAssertTrue(source.contains(#""preview""#))
        XCTAssertTrue(source.contains(#""usdassets""#))
        XCTAssertTrue(source.contains("forbiddenSubmeshSourcePrimPath"))
    }

    func testRuntimeMeshMaterialContractRejectsCrossGroupMaterialBindings() throws {
        try Character3DRuntimeMeshMaterialContract.validate(materialId: "skin_lip", forGroup: "face")
        try Character3DRuntimeMeshMaterialContract.validate(materialId: "skin_base", forGroup: "body")
        try Character3DRuntimeMeshMaterialContract.validate(materialId: "hair_black", forGroup: "hair")
        try Character3DRuntimeMeshMaterialContract.validate(materialId: "cloth_520_aqua", forGroup: "innerRobe")
        try Character3DRuntimeMeshMaterialContract.validate(materialId: "cloth_xianxia_white", forGroup: "outerRobe")
        try Character3DRuntimeMeshMaterialContract.validate(materialId: "weapon_steel", forGroup: "ornaments")

        XCTAssertThrowsError(
            try Character3DRuntimeMeshMaterialContract.validate(materialId: "skin_base", forGroup: "hair")
        ) { error in
            XCTAssertEqual(
                error as? Character3DRuntimeMeshMaterialContractError,
                .materialNotAllowed(group: "hair", materialId: "skin_base")
            )
        }
        XCTAssertThrowsError(
            try Character3DRuntimeMeshMaterialContract.validate(materialId: "hair_black", forGroup: "body")
        ) { error in
            XCTAssertEqual(
                error as? Character3DRuntimeMeshMaterialContractError,
                .materialNotAllowed(group: "body", materialId: "hair_black")
            )
        }
        XCTAssertThrowsError(
            try Character3DRuntimeMeshMaterialContract.validate(materialId: "cloth_520_aqua", forGroup: "ornaments")
        ) { error in
            XCTAssertEqual(
                error as? Character3DRuntimeMeshMaterialContractError,
                .materialNotAllowed(group: "ornaments", materialId: "cloth_520_aqua")
            )
        }
    }

    func testRuntimeMeshPayloadLoaderUsesGroupMaterialContract() throws {
        let source = try String(contentsOf: repoRoot()
            .appendingPathComponent("Sources")
            .appendingPathComponent("DivineFavoredCoupleApp")
            .appendingPathComponent("Rendering")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Character3DRuntimeAssetLoader.swift"), encoding: .utf8)

        XCTAssertTrue(source.contains("try Character3DRuntimeMeshMaterialContract.validate(materialId: materialId, forGroup: group)"))
        XCTAssertTrue(source.contains("submeshMaterialNotAllowed"))
    }

    func testRuntimeAssetLoaderRejectsHairGroupUsingSkinBaseMaterial() throws {
        try assertRuntimeAssetLoaderRejectsMaterial(
            "skin_base",
            inGroup: "hair",
            submeshId: "hair_primary"
        )
    }

    func testRuntimeAssetLoaderRejectsBodyGroupUsingHairBlackMaterial() throws {
        try assertRuntimeAssetLoaderRejectsMaterial(
            "hair_black",
            inGroup: "body",
            submeshId: "body_primary"
        )
    }

    func testRuntimeAssetLoaderRejectsOrnamentsGroupUsingClothMaterial() throws {
        try assertRuntimeAssetLoaderRejectsMaterial(
            "cloth_520_aqua",
            inGroup: "ornaments",
            submeshId: "ornaments_primary"
        )
    }

    func testRuntimeAssetLoaderRejectsForgedDescriptorRuntimeFileContract() throws {
        guard let device = MTLCreateSystemDefaultDevice() else {
            throw XCTSkip("Metal device is required for Character3DRuntimeAssetLoader")
        }
        let package = try writeLoaderRuntimePackage()
        defer { try? FileManager.default.removeItem(at: package.root) }

        var forgedRuntimeFiles = package.descriptor.runtimeFiles
        forgedRuntimeFiles[0] = Character3DRuntimeFileDescriptor(
            id: forgedRuntimeFiles[0].id,
            path: "Characters/LiQingran/Meshes/forged_body_lod0.usdc",
            kind: forgedRuntimeFiles[0].kind,
            sizeBytes: forgedRuntimeFiles[0].sizeBytes,
            sha256: forgedRuntimeFiles[0].sha256
        )
        let forgedDescriptor = Character3DRuntimePackageDescriptor(
            characterId: package.descriptor.characterId,
            displayName: package.descriptor.displayName,
            manifestSHA256: package.descriptor.manifestSHA256,
            outfitIds: package.descriptor.outfitIds,
            runtimeFiles: forgedRuntimeFiles,
            requiredRuntimeFileCount: package.descriptor.requiredRuntimeFileCount,
            requiredRuntimeBytes: package.descriptor.requiredRuntimeBytes,
            metalRuntimeDecision: package.descriptor.metalRuntimeDecision
        )

        XCTAssertThrowsError(
            try Character3DRuntimeAssetLoader(device: device).loadVerifiedAsset(
                descriptor: forgedDescriptor,
                manifestURL: package.manifestURL,
                assetRoot: package.root
            )
        ) { error in
            XCTAssertEqual(
                error as? Character3DRuntimeAssetLoaderError,
                .descriptorRuntimeFilesMismatch
            )
        }
    }

    func testRuntimeAssetLoaderRejectsRuntimeMeshPayloadTamperedAfterGate() throws {
        guard let device = MTLCreateSystemDefaultDevice() else {
            throw XCTSkip("Metal device is required for Character3DRuntimeAssetLoader")
        }
        let package = try writeLoaderRuntimePackage()
        defer { try? FileManager.default.removeItem(at: package.root) }
        guard let meshPayloadFile = package.descriptor.runtimeFiles.first(where: { $0.id == "body_lod0_mesh_payload" }) else {
            return XCTFail("Fixture descriptor is missing body_lod0_mesh_payload")
        }
        let meshPayloadURL = package.root.appendingPathComponent(meshPayloadFile.path)
        var tamperedPayload = try Data(contentsOf: meshPayloadURL)
        tamperedPayload[tamperedPayload.count - 1] = tamperedPayload[tamperedPayload.count - 1] ^ 0x01
        try tamperedPayload.write(to: meshPayloadURL)
        let tamperedSHA256 = Self.sha256Hex(tamperedPayload)

        XCTAssertThrowsError(
            try Character3DRuntimeAssetLoader(device: device).loadVerifiedAsset(
                descriptor: package.descriptor,
                manifestURL: package.manifestURL,
                assetRoot: package.root
            )
        ) { error in
            XCTAssertEqual(
                error as? Character3DRuntimeAssetLoaderError,
                .runtimeFileSHA256Mismatch(
                    fileId: "body_lod0_mesh_payload",
                    path: meshPayloadURL.path,
                    expected: meshPayloadFile.sha256,
                    actual: tamperedSHA256
                )
            )
        }
    }

    func testUnrealRuntimeMeshExporterRequiresProductionGeometryScriptMetadata() throws {
        let source = try String(contentsOf: repoRoot()
            .appendingPathComponent("LiQingran")
            .appendingPathComponent("Scripts")
            .appendingPathComponent("ExportRuntimeMeshFromUnreal.py"), encoding: .utf8)

        XCTAssertTrue(source.contains("SCRIPT_DIR = Path(__file__).resolve().parent"))
        XCTAssertTrue(source.contains("GeometryScript_AssetUtils"))
        XCTAssertTrue(source.contains("copy_mesh_from_static_mesh_v2"))
        XCTAssertTrue(source.contains("copy_mesh_from_skeletal_mesh"))
        XCTAssertTrue(source.contains("sourceAssetProfile metadata"))
        XCTAssertTrue(source.contains("sourcePrimPath metadata"))
        XCTAssertTrue(source.contains("validate_production_source_asset_profile"))
        XCTAssertTrue(source.contains("validate_runtime_source_prim_path"))
        XCTAssertTrue(source.contains("get_triangle_u_vs"))
        XCTAssertTrue(source.contains("get_triangle_normal_tangents"))
        XCTAssertTrue(source.contains("mesh_has_bone_weights"))
        XCTAssertTrue(source.contains("get_vertex_bone_weights"))
        XCTAssertTrue(source.contains("more than four positive bone influences"))
        XCTAssertFalse(source.contains("compute_tangents("))
        XCTAssertFalse(source.contains("compute_split_normals("))
        XCTAssertFalse(source.contains(#""boneWeights": [1.0, 0.0, 0.0, 0.0]"#))
    }

    func testProductionDCCValidationReportRequiresUEBindingAndLODProvenance() throws {
        let swiftSource = try String(contentsOf: repoRoot()
            .appendingPathComponent("Sources")
            .appendingPathComponent("GameKernel")
            .appendingPathComponent("Presentation")
            .appendingPathComponent("Character3DAssetManifest.swift"), encoding: .utf8)
        let pythonSource = try String(contentsOf: repoRoot()
            .appendingPathComponent("LiQingran")
            .appendingPathComponent("Scripts")
            .appendingPathComponent("ValidateProductionDCCAssets.py"), encoding: .utf8)
        let unrealAuditSource = try String(contentsOf: repoRoot()
            .appendingPathComponent("LiQingran")
            .appendingPathComponent("Scripts")
            .appendingPathComponent("BuildProductionDCCAuditFromUnreal.py"), encoding: .utf8)

        XCTAssertTrue(swiftSource.contains("let sourceAssetProfile: String"))
        XCTAssertTrue(swiftSource.contains("let auditProducer: String"))
        XCTAssertTrue(swiftSource.contains("let sourcePackageReportProducer: String"))
        XCTAssertTrue(swiftSource.contains("let sourceAssetBindings: [Character3DProductionValidationSourceAssetBinding]"))
        XCTAssertTrue(swiftSource.contains("let ueAssetRoot: String"))
        XCTAssertTrue(swiftSource.contains("let skeletalMeshPath: String"))
        XCTAssertTrue(swiftSource.contains("let groomProfileBindings: [Character3DProductionValidationProfileBinding]"))
        XCTAssertTrue(swiftSource.contains("let referenceFileIds: [String]"))
        XCTAssertTrue(swiftSource.contains("let materialIds: [String]"))
        XCTAssertTrue(swiftSource.contains("let meshLODReports: [Character3DProductionValidationLODReport]"))
        XCTAssertTrue(swiftSource.contains("productionValidationReportInvalidUEAssetRoot"))
        XCTAssertTrue(swiftSource.contains("productionValidationReportInvalidUEAssetPath"))
        XCTAssertTrue(swiftSource.contains("productionValidationReportAuditProducerMismatch"))
        XCTAssertTrue(swiftSource.contains("productionValidationReportSourceAssetBindingHashMismatch"))
        XCTAssertTrue(swiftSource.contains("productionValidationReportMissingLODMaterial"))
        XCTAssertTrue(pythonSource.contains("AUDIT_PRODUCER = \"ValidateProductionDCCAssets.unrealEditorAudit\""))
        XCTAssertTrue(pythonSource.contains("SOURCE_PACKAGE_REPORT_PRODUCER = \"ValidateProductionSourcePackage.py\""))
        XCTAssertTrue(pythonSource.contains("\"auditProducer\": audit.get(\"producer\")"))
        XCTAssertTrue(pythonSource.contains("\"sourceAssetBindings\": source_asset_bindings"))
        XCTAssertTrue(pythonSource.contains("skeletalMeshPath"))
        XCTAssertTrue(pythonSource.contains("controlRigPath"))
        XCTAssertTrue(pythonSource.contains("groomProfileBindings"))
        XCTAssertTrue(pythonSource.contains("clothProfileBindings"))
        XCTAssertTrue(pythonSource.contains("validate_lod_reports"))
        XCTAssertTrue(unrealAuditSource.contains("ARKIT_52_BLEND_SHAPES"))
        XCTAssertTrue(unrealAuditSource.contains("boundSkeletalMeshPath mismatch"))
        XCTAssertTrue(unrealAuditSource.contains("skinWeightsNormalized metadata must be true"))
        XCTAssertTrue(unrealAuditSource.contains("failed to read Unreal editor property"))
        XCTAssertTrue(unrealAuditSource.contains("sourcePackageReportSha256"))
        XCTAssertTrue(unrealAuditSource.contains("sourceFileId metadata is required"))
        XCTAssertTrue(unrealAuditSource.contains("BuildProductionDCCAuditFromUnreal.py"))
    }

    func testProductionValidationRejectsAuthoringPreviewManifest() throws {
        let json = validManifestJSON()
            .replacingOccurrences(of: #""assetReadiness":"runtimePackage""#, with: #""assetReadiness":"authoringPreview""#)
        let manifest = try decodeManifest(json)

        XCTAssertTrue(manifest.validationIssues().isEmpty)
        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: temporaryRuntimeRoot())) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid manifest, got \(error)")
            }
            XCTAssertTrue(issues.contains(.runtimePackageRequired(.authoringPreview)))
        }
    }

    func testProductionValidationRejectsProceduralFallbackAndMissing520Skin() throws {
        let json = validManifestJSON()
            .replacingOccurrences(of: #""allowsProceduralFallback":false"#, with: #""allowsProceduralFallback":true"#)
            .replacingOccurrences(of: #""role":"eventSkin""#, with: #""role":"defaultCostume""#)
        let manifest = try decodeManifest(json)

        let issues = manifest.validationIssues()
        XCTAssertTrue(issues.contains(.proceduralFallbackNotAllowed))
        XCTAssertTrue(issues.contains(.missingRequiredOutfitRole(.eventSkin)))
        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: temporaryRuntimeRoot()))
    }

    func testProductionValidationRequiresFineMaterialSlots() throws {
        let manifest = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(of: #""id":"hair_black""#, with: #""id":"hair_black_missing""#)
        )

        XCTAssertTrue(manifest.validationIssues().contains(.missingRequiredMaterialSlot("hair_black")))
    }

    func testRuntimeFileValidationFailsClosedForMissingRequiredAssets() throws {
        let manifest = try decodeManifest(validManifestJSON())
        let root = URL(fileURLWithPath: NSTemporaryDirectory())
            .appendingPathComponent("missing-liqingran-assets-\(UUID().uuidString)")

        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: root)) { error in
            guard case Character3DAssetManifestError.missingRequiredFile(let path) = error else {
                return XCTFail("Expected missing required file, got \(error)")
            }
            XCTAssertEqual(path, "Characters/LiQingran/Meshes/body_lod0.usdc")
        }
    }

    func testProductionValidationRejectsPublicityBackgroundAsRuntimeAsset() throws {
        let json = validManifestJSON()
            .replacingOccurrences(
                of: #""path":"Characters/LiQingran/Textures/skin_base_albedo.ktx2""#,
                with: #""path":"Characters/LiQingran/Runtime/520_publicity_background.png""#
            )
        let manifest = try decodeManifest(json)

        XCTAssertTrue(manifest.validationIssues().contains(.publicityBackgroundInRuntimeAsset(path: "Characters/LiQingran/Runtime/520_publicity_background.png")))
    }

    func testProductionValidationRejectsRuntimeFileExtensionMismatch() throws {
        let manifest = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""path":"Characters/LiQingran/Textures/skin_base_albedo.ktx2""#,
                    with: #""path":"Characters/LiQingran/Textures/skin_base_albedo.png""#
                )
        )

        XCTAssertTrue(
            manifest.validationIssues().contains(
                .runtimeFileExtensionMismatch(
                    fileId: "skin_albedo",
                    path: "Characters/LiQingran/Textures/skin_base_albedo.png",
                    kind: .texture,
                    expectedExtensions: ["ktx2"]
                )
            )
        )
    }

    func testProductionValidationRejectsRuntimeReferenceImageKind() throws {
        let manifest = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""kind":"texture""#,
                    with: #""kind":"referenceImage""#
                )
        )

        XCTAssertTrue(
            manifest.validationIssues().contains(
                .runtimeFileKindNotAllowed(fileId: "skin_albedo", kind: .referenceImage)
            )
        )
    }

    func testProductionValidationRejectsAbsoluteAndTraversalAssetPaths() throws {
        let absolutePathManifest = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""path":"Characters/LiQingran/Meshes/body_lod0.usdc""#,
                with: #""path":"/tmp/body_lod0.usdc""#
            )
        )
        XCTAssertTrue(absolutePathManifest.validationIssues().contains(.unsafeAssetPath(path: "/tmp/body_lod0.usdc")))

        let traversalManifest = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""path":"Characters/LiQingran/Meshes/body_lod0.usdc""#,
                with: #""path":"Characters/LiQingran/../Secrets/body_lod0.usdc""#
            )
        )
        XCTAssertTrue(traversalManifest.validationIssues().contains(.unsafeAssetPath(path: "Characters/LiQingran/../Secrets/body_lod0.usdc")))
    }

    func testProductionValidationRequiresRuntimeMeshPayloadBinding() throws {
        let missingPayloadManifest = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""runtimeMeshPayloadFileId":"body_lod0_mesh_payload""#,
                with: #""runtimeMeshPayloadFileId":null"#
            )
        )
        XCTAssertTrue(missingPayloadManifest.validationIssues().contains(.missingRuntimeMeshPayload("body_lod0")))

        let missingLODLevelManifest = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""lodLevel":0,"#,
                with: ""
            )
        )
        XCTAssertTrue(missingLODLevelManifest.validationIssues().contains(.missingMeshLODLevel("body_lod0")))
    }

    func testProductionValidationRejectsWrongRuntimeMeshPayloadKind() throws {
        let manifest = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""runtimeMeshPayloadFileId":"body_lod0_mesh_payload""#,
                with: #""runtimeMeshPayloadFileId":"skin_albedo""#
            )
        )

        XCTAssertTrue(
            manifest.validationIssues().contains(
                .meshRuntimePayloadFileKindMismatch(
                    lodId: "body_lod0",
                    fileId: "skin_albedo",
                    actual: .texture
                )
            )
        )
    }

    func testProductionValidationRejectsInvalidHashLowBoneCountAndOverBudget() throws {
        let json = validManifestJSON()
            .replacingOccurrences(
                of: #""sha256":"\#(Self.sha256Hex(Self.runtimeFixtureData["body_lod0_usd"]!))""#,
                with: #""sha256":"not-a-sha256""#
            )
            .replacingOccurrences(of: #""jointCount":72"#, with: #""jointCount":67"#)
            .replacingOccurrences(of: #""maxResidentMemoryMB":384"#, with: #""maxResidentMemoryMB":513"#)
        let manifest = try decodeManifest(json)
        let issues = manifest.validationIssues()

        XCTAssertTrue(issues.contains(.invalidSHA256("body_lod0_usd")))
        XCTAssertTrue(issues.contains(.skeletonJointCountTooLow(67)))
        XCTAssertTrue(issues.contains(.residentMemoryBudgetTooHigh(513)))
    }

    func testProductionValidationRequiresDefaultAnd520OutfitPreviews() throws {
        let json = validManifestJSON()
            .replacingOccurrences(
                of: #""requiredOutfitPreviews":["xianxia_cultivator","event_520_swimwear"]"#,
                with: #""requiredOutfitPreviews":["xianxia_cultivator"]"#
            )
        let manifest = try decodeManifest(json)

        XCTAssertTrue(manifest.validationIssues().contains(.missingOutfitPreview("event_520_swimwear")))
    }

    func testProductionValidationRejectsInvalidAuthoringSourceStageReference() throws {
        let unknownSource = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""sourceStageFileId":"source_metahuman_usdc""#,
                    with: #""sourceStageFileId":"missing_authoring_stage""#
                )
        )
        XCTAssertTrue(unknownSource.validationIssues().contains(.unknownFileReference("missing_authoring_stage")))

        let badPrimPath = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""sourceStagePrimPath":"/LiQingran""#,
                    with: #""sourceStagePrimPath":"LiQingran""#
                )
        )
        XCTAssertTrue(badPrimPath.validationIssues().contains(.invalidAuthoringSourceStagePrimPath("LiQingran")))

        let wrongKind = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""sourceStageFileId":"source_metahuman_usdc""#,
                    with: #""sourceStageFileId":"event_520_reference""#
                )
        )
        XCTAssertTrue(
            wrongKind.validationIssues().contains(
                .authoringSourceStageFileKindMismatch(
                    fileId: "event_520_reference",
                    actual: .referenceImage
                )
            )
        )
    }

    func testProductionValidationRejectsProxyOrUnrealOnlyAuthoringSource() throws {
        let proxyProfile = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""sourceAssetProfile":"metahumanDCC""#,
                with: #""sourceAssetProfile":"authoringProxy""#
            )
        )
        XCTAssertTrue(
            proxyProfile.validationIssues().contains(
                .productionSourceAssetProfileRequired(.authoringProxy)
            )
        )

        let unrealOnlyDCC = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""primaryDCC":"MetaHuman Creator + Maya + Blender""#,
                with: #""primaryDCC":"Unreal""#
            )
        )
        XCTAssertTrue(
            unrealOnlyDCC.validationIssues().contains(
                .productionPrimaryDCCMustBeExternal("Unreal")
            )
        )

        let proxySourceStage = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""sourceStageFileId":"source_metahuman_usdc""#,
                with: #""sourceStageFileId":"authoring_proxy_usda""#
            )
        )
        XCTAssertTrue(
            proxySourceStage.validationIssues().contains(
                .productionSourceStageMustNotBeAuthoringProxy(
                    fileId: "authoring_proxy_usda",
                    path: "LiQingran/Character3D/Authoring/LiQingran_AuthoringProxy.usda"
                )
            )
        )

        let renamedProxySource = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""path":"Characters/LiQingran/Source/MetaHuman/LiQingran_source.usdc""#,
                with: #""path":"Characters/LiQingran/Source/LiQingranProxy.usdc""#
            )
        )
        XCTAssertTrue(
            renamedProxySource.validationIssues().contains(
                .productionSourceStageMustNotBeAuthoringProxy(
                    fileId: "source_metahuman_usdc",
                    path: "Characters/LiQingran/Source/LiQingranProxy.usdc"
                )
            )
        )
    }

    func testProductionValidationRequiresConcreteProductionSourceContract() throws {
        let missingContract = try decodeManifest(validManifestJSON(includeProductionSource: false))
        XCTAssertTrue(missingContract.validationIssues().contains(.missingProductionSourceContract))

        let proxyDCCScene = try decodeManifest(
            validManifestJSON().replacingOccurrences(
                of: #""dccSceneFileIds":["source_metahuman_usdc"]"#,
                with: #""dccSceneFileIds":["authoring_proxy_usda"]"#
            )
        )
        let proxyIssues = proxyDCCScene.validationIssues()
        XCTAssertTrue(
            proxyIssues.contains(
                .productionDCCSceneMustNotBeAuthoringProxy(
                    fileId: "authoring_proxy_usda",
                    path: "LiQingran/Character3D/Authoring/LiQingran_AuthoringProxy.usda"
                )
            )
        )
        XCTAssertTrue(
            proxyIssues.contains(
                .productionSourceStageNotDeclaredInDCCScenes("source_metahuman_usdc")
            )
        )

        let weakSource = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(of: #""minimumBlendShapeCount":52"#, with: #""minimumBlendShapeCount":12"#)
                .replacingOccurrences(of: #""reference_match""#, with: #""thumbnail_only""#)
        )
        let weakIssues = weakSource.validationIssues()
        XCTAssertTrue(weakIssues.contains(.productionBlendShapeCountTooLow(actual: 12, minimum: 52)))
        XCTAssertTrue(weakIssues.contains(.missingProductionValidationCheck("reference_match")))

        let missing520SourceCoverage = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""requiredOutfitIds":["xianxia_cultivator","event_520_swimwear"]"#,
                    with: #""requiredOutfitIds":["xianxia_cultivator"]"#
                )
        )
        XCTAssertTrue(
            missing520SourceCoverage.validationIssues().contains(
                .missingProductionSourceOutfit("event_520_swimwear")
            )
        )
    }

    func testProductionValidationReportMustBindSourceHashesAndChecks() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        let wrongSourceStageHash = String(repeating: "0", count: 64)
        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: wrongSourceStageHash,
            metahumanIdentitySHA256: Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!),
            dnaSHA256: Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!)
        )
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: root)) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid validation report, got \(error)")
            }
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportHashMismatch(
                        fileId: "source_metahuman_usdc",
                        expected: Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!),
                        actual: wrongSourceStageHash
                    )
                )
            )
        }
    }

    func testProductionValidationReportMustBindSourcePackageProvenance() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        let sourceStageSHA256 = Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!)
        let metahumanIdentitySHA256 = Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!)
        let dnaSHA256 = Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!)
        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: sourceStageSHA256,
            metahumanIdentitySHA256: metahumanIdentitySHA256,
            dnaSHA256: dnaSHA256,
            sourcePackageFiles: [
                (fileId: "source_metahuman_usdc", kind: "mesh", sha256: sourceStageSHA256),
                (fileId: "metahuman_identity", kind: "metahumanIdentity", sha256: metahumanIdentitySHA256),
                (fileId: "metahuman_dna", kind: "dna", sha256: metahumanIdentitySHA256),
                (fileId: "hair_groom", kind: "groom", sha256: Self.sha256Hex(Data("LiQingran_long_hair_source".utf8))),
                (fileId: "cloth_xianxia", kind: "cloth", sha256: Self.sha256Hex(Data("LiQingran_xianxia_cloth_source".utf8))),
                (fileId: "cloth_520", kind: "cloth", sha256: Self.sha256Hex(Data("LiQingran_520_swimwear_cloth_source".utf8))),
            ]
        )
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: root)) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid source package provenance, got \(error)")
            }
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportSourceAssetBindingHashMismatch(
                        assetRole: "dna",
                        sourceFileId: "metahuman_dna",
                        expected: metahumanIdentitySHA256,
                        actual: dnaSHA256
                    )
                )
            )
        }
    }

    func testProductionValidationReportMustBindRuntimeMeshPayloadHashes() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!),
            metahumanIdentitySHA256: Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!),
            dnaSHA256: Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!),
            runtimeMeshPayloads: []
        )
        let missingReportManifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let missingReportManifest = try decodeManifest(missingReportManifestJSON)
        let missingReportRoot = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: missingReportRoot) }
        try writeRequiredRuntimeFiles(
            for: missingReportManifest,
            root: missingReportRoot,
            runtimeFixtureData: runtimeFixtureData
        )

        XCTAssertThrowsError(try missingReportManifest.validateRequiredFiles(root: missingReportRoot)) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid validation report, got \(error)")
            }
            XCTAssertTrue(
                issues.contains(.productionValidationReportMissingRuntimeMeshPayload("body_lod0_mesh_payload"))
            )
        }

        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!),
            metahumanIdentitySHA256: Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!),
            dnaSHA256: Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!),
            runtimeMeshPayloads: [
                (
                    fileId: "body_lod0_mesh_payload",
                    sha256: String(repeating: "f", count: 64)
                )
            ]
        )
        let wrongHashManifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let wrongHashManifest = try decodeManifest(wrongHashManifestJSON)
        let wrongHashRoot = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: wrongHashRoot) }
        try writeRequiredRuntimeFiles(
            for: wrongHashManifest,
            root: wrongHashRoot,
            runtimeFixtureData: runtimeFixtureData
        )

        XCTAssertThrowsError(try wrongHashManifest.validateRequiredFiles(root: wrongHashRoot)) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid validation report, got \(error)")
            }
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportHashMismatch(
                        fileId: "body_lod0_mesh_payload",
                        expected: Self.sha256Hex(runtimeFixtureData["body_lod0_mesh_payload"]!),
                        actual: String(repeating: "f", count: 64)
                    )
                )
            )
        }
    }

    func testProductionValidationReportRejectsFailedDCCChecksAndWeakMetrics() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!),
            metahumanIdentitySHA256: Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!),
            dnaSHA256: Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!),
            result: "failed",
            passedChecks: Self.productionValidationChecks.filter { $0 != "reference_match" },
            failedChecks: ["reference_match"],
            blendShapeCount: 12,
            lodCount: 0,
            skinWeightMaxInfluences: 8,
            outfitIds: ["xianxia_cultivator"],
            groomProfileIds: [],
            clothProfileIds: ["xianxia_cultivator"]
        )
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: root)) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid validation report, got \(error)")
            }
            XCTAssertTrue(issues.contains(.productionValidationReportNotPassed("failed")))
            XCTAssertTrue(issues.contains(.productionValidationReportFailedChecks(["reference_match"])))
            XCTAssertTrue(issues.contains(.productionValidationReportMissingCheck("reference_match")))
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportBlendShapeCountTooLow(actual: 12, minimum: 52)
                )
            )
            XCTAssertTrue(issues.contains(.productionValidationReportLODCountTooLow(actual: 0, minimum: 1)))
            XCTAssertTrue(issues.contains(.productionValidationReportSkinInfluenceTooHigh(actual: 8, maximum: 4)))
            XCTAssertTrue(issues.contains(.productionValidationReportMissingOutfit("event_520_swimwear")))
            XCTAssertTrue(issues.contains(.productionValidationReportMissingGroomProfile("long_hair")))
            XCTAssertTrue(issues.contains(.productionValidationReportMissingClothProfile("event_520_swimwear")))
        }
    }

    func testProductionValidationReportRequiresUnrealAuditProducer() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!),
            metahumanIdentitySHA256: Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!),
            dnaSHA256: Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!),
            auditProducer: "handwritten.report"
        )
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: root)) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid validation report, got \(error)")
            }
            XCTAssertTrue(issues.contains(.productionValidationReportAuditProducerMismatch("handwritten.report")))
        }
    }

    func testProductionValidationReportMustDeclareProductionBindingsAndLODMaterialCoverage() throws {
        var runtimeFixtureData = Self.runtimeFixtureData
        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!),
            metahumanIdentitySHA256: Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!),
            dnaSHA256: Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!),
            sourceAssetProfile: "authoringProxy",
            ueAssetRoot: "/Game/UsdAssets/LiQingran_AuthoringProxy/StaticMeshes",
            skeletalMeshPath: "/Game/Characters/LiQingran/Runtime/Preview/SK_LiQingran_Proxy",
            referenceFileIds: [],
            materialIds: ["skin_base"],
            meshLODReports: [
                .init(
                    lodId: "body_lod0",
                    runtimeMeshPayloadFileId: "wrong_payload",
                    lodLevel: 1,
                    vertexCount: 12,
                    triangleCount: 6,
                    submeshCount: 0,
                    materialIds: ["skin_base"]
                )
            ],
            groomProfileBindings: [
                ("long_hair", "/Game/Characters/LiQingran/Runtime/Preview/GR_LiQingran_LongHair")
            ],
            clothProfileBindings: [
                ("xianxia_cultivator", "/Game/Characters/LiQingran/Runtime/Cloth/CL_LiQingran_Xianxia")
            ]
        )
        let manifestJSON = validManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        XCTAssertThrowsError(try manifest.validateRequiredFiles(root: root)) { error in
            guard case Character3DAssetManifestError.invalidManifest(let issues) = error else {
                return XCTFail("Expected invalid validation report, got \(error)")
            }
            XCTAssertTrue(issues.contains(.productionValidationReportSourceAssetProfileMismatch("authoringProxy")))
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportInvalidUEAssetRoot(
                        "/Game/UsdAssets/LiQingran_AuthoringProxy/StaticMeshes"
                    )
                )
            )
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportInvalidUEAssetPath(
                        field: "skeletalMeshPath",
                        path: "/Game/Characters/LiQingran/Runtime/Preview/SK_LiQingran_Proxy"
                    )
                )
            )
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportInvalidUEAssetPath(
                        field: "groomProfileBindings.long_hair",
                        path: "/Game/Characters/LiQingran/Runtime/Preview/GR_LiQingran_LongHair"
                    )
                )
            )
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportMissingProfileBinding(
                        field: "clothProfileBindings",
                        profileId: "event_520_swimwear"
                    )
                )
            )
            XCTAssertTrue(issues.contains(.productionValidationReportMissingReference("event_520_reference")))
            XCTAssertTrue(issues.contains(.productionValidationReportMissingMaterial("cloth_520_aqua")))
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportMeshLODPayloadMismatch(
                        lodId: "body_lod0",
                        expected: "body_lod0_mesh_payload",
                        actual: "wrong_payload"
                    )
                )
            )
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportMeshLODFieldMismatch(
                        lodId: "body_lod0",
                        field: "lodLevel",
                        expected: 0,
                        actual: 1
                    )
                )
            )
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportMeshLODFieldMismatch(
                        lodId: "body_lod0",
                        field: "vertexCount",
                        expected: 96_000,
                        actual: 12
                    )
                )
            )
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportSubmeshCountTooLow(
                        lodId: "body_lod0",
                        actual: 0,
                        minimum: 1
                    )
                )
            )
            XCTAssertTrue(
                issues.contains(
                    .productionValidationReportMissingLODMaterial(
                        lodId: "body_lod0",
                        materialId: "cloth_520_aqua"
                    )
                )
            )
        }
    }

    func testProductionValidationRequiresOutfitClothAndGroomBindings() throws {
        let missingClothManifest = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""requiredClothFileIds":["cloth_520"]"#,
                    with: #""requiredClothFileIds":[]"#
                )
        )
        XCTAssertTrue(missingClothManifest.validationIssues().contains(.missingOutfitClothBinding("event_520_swimwear")))

        let wrongKindManifest = try decodeManifest(
            validManifestJSON()
                .replacingOccurrences(
                    of: #""requiredGroomFileIds":["hair_groom"]"#,
                    with: #""requiredGroomFileIds":["skin_albedo"]"#
                )
        )
        XCTAssertTrue(
            wrongKindManifest.validationIssues().contains(
                .outfitFileKindMismatch(
                    outfitId: "xianxia_cultivator",
                    fileId: "skin_albedo",
                    expected: .groom,
                    actual: .texture
                )
            )
        )
    }

    private func decodeManifest(_ json: String) throws -> Character3DAssetManifest {
        try JSONDecoder().decode(Character3DAssetManifest.self, from: Data(json.utf8))
    }

    private func repoRoot() -> URL {
        URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
    }

    private func checkedInManifestURL() -> URL {
        repoRoot()
            .appendingPathComponent("LiQingran")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Contracts")
            .appendingPathComponent("li_qingran.character3d.json")
    }

    private func temporaryRuntimeRoot() -> URL {
        URL(fileURLWithPath: NSTemporaryDirectory())
            .appendingPathComponent("liqingran-runtime-assets-\(UUID().uuidString)")
    }

    private func writeRequiredRuntimeFiles(
        for manifest: Character3DAssetManifest,
        root: URL,
        runtimeFixtureData: [String: Data] = Character3DAssetContractTests.runtimeFixtureData,
        excludingFileIds: Set<String> = []
    ) throws {
        let productionSourceFileIds = Set([
            manifest.authoring.productionSource?.metahumanIdentityFileId,
            manifest.authoring.productionSource?.dnaFileId,
            manifest.authoring.productionSource?.validationReportFileId,
        ].compactMap { $0 })
            .union(manifest.authoring.productionSource?.dccSceneFileIds ?? [])
        let packageValidationFileIds = Set(manifest.files.filter(\.requiredAtRuntime).map(\.id))
            .union(productionSourceFileIds)
            .subtracting(excludingFileIds)
        for file in manifest.files where packageValidationFileIds.contains(file.id) {
            guard let contents = runtimeFixtureData[file.id] else {
                return XCTFail("Missing fixture data for \(file.id)")
            }
            let url = root.appendingPathComponent(file.path)
            try FileManager.default.createDirectory(
                at: url.deletingLastPathComponent(),
                withIntermediateDirectories: true
            )
            try contents.write(to: url)
        }
    }

    private func assertRuntimeAssetLoaderRejectsMaterial(
        _ materialId: String,
        inGroup group: String,
        submeshId: String
    ) throws {
        guard let device = MTLCreateSystemDefaultDevice() else {
            throw XCTSkip("Metal device is required for Character3DRuntimeAssetLoader")
        }

        var runtimeFixtureData = Self.runtimeFixtureData
        let meshPayload = Self.runtimeMeshPayload(
            lodLevel: 0,
            materialOverridesByGroup: [group: materialId]
        )
        runtimeFixtureData["body_lod0_mesh_payload"] = meshPayload
        runtimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
            sourceStageSHA256: Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!),
            metahumanIdentitySHA256: Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!),
            dnaSHA256: Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!),
            meshLODReports: [
                .init(
                    lodId: "body_lod0",
                    runtimeMeshPayloadFileId: "body_lod0_mesh_payload",
                    lodLevel: 0,
                    vertexCount: 18,
                    triangleCount: 6,
                    submeshCount: 6,
                    materialIds: Array(Self.requiredFineMaterialIds).sorted()
                )
            ],
            runtimeMeshPayloads: [
                (fileId: "body_lod0_mesh_payload", sha256: Self.sha256Hex(meshPayload))
            ]
        )

        let manifestJSON = loaderRuntimeManifestJSON(runtimeFixtureData: runtimeFixtureData)
        let manifest = try decodeManifest(manifestJSON)
        let root = temporaryRuntimeRoot()
        defer { try? FileManager.default.removeItem(at: root) }
        let manifestURL = root
            .appendingPathComponent("LiQingran")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Contracts")
            .appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(
            at: manifestURL.deletingLastPathComponent(),
            withIntermediateDirectories: true
        )
        try Data(manifestJSON.utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: runtimeFixtureData)

        let descriptor = try Character3DRuntimePackageGate().loadValidatedPackage(
            manifestURL: manifestURL,
            assetRoot: root,
            metalProfile: Character3DMetalRuntimeProfile(
                supportsMetal3Family: true,
                supportsMetal4Family: false,
                operatingSystemMajorVersion: 15
            )
        )

        XCTAssertThrowsError(
            try Character3DRuntimeAssetLoader(device: device).loadVerifiedAsset(
                descriptor: descriptor,
                manifestURL: manifestURL,
                assetRoot: root
            )
        ) { error in
            XCTAssertEqual(
                error as? Character3DRuntimeAssetLoaderError,
                .submeshMaterialNotAllowed(
                    lodId: "body_lod0",
                    group: group,
                    submeshId: submeshId,
                    materialId: materialId
                )
            )
        }
    }

    private func writeLoaderRuntimePackage(
        runtimeFixtureData: [String: Data] = Character3DAssetContractTests.runtimeFixtureData,
        manifestJSON: String? = nil
    ) throws -> (
        root: URL,
        manifestURL: URL,
        descriptor: Character3DRuntimePackageDescriptor
    ) {
        var packageRuntimeFixtureData = runtimeFixtureData
        if manifestJSON == nil {
            let sourceStage = try XCTUnwrap(packageRuntimeFixtureData["source_metahuman_usdc"])
            let metahumanIdentity = try XCTUnwrap(packageRuntimeFixtureData["metahuman_identity"])
            let dna = try XCTUnwrap(packageRuntimeFixtureData["metahuman_dna"])
            let meshPayload = try XCTUnwrap(packageRuntimeFixtureData["body_lod0_mesh_payload"])
            packageRuntimeFixtureData["dcc_validation_report"] = Self.productionValidationReportData(
                sourceStageSHA256: Self.sha256Hex(sourceStage),
                metahumanIdentitySHA256: Self.sha256Hex(metahumanIdentity),
                dnaSHA256: Self.sha256Hex(dna),
                meshLODReports: [
                    .init(
                        lodId: "body_lod0",
                        runtimeMeshPayloadFileId: "body_lod0_mesh_payload",
                        lodLevel: 0,
                        vertexCount: 18,
                        triangleCount: 6,
                        submeshCount: 6,
                        materialIds: Array(Self.requiredFineMaterialIds).sorted()
                    )
                ],
                runtimeMeshPayloads: [
                    (fileId: "body_lod0_mesh_payload", sha256: Self.sha256Hex(meshPayload))
                ]
            )
        }
        let packageManifestJSON = manifestJSON ?? loaderRuntimeManifestJSON(runtimeFixtureData: packageRuntimeFixtureData)
        let manifest = try decodeManifest(packageManifestJSON)
        let root = temporaryRuntimeRoot()
        let manifestURL = root
            .appendingPathComponent("LiQingran")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Contracts")
            .appendingPathComponent("li_qingran.character3d.json")
        try FileManager.default.createDirectory(
            at: manifestURL.deletingLastPathComponent(),
            withIntermediateDirectories: true
        )
        try Data(packageManifestJSON.utf8).write(to: manifestURL)
        try writeRequiredRuntimeFiles(for: manifest, root: root, runtimeFixtureData: packageRuntimeFixtureData)
        let descriptor = try Character3DRuntimePackageGate().loadValidatedPackage(
            manifestURL: manifestURL,
            assetRoot: root,
            metalProfile: Character3DMetalRuntimeProfile(
                supportsMetal3Family: true,
                supportsMetal4Family: false,
                operatingSystemMajorVersion: 15
            )
        )
        return (root: root, manifestURL: manifestURL, descriptor: descriptor)
    }

    private func loaderRuntimeManifestJSON(runtimeFixtureData: [String: Data]) -> String {
        validManifestJSON(runtimeFixtureData: runtimeFixtureData)
            .replacingOccurrences(of: #""vertexCount":96000"#, with: #""vertexCount":18"#)
            .replacingOccurrences(of: #""triangleCount":164000"#, with: #""triangleCount":6"#)
    }

    private static let usdCrateHeader = Data("PXR-USDC\n".utf8)
    private static let meshPayloadMagic = Data("DFC3D-MESH-V1\n".utf8)
    private static let ktx2Identifier = Data([0xAB, 0x4B, 0x54, 0x58, 0x20, 0x32, 0x30, 0xBB, 0x0D, 0x0A, 0x1A, 0x0A])
    private static let hdf5Identifier = Data([0x89, 0x48, 0x44, 0x46, 0x0D, 0x0A, 0x1A, 0x0A])
    private static let requiredFineMaterialIds: Set<String> = [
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

    private static let productionValidationChecks = [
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

    private static let runtimeFixtureData: [String: Data] = {
        let bodyLOD0USD = runtimePayload(header: usdCrateHeader, fillByte: 0x4D, minimumSize: 4_096)
        let bodyLOD0MeshPayload = runtimeMeshPayload(lodLevel: 0)
        let skeletonUSD = runtimePayload(header: usdCrateHeader, fillByte: 0x53, minimumSize: 4_096)
        let skinAlbedo = runtimePayload(header: ktx2Identifier, fillByte: 0x54)
        let hairGroom = runtimePayload(header: hdf5Identifier, fillByte: 0x47, minimumSize: 4_096)
        let clothXianxia = runtimePayload(header: usdCrateHeader, fillByte: 0x58, minimumSize: 4_096)
        let cloth520 = runtimePayload(header: usdCrateHeader, fillByte: 0x52, minimumSize: 4_096)
        let sourceMetaHumanUSDC = runtimePayload(header: usdCrateHeader, fillByte: 0x41, minimumSize: 4_096)
        let metahumanIdentity = runtimePayload(header: Data("DFCMHID-V1\n".utf8), fillByte: 0x49, minimumSize: 1_024)
        let metahumanDNA = runtimePayload(header: Data("DFCDNA-V1\n".utf8), fillByte: 0x44, minimumSize: 2_048)
        let dccValidationReport = productionValidationReportData(
            sourceStageSHA256: sha256Hex(sourceMetaHumanUSDC),
            metahumanIdentitySHA256: sha256Hex(metahumanIdentity),
            dnaSHA256: sha256Hex(metahumanDNA)
        )
        return [
            "body_lod0_usd": bodyLOD0USD,
            "body_lod0_mesh_payload": bodyLOD0MeshPayload,
            "skeleton_usd": skeletonUSD,
            "skin_albedo": skinAlbedo,
            "hair_groom": hairGroom,
            "cloth_xianxia": clothXianxia,
            "cloth_520": cloth520,
            "source_metahuman_usdc": sourceMetaHumanUSDC,
            "metahuman_identity": metahumanIdentity,
            "metahuman_dna": metahumanDNA,
            "dcc_validation_report": dccValidationReport,
            "authoring_proxy_usda": Data("#usda 1.0\n".utf8)
        ]
    }()

    private static func runtimePayload(header: Data, fillByte: UInt8, minimumSize: Int = 128) -> Data {
        var data = header
        if data.count < minimumSize {
            data.append(contentsOf: Array(repeating: fillByte, count: minimumSize - data.count))
        }
        return data
    }

    private static func runtimeMeshPayload(lodLevel: Int, materialOverridesByGroup: [String: String] = [:]) -> Data {
        let groups = ["face", "body", "hair", "innerRobe", "outerRobe", "ornaments"]
            .map { runtimeMeshGroupJSON($0, materialOverride: materialOverridesByGroup[$0]) }
            .joined(separator: ",")
        let json = #"{"schemaVersion":2,"lodLevel":\#(lodLevel),"groups":[\#(groups)]}"#
        var data = meshPayloadMagic
        data.append(Data(json.utf8))
        return data
    }

    private static func runtimeMeshGroupJSON(_ group: String, materialOverride: String? = nil) -> String {
        let materialId = materialOverride ?? defaultRuntimeMeshMaterialId(for: group)
        return #"{"group":"\#(group)","vertices":[\#(runtimeMeshVertexJSON([0.0, 1.0, 0.0], uv: [0.5, 1.0])),\#(runtimeMeshVertexJSON([-1.0, -1.0, 0.0], uv: [0.0, 0.0])),\#(runtimeMeshVertexJSON([1.0, -1.0, 0.0], uv: [1.0, 0.0]))],"indices":[0,1,2],"submeshes":[{"id":"\#(group)_primary","partId":"LiQingran.\#(group)","semantic":"liqingran.\#(group)","materialId":"\#(materialId)","sourcePrimPath":"/LiQingran/\#(group)","indexStart":0,"indexCount":3}]}"#
    }

    private static func defaultRuntimeMeshMaterialId(for group: String) -> String {
        switch group {
        case "hair":
            return "hair_black"
        case "innerRobe", "outerRobe":
            return "cloth_xianxia_white"
        case "ornaments":
            return "ornament_silver"
        default:
            return "skin_base"
        }
    }

    private static func runtimeMeshVertexJSON(_ position: [Float], uv: [Float]) -> String {
        let positionJSON = position.map { String($0) }.joined(separator: ",")
        let uvJSON = uv.map { String($0) }.joined(separator: ",")
        return #"{"position":[\#(positionJSON)],"normal":[0.0,0.0,1.0],"tangent":[1.0,0.0,0.0,1.0],"uv":[\#(uvJSON)],"boneIndices":[0,0,0,0],"boneWeights":[1.0,0.0,0.0,0.0]}"#
    }

    private static func productionValidationReportData(
        sourceStageSHA256: String,
        metahumanIdentitySHA256: String,
        dnaSHA256: String,
        result: String = "passed",
        auditProducer: String = "ValidateProductionDCCAssets.unrealEditorAudit",
        sourcePackageReportProducer: String = "ValidateProductionSourcePackage.py",
        sourcePackageReportSha256: String? = nil,
        sourceAssetProfile: String = "metahumanDCC",
        ueAssetRoot: String = "/Game/Characters/LiQingran/Runtime",
        skeletalMeshPath: String = "/Game/Characters/LiQingran/Runtime/SkeletalMeshes/SK_LiQingran_Body",
        metahumanIdentityPath: String = "/Game/Characters/LiQingran/Runtime/Identity/LiQingran_Identity",
        dnaPath: String = "/Game/Characters/LiQingran/Runtime/DNA/LiQingran_DNA",
        controlRigPath: String = "/Game/Characters/LiQingran/Runtime/Rig/CR_LiQingran",
        ikRigPath: String = "/Game/Characters/LiQingran/Runtime/Rig/IK_LiQingran",
        physicsAssetPath: String = "/Game/Characters/LiQingran/Runtime/Physics/PHYS_LiQingran",
        referenceFileIds: [String] = ["event_520_reference"],
        materialIds: [String] = Array(requiredFineMaterialIds).sorted(),
        meshLODReports: [ProductionValidationLODReportFixture] = [
            .init(
                lodId: "body_lod0",
                runtimeMeshPayloadFileId: "body_lod0_mesh_payload",
                lodLevel: 0,
                vertexCount: 96_000,
                triangleCount: 164_000,
                submeshCount: 12,
                materialIds: Array(requiredFineMaterialIds).sorted()
            )
        ],
        passedChecks: [String]? = nil,
        failedChecks: [String] = [],
        blendShapeCount: Int = 52,
        lodCount: Int = 1,
        skinWeightMaxInfluences: Int = 4,
        outfitIds: [String] = ["xianxia_cultivator", "event_520_swimwear"],
        groomProfileIds: [String] = ["long_hair"],
        clothProfileIds: [String] = ["xianxia_cultivator", "event_520_swimwear"],
        groomProfileBindings: [(profileId: String, assetPath: String)] = [
            ("long_hair", "/Game/Characters/LiQingran/Runtime/Groom/GR_LiQingran_LongHair")
        ],
        clothProfileBindings: [(profileId: String, assetPath: String)] = [
            ("xianxia_cultivator", "/Game/Characters/LiQingran/Runtime/Cloth/CL_LiQingran_Xianxia"),
            ("event_520_swimwear", "/Game/Characters/LiQingran/Runtime/Cloth/CL_LiQingran_520"),
        ],
        runtimeMeshPayloads: [(fileId: String, sha256: String)]? = nil,
        sourcePackageFiles: [(fileId: String, kind: String, sha256: String)]? = nil,
        sourceAssetBindings: [(assetRole: String, assetPath: String, sourceFileId: String, sourceSha256: String)]? = nil
    ) -> Data {
        let reportSourcePackageReportSHA256 = sourcePackageReportSha256 ?? sha256Hex(Data("LiQingran_source_package_report".utf8))
        let reportPassedChecks = passedChecks ?? productionValidationChecks
        let reportRuntimeMeshPayloads = runtimeMeshPayloads ?? [
            (
                fileId: "body_lod0_mesh_payload",
                sha256: sha256Hex(runtimeMeshPayload(lodLevel: 0))
            )
        ]
        let hairGroomSourceSHA256 = sha256Hex(Data("LiQingran_long_hair_source".utf8))
        let xianxiaClothSourceSHA256 = sha256Hex(Data("LiQingran_xianxia_cloth_source".utf8))
        let swimwearClothSourceSHA256 = sha256Hex(Data("LiQingran_520_swimwear_cloth_source".utf8))
        let reportSourcePackageFiles = sourcePackageFiles ?? [
            (fileId: "source_metahuman_usdc", kind: "mesh", sha256: sourceStageSHA256),
            (fileId: "metahuman_identity", kind: "metahumanIdentity", sha256: metahumanIdentitySHA256),
            (fileId: "metahuman_dna", kind: "dna", sha256: dnaSHA256),
            (fileId: "hair_groom", kind: "groom", sha256: hairGroomSourceSHA256),
            (fileId: "cloth_xianxia", kind: "cloth", sha256: xianxiaClothSourceSHA256),
            (fileId: "cloth_520", kind: "cloth", sha256: swimwearClothSourceSHA256),
        ]
        let reportSourceAssetBindings = sourceAssetBindings ?? [
            (
                assetRole: "skeletalMesh",
                assetPath: skeletalMeshPath,
                sourceFileId: "source_metahuman_usdc",
                sourceSha256: sourceStageSHA256
            ),
            (
                assetRole: "metahumanIdentity",
                assetPath: metahumanIdentityPath,
                sourceFileId: "metahuman_identity",
                sourceSha256: metahumanIdentitySHA256
            ),
            (
                assetRole: "dna",
                assetPath: dnaPath,
                sourceFileId: "metahuman_dna",
                sourceSha256: dnaSHA256
            ),
            (
                assetRole: "controlRig",
                assetPath: controlRigPath,
                sourceFileId: "source_metahuman_usdc",
                sourceSha256: sourceStageSHA256
            ),
            (
                assetRole: "ikRig",
                assetPath: ikRigPath,
                sourceFileId: "source_metahuman_usdc",
                sourceSha256: sourceStageSHA256
            ),
            (
                assetRole: "physicsAsset",
                assetPath: physicsAssetPath,
                sourceFileId: "source_metahuman_usdc",
                sourceSha256: sourceStageSHA256
            ),
            (
                assetRole: "groomProfile:long_hair",
                assetPath: "/Game/Characters/LiQingran/Runtime/Groom/GR_LiQingran_LongHair",
                sourceFileId: "hair_groom",
                sourceSha256: hairGroomSourceSHA256
            ),
            (
                assetRole: "clothProfile:xianxia_cultivator",
                assetPath: "/Game/Characters/LiQingran/Runtime/Cloth/CL_LiQingran_Xianxia",
                sourceFileId: "cloth_xianxia",
                sourceSha256: xianxiaClothSourceSHA256
            ),
            (
                assetRole: "clothProfile:event_520_swimwear",
                assetPath: "/Game/Characters/LiQingran/Runtime/Cloth/CL_LiQingran_520",
                sourceFileId: "cloth_520",
                sourceSha256: swimwearClothSourceSHA256
            ),
        ]
        return Data(
            """
            {
              "schemaVersion":1,
              "auditProducer":"\(auditProducer)",
              "sourcePackageReportProducer":"\(sourcePackageReportProducer)",
              "sourcePackageReportSha256":"\(reportSourcePackageReportSHA256)",
              "sourcePackageFiles":\(jsonSourcePackageFileArray(reportSourcePackageFiles)),
              "sourceAssetBindings":\(jsonSourceAssetBindingArray(reportSourceAssetBindings)),
              "result":"\(result)",
              "sourceAssetProfile":"\(sourceAssetProfile)",
              "ueAssetRoot":"\(ueAssetRoot)",
              "skeletalMeshPath":"\(skeletalMeshPath)",
              "metahumanIdentityPath":"\(metahumanIdentityPath)",
              "dnaPath":"\(dnaPath)",
              "controlRigPath":"\(controlRigPath)",
              "ikRigPath":"\(ikRigPath)",
              "physicsAssetPath":"\(physicsAssetPath)",
              "sourceStageFileId":"source_metahuman_usdc",
              "sourceStageSha256":"\(sourceStageSHA256)",
              "metahumanIdentityFileId":"metahuman_identity",
              "metahumanIdentitySha256":"\(metahumanIdentitySHA256)",
              "dnaFileId":"metahuman_dna",
              "dnaSha256":"\(dnaSHA256)",
              "dccSceneFiles":[{"fileId":"source_metahuman_usdc","sha256":"\(sourceStageSHA256)"}],
              "runtimeMeshPayloads":\(jsonFileDigestArray(reportRuntimeMeshPayloads)),
              "referenceFileIds":\(jsonStringArray(referenceFileIds)),
              "materialIds":\(jsonStringArray(materialIds)),
              "meshLODReports":\(meshLODReportsJSON(meshLODReports)),
              "passedChecks":\(jsonStringArray(reportPassedChecks)),
              "failedChecks":\(jsonStringArray(failedChecks)),
              "blendShapeCount":\(blendShapeCount),
              "lodCount":\(lodCount),
              "skinWeightMaxInfluences":\(skinWeightMaxInfluences),
              "outfitIds":\(jsonStringArray(outfitIds)),
              "groomProfileIds":\(jsonStringArray(groomProfileIds)),
              "clothProfileIds":\(jsonStringArray(clothProfileIds)),
              "groomProfileBindings":\(jsonProfileBindingArray(groomProfileBindings)),
              "clothProfileBindings":\(jsonProfileBindingArray(clothProfileBindings))
            }
            """.utf8
        )
    }

    private struct ProductionValidationLODReportFixture {
        let lodId: String
        let runtimeMeshPayloadFileId: String
        let lodLevel: Int
        let vertexCount: Int
        let triangleCount: Int
        let submeshCount: Int
        let materialIds: [String]
    }

    private static func jsonStringArray(_ values: [String]) -> String {
        "[" + values.map { #""\#($0)""# }.joined(separator: ",") + "]"
    }

    private static func jsonFileDigestArray(_ values: [(fileId: String, sha256: String)]) -> String {
        "[" + values.map { #"{"fileId":"\#($0.fileId)","sha256":"\#($0.sha256)"}"# }.joined(separator: ",") + "]"
    }

    private static func jsonSourcePackageFileArray(_ values: [(fileId: String, kind: String, sha256: String)]) -> String {
        "[" + values.map { #"{"fileId":"\#($0.fileId)","kind":"\#($0.kind)","sha256":"\#($0.sha256)"}"# }.joined(separator: ",") + "]"
    }

    private static func jsonSourceAssetBindingArray(
        _ values: [(assetRole: String, assetPath: String, sourceFileId: String, sourceSha256: String)]
    ) -> String {
        "[" + values.map {
            #"{"assetRole":"\#($0.assetRole)","assetPath":"\#($0.assetPath)","sourceFileId":"\#($0.sourceFileId)","sourceSha256":"\#($0.sourceSha256)"}"#
        }.joined(separator: ",") + "]"
    }

    private static func jsonProfileBindingArray(_ values: [(profileId: String, assetPath: String)]) -> String {
        "[" + values.map { #"{"profileId":"\#($0.profileId)","assetPath":"\#($0.assetPath)"}"# }.joined(separator: ",") + "]"
    }

    private static func meshLODReportsJSON(_ values: [ProductionValidationLODReportFixture]) -> String {
        "[" + values.map {
            """
            {"lodId":"\($0.lodId)","runtimeMeshPayloadFileId":"\($0.runtimeMeshPayloadFileId)","lodLevel":\($0.lodLevel),"vertexCount":\($0.vertexCount),"triangleCount":\($0.triangleCount),"submeshCount":\($0.submeshCount),"materialIds":\(jsonStringArray($0.materialIds))}
            """
        }.joined(separator: ",") + "]"
    }

    private static func sha256Hex(_ data: Data) -> String {
        SHA256.hash(data: data)
            .map { String(format: "%02x", $0) }
            .joined()
    }

    private func validManifestJSON(
        runtimeFixtureData: [String: Data] = Character3DAssetContractTests.runtimeFixtureData,
        includeProductionSource: Bool = true
    ) -> String {
        """
        {
          "schemaVersion":1,
          "characterId":"li_qingran",
          "displayName":"李清然",
          "assetReadiness":"runtimePackage",
          "ageProfile":"adult",
          "runtime":{
            "baselineMetalVersion":3,
            "optionalMetalVersion":4,
            "allowsProceduralFallback":false,
            "requiresFailClosedAssets":true,
            "targetFPSOnM1M2":60
          },
            "authoring":{
            "primaryDCC":"MetaHuman Creator + Maya + Blender",
            "sourceAssetProfile":"metahumanDCC",
            "ueProjectRelativePath":"LiQingran/LiQingran.uproject",
            "previewMap":"/Game/LiQingran/Maps/L_LiQingran_Turntable",
            "sourceStageFileId":"source_metahuman_usdc",
            "sourceStagePrimPath":"/LiQingran",
            "requiredTurntableSeconds":10,
            "requiredPreviewCaptures":["front","back","left","right","faceCloseup"],
            "requiredOutfitPreviews":["xianxia_cultivator","event_520_swimwear"],
            "requiredPlugins":["MetaHuman","HairStrands","ChaosCloth","ChaosClothEditor","ControlRig","IKRig","PythonScriptPlugin","EditorScriptingUtilities","GeometryScripting","USDImporter","InterchangeOpenUSD","MovieRenderPipeline","SequencerScripting","LevelSequenceEditor"]
            \(productionSourceJSON(include: includeProductionSource))
          },
          "files":[
            {
              "id":"body_lod0_usd",
              "path":"Characters/LiQingran/Meshes/body_lod0.usdc",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["body_lod0_usd"]!))",
              "sizeBytes":\(runtimeFixtureData["body_lod0_usd"]!.count),
              "kind":"mesh",
              "requiredAtRuntime":true
            },
            {
              "id":"body_lod0_mesh_payload",
              "path":"Characters/LiQingran/Meshes/body_lod0.dfcmesh",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["body_lod0_mesh_payload"]!))",
              "sizeBytes":\(runtimeFixtureData["body_lod0_mesh_payload"]!.count),
              "kind":"meshPayload",
              "requiredAtRuntime":true
            },
            {
              "id":"skeleton_usd",
              "path":"Characters/LiQingran/Rig/liqingran_skeleton.usdc",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["skeleton_usd"]!))",
              "sizeBytes":\(runtimeFixtureData["skeleton_usd"]!.count),
              "kind":"skeleton",
              "requiredAtRuntime":true
            },
            {
              "id":"skin_albedo",
              "path":"Characters/LiQingran/Textures/skin_base_albedo.ktx2",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["skin_albedo"]!))",
              "sizeBytes":\(runtimeFixtureData["skin_albedo"]!.count),
              "kind":"texture",
              "requiredAtRuntime":true
            },
            {
              "id":"hair_groom",
              "path":"Characters/LiQingran/Groom/long_hair.abc",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["hair_groom"]!))",
              "sizeBytes":\(runtimeFixtureData["hair_groom"]!.count),
              "kind":"groom",
              "requiredAtRuntime":true
            },
            {
              "id":"cloth_xianxia",
              "path":"Characters/LiQingran/Cloth/xianxia_cultivator_cloth.usdc",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["cloth_xianxia"]!))",
              "sizeBytes":\(runtimeFixtureData["cloth_xianxia"]!.count),
              "kind":"cloth",
              "requiredAtRuntime":true
            },
            {
              "id":"cloth_520",
              "path":"Characters/LiQingran/Cloth/event_520_swimwear_cloth.usdc",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["cloth_520"]!))",
              "sizeBytes":\(runtimeFixtureData["cloth_520"]!.count),
              "kind":"cloth",
              "requiredAtRuntime":true
            },
            {
              "id":"event_520_reference",
              "path":"References/520_gufeng_bikini_4k_clarity_enhanced.png",
              "sha256":"2222222222222222222222222222222222222222222222222222222222222222",
              "sizeBytes":8388608,
              "kind":"referenceImage",
              "requiredAtRuntime":false
            },
            {
              "id":"source_metahuman_usdc",
              "path":"Characters/LiQingran/Source/MetaHuman/LiQingran_source.usdc",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["source_metahuman_usdc"]!))",
              "sizeBytes":\(runtimeFixtureData["source_metahuman_usdc"]!.count),
              "kind":"mesh",
              "requiredAtRuntime":false
            },
            {
              "id":"metahuman_identity",
              "path":"Characters/LiQingran/Source/MetaHuman/LiQingran_identity.mhid",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["metahuman_identity"]!))",
              "sizeBytes":\(runtimeFixtureData["metahuman_identity"]!.count),
              "kind":"metahumanIdentity",
              "requiredAtRuntime":false
            },
            {
              "id":"metahuman_dna",
              "path":"Characters/LiQingran/Source/MetaHuman/LiQingran.dna",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["metahuman_dna"]!))",
              "sizeBytes":\(runtimeFixtureData["metahuman_dna"]!.count),
              "kind":"dna",
              "requiredAtRuntime":false
            },
            {
              "id":"dcc_validation_report",
              "path":"Characters/LiQingran/Source/MetaHuman/LiQingran_dcc_validation.json",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["dcc_validation_report"]!))",
              "sizeBytes":\(runtimeFixtureData["dcc_validation_report"]!.count),
              "kind":"validationReport",
              "requiredAtRuntime":false
            },
            {
              "id":"authoring_proxy_usda",
              "path":"LiQingran/Character3D/Authoring/LiQingran_AuthoringProxy.usda",
              "sha256":"\(Self.sha256Hex(runtimeFixtureData["authoring_proxy_usda"]!))",
              "sizeBytes":\(runtimeFixtureData["authoring_proxy_usda"]!.count),
              "kind":"mesh",
              "requiredAtRuntime":false
            }
          ],
          "skeleton":{
            "fileId":"skeleton_usd",
            "rootJoint":"root",
            "jointCount":72,
            "inverseBindPoseFileId":"skeleton_usd"
          },
          "meshLODs":[
            {
              "id":"body_lod0",
              "fileId":"body_lod0_usd",
              "runtimeMeshPayloadFileId":"body_lod0_mesh_payload",
              "lodLevel":0,
              "vertexCount":96000,
              "triangleCount":164000,
              "screenCoverageThreshold":0.55
            }
          ],
          "materials":[
            {
              "id":"skin_base",
              "surface":"skin",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"skin_lip",
              "surface":"lip",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"skin_blush",
              "surface":"skin",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"eye_white",
              "surface":"eye",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"eye_iris",
              "surface":"eye",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"hair_black",
              "surface":"hair",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"cloth_xianxia_white",
              "surface":"cloth",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"cloth_520_aqua",
              "surface":"cloth",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"ornament_silver",
              "surface":"metal",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"ornament_jade",
              "surface":"jade",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"weapon_steel",
              "surface":"weapon",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            },
            {
              "id":"wood_black",
              "surface":"wood",
              "albedoFileId":"skin_albedo",
              "normalFileId":"skin_albedo",
              "roughnessFileId":"skin_albedo",
              "metallicFileId":null,
              "aoFileId":"skin_albedo"
            }
          ],
          "outfits":[
            {
              "id":"xianxia_cultivator",
              "displayName":"仙侠常服",
              "role":"defaultCostume",
              "meshLODIds":["body_lod0"],
              "materialIds":["skin_base","skin_blush","skin_lip","eye_white","eye_iris","hair_black","cloth_xianxia_white","ornament_silver","ornament_jade","weapon_steel","wood_black"],
              "requiredClothFileIds":["cloth_xianxia"],
              "requiredGroomFileIds":["hair_groom"],
              "requiredAccessories":["hairpin","sword","flute"]
            },
            {
              "id":"event_520_swimwear",
              "displayName":"520 泳装",
              "role":"eventSkin",
              "eventTag":"520",
              "meshLODIds":["body_lod0"],
              "materialIds":["skin_base","skin_blush","skin_lip","eye_white","eye_iris","hair_black","cloth_520_aqua","ornament_silver","ornament_jade","wood_black"],
              "requiredClothFileIds":["cloth_520"],
              "requiredGroomFileIds":["hair_groom"],
              "requiredAccessories":["hairpin","flute"]
            }
          ],
          "accessories":[
            {"id":"hairpin","kind":"hairpin","fileId":"body_lod0_usd"},
            {"id":"sword","kind":"weapon","fileId":"body_lod0_usd"},
            {"id":"flute","kind":"instrument","fileId":"body_lod0_usd"}
          ],
          "budgets":{
            "maxDownloadBytes":180000000,
            "maxResidentMemoryMB":384
          }
        }
        """
    }

    private func productionSourceJSON(include: Bool) -> String {
        guard include else { return "" }
        return #"""
,
            "productionSource":{
              "metahumanIdentityFileId":"metahuman_identity",
              "dnaFileId":"metahuman_dna",
              "validationReportFileId":"dcc_validation_report",
              "dccSceneFileIds":["source_metahuman_usdc"],
              "minimumBlendShapeCount":52,
              "requiredValidationChecks":["metahuman_identity_bound","dna_calibrated","skin_weights_4_influences","blend_shapes_arkit_52","authored_lod_chain","pbr_texture_sets","groom_binding","chaos_cloth_profiles","xianxia_and_520_outfits","reference_match"],
              "requiredOutfitIds":["xianxia_cultivator","event_520_swimwear"],
              "requiredGroomProfileIds":["long_hair"],
              "requiredClothProfileIds":["xianxia_cultivator","event_520_swimwear"]
            }
"""#
    }
}
