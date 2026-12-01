import CryptoKit
import Foundation
import GameKernel
import Metal
import simd

public final class Character3DRuntimeAssetLoader {
    private static let meshPayloadMagic = Data("DFC3D-MESH-V1\n".utf8)
    private static let requiredMeshPayloadSchemaVersion = 2
    private static let forbiddenRuntimeSourcePrimPathTokens = [
        "authoring",
        "proxy",
        "preview",
        "usdassets",
    ]

    private let device: MTLDevice

    public init(device: MTLDevice) {
        self.device = device
    }

    public func loadVerifiedAsset(
        descriptor: Character3DRuntimePackageDescriptor,
        manifestURL: URL,
        assetRoot: URL
    ) throws -> CharacterAsset {
        let manifestData: Data
        do {
            manifestData = try Data(contentsOf: manifestURL)
        } catch {
            throw Character3DRuntimeAssetLoaderError.manifestReadFailed(path: manifestURL.path)
        }

        let manifest: Character3DAssetManifest
        do {
            manifest = try JSONDecoder().decode(Character3DAssetManifest.self, from: manifestData)
        } catch {
            throw Character3DRuntimeAssetLoaderError.manifestDecodeFailed(path: manifestURL.path)
        }

        let manifestSHA256 = Self.sha256Hex(manifestData)
        guard descriptor.manifestSHA256.lowercased() == manifestSHA256 else {
            throw Character3DRuntimeAssetLoaderError.descriptorManifestSHA256Mismatch(
                expected: descriptor.manifestSHA256.lowercased(),
                actual: manifestSHA256
            )
        }
        guard manifest.characterId == descriptor.characterId else {
            throw Character3DRuntimeAssetLoaderError.descriptorManifestMismatch(
                descriptorCharacterId: descriptor.characterId,
                manifestCharacterId: manifest.characterId
            )
        }
        guard !manifest.meshLODs.isEmpty else {
            throw Character3DRuntimeAssetLoaderError.missingMeshLODs
        }

        try validateDescriptorRuntimeFiles(descriptor, manifest: manifest)
        let runtimeFileById = try runtimeFileLookup(from: descriptor.runtimeFiles)
        let materialSurfaceById = try materialSurfaceLookup(from: manifest.materials)
        let materialIds = Set(materialSurfaceById.keys)
        let meshBuilder = MeshBuilder(device: device)
        var meshLODs: [Int: CharacterMeshCollection] = [:]

        for meshLOD in manifest.meshLODs {
            guard let lodLevel = meshLOD.lodLevel else {
                throw Character3DRuntimeAssetLoaderError.missingMeshLODLevel(lodId: meshLOD.id)
            }
            guard lodLevel >= 0 else {
                throw Character3DRuntimeAssetLoaderError.invalidMeshLODLevel(lodId: meshLOD.id, lodLevel: lodLevel)
            }
            guard meshLODs[lodLevel] == nil else {
                throw Character3DRuntimeAssetLoaderError.duplicateMeshLODLevel(lodLevel)
            }
            guard let payloadFileId = meshLOD.runtimeMeshPayloadFileId else {
                throw Character3DRuntimeAssetLoaderError.missingRuntimeMeshPayload(lodId: meshLOD.id)
            }
            guard let payloadFile = runtimeFileById[payloadFileId] else {
                throw Character3DRuntimeAssetLoaderError.runtimeMeshPayloadNotValidated(
                    lodId: meshLOD.id,
                    fileId: payloadFileId
                )
            }
            guard payloadFile.kind == .meshPayload else {
                throw Character3DRuntimeAssetLoaderError.runtimeMeshPayloadKindMismatch(
                    lodId: meshLOD.id,
                    fileId: payloadFileId,
                    actual: payloadFile.kind
                )
            }

            let payloadURL = assetRoot.appendingPathComponent(payloadFile.path)
            let payload = try loadMeshPayload(url: payloadURL, expectedFile: payloadFile, expectedLODLevel: lodLevel)
            let collection = try makeMeshCollection(
                payload: payload,
                lodId: meshLOD.id,
                materialIds: materialIds,
                meshBuilder: meshBuilder
            )

            guard collection.totalVertexCount == meshLOD.vertexCount else {
                throw Character3DRuntimeAssetLoaderError.meshPayloadVertexCountMismatch(
                    lodId: meshLOD.id,
                    expected: meshLOD.vertexCount,
                    actual: collection.totalVertexCount
                )
            }
            let actualTriangleCount = collection.totalIndexCount / 3
            guard actualTriangleCount == meshLOD.triangleCount else {
                throw Character3DRuntimeAssetLoaderError.meshPayloadTriangleCountMismatch(
                    lodId: meshLOD.id,
                    expected: meshLOD.triangleCount,
                    actual: actualTriangleCount
                )
            }

            meshLODs[lodLevel] = collection
        }

        return try CharacterAsset(
            descriptor: descriptor,
            manifestURL: manifestURL,
            assetRoot: assetRoot,
            materialSurfaceById: materialSurfaceById,
            meshLODs: meshLODs
        )
    }

