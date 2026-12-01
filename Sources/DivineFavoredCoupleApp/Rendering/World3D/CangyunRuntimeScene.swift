import CryptoKit
import Foundation
import MetalKit
import GameKernel
import simd

struct CangyunRuntimeScene {
    struct Material {
        let color: SIMD4<Float>
        let texture: MTLTexture?
        let cutout: Bool
        let detail: MTLTexture?
        let response: SIMD4<Float>
        let horizon: Bool
    }
    enum Anchor: String, Decodable { case trainingDummy }

    struct Part {
        let anchor: Anchor?
        let start: Int
        let count: Int
        let material: Int
    }
    struct Instance {
        let part: Int
        let matrix: simd_float4x4
    }
    struct Batch {
        let part: Int
        let matrices: MTLBuffer
        let count: Int
    }

    let route: CangyunWalkRoute.ID?
    let vertices: MTLBuffer
    let indices: MTLBuffer
    let materials: [Material]
    let parts: [Part]
    let batches: [Batch]

    let hasTrainingDummy: Bool
    let daylight: WalkDaylight

    func encode(_ encoder: MTLRenderCommandEncoder, viewProjection: simd_float4x4,
                eye: SIMD3<Float>, time: Float, character: Character3DRenderer? = nil, horizonOrigin: SIMD3<Float>? = nil,
                dummyPosition: SIMD3<Float>? = nil, swordLamps: SwordLamps = .init()) {
        daylight.begin(encoder, projection: viewProjection, eye: eye, time: time, character: character, dummyPosition: dummyPosition)
        var lamps = swordLamps
        encoder.setFragmentBytes(&lamps,length:MemoryLayout<SwordLamps>.stride,index:7)
        encoder.setVertexBuffer(vertices, offset: 0, index: 0)
        let nearFrame = WalkDaylight.Frame(projection: viewProjection, eyeTime: SIMD4(eye,time))
        var shifted = matrix_identity_float4x4
        let origin = horizonOrigin.map { SIMD3($0.x,0,$0.z) } ?? .zero
        shifted.columns.3 = SIMD4(origin,1)
        let farFrame = WalkDaylight.Frame(projection: viewProjection * shifted, eyeTime: SIMD4(eye-origin,time))
        var dummyFrame = nearFrame
        dummyFrame.anchor = SIMD4(dummyPosition ?? .zero, 0)
        var boundAnchor: Anchor?
        var drawingHorizon = false
        for batch in batches {
            let part = parts[batch.part], material = materials[part.material]
            if part.anchor == .trainingDummy && dummyPosition == nil { continue }
            if material.horizon != drawingHorizon || part.anchor != boundAnchor {
                boundAnchor = part.anchor
                drawingHorizon = material.horizon
                var camera = boundAnchor == .trainingDummy ? dummyFrame : (drawingHorizon ? farFrame : nearFrame)
                encoder.setVertexBytes(&camera, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 1)
                encoder.setFragmentBytes(&camera, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 0)
            }
            var surface = WalkDaylight.Surface(color: material.color, response: material.response,
                maps: SIMD4(material.texture == nil ? 0 : 1, material.detail == nil ? 0 : 1, material.cutout ? 1 : 0, 0))
            encoder.setVertexBuffer(batch.matrices, offset: 0, index: 2)
            encoder.setVertexBytes(&surface, length: MemoryLayout<WalkDaylight.Surface>.stride, index: 3)
            encoder.setFragmentBytes(&surface, length: MemoryLayout<WalkDaylight.Surface>.stride, index: 1)
            encoder.setFragmentTexture(material.texture ?? daylight.sky, index: 0)
            encoder.setFragmentTexture(material.detail ?? daylight.sky, index: 1)
            encoder.drawIndexedPrimitives(type: .triangle, indexCount: part.count, indexType: .uint32,
                indexBuffer: indices, indexBufferOffset: part.start * 4, instanceCount: batch.count)
        }
    }

    enum LoadError: LocalizedError {
        case missingAsset
        case invalidAsset
        case allocationFailed
        var errorDescription: String? {
            switch self {
            case .missingAsset: "三维场景资源尚未安装"
            case .invalidAsset: "三维场景资源校验失败"
            case .allocationFailed: "场景网格显存分配失败"
            }
        }
    }

