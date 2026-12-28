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

    /// Both profiles carry the signed distance to the ribbon centre in
    /// vertex word seven. The owner controls dye replacement and draw order.
    enum Coverage: String, Decodable, Sendable {
        case strand
        case tassel

        var surface: Character3DMaterialSurface {
            switch self {
            case .strand: .hair
            case .tassel: .cloth
            }
        }

        var group: MeshGroup {
            switch self {
            case .strand: .hair
            case .tassel: .ornaments
            }
        }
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
        let skinResponse: String?
        let coverage: Coverage?
    }

    struct TravelCloth: Decodable {
        let albedo: String
        let detail: String
        let dyes: [String: [Float]]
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
    let travelCloth: TravelCloth?
    let parts: [Part]
    let stageFace: StageFace.Record?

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
        let asset = try load(manifestURL: url, device: device)
        guard asset.stageFace != nil else { throw PackageError.invalid("missing bundled facial performance") }
        return asset
    }

    static func load(manifestURL: URL, device: MTLDevice) throws -> CharacterAsset {
        let data = try Data(contentsOf: manifestURL)
        let package = try JSONDecoder().decode(Self.self, from: data)
        return try package.asset(root: manifestURL.deletingLastPathComponent(), manifestURL: manifestURL,
                                 manifestData: data, device: device)
    }

    /// Validate the versioned UV and dye contract before allocating character buffers.
    func dataTextureNames() throws -> Set<String> {
        guard (1...4).contains(schemaVersion), (schemaVersion >= 3) == (travelCloth != nil) else {
            throw PackageError.invalid("outfit version")
        }
        let strands = materials.filter { $0.coverage == .strand }
        guard strands.count == (schemaVersion == 4 ? 2 : 0) else { throw PackageError.invalid("strand profiles") }
        // Earlier V4 packs had opaque tassels. A pack using profiled
        // silk must supply the hair ornaments and the waist drop together.
        let tassels = materials.filter { $0.coverage == .tassel }
        guard tassels.isEmpty || (schemaVersion == 4 && tassels.count == 2) else {
            throw PackageError.invalid("tassel profiles")
        }
        for material in strands + tassels {
            guard let coverage = material.coverage, material.surface == coverage.surface,
                  material.albedo != nil, material.detail == nil else {
                throw PackageError.invalid("strand coverage on \(material.id)")
            }
        }
        var dataMaps = Set(materials.compactMap(\.detail))
        var colors = Set(materials.compactMap(\.albedo))
        let responses = materials.filter { $0.skinResponse != nil }
        guard responses.count == (schemaVersion >= 3 ? 1 : 0) else {
            throw PackageError.invalid("skin response count")
        }
        if let face = responses.first, let map = face.skinResponse {
            guard face.name == "Complexion", face.surface == .skin, face.albedo != nil, face.detail != nil,
                  map != travelCloth?.detail, dataMaps.insert(map).inserted else {
                throw PackageError.invalid("skin response domain")
            }
        }
        if let travelCloth {
            let cloth = materials.filter { $0.surface == .cloth && $0.albedo != nil && $0.coverage == nil }
            guard !cloth.isEmpty, Set(cloth.map(\.id)) == Set(travelCloth.dyes.keys),
                  travelCloth.dyes.values.allSatisfy({ $0.count == 3 && $0.allSatisfy { $0.isFinite && (0...1).contains($0) } }) else {
                throw PackageError.invalid("travel cloth dyes")
            }
            dataMaps.insert(travelCloth.detail)
            colors.insert(travelCloth.albedo)
            guard colors.union(dataMaps) == Set(textures.map(\.path)) else {
                throw PackageError.invalid("missing or unreferenced texture")
            }
        }
        guard dataMaps.isDisjoint(with: colors) else { throw PackageError.invalid("conflicting texture colour spaces") }
        return dataMaps
    }

    /// Convert the old two-axis blink exactly once after the file's digest and byte count are known.
    /// V1 did not assign the eyelid bytes. V2 and V3 store two Float values in metres.
    static func upgradeVertices(_ data: inout Data, from version: Int) throws {
        guard (1...3).contains(version), !data.isEmpty, data.count.isMultiple(of: CharacterVertex.stride) else {
            throw PackageError.invalid("legacy vertex layout")
        }
        try data.withUnsafeMutableBytes { buffer in
            for start in stride(from: 0, to: buffer.count, by: CharacterVertex.stride) {
                if version < 3 {
                    buffer.storeBytes(of: Float.zero, toByteOffset: start + CharacterVertex.occlusionOffset, as: Float.self)
                }
                buffer.storeBytes(of: Float.zero, toByteOffset: start + CharacterVertex.strandOffset, as: Float.self)
                let offset = start + CharacterVertex.lidOffset
                var encoded = SIMD4<Int16>.zero
                if version >= 2 {
                    let old = buffer.loadUnaligned(fromByteOffset: offset, as: SIMD2<Float>.self)
                    guard simd_length(old) <= 0.03 else { throw PackageError.invalid("legacy blink at byte \(offset)") }
                    encoded.y = Int16((old.x * 1_000_000).rounded())
                    encoded.z = Int16((old.y * 1_000_000).rounded())
                }
                buffer.storeBytes(of: encoded, toByteOffset: offset, as: SIMD4<Int16>.self)
            }
        }
    }

    func validatedFiles() throws -> [File] {
        guard format == "dcc-skinned-v1", characterId == "li_qingran",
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
        return files
    }

    private func asset(root: URL, manifestURL: URL, manifestData: Data, device: MTLDevice) throws -> CharacterAsset {
        let dataMaps = try dataTextureNames()
        let files = try validatedFiles()
        var vertexData = try vertices.read(in: root)
        if schemaVersion < 4 { try Self.upgradeVertices(&vertexData, from: schemaVersion) }
        let indexData = try indices.read(in: root)
        var rigData = try JSONDecoder().decode(CharacterRigAnimation.self, from: rig.read(in: root))
        if let swordplay {
            let bank = try JSONDecoder().decode(SwordArtBank.self, from: swordplay.read(in: root))
            try bank.validate(skeleton: rigData, digest: rig.sha256)
            rigData.swordplay = bank
        }
        try rigData.validate()
        let grouped = try submeshes(vertexData, indexData)
        let soles = try validateGeometry(vertexData, bones: rigData.bones)
        // Historical stand-alone packs predate the scripted face. The
        // shipped cast is checked for this capability in loadBundled.
        let expressions = try stageFace.map { try StageFace($0, package: self, indices: indexData, device: device) }
        guard let vb = device.makeBuffer(bytes: [UInt8](vertexData), length: vertexData.count),
              let ib = device.makeBuffer(bytes: [UInt8](indexData), length: indexData.count) else {
            throw PackageError.invalid("GPU mesh allocation")
        }
        var texturesByName: [String: MTLTexture] = [:]
        let textureLoader = MTKTextureLoader(device: device)
        for file in textures {
            let bytes = try file.read(in: root)
            texturesByName[file.path] = try textureLoader.newTexture(data: bytes, options: [
                .SRGB: !dataMaps.contains(file.path), .origin: MTKTextureLoader.Origin.bottomLeft, .generateMipmaps: true
            ])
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
            if material.coverage != nil {
                guard let name = material.albedo, let profile = texturesByName[name],
                      profile.width == 64, profile.height == 64 else {
                    throw PackageError.invalid("strand lookup on \(material.id)")
                }
            }
            surfaces[material.id] = material.surface
            let skin = try material.skinResponse.map { name in
                guard let response = texturesByName[name], let detailName = material.detail,
                      let normal = texturesByName[detailName], response.width == normal.width, response.height == normal.height else {
                    throw PackageError.invalid("skin response maps")
                }
                return response
            }
            var travel: CharacterSurfaceMaterial.Fabric?
            if let travelCloth, let dye = travelCloth.dyes[material.id] {
                guard let albedo = texturesByName[travelCloth.albedo], let detail = texturesByName[travelCloth.detail],
                      albedo.width == detail.width, albedo.height == detail.height else {
                    throw PackageError.invalid("travel cloth maps")
                }
                travel = .init(color: SIMD3(dye[0], dye[1], dye[2]), albedo: albedo, detail: detail)
            }
            authored[material.id] = CharacterSurfaceMaterial(
                color: SIMD3(material.color[0], material.color[1], material.color[2]),
                roughness: material.roughness, metallic: material.metallic,
                surface: material.surface, albedo: material.albedo.flatMap { texturesByName[$0] },
                detail: material.detail.flatMap { texturesByName[$0] }, skinResponse: skin, travel: travel,
                coverage: material.coverage)
        }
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
            materialSurfaceById: surfaces, meshLODs: [0: mesh], authoredRig: rigData, authoredMaterials: authored,
            soles: soles, stageFace: expressions)
    }

    /// The byte counts were checked against the manifest before reading either file.
    /// Check each index in its material domain before allocating GPU buffers.
    private func submeshes(_ vertices: Data, _ indices: Data) throws -> [MeshGroup: [MeshSubmesh]] {
        guard !materials.isEmpty, Set(materials.map(\.id)).count == materials.count else {
            throw PackageError.invalid("material identities")
        }
        let palette = Dictionary(uniqueKeysWithValues: materials.map { ($0.id, $0) })
        var end = 0
        var identities = Set<String>()
        var grouped: [MeshGroup: [MeshSubmesh]] = [:]
        var drawingStrands = false
        for part in parts {
            guard identities.insert(part.id).inserted, !part.id.isEmpty,
                  let material = palette[part.material], part.indexStart == end,
                  part.indexCount > 0, part.indexCount % 3 == 0,
                  part.indexCount <= indexCount - end else { throw PackageError.invalid("part \(part.id)") }
            let strand = material.coverage != nil
            if let coverage = material.coverage {
                guard part.group == coverage.group else { throw PackageError.invalid("strand group \(part.id)") }
                if coverage == .strand { drawingStrands = true }
            } else if drawingStrands && part.group == .hair {
                throw PackageError.invalid("opaque hair after strands")
            }
            end += part.indexCount
            try vertices.withUnsafeBytes { points in
                try indices.withUnsafeBytes { corners in
                    for index in part.indexStart..<end {
                        let corner = corners.loadUnaligned(fromByteOffset: index * 4, as: UInt32.self)
                        guard corner < vertexCount else { throw PackageError.invalid("triangle index \(index)") }
                        let start = Int(corner) * vertexStride
                        let offset = points.loadUnaligned(fromByteOffset: start + CharacterVertex.strandOffset, as: Float.self)
                        guard strand ? abs(offset) > 1e-8 && abs(offset) <= 0.002 : offset == 0 else {
                            throw PackageError.invalid("strand offset at vertex \(corner)")
                        }
                        if strand {
                            let uv = points.loadUnaligned(fromByteOffset: start + CharacterVertex.uvOffset, as: SIMD2<Float>.self)
                            guard abs(abs(uv.x - 0.5) - 0.492) <= 1e-6, (0.008..<0.992).contains(uv.y) else {
                                throw PackageError.invalid("strand coordinates at vertex \(corner)")
                            }
                        }
                    }
                }
            }
            grouped[part.group, default: []].append(MeshSubmesh(
                id: part.id, partId: part.id, semantic: part.group.rawValue, materialId: part.material,
                sourcePrimPath: "/LiQingran/FullBody/\(part.id)", indexStart: part.indexStart, indexCount: part.indexCount))
        }
        guard end == indexCount else { throw PackageError.invalid("incomplete surface coverage") }
        return grouped
    }

    private func validateGeometry(_ vertices: Data, bones: [CharacterRigAnimation.Bone]) throws -> TravelFooting.Pair? {
        let boneCount = bones.count
        var low = SIMD3<Float>(repeating: .greatestFiniteMagnitude)
        var high = -low
        guard bounds.count == 2, bounds.allSatisfy({ $0.count == 3 && $0.allSatisfy(\.isFinite) }) else {
            throw PackageError.invalid("mesh bounds")
        }
        let floor = bounds[0][1]
        var samples: [Int: [SIMD3<Float>]] = [:]
        var hasContactShade = false
        var hasLidArc = false
        try vertices.withUnsafeBytes { bytes in
            for index in 0..<vertexCount {
                let v = bytes.loadUnaligned(fromByteOffset: index * vertexStride, as: CharacterVertex.self)
                let shade = bytes.loadUnaligned(fromByteOffset: index * vertexStride + CharacterVertex.occlusionOffset, as: Float.self)
                guard (0...1).contains(shade) else { throw PackageError.invalid("occlusion at vertex \(index)") }
                hasContactShade = hasContactShade || shade > 0
                if schemaVersion == 4, v.lidMicrometres != .zero {
                    let motion = SIMD4<Float>(v.lidMicrometres)
                    // Match the 7.8 mm curvature used in lid_arc.py, allowing one micron for rounding.
                    let rise = motion.y * motion.y / (8 * 7_800)
                    guard simd_length(SIMD3(motion.x, motion.y, motion.z)) <= 30_000,
                          (-4_000...0).contains(motion.w), abs(motion.w + rise) <= 1 else {
                        throw PackageError.invalid("eyelid at vertex \(index)")
                    }
                    hasLidArc = hasLidArc || motion.w < -1_000
                }
                guard [v.position.x,v.position.y,v.position.z,v.normal.x,v.normal.y,v.normal.z,v.uv.x,v.uv.y,
                       v.tangent.x,v.tangent.y,v.tangent.z,v.tangent.w,
                       v.boneWeights.x,v.boneWeights.y,v.boneWeights.z,v.boneWeights.w].allSatisfy(\.isFinite),
                      simd_length(v.normal) > 0.8, simd_length(v.normal) < 1.2,
                      (0..<4).allSatisfy({ v.boneIndices[$0] < boneCount && v.boneWeights[$0] >= 0 }),
                      abs(v.boneWeights.sum() - 1) < 0.001 else {
                    throw PackageError.invalid("vertex \(index)")
                }
                low = simd_min(low, v.position); high = simd_max(high, v.position)
                if travelCloth != nil && v.position.y < floor + 0.0001 {
                    let joint = Int(v.boneIndices.x)
                    guard v.boneWeights.x == 1, ["foot_L", "foot_R"].contains(bones[joint].name),
                          samples[joint, default: []].count < 512 else { throw PackageError.invalid("sole binding") }
                    samples[joint, default: []].append(v.position)
                }
            }
        }
        guard schemaVersion < 3 || hasContactShade else { throw PackageError.invalid("missing contact shade") }
        guard schemaVersion < 4 || hasLidArc else { throw PackageError.invalid("missing lid arc") }
        guard abs(low.y) < 0.03, (1.55...1.95).contains(high.y),
              high.x - low.x < 1.4, high.z - low.z < 1,
              (0..<3).allSatisfy({ abs(low[$0]-bounds[0][$0]) < 0.001 && abs(high[$0]-bounds[1][$0]) < 0.001 }) else {
            throw PackageError.invalid("metre scale or grounded bounds")
        }
        guard travelCloth != nil else { return nil }
        func sole(_ name: String) throws -> TravelFooting.Shoe {
            guard let bone = bones.firstIndex(where: { $0.name == name }), let points = samples[bone] else {
                throw PackageError.invalid("missing sole \(name)")
            }
            return try TravelFooting.Shoe(bone: bone, vertices: points, inverseBind: bones[bone].inverseBindMatrix)
        }
        return try TravelFooting.Pair(left: sole("foot_L"), right: sole("foot_R"))
    }
}