    private func validateDescriptorRuntimeFiles(
        _ descriptor: Character3DRuntimePackageDescriptor,
        manifest: Character3DAssetManifest
    ) throws {
        let expectedFiles = manifest.files
            .filter(\.requiredAtRuntime)
            .map {
                Character3DRuntimeFileDescriptor(
                    id: $0.id,
                    path: $0.path,
                    kind: $0.kind,
                    sizeBytes: $0.sizeBytes,
                    sha256: $0.sha256.lowercased()
                )
            }
        let descriptorFiles = descriptor.runtimeFiles.map {
            Character3DRuntimeFileDescriptor(
                id: $0.id,
                path: $0.path,
                kind: $0.kind,
                sizeBytes: $0.sizeBytes,
                sha256: $0.sha256.lowercased()
            )
        }
        guard descriptorFiles == expectedFiles else {
            throw Character3DRuntimeAssetLoaderError.descriptorRuntimeFilesMismatch
        }
        guard descriptor.requiredRuntimeFileCount == expectedFiles.count else {
            throw Character3DRuntimeAssetLoaderError.descriptorRuntimeFileCountMismatch(
                expected: expectedFiles.count,
                actual: descriptor.requiredRuntimeFileCount
            )
        }
        let expectedBytes = expectedFiles.reduce(Int64(0)) { $0 + $1.sizeBytes }
        guard descriptor.requiredRuntimeBytes == expectedBytes else {
            throw Character3DRuntimeAssetLoaderError.descriptorRuntimeBytesMismatch(
                expected: expectedBytes,
                actual: descriptor.requiredRuntimeBytes
            )
        }
    }

    private func runtimeFileLookup(
        from files: [Character3DRuntimeFileDescriptor]
    ) throws -> [String: Character3DRuntimeFileDescriptor] {
        var lookup: [String: Character3DRuntimeFileDescriptor] = [:]
        for file in files {
            guard lookup[file.id] == nil else {
                throw Character3DRuntimeAssetLoaderError.duplicateRuntimeFileId(file.id)
            }
            lookup[file.id] = file
        }
        return lookup
    }

    private func materialSurfaceLookup(
        from materials: [Character3DMaterialSlot]
    ) throws -> [String: Character3DMaterialSurface] {
        var lookup: [String: Character3DMaterialSurface] = [:]
        for material in materials {
            guard lookup[material.id] == nil else {
                throw Character3DRuntimeAssetLoaderError.duplicateMaterialId(material.id)
            }
            lookup[material.id] = material.surface
        }
        return lookup
    }