    private struct Manifest: Decodable {
        struct Material: Decodable {
            let name: String
            let texture: String?
            let surfaceMap: String?
            let cutout: Bool?
            let roughness: Float?
            let saturation: Float?
            let leafMotion: Float?
            let horizon: Bool?
            let color: [Float]
        }
        struct Part: Decodable {
            let anchor: Anchor?
            let firstIndex: Int
            let indexCount: Int
            let material: Int
        }
        struct Instance: Decodable {
            let part: Int
            let matrix: [Float]
        }
        let version: Int
        let sky: String?
        let route: CangyunWalkRoute.ID?
        let scene: String?
        let vertexFile: String
        let vertexStride: Int
        let vertexCount: Int
        let indexFile: String
        let indexCount: Int
        let indexSHA256: String
        let materials: [Material]
        let parts: [Part]
        let instances: [Instance]
        let sha256: String
    }

    static func load(_ id: CangyunWalkRoute.ID, device: MTLDevice, colorFormat: MTLPixelFormat = .bgra8Unorm) throws -> Self {
        guard let url = AppResources.bundle.url(forResource: "\(id.rawValue).runtime", withExtension: "json") else {
            throw LoadError.missingAsset
        }
        return try load(from: url, route: id, device: device, colorFormat: colorFormat)
    }

    static func load(from url: URL, route: CangyunWalkRoute.ID, device: MTLDevice, colorFormat: MTLPixelFormat = .bgra8Unorm) throws -> Self {
        try loadMesh(from: url, route: route, scene: nil, device: device, colorFormat: colorFormat)
    }

    static func trainingCourt(device: MTLDevice, colorFormat: MTLPixelFormat) throws -> Self {
        let name = "training_court"
        guard let url = AppResources.bundle.url(forResource: name + ".runtime", withExtension: "json") else {
            throw LoadError.missingAsset
        }
        return try loadMesh(from: url, route: nil, scene: name, device: device, colorFormat: colorFormat)
    }