struct CharacterSurfaceMaterial {
    struct Fabric {
        let color: SIMD3<Float>
        let albedo: MTLTexture
        let detail: MTLTexture
    }

    let color: SIMD3<Float>
    let roughness: Float
    let metallic: Float
    let surface: Character3DMaterialSurface
    let albedo: MTLTexture?
    let detail: MTLTexture?
    var skinResponse: MTLTexture?
    var travel: Fabric?
    var coverage: CharacterNativePackage.Coverage?

    func dressedForTravel() -> Self {
        guard let travel else { return self }
        return Self(color: travel.color, roughness: 0.72, metallic: 0, surface: .cloth,
                    albedo: travel.albedo, detail: travel.detail)
    }

    /// Coverage is one on opaque materials. The surviving edges of hair cards blend over
    /// the skin or the underlying locks. The depth-only pipeline never enables blending.
    static func configureCoverage(_ target: MTLRenderPipelineColorAttachmentDescriptor) {
        target.isBlendingEnabled = true
        target.sourceRGBBlendFactor = .sourceAlpha
        target.destinationRGBBlendFactor = .oneMinusSourceAlpha
        target.sourceAlphaBlendFactor = .one
        target.destinationAlphaBlendFactor = .oneMinusSourceAlpha
    }
}

struct CharacterSurfaceUniforms {
    // Matches CharacterFinish in Shaders.metal. Pass the UInt32 value explicitly,
    // since the Swift enum itself need not occupy four bytes.
    private enum Finish: UInt32 {
        case skin = 1, hair, cloth, hard, eye, mouth, chasedSilver