    private func loadMeshPayload(
        url: URL,
        expectedFile: Character3DRuntimeFileDescriptor,
        expectedLODLevel: Int
    ) throws -> RuntimeMeshPayload {
        let data: Data
        do {
            data = try Data(contentsOf: url)
        } catch {
            throw Character3DRuntimeAssetLoaderError.payloadReadFailed(path: url.path)
        }

        let actualSizeBytes = Int64(data.count)
        guard actualSizeBytes == expectedFile.sizeBytes else {
            throw Character3DRuntimeAssetLoaderError.runtimeFileSizeMismatch(
                fileId: expectedFile.id,
                path: url.path,
                expected: expectedFile.sizeBytes,
                actual: actualSizeBytes
            )
        }
        let actualSHA256 = Self.sha256Hex(data)
        guard actualSHA256 == expectedFile.sha256.lowercased() else {
            throw Character3DRuntimeAssetLoaderError.runtimeFileSHA256Mismatch(
                fileId: expectedFile.id,
                path: url.path,
                expected: expectedFile.sha256.lowercased(),
                actual: actualSHA256
            )
        }

        guard data.starts(with: Self.meshPayloadMagic) else {
            throw Character3DRuntimeAssetLoaderError.payloadMagicMismatch(path: url.path)
        }

        let jsonData = Data(data.dropFirst(Self.meshPayloadMagic.count))
        let payload: RuntimeMeshPayload
        do {
            payload = try JSONDecoder().decode(RuntimeMeshPayload.self, from: jsonData)
        } catch {
            throw Character3DRuntimeAssetLoaderError.payloadDecodeFailed(path: url.path)
        }

        guard payload.schemaVersion == Self.requiredMeshPayloadSchemaVersion else {
            throw Character3DRuntimeAssetLoaderError.unsupportedPayloadSchemaVersion(
                path: url.path,
                expected: Self.requiredMeshPayloadSchemaVersion,
                actual: payload.schemaVersion
            )
        }
        guard payload.lodLevel == expectedLODLevel else {
            throw Character3DRuntimeAssetLoaderError.payloadLODLevelMismatch(
                path: url.path,
                expected: expectedLODLevel,
                actual: payload.lodLevel
            )
        }
        return payload
    }

    private func makeMeshCollection(
        payload: RuntimeMeshPayload,
        lodId: String,
        materialIds: Set<String>,
        meshBuilder: MeshBuilder
    ) throws -> CharacterMeshCollection {
        let collection = CharacterMeshCollection(lodLevel: payload.lodLevel)
        var seenGroups: Set<MeshGroup> = []

        for groupPayload in payload.groups {
            guard let group = MeshGroup(rawValue: groupPayload.group) else {
                throw Character3DRuntimeAssetLoaderError.unknownMeshGroup(
                    lodId: lodId,
                    group: groupPayload.group
                )
            }
            guard seenGroups.insert(group).inserted else {
                throw Character3DRuntimeAssetLoaderError.duplicateMeshGroup(
                    lodId: lodId,
                    group: group.rawValue
                )
            }
            guard !groupPayload.vertices.isEmpty else {
                throw Character3DRuntimeAssetLoaderError.emptyMeshGroup(
                    lodId: lodId,
                    group: group.rawValue
                )
            }
            guard groupPayload.indices.count >= 3, groupPayload.indices.count % 3 == 0 else {
                throw Character3DRuntimeAssetLoaderError.invalidIndexCount(
                    lodId: lodId,
                    group: group.rawValue,
                    indexCount: groupPayload.indices.count
                )
            }
            let vertexCount = groupPayload.vertices.count
            for index in groupPayload.indices where Int(index) >= vertexCount {
                throw Character3DRuntimeAssetLoaderError.indexOutOfBounds(
                    lodId: lodId,
                    group: group.rawValue,
                    index: index,
                    vertexCount: vertexCount
                )
            }
            let submeshes = try makeSubmeshes(
                groupPayload.submeshes,
                indexCount: groupPayload.indices.count,
                lodId: lodId,
                group: group.rawValue,
                materialIds: materialIds
            )

            let vertices = try groupPayload.vertices.map { vertexPayload in
                let validatedBoneWeights = try boneWeights(
                    vertexPayload.boneWeights,
                    lodId: lodId,
                    group: group.rawValue
                )
                return CharacterVertex(
                    position: try vector3(vertexPayload.position, field: "position", lodId: lodId, group: group.rawValue),
                    normal: try vector3(vertexPayload.normal, field: "normal", lodId: lodId, group: group.rawValue),
                    tangent: try vector4(vertexPayload.tangent, field: "tangent", lodId: lodId, group: group.rawValue),
                    uv: try vector2(vertexPayload.uv, field: "uv", lodId: lodId, group: group.rawValue),
                    boneIndices: try uintVector4(vertexPayload.boneIndices, field: "boneIndices", lodId: lodId, group: group.rawValue),
                    boneWeights: validatedBoneWeights
                )
            }

            guard let mesh = meshBuilder.buildCharacterMesh(
                vertices: vertices,
                indices: groupPayload.indices,
                group: group,
                lodLevel: payload.lodLevel,
                submeshes: submeshes
            ) else {
                throw Character3DRuntimeAssetLoaderError.gpuBufferCreationFailed(
                    lodId: lodId,
                    group: group.rawValue
                )
            }
            collection.addMesh(mesh)
        }

        guard collection.isComplete else {
            throw Character3DRuntimeAssetLoaderError.incompleteMeshLOD(
                lodLevel: payload.lodLevel,
                missingGroups: collection.missingGroups.map(\.rawValue).sorted()
            )
        }
        return collection
    }

