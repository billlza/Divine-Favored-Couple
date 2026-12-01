import CryptoKit
import Foundation
import GameKernel
import MetalKit
import simd

/// Native DCC package used by the scene character. The separate MetaHuman
/// acceptance contract retains its existing provenance and outfit requirements.
struct CharacterNativePackage: Decodable {
    struct File: Decodable {
        let path: String
        let sizeBytes: Int
        let sha256: String

        func read(in root: URL) throws -> Data {
            guard path == URL(fileURLWithPath: path).lastPathComponent,
                  !path.isEmpty, sizeBytes > 0, sizeBytes < 120_000_000 else {
                throw PackageError.invalid("unsafe file \(path)")
            }
            let data = try Data(contentsOf: root.appendingPathComponent(path))
            guard data.count == sizeBytes, Self.hash(data) == sha256 else {
                throw PackageError.invalid("size or digest mismatch: \(path)")
            }
            return data
        }

        static func hash(_ data: Data) -> String {
            SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        }
    }

    struct Source: Decodable {
        let file: String
        let sha256: String
        let body: String
        let head: String
        let license: String
    }

    struct Material: Decodable {
        let id: String
        let name: String
        let color: [Float]
        let roughness: Float
        let metallic: Float
        let surface: Character3DMaterialSurface
        let albedo: String?
        let detail: String?
    }

    struct Part: Decodable {
        let id: String
        let group: MeshGroup
        let material: String
        let indexStart: Int
        let indexCount: Int
    }

    let schemaVersion: Int
    let format: String
    let characterId: String
    let displayName: String
    let source: Source
    let vertexStride: Int
    let vertexCount: Int
    let indexCount: Int
    let bounds: [[Float]]
    let vertices: File
    let indices: File
    let rig: File
    let swordplay: File?
    let textures: [File]
    let materials: [Material]
    let parts: [Part]

    enum PackageError: Error, LocalizedError {
        case missing
        case invalid(String)
        var errorDescription: String? {
            switch self {
            case .missing: "李清然的人物资源未安装"
            case .invalid(let detail): "李清然人物资源校验失败 (\(detail))"
            }
        }
    }