        init(_ surface: Character3DMaterialSurface) {
            switch surface {
            case .skin: self = .skin
            case .hair: self = .hair
            case .cloth: self = .cloth
            case .metal, .jade, .weapon, .wood: self = .hard
            case .eye: self = .eye
            // The vermilion is painted on the facial surface. Only the tissue
            // and enamel behind it use this material domain in the DCC package.
            case .lip: self = .mouth
            }
        }
    }

    var color: SIMD3<Float>
    var metallic: Float
    var roughness: Float
    var finish: UInt32
    var hasDetail: UInt32
    /// How far Cloud Without Form has eroded her, along the lines of sight from `cloudLens`, the main camera's eye,
    /// read where they pass `cloudCentre`, her middle.
    var cloudDissolve: Float = 0
    var hasSkinResponse: UInt32
    var hasStrandCoverage: UInt32
    /// Additional variance of unresolved fibres, in squared roughness units.
    var fibreVariance: Float = 0
    var cloudLens: SIMD3<Float> = .zero
    var cloudCentre: SIMD3<Float> = .zero
    var isForelock: UInt32 = 0
    /// Linear pigment and thread visibility. Zero for the ordinary outfit.
    var ceremonialDye: SIMD4<Float> = .zero
    var reflectionProbe = SIMD4<Float>.zero