    private func makeSubmeshes(
        _ payloads: [RuntimeMeshPayloadSubmesh]?,
        indexCount: Int,
        lodId: String,
        group: String,
        materialIds: Set<String>
    ) throws -> [MeshSubmesh] {
        guard let payloads, !payloads.isEmpty else {
            throw Character3DRuntimeAssetLoaderError.missingSubmeshes(lodId: lodId, group: group)
        }

        var seenIds: Set<String> = []
        var ranges: [(start: Int, end: Int, id: String)] = []
        var submeshes: [MeshSubmesh] = []
        submeshes.reserveCapacity(payloads.count)

        for payload in payloads {
            let id = payload.id.trimmingCharacters(in: .whitespacesAndNewlines)
            let partId = payload.partId.trimmingCharacters(in: .whitespacesAndNewlines)
            let semantic = payload.semantic.trimmingCharacters(in: .whitespacesAndNewlines)
            let materialId = payload.materialId.trimmingCharacters(in: .whitespacesAndNewlines)
            let sourcePrimPath = payload.sourcePrimPath.trimmingCharacters(in: .whitespacesAndNewlines)

            for (field, value) in [
                ("id", id),
                ("partId", partId),
                ("semantic", semantic),
                ("materialId", materialId),
                ("sourcePrimPath", sourcePrimPath),
            ] where value.isEmpty {
                throw Character3DRuntimeAssetLoaderError.invalidSubmeshIdentity(
                    lodId: lodId,
                    group: group,
                    field: field
                )
            }
            guard seenIds.insert(id).inserted else {
                throw Character3DRuntimeAssetLoaderError.duplicateSubmeshId(
                    lodId: lodId,
                    group: group,
                    id: id
                )
            }
            guard materialIds.contains(materialId) else {
                throw Character3DRuntimeAssetLoaderError.unknownSubmeshMaterial(
                    lodId: lodId,
                    group: group,
                    submeshId: id,
                    materialId: materialId
                )
            }
            do {
                try Character3DRuntimeMeshMaterialContract.validate(materialId: materialId, forGroup: group)
            } catch {
                throw Character3DRuntimeAssetLoaderError.submeshMaterialNotAllowed(
                    lodId: lodId,
                    group: group,
                    submeshId: id,
                    materialId: materialId
                )
            }
            guard sourcePrimPath.hasPrefix("/") else {
                throw Character3DRuntimeAssetLoaderError.invalidSubmeshSourcePrimPath(
                    lodId: lodId,
                    group: group,
                    submeshId: id,
                    sourcePrimPath: sourcePrimPath
                )
            }
            let loweredSourcePrimPath = sourcePrimPath.lowercased()
            for token in Self.forbiddenRuntimeSourcePrimPathTokens where loweredSourcePrimPath.contains(token) {
                throw Character3DRuntimeAssetLoaderError.forbiddenSubmeshSourcePrimPath(
                    lodId: lodId,
                    group: group,
                    submeshId: id,
                    sourcePrimPath: sourcePrimPath,
                    forbiddenToken: token
                )
            }
            guard payload.indexStart >= 0,
                  payload.indexCount > 0,
                  payload.indexStart % 3 == 0,
                  payload.indexCount % 3 == 0,
                  payload.indexStart + payload.indexCount <= indexCount else {
                throw Character3DRuntimeAssetLoaderError.invalidSubmeshIndexRange(
                    lodId: lodId,
                    group: group,
                    submeshId: id,
                    indexStart: payload.indexStart,
                    indexCount: payload.indexCount,
                    totalIndexCount: indexCount
                )
            }

            ranges.append((payload.indexStart, payload.indexStart + payload.indexCount, id))
            submeshes.append(
                MeshSubmesh(
                    id: id,
                    partId: partId,
                    semantic: semantic,
                    materialId: materialId,
                    sourcePrimPath: sourcePrimPath,
                    indexStart: payload.indexStart,
                    indexCount: payload.indexCount
                )
            )
        }

        var expectedStart = 0
        let sortedRanges = ranges.sorted { lhs, rhs in
            if lhs.start != rhs.start { return lhs.start < rhs.start }
            if lhs.end != rhs.end { return lhs.end < rhs.end }
            return lhs.id < rhs.id
        }
        for range in sortedRanges {
            guard range.start == expectedStart else {
                throw Character3DRuntimeAssetLoaderError.incompleteSubmeshCoverage(
                    lodId: lodId,
                    group: group,
                    expectedIndexStart: expectedStart,
                    actualIndexStart: range.start,
                    totalIndexCount: indexCount
                )
            }
            expectedStart = range.end
        }
        guard expectedStart == indexCount else {
            throw Character3DRuntimeAssetLoaderError.incompleteSubmeshCoverage(
                lodId: lodId,
                group: group,
                expectedIndexStart: expectedStart,
                actualIndexStart: indexCount,
                totalIndexCount: indexCount
            )
        }

        return submeshes
    }