    static func loadBundled(device: MTLDevice) throws -> CharacterAsset {
        guard let url = AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json") else {
            throw PackageError.missing
        }
        return try load(manifestURL: url, device: device)
    }

    static func load(manifestURL: URL, device: MTLDevice) throws -> CharacterAsset {
        let data = try Data(contentsOf: manifestURL)
        let package = try JSONDecoder().decode(Self.self, from: data)
        return try package.asset(root: manifestURL.deletingLastPathComponent(), manifestURL: manifestURL,
                                 manifestData: data, device: device)
    }

    private func asset(root: URL, manifestURL: URL, manifestData: Data, device: MTLDevice) throws -> CharacterAsset {
        guard (1...2).contains(schemaVersion), format == "dcc-skinned-v1", characterId == "li_qingran",
              vertexStride == MemoryLayout<CharacterVertex>.stride,
              vertexCount > 20_000, vertexCount < 1_000_000,
              indexCount > 60_000, indexCount < 6_000_000, indexCount % 3 == 0,
              vertices.sizeBytes == vertexCount * vertexStride, indices.sizeBytes == indexCount * 4,
              source.sha256.count == 64, !source.body.isEmpty, !source.head.isEmpty,
              !source.license.isEmpty else { throw PackageError.invalid("mesh header") }
        let files = [vertices, indices, rig] + [swordplay].compactMap { $0 } + textures
        guard files.count < 64, files.allSatisfy({ $0.sizeBytes > 0 && $0.sizeBytes < 120_000_000 }),
              Set(files.map(\.path)).count == files.count,
              files.reduce(0, { $0 + $1.sizeBytes }) < 160_000_000 else {
            throw PackageError.invalid("duplicate files or memory budget")
        }
        var vertexData = try vertices.read(in: root)
        if schemaVersion == 1 {
            // This slot was padding in the original 96-byte vertex layout.
            let offset = MemoryLayout<CharacterVertex>.offset(of: \.lidTravel)!
            vertexData.withUnsafeMutableBytes { buffer in
                for i in 0..<vertexCount { buffer.storeBytes(of: SIMD2<Float>.zero, toByteOffset: i * vertexStride + offset, as: SIMD2<Float>.self) }
            }
        }
        let indexData = try indices.read(in: root)
        var rigData = try JSONDecoder().decode(CharacterRigAnimation.self, from: rig.read(in: root))
        if let swordplay {
            let bank = try JSONDecoder().decode(SwordArtBank.self, from: swordplay.read(in: root))
            try bank.validate(skeleton: rigData, digest: rig.sha256)
            rigData.swordplay = bank
        }
        try rigData.validate()
        try validateGeometry(vertexData, indexData, boneCount: rigData.bones.count)
        guard let vb = device.makeBuffer(bytes: [UInt8](vertexData), length: vertexData.count),
              let ib = device.makeBuffer(bytes: [UInt8](indexData), length: indexData.count) else {
            throw PackageError.invalid("GPU mesh allocation")
        }
        let dataMaps = Set(materials.compactMap(\.detail))
        guard dataMaps.isDisjoint(with: Set(materials.compactMap(\.albedo))) else { throw PackageError.invalid("conflicting texture colour spaces") }
        var texturesByName: [String: MTLTexture] = [:]
        let textureLoader = MTKTextureLoader(device: device)
        for file in textures {
            let bytes = try file.read(in: root)
            texturesByName[file.path] = try textureLoader.newTexture(data: bytes, options: [
                .SRGB: !dataMaps.contains(file.path), .origin: MTKTextureLoader.Origin.bottomLeft, .generateMipmaps: true
            ])
        }
        guard !materials.isEmpty, Set(materials.map(\.id)).count == materials.count else {
            throw PackageError.invalid("material identities")
        }
        var surfaces: [String: Character3DMaterialSurface] = [:]
        var authored: [String: CharacterSurfaceMaterial] = [:]
        for material in materials {
            guard material.color.count == 3, material.color.allSatisfy({ $0.isFinite && $0 >= 0 && $0 <= 1 }),
                  material.roughness.isFinite, (0...1).contains(material.roughness),
                  material.metallic.isFinite, (0...1).contains(material.metallic),
                  material.albedo.map({ texturesByName[$0] != nil }) ?? true,
                  material.detail.map({ texturesByName[$0] != nil }) ?? true else {
                throw PackageError.invalid("material \(material.id)")
            }
            surfaces[material.id] = material.surface
            authored[material.id] = CharacterSurfaceMaterial(
                color: SIMD3(material.color[0], material.color[1], material.color[2]),
                roughness: material.roughness, metallic: material.metallic,
                surface: material.surface, albedo: material.albedo.flatMap { texturesByName[$0] },
                detail: material.detail.flatMap { texturesByName[$0] })
        }
        var end = 0
        var identities = Set<String>()
        var grouped: [MeshGroup: [MeshSubmesh]] = [:]
        for part in parts {
            guard identities.insert(part.id).inserted, !part.id.isEmpty,
                  authored[part.material] != nil, part.indexStart == end,
                  part.indexCount > 0, part.indexCount % 3 == 0,
                  part.indexCount <= indexCount - end else { throw PackageError.invalid("part \(part.id)") }
            end += part.indexCount
            grouped[part.group, default: []].append(MeshSubmesh(
                id: part.id, partId: part.id, semantic: part.group.rawValue, materialId: part.material,
                sourcePrimPath: "/LiQingran/FullBody/\(part.id)", indexStart: part.indexStart, indexCount: part.indexCount))
        }
        guard end == indexCount else { throw PackageError.invalid("incomplete surface coverage") }
        let mesh = CharacterMeshCollection(lodLevel: 0)
        for group in MeshGroup.allCases {
            guard let submeshes = grouped[group], !submeshes.isEmpty else {
                throw PackageError.invalid("missing anatomical group \(group)")
            }
            mesh.addMesh(MeshData(vertices: vb, indices: ib, vertexCount: vertexCount, indexCount: indexCount,
                                  group: group, submeshes: submeshes))
        }
        let descriptor = Character3DRuntimePackageDescriptor(
            characterId: characterId, displayName: displayName, manifestSHA256: File.hash(manifestData),
            outfitIds: ["xianxia_cultivator"], runtimeFiles: files.map {
                Character3DRuntimeFileDescriptor(id: $0.path, path: $0.path,
                    kind: ($0.path == rig.path || $0.path == swordplay?.path) ? .skeleton : $0.path.hasSuffix("png") ? .texture : .meshPayload,
                    sizeBytes: Int64($0.sizeBytes), sha256: $0.sha256)
            }, requiredRuntimeFileCount: files.count, requiredRuntimeBytes: Int64(files.reduce(0) { $0 + $1.sizeBytes }))
        return try CharacterAsset(descriptor: descriptor, manifestURL: manifestURL, assetRoot: root,
            materialSurfaceById: surfaces, meshLODs: [0: mesh], authoredRig: rigData, authoredMaterials: authored)
    }

    private func validateGeometry(_ vertices: Data, _ indices: Data, boneCount: Int) throws {
        var low = SIMD3<Float>(repeating: .greatestFiniteMagnitude)
        var high = -low
        try vertices.withUnsafeBytes { bytes in
            for index in 0..<vertexCount {
                let v = bytes.loadUnaligned(fromByteOffset: index * vertexStride, as: CharacterVertex.self)
                guard [v.position.x,v.position.y,v.position.z,v.normal.x,v.normal.y,v.normal.z,v.uv.x,v.uv.y,
                       v.tangent.x,v.tangent.y,v.tangent.z,v.tangent.w,
                       v.boneWeights.x,v.boneWeights.y,v.boneWeights.z,v.boneWeights.w].allSatisfy(\.isFinite),
                      simd_length(v.lidTravel) <= 0.03, simd_length(v.normal) > 0.8, simd_length(v.normal) < 1.2,
                      (0..<4).allSatisfy({ v.boneIndices[$0] < boneCount && v.boneWeights[$0] >= 0 }),
                      abs(v.boneWeights.sum() - 1) < 0.001 else {
                    throw PackageError.invalid("vertex \(index)")
                }
                low = simd_min(low, v.position); high = simd_max(high, v.position)
            }
        }
        guard bounds.count == 2, bounds.allSatisfy({ $0.count == 3 && $0.allSatisfy(\.isFinite) }),
              abs(low.y) < 0.03, (1.55...1.95).contains(high.y),
              high.x - low.x < 1.4, high.z - low.z < 1,
              (0..<3).allSatisfy({ abs(low[$0]-bounds[0][$0]) < 0.001 && abs(high[$0]-bounds[1][$0]) < 0.001 }) else {
            throw PackageError.invalid("metre scale or grounded bounds")
        }
        try indices.withUnsafeBytes { bytes in
            for index in 0..<indexCount where bytes.loadUnaligned(fromByteOffset: index * 4, as: UInt32.self) >= vertexCount {
                throw PackageError.invalid("triangle index \(index)")
            }
        }
    }
}

struct CharacterSurfaceMaterial {
    let color: SIMD3<Float>
    let roughness: Float
    let metallic: Float
    let surface: Character3DMaterialSurface
    let albedo: MTLTexture?
    let detail: MTLTexture?
}

struct CharacterSurfaceUniforms {
    var color: SIMD3<Float>
    var metallic: Float
    var roughness: Float
    var surface: UInt32
    var hasDetail: UInt32
    var cloudDissolve: Float = 0

    init(_ material: CharacterSurfaceMaterial) {
        color = material.color; metallic = material.metallic; roughness = material.roughness
        switch material.surface {
        case .skin, .lip: surface = 1
        case .hair: surface = 2
        case .cloth: surface = 3
        case .eye: surface = 5
        case .metal, .jade, .weapon, .wood: surface = 4
        }
        hasDetail = material.detail == nil ? 0 : 1
    }
}