    private static func loadMesh(from url: URL, route: CangyunWalkRoute.ID?, scene: String?,
                                 device: MTLDevice, colorFormat: MTLPixelFormat) throws -> Self {
        let manifest = try JSONDecoder().decode(Manifest.self, from: Data(contentsOf: url))
        func file(_ name: String) throws -> URL {
            guard !name.isEmpty, URL(fileURLWithPath: name).lastPathComponent == name,
                  !name.contains(".."), !name.contains("\\") else { throw LoadError.invalidAsset }
            return url.deletingLastPathComponent().appendingPathComponent(name)
        }
        guard (1...2).contains(manifest.version), manifest.route == route, manifest.scene == scene, manifest.vertexStride == MemoryLayout<WorldMeshVertex>.stride,
              (3...4_000_000).contains(manifest.vertexCount), (3...12_000_000).contains(manifest.indexCount),
              !manifest.parts.isEmpty,
              (1...12000).contains(manifest.instances.count), (1...256).contains(manifest.materials.count) else {
            throw LoadError.invalidAsset
        }
        let data = try Data(contentsOf: file(manifest.vertexFile), options: .mappedIfSafe)
        let hash = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        guard data.count == manifest.vertexCount * manifest.vertexStride, hash == manifest.sha256 else {
            throw LoadError.invalidAsset
        }
        let finite = data.withUnsafeBytes { raw in raw.bindMemory(to: Float.self).allSatisfy(\.isFinite) }
        guard finite else { throw LoadError.invalidAsset }
        let indexData = try Data(contentsOf: file(manifest.indexFile), options: .mappedIfSafe)
        let indexHash = SHA256.hash(data: indexData).map { String(format: "%02x", $0) }.joined()
        guard indexData.count == manifest.indexCount * 4, indexHash == manifest.indexSHA256,
              indexData.withUnsafeBytes({ $0.bindMemory(to: UInt32.self).allSatisfy { $0 < UInt32(manifest.vertexCount) } }) else {
            throw LoadError.invalidAsset
        }
        let textureLoader = MTKTextureLoader(device: device)
        var textureCache: [URL: (map: MTLTexture, color: Bool)] = [:]
        func image(_ url: URL, color: Bool) throws -> MTLTexture {
            if let cached = textureCache[url] {
                guard cached.color == color else { throw LoadError.invalidAsset }
                return cached.map
            }
            let map = try textureLoader.newTexture(URL: url, options: [
                .SRGB: color, .generateMipmaps: true, .textureUsage: MTLTextureUsage.shaderRead.rawValue
            ])
            textureCache[url] = (map, color)
            return map
        }
        let sky: MTLTexture
        if let name = manifest.sky {
            sky = try image(file(name), color: true)
        } else if manifest.version == 1,
                  let legacySky = AppResources.bundle.url(forResource: "pingxi_dawn", withExtension: "png") {
            sky = try image(legacySky, color: true)
        } else {
            throw LoadError.missingAsset
        }
        let materials = try manifest.materials.map { material in
            let rough = material.roughness ?? 0.8, saturation = material.saturation ?? 1
            let motion = material.leafMotion ?? 0
            guard (material.horizon != true || scene != nil), material.color.count == 4, material.color.allSatisfy({ $0.isFinite && $0 >= 0 && $0 <= 4 }),
                  (0...1).contains(rough), (0...2).contains(saturation), (0...1).contains(motion),
                  material.cutout != true || material.texture != nil,
                  manifest.version == 1 || (material.roughness != nil && (material.texture == nil || material.surfaceMap != nil || material.cutout == true))
            else { throw LoadError.invalidAsset }
            let texture = try material.texture.map { try image(file($0), color: true) }
            let detail = try material.surfaceMap.map { try image(file($0), color: false) }
            return Material(color: SIMD4(material.color[0], material.color[1], material.color[2], material.color[3]),
                texture: texture, cutout: material.cutout == true, detail: detail, response: SIMD4(rough, saturation, motion, manifest.version == 2 ? 1 : 0), horizon: material.horizon == true)
        }
        let parts = try manifest.parts.map { part in
            guard part.firstIndex >= 0, part.indexCount > 0, part.indexCount % 3 == 0,
                  part.firstIndex <= manifest.indexCount,
                  part.indexCount <= manifest.indexCount - part.firstIndex,
                  materials.indices.contains(part.material) else { throw LoadError.invalidAsset }
            guard part.anchor == nil || (scene == "training_court" && !materials[part.material].horizon) else {
                throw LoadError.invalidAsset
            }
            return Part(anchor: part.anchor, start: part.firstIndex, count: part.indexCount, material: part.material)
        }
        let instances = try manifest.instances.map { placement in
            let m = placement.matrix
            guard parts.indices.contains(placement.part), m.count == 16, m.allSatisfy(\.isFinite),
                  abs(m[3]) < .ulpOfOne, abs(m[7]) < .ulpOfOne, abs(m[11]) < .ulpOfOne,
                  abs(m[15] - 1) < .ulpOfOne else { throw LoadError.invalidAsset }
            return Instance(part: placement.part, matrix: simd_float4x4(columns: (
                SIMD4(m[0], m[1], m[2], m[3]), SIMD4(m[4], m[5], m[6], m[7]),
                SIMD4(m[8], m[9], m[10], m[11]), SIMD4(m[12], m[13], m[14], m[15])
            )))
        }
        let buffer = data.withUnsafeBytes { raw -> MTLBuffer? in
            guard let base = raw.baseAddress else { return nil }
            return device.makeBuffer(bytes: base, length: data.count, options: .storageModeShared)
        }
        guard let buffer else { throw LoadError.allocationFailed }
        let indexBuffer = indexData.withUnsafeBytes { raw -> MTLBuffer? in
            guard let base = raw.baseAddress else { return nil }
            return device.makeBuffer(bytes: base, length: indexData.count, options: .storageModeShared)
        }
        guard let indexBuffer else { throw LoadError.allocationFailed }
        let grouped = Dictionary(grouping: instances, by: \.part)
        let batches = try grouped.sorted(by: { $0.key < $1.key }).map { part, placements in
            let transforms = placements.map(\.matrix)
            let buffer = transforms.withUnsafeBufferPointer { values -> MTLBuffer? in
                guard let base = values.baseAddress else { return nil }
                return device.makeBuffer(bytes: base, length: values.count * MemoryLayout<simd_float4x4>.stride,
                                         options: .storageModeShared)
            }
            guard let matrices = buffer else {
                throw LoadError.allocationFailed
            }
            return Batch(part: part, matrices: matrices, count: transforms.count)
        }
        let daylight = try WalkDaylight(device: device, colorFormat: colorFormat, sky: sky, vertices: buffer, indices: indexBuffer, materials: materials, parts: parts, batches: batches)
        return Self(route: route, vertices: buffer, indices: indexBuffer, materials: materials, parts: parts, batches: batches, hasTrainingDummy: parts.contains { $0.anchor == .trainingDummy }, daylight: daylight)
    }
}