    private func vector2(_ values: [Float], field: String, lodId: String, group: String) throws -> SIMD2<Float> {
        guard values.count == 2 else {
            throw Character3DRuntimeAssetLoaderError.invalidVectorWidth(
                lodId: lodId,
                group: group,
                field: field,
                expected: 2,
                actual: values.count
            )
        }
        try requireFinite(values, field: field, lodId: lodId, group: group)
        return SIMD2<Float>(values[0], values[1])
    }

    private func vector3(_ values: [Float], field: String, lodId: String, group: String) throws -> SIMD3<Float> {
        guard values.count == 3 else {
            throw Character3DRuntimeAssetLoaderError.invalidVectorWidth(
                lodId: lodId,
                group: group,
                field: field,
                expected: 3,
                actual: values.count
            )
        }
        try requireFinite(values, field: field, lodId: lodId, group: group)
        return SIMD3<Float>(values[0], values[1], values[2])
    }

    private func vector4(_ values: [Float], field: String, lodId: String, group: String) throws -> SIMD4<Float> {
        guard values.count == 4 else {
            throw Character3DRuntimeAssetLoaderError.invalidVectorWidth(
                lodId: lodId,
                group: group,
                field: field,
                expected: 4,
                actual: values.count
            )
        }
        try requireFinite(values, field: field, lodId: lodId, group: group)
        return SIMD4<Float>(values[0], values[1], values[2], values[3])
    }

    private func boneWeights(_ values: [Float], lodId: String, group: String) throws -> SIMD4<Float> {
        let weights = try vector4(values, field: "boneWeights", lodId: lodId, group: group)
        let components = [weights.x, weights.y, weights.z, weights.w]
        guard components.allSatisfy({ $0 >= 0.0 && $0 <= 1.0 }) else {
            throw Character3DRuntimeAssetLoaderError.invalidBoneWeightComponent(lodId: lodId, group: group)
        }
        let sum = components.reduce(0.0, +)
        guard abs(sum - 1.0) <= 0.001 else {
            throw Character3DRuntimeAssetLoaderError.invalidBoneWeightSum(lodId: lodId, group: group, sum: sum)
        }
        return weights
    }

    private func requireFinite(_ values: [Float], field: String, lodId: String, group: String) throws {
        guard values.allSatisfy(\.isFinite) else {
            throw Character3DRuntimeAssetLoaderError.invalidVectorComponent(
                lodId: lodId,
                group: group,
                field: field
            )
        }
    }

    private func uintVector4(_ values: [UInt32], field: String, lodId: String, group: String) throws -> SIMD4<UInt32> {
        guard values.count == 4 else {
            throw Character3DRuntimeAssetLoaderError.invalidVectorWidth(
                lodId: lodId,
                group: group,
                field: field,
                expected: 4,
                actual: values.count
            )
        }
        return SIMD4<UInt32>(values[0], values[1], values[2], values[3])
    }

    private static func sha256Hex(_ data: Data) -> String {
        SHA256.hash(data: data)
            .map { String(format: "%02x", $0) }
            .joined()
    }
}