    init(silverMask: ArenaFaceGuard) {
        self.init(silverMask.silver)
        finish = Finish.chasedSilver.rawValue
        reflectionProbe = silverMask.probe
    }

    mutating func dressForArena(_ material: CharacterSurfaceMaterial) {
        if material.surface == .cloth {
            ceremonialDye = material.albedo == nil
                ? SIMD4(0.167, 0.251, 0.281, 0.42)
                : SIMD4(0.841, 0.87, 0.914, 0.37)
        }
    }

    mutating func dressForCeremony(_ material: CharacterSurfaceMaterial) {
        switch material.surface {
        case .cloth:
            if material.coverage == .tassel {
                ceremonialDye = SIMD4(0.82, 0.406, 0.073, 0.12)
            } else if material.albedo == nil {
                ceremonialDye = SIMD4(0.76, 0.376, 0.084, 0.26)
            } else {
                ceremonialDye = SIMD4(0.692, 0.013, 0.022, 1)
            }
        case .metal, .jade:
            ceremonialDye = SIMD4(0.91, 0.537, 0.137, 0.14)
        default: break
        }
    }

    init(_ material: CharacterSurfaceMaterial) {
        color = material.color; metallic = material.metallic; roughness = material.roughness
        finish = Finish(material.surface).rawValue
        hasDetail = material.detail == nil ? 0 : 1
        hasSkinResponse = material.skinResponse == nil ? 0 : 1
        hasStrandCoverage = material.coverage == nil ? 0 : 1
    }
}