public enum Character3DRuntimeAssetLoaderError: Error, Sendable, Equatable {
    case manifestReadFailed(path: String)
    case manifestDecodeFailed(path: String)
    case descriptorManifestSHA256Mismatch(expected: String, actual: String)
    case descriptorManifestMismatch(descriptorCharacterId: String, manifestCharacterId: String)
    case descriptorRuntimeFilesMismatch
    case descriptorRuntimeFileCountMismatch(expected: Int, actual: Int)
    case descriptorRuntimeBytesMismatch(expected: Int64, actual: Int64)
    case missingMeshLODs
    case duplicateRuntimeFileId(String)
    case duplicateMaterialId(String)
    case missingMeshLODLevel(lodId: String)
    case invalidMeshLODLevel(lodId: String, lodLevel: Int)
    case duplicateMeshLODLevel(Int)
    case missingRuntimeMeshPayload(lodId: String)
    case runtimeMeshPayloadNotValidated(lodId: String, fileId: String)
    case runtimeMeshPayloadKindMismatch(lodId: String, fileId: String, actual: Character3DAssetFileKind)
    case runtimeFileSizeMismatch(fileId: String, path: String, expected: Int64, actual: Int64)
    case runtimeFileSHA256Mismatch(fileId: String, path: String, expected: String, actual: String)
    case payloadReadFailed(path: String)
    case payloadMagicMismatch(path: String)
    case payloadDecodeFailed(path: String)
    case unsupportedPayloadSchemaVersion(path: String, expected: Int, actual: Int?)
    case payloadLODLevelMismatch(path: String, expected: Int, actual: Int)
    case unknownMeshGroup(lodId: String, group: String)
    case duplicateMeshGroup(lodId: String, group: String)
    case emptyMeshGroup(lodId: String, group: String)
    case invalidIndexCount(lodId: String, group: String, indexCount: Int)
    case indexOutOfBounds(lodId: String, group: String, index: UInt32, vertexCount: Int)
    case missingSubmeshes(lodId: String, group: String)
    case invalidSubmeshIdentity(lodId: String, group: String, field: String)
    case duplicateSubmeshId(lodId: String, group: String, id: String)
    case unknownSubmeshMaterial(lodId: String, group: String, submeshId: String, materialId: String)
    case submeshMaterialNotAllowed(lodId: String, group: String, submeshId: String, materialId: String)
    case invalidSubmeshSourcePrimPath(lodId: String, group: String, submeshId: String, sourcePrimPath: String)
    case forbiddenSubmeshSourcePrimPath(
        lodId: String,
        group: String,
        submeshId: String,
        sourcePrimPath: String,
        forbiddenToken: String
    )
    case invalidSubmeshIndexRange(
        lodId: String,
        group: String,
        submeshId: String,
        indexStart: Int,
        indexCount: Int,
        totalIndexCount: Int
    )
    case incompleteSubmeshCoverage(
        lodId: String,
        group: String,
        expectedIndexStart: Int,
        actualIndexStart: Int,
        totalIndexCount: Int
    )
    case invalidVectorWidth(lodId: String, group: String, field: String, expected: Int, actual: Int)
    case invalidVectorComponent(lodId: String, group: String, field: String)
    case invalidBoneWeightComponent(lodId: String, group: String)
    case invalidBoneWeightSum(lodId: String, group: String, sum: Float)
    case gpuBufferCreationFailed(lodId: String, group: String)
    case incompleteMeshLOD(lodLevel: Int, missingGroups: [String])
    case meshPayloadVertexCountMismatch(lodId: String, expected: Int, actual: Int)
    case meshPayloadTriangleCountMismatch(lodId: String, expected: Int, actual: Int)
}

private struct RuntimeMeshPayload: Decodable {
    let schemaVersion: Int?
    let lodLevel: Int
    let groups: [RuntimeMeshPayloadGroup]
}

private struct RuntimeMeshPayloadGroup: Decodable {
    let group: String
    let vertices: [RuntimeMeshPayloadVertex]
    let indices: [UInt32]
    let submeshes: [RuntimeMeshPayloadSubmesh]?
}

private struct RuntimeMeshPayloadSubmesh: Decodable {
    let id: String
    let partId: String
    let semantic: String
    let materialId: String
    let sourcePrimPath: String
    let indexStart: Int
    let indexCount: Int
}

private struct RuntimeMeshPayloadVertex: Decodable {
    let position: [Float]
    let normal: [Float]
    let tangent: [Float]
    let uv: [Float]
    let boneIndices: [UInt32]
    let boneWeights: [Float]
}
