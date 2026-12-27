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
        let reflection: MTLTexture?
        let cornea: Bool
        let silt: Bool
        let response: SIMD4<Float>
        let horizon: Bool
        var hillside = false
        var valleySurface: ValleySurface?
        var journeySurface: JourneySurface = .matter
        var emission: SIMD3<Float> = .zero
        var atlasNormal = false

        enum ValleySurface: String, Decodable {
            case plaster, cliff, pine, fall, pool
        }

        /// WalkMaterial.maps.x in WalkLighting.metal. Water and the photographic
        /// surfaces share a texture slot. The cornea reflects the sky directly.
        enum Surface: UInt32 {
            case solid, albedo, water, cornea, silt, hillside
            case plaster, cliff, pine, fall, pool
        }

        var surface: Surface {
            if let valleySurface {
                switch valleySurface {
                case .plaster: return .plaster
                case .cliff: return .cliff
                case .pine: return .pine
                case .fall: return .fall
                case .pool: return .pool
                }
            }
            if cornea { return .cornea }
            if reflection != nil { return .water }
            if silt { return .silt }
            if hillside { return .hillside }
            return texture == nil ? .solid : .albedo
        }
    }
    enum Anchor: String, Decodable {
        case trainingDummy, flyingSword, westernPeak, easternPeak, escort, speaker, sequence

        var isActor: Bool {
            switch self {
            case .escort, .flyingSword, .speaker, .sequence: true
            case .trainingDummy, .westernPeak, .easternPeak: false
            }
        }
    }

    struct Part {
        let anchor: Anchor?
        let track: Int?
        let glance: Glance?
        let blink: Blink?
        let start: Int
        let count: Int
        let material: Int
    }
    struct Instance {
        let part: Int
        let matrix: simd_float4x4
    }
    /// A binding batch shares one material, one matrix buffer and one object
    /// state. Its meshes keep their own triangle ranges and visibility trees.
    struct Batch {
        struct Draw {
            let part: Int
            let placements: Range<Int>
            let groves: [WalkGrove]
        }
        let part: Int
        let matrices: MTLBuffer
        let draws: [Draw]

        func encode(_ encoder: MTLRenderCommandEncoder, parts: [Part], indices: MTLBuffer,
                    frustum: WalkFrustum? = nil, pose: [simd_float4x4] = []) {
            if let track = parts[part].track {
                var matrix = pose[track]
                encoder.setVertexBytes(&matrix, length: MemoryLayout<simd_float4x4>.stride, index: 2)
            } else {
                encoder.setVertexBuffer(matrices, offset: 0, index: 2)
            }
            for draw in draws {
                let mesh = parts[draw.part]
                func submit(_ range: Range<Int>) {
                    encoder.drawIndexedPrimitives(type: .triangle, indexCount: mesh.count, indexType: .uint32,
                        indexBuffer: indices, indexBufferOffset: mesh.start * MemoryLayout<UInt32>.stride,
                        instanceCount: range.count, baseVertex: 0, baseInstance: draw.placements.lowerBound + range.lowerBound)
                }
                if let frustum, !draw.groves.isEmpty { frustum.visible(draw.groves, draw: submit) }
                else { submit(0..<draw.placements.count) }
            }
        }
    }

    let walkway: CangyunWalkRoute?
    var route: CangyunWalkRoute.ID? { walkway?.id }
    let vertices: MTLBuffer
    let indices: MTLBuffer
    let materials: [Material]
    let parts: [Part]
    let batches: [Batch]

    let hasTrainingDummy: Bool
    let daylight: WalkDaylight
    let inspections: [String: CameraPose]
    let mirror: ChapterMirror?
    let faceGuard: ArenaFaceGuard?

    /// Must match WalkAtmosphere in WalkLighting.metal.
    private enum Atmosphere: UInt32 { case open, valley, court, regional }

    func encode(_ encoder: MTLRenderCommandEncoder, viewProjection: simd_float4x4,
                eye: SIMD3<Float>, time: Float, event: ChapterPerformance.Phase? = nil,
                actor: JourneyActor? = nil, character: Character3DRenderer? = nil, horizonOrigin: SIMD3<Float>? = nil,
                dummyPosition: SIMD3<Float>? = nil, swordLamps: SwordLamps = .init()) {
        var nearFrame = daylight.frame(projection: viewProjection, eye: eye, time: time)
        if let event {
            nearFrame.region.key.w = Float(event.action.rawValue)
            nearFrame.region.event = event.originAndAge
            switch route {
            case .executionDais: nearFrame.region.plumeRadii.x = 30.17
            case .lotusSea: nearFrame.region.plumeRadii.y = 86
            case .centuryAvenue: nearFrame.region.plumeRadii.z = 53.7
            default: break
            }
        }
        if let actor { nearFrame.escortGround = actor.contact }
        daylight.begin(encoder, frame: nearFrame, character: character, dummyPosition: dummyPosition, actor: actor)
        var lamps = swordLamps
        encoder.setFragmentBytes(&lamps,length:MemoryLayout<SwordLamps>.stride,index:7)
        encoder.setVertexBuffer(vertices, offset: 0, index: 0)
        let atmosphere: Atmosphere
        if daylight.isTrainingCourt { atmosphere = .court }
        else if route == .pingxi { atmosphere = .valley }
        else { atmosphere = daylight.region == nil ? .open : .regional }
        let frustum = WalkFrustum(viewProjection)
        var shifted = matrix_identity_float4x4
        let origin = horizonOrigin.map { SIMD3($0.x,0,$0.z) } ?? .zero
        shifted.columns.3 = SIMD4(origin,1)
        let farFrame = WalkDaylight.Frame(projection: viewProjection * shifted, eyeTime: SIMD4(eye-origin,time))
        var dummyFrame = nearFrame
        dummyFrame.anchor = SIMD4(dummyPosition ?? .zero, 0)
        var boundAnchor: Anchor?
        var boundOpacity: Float = 1
        var drawingHorizon = false
        let traveller = character.map { renderer in
            let position = renderer.modelMatrix.columns.3
            return SIMD3(position.x, position.y, position.z)
        }
        for batch in batches {
            let part = parts[batch.part], material = materials[part.material]
            let diffuse: MTLTexture
            if material.journeySurface.isMirror {
                guard let mirror, mirror.visible(in: frustum, actor: actor) else { continue }
                diffuse = mirror.image
            } else {
                diffuse = material.reflection ?? material.texture ?? daylight.sky
            }
            if part.anchor == .trainingDummy && dummyPosition == nil { continue }
            if part.anchor?.isActor == true && actor?.drives(part.anchor) != true { continue }
            let opacity = actor?.opacity(for: part.anchor, track: part.track) ?? 1
            guard opacity > 0 else { continue }
            if material.horizon != drawingHorizon || part.anchor != boundAnchor || opacity != boundOpacity {
                boundOpacity = opacity
                boundAnchor = part.anchor
                drawingHorizon = material.horizon
                var camera = drawingHorizon ? farFrame : nearFrame
                switch boundAnchor {
                case .trainingDummy: camera = dummyFrame
                case .flyingSword, .escort, .speaker, .sequence:
                    guard let actor else { continue }
                    camera = actor.applying(to: nearFrame, anchor: part.anchor, opacity: opacity)
                case .westernPeak, .easternPeak:
                    camera.anchor = event?.mountainOffset(east: boundAnchor == .easternPeak) ?? .zero
                case nil: break
                }
                encoder.setVertexBytes(&camera, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 1)
                encoder.setFragmentBytes(&camera, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 0)
            }
            var surface = WalkDaylight.Surface(color: material.color, response: material.response,
                maps: SIMD4(material.surface.rawValue, material.atlasNormal ? 2 : (material.detail == nil ? 0 : 1),
                            material.cutout ? 1 : 0, atmosphere.rawValue),
                emission: SIMD4(material.emission, material.journeySurface.index))
            if let gaze = part.glance {
                surface.glance = SIMD4(gaze.neck, gaze.turn(towards: traveller, time: time))
            }
            if let blink = part.blink {
                surface.lids = SIMD4(blink.pivot, blink.closure(time: time))
            }
            encoder.setVertexBytes(&surface, length: MemoryLayout<WalkDaylight.Surface>.stride, index: 3)
            encoder.setFragmentBytes(&surface, length: MemoryLayout<WalkDaylight.Surface>.stride, index: 1)
            encoder.setFragmentTexture(diffuse, index: 0)
            encoder.setFragmentTexture(material.detail ?? daylight.sky, index: 1)
            batch.encode(encoder, parts: parts, indices: indices,
                         frustum: material.journeySurface.movesBeyondBounds ? nil : frustum, pose: actor?.pose ?? [])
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
            let journeySurface: JourneySurface?
            let emission: SIMD3<Float>?
            let atlasTile: Bool?
            let texture: String?
            let surfaceMap: String?
            let reflection: String?
            let cornea: Bool?
            let silt: Bool?
            let hillside: Bool?
            let valleySurface: CangyunRuntimeScene.Material.ValleySurface?
            let cutout: Bool?
            let roughness: Float?
            let saturation: Float?
            let leafMotion: Float?
            let horizon: Bool?
            let color: [Float]
        }
        struct Part: Decodable {
            let anchor: Anchor?
            let track: Int?
            let glance: [Float]?
            let blink: [Float]?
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
        let bufferEncoding: WalkMeshBuffer.Encoding?
        let vertexContentSHA256: String?
        let indexContentSHA256: String?
        let vertexFile: String
        let lighting: JourneyLighting?
        let motion: JourneyMotion?
        let inspections: [JourneyInspection]?
        let faceGuard: ArenaFaceGuard.Fitting?
        let sourceRouteSHA256: String?
        let shaded: Bool?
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
        let regional = manifest.lighting != nil
        guard (route == .arenaFinal) == (manifest.faceGuard != nil) else { throw LoadError.invalidAsset }
        let faceGuard = try manifest.faceGuard.map { try ArenaFaceGuard($0, device: device) }
        let walkway = try route.map(CangyunWalkRoute.load)
        let inspections = try JourneyInspection.checked(manifest.inspections, route: walkway)
        guard regional == (route != nil && route != .pingxi) else { throw LoadError.invalidAsset }
        if let lighting = manifest.lighting {
            try lighting.validate()
            let requiresMist = route == .swordMist || route == .pingxiFlight || route == .lingxi
            guard let walkway, manifest.sourceRouteSHA256 == walkway.sourceDigest,
                  (lighting.mistBank != nil) == requiresMist,
                  (lighting.swell != nil) == (route == .gale),
                  manifest.version == 3, manifest.bufferEncoding == .zlib, manifest.shaded == true,
                  manifest.vertexFile == walkway.id.rawValue + ".vertices",
                  manifest.indexFile == walkway.id.rawValue + ".indices",
                  manifest.sky == walkway.id.rawValue + ".sky.png" else { throw LoadError.invalidAsset }
        }
        func file(_ name: String, in folder: URL? = nil) throws -> URL {
            guard !name.isEmpty, URL(fileURLWithPath: name).lastPathComponent == name,
                  !name.contains(".."), !name.contains("\\") else { throw LoadError.invalidAsset }
            return (folder ?? url.deletingLastPathComponent()).appendingPathComponent(name)
        }
        let atlas = url.deletingLastPathComponent().appendingPathComponent("CangyunAtlas", isDirectory: true)
        let tiles = atlas.appendingPathComponent("Surfaces", isDirectory: true)
        let layout = try WalkVertexLayout(version: manifest.version)
        guard manifest.route == route, manifest.scene == scene,
              manifest.version < 3 || route == .pingxi || regional, manifest.vertexStride == layout.byteCount,
              (3...4_000_000).contains(manifest.vertexCount), (3...12_000_000).contains(manifest.indexCount),
              !manifest.parts.isEmpty,
              (1...12000).contains(manifest.instances.count), (1...256).contains(manifest.materials.count) else {
            throw LoadError.invalidAsset
        }
        let data = try WalkMeshBuffer.read(file(manifest.vertexFile),
            byteCount: manifest.vertexCount * manifest.vertexStride, encoding: manifest.bufferEncoding,
            fileHash: manifest.sha256, contentHash: manifest.vertexContentSHA256)
        guard layout.valid(data) else { throw LoadError.invalidAsset }
        let indexData = try WalkMeshBuffer.read(file(manifest.indexFile),
            byteCount: manifest.indexCount * 4, encoding: manifest.bufferEncoding,
            fileHash: manifest.indexSHA256, contentHash: manifest.indexContentSHA256)
        guard indexData.withUnsafeBytes({ $0.bindMemory(to: UInt32.self).allSatisfy { $0 < UInt32(manifest.vertexCount) } }) else {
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
            sky = try image(file(name, in: regional ? atlas : nil), color: true)
        } else if manifest.version == 1,
                  let legacySky = AppResources.bundle.url(forResource: "pingxi_dawn", withExtension: "png") {
            sky = try image(legacySky, color: true)
        } else {
            throw LoadError.missingAsset
        }
        let materials = try manifest.materials.map { material in
            let rough = material.roughness ?? 0.8, saturation = material.saturation ?? 1
            let motion = material.leafMotion ?? 0
            let atlasTile = material.atlasTile == true
            let emission = material.emission ?? .zero
            guard regional == (material.journeySurface != nil),
                  !atlasTile || (regional && material.texture != nil),
                  regional || material.emission == nil,
                  [emission.x, emission.y, emission.z].allSatisfy({ (0...48).contains($0) }),
                  !regional || (material.reflection == nil && material.cornea == nil &&
                      material.silt == nil && material.hillside == nil && material.valleySurface == nil &&
                      material.leafMotion == nil && (material.cutout == nil ||
                          (material.cutout == true && material.journeySurface == .foliage &&
                           material.texture == "pingxi_elm_bough.png" && !atlasTile && material.surfaceMap == nil)))
            else { throw LoadError.invalidAsset }
            guard (material.horizon != true || scene != nil), material.color.count == 4, material.color.allSatisfy({ $0.isFinite && $0 >= 0 && $0 <= 4 }),
                  (0...1).contains(rough), (0...2).contains(saturation), (0...1).contains(motion),
                  material.cutout != true || material.texture != nil,
                  manifest.version == 1 || (material.roughness != nil && (material.texture == nil || material.surfaceMap != nil || material.cutout == true || atlasTile))
            else { throw LoadError.invalidAsset }
            let folder = atlasTile ? tiles : nil
            let texture = try material.texture.map { try image(file($0, in: folder), color: true) }
            let detail = try material.surfaceMap.map { try image(file($0, in: folder), color: false) }
            let reflection = try material.reflection.map { try image(file($0), color: true) }
            if let reflection {
                guard layout == .painted, texture == nil, detail == nil, motion == 0,
                      reflection.width == 1024, reflection.height == 512 else { throw LoadError.invalidAsset }
            }
            if material.cornea == true {
                guard layout == .painted, texture == nil, detail == nil, reflection == nil,
                      motion == 0, material.horizon != true else { throw LoadError.invalidAsset }
            }
            if material.silt == true || material.hillside == true {
                guard layout == .painted, texture != nil, detail != nil, motion == 0,
                      !(material.silt == true && material.hillside == true),
                      material.cutout != true, material.horizon != true else { throw LoadError.invalidAsset }
            }
            if let style = material.valleySurface {
                let scanned = style == .plaster
                guard route == .pingxi, layout == .painted, (texture != nil) == scanned,
                      (detail != nil) == scanned, motion == 0, reflection == nil,
                      material.silt != true, material.hillside != true, material.cornea != true,
                      material.cutout != true, material.horizon != true else { throw LoadError.invalidAsset }
            }
            return Material(color: SIMD4(material.color[0], material.color[1], material.color[2], material.color[3]),
                texture: texture, cutout: material.cutout == true, detail: detail, reflection: reflection, cornea: material.cornea == true,
                silt: material.silt == true,
                response: SIMD4(rough, saturation, motion, Float(manifest.version - 1)), horizon: material.horizon == true,
                hillside: material.hillside == true, valleySurface: material.valleySurface,
                journeySurface: material.journeySurface ?? .matter, emission: emission, atlasNormal: atlasTile && detail != nil)
        }
        let cue = route.flatMap { ChapterPerformance.cue(for: $0) }
        let tracks = Set(manifest.parts.compactMap(\.track))
        if let motion = manifest.motion {
            guard let cue, cue.action == .sequence, manifest.version == 3 else { throw LoadError.invalidAsset }
            try motion.validate(duration: cue.duration, used: tracks)
        } else if !tracks.isEmpty || cue?.action == .sequence {
            throw LoadError.invalidAsset
        }
        let parts = try manifest.parts.map { part in
            guard part.firstIndex >= 0, part.indexCount > 0, part.indexCount % 3 == 0,
                  part.firstIndex <= manifest.indexCount,
                  part.indexCount <= manifest.indexCount - part.firstIndex,
                  materials.indices.contains(part.material) else { throw LoadError.invalidAsset }
            let anchorAllowed = switch part.anchor {
            case .trainingDummy: scene == "training_court"
            case .flyingSword: walkway?.flight != nil
            case .westernPeak, .easternPeak: route == .zhongzhou
            case .escort: route == .wedding || route == .pingxiFlight
            case .speaker: route == .canglan
            case .sequence: manifest.motion != nil
            case nil: true
            }
            guard anchorAllowed, (part.anchor == .sequence) == (part.track != nil),
                  part.anchor == nil || !materials[part.material].horizon else {
                throw LoadError.invalidAsset
            }
            let glance = try part.glance.map(Glance.init)
            let material = materials[part.material]
            guard glance == nil || (manifest.version == 3 && route == .pingxi && part.anchor == nil &&
                                    material.response.z == 0 && !material.horizon && material.reflection == nil) else {
                throw LoadError.invalidAsset
            }
            let blink = try part.blink.map { try Blink($0, glance: glance) }
            guard !material.cornea || (glance != nil && blink == nil) else { throw LoadError.invalidAsset }
            if let blink {
                let range = part.firstIndex..<(part.firstIndex + part.indexCount)
                guard let glance, material.texture == nil, material.detail == nil,
                      layout.validLids(vertices: data, indices: indexData, range: range,
                                       hinge: blink.pivot, yaw: glance.restYaw) else { throw LoadError.invalidAsset }
            }
            return Part(anchor: part.anchor, track: part.track, glance: glance, blink: blink, start: part.firstIndex,
                        count: part.indexCount, material: part.material)
        }
        guard parts.contains(where: { $0.anchor == .flyingSword }) == (walkway?.flight != nil) else {
            throw LoadError.invalidAsset
        }
        guard parts.contains(where: { $0.anchor == .escort }) == (route == .wedding || route == .pingxiFlight),
              parts.contains(where: { $0.anchor == .speaker }) == (route == .canglan) else {
            throw LoadError.invalidAsset
        }
        if route == .zhongzhou {
            guard parts.contains(where: { $0.anchor == .westernPeak }),
                  parts.contains(where: { $0.anchor == .easternPeak }) else { throw LoadError.invalidAsset }
        }
        if layout == .painted && route == .pingxi {
            let faces = Set(parts.filter { $0.blink == nil }.compactMap(\.glance))
            let lids = parts.filter { $0.blink != nil }.compactMap(\.glance)
            let eyes = parts.filter { materials[$0.material].cornea }.compactMap(\.glance)
            guard !faces.isEmpty, faces.count == lids.count, faces == Set(lids),
                  faces.count == eyes.count, faces == Set(eyes) else { throw LoadError.invalidAsset }
            let pools = parts.filter { materials[$0.material].reflection != nil }
            guard pools.count == 1, let pool = pools.first,
                  layout.validWater(vertices: data, indices: indexData,
                                    range: pool.start..<(pool.start + pool.count)) else { throw LoadError.invalidAsset }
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
        guard layout != .painted || grouped.count == parts.count else {
            throw LoadError.invalidAsset
        }
        let glass = materials.indices.filter { materials[$0].journeySurface.isMirror }
        var mirror: ChapterMirror?
        if route == .gateMirror || route == .ascensionDesk {
            guard glass.count == 1, let material = glass.first,
                  materials[material].texture == nil, materials[material].detail == nil,
                  materials[material].reflection == nil else { throw LoadError.invalidAsset }
            let panes = parts.indices.filter { parts[$0].material == material }
            guard panes.count == 1, let id = panes.first,
                  let placements = grouped[id], placements.count == 1, let placement = placements.first,
                  simd_equal(placement.matrix, matrix_identity_float4x4) else { throw LoadError.invalidAsset }
            let part = parts[id]
            let source: ChapterMirror.Source
            let diameter: ClosedRange<Float>
            if route == .gateMirror {
                guard part.anchor == nil, part.track == nil, materials[material].journeySurface == .livingGlass
                else { throw LoadError.invalidAsset }
                diameter = 2...4
                try Task.checkCancellation()
                source = .room(try .load(.soulRoom, device: device, colorFormat: colorFormat))
            } else {
                guard part.anchor == .sequence, materials[material].journeySurface == .portraitGlass,
                      let track = part.track, let tracks = manifest.motion?.tracks, tracks.indices.contains(track),
                      tracks[track].name == "Yu Ci | wrist", tracks[track].hemScale == nil,
                      tracks[track].appearance == nil else { throw LoadError.invalidAsset }
                diameter = 0.21...0.35
                source = .portrait(track: track)
            }
            let aperture = try layout.aperture(vertices: data, indices: indexData,
                                               range: part.start..<(part.start + part.count), diameter: diameter)
            mirror = try ChapterMirror(source: source, aperture: aperture, device: device, colorFormat: colorFormat)
        } else if !glass.isEmpty {
            throw LoadError.invalidAsset
        }
        var springImpact: SIMD3<Float>?
        for (id, part) in parts.enumerated() where materials[part.material].surface == .pool {
            guard springImpact == nil, let placements = grouped[id], placements.count == 1,
                  let pool = placements.first, simd_equal(pool.matrix, matrix_identity_float4x4) else {
                throw LoadError.invalidAsset
            }
            springImpact = try layout.springImpact(vertices: data, indices: indexData,
                                                   range: part.start..<(part.start + part.count))
        }
        guard (springImpact != nil) == materials.contains(where: { $0.surface == .fall }) else {
            throw LoadError.invalidAsset
        }
        // Only static, repeated props can share bindings. Keep the authored
        // order of singletons, moving anchors, portraits and probe surfaces.
        var bins: [[Int]] = []
        var binsByMaterial: [Int: Int] = [:]
        for (id, instances) in grouped.sorted(by: { $0.key < $1.key }) {
            let part = parts[id]
            let shared = layout == .painted && instances.count > 1 && part.anchor == nil
                && part.glance == nil && materials[part.material].reflection == nil
            if shared, let bin = binsByMaterial[part.material] {
                bins[bin].append(id)
            } else {
                if shared { binsByMaterial[part.material] = bins.count }
                bins.append([id])
            }
        }
        let batches = try bins.map { ids in
            var models: [simd_float4x4] = []
            var draws: [Batch.Draw] = []
            for id in ids {
                let mesh = parts[id], material = materials[mesh.material]
                guard let placements = grouped[id] else { throw LoadError.invalidAsset }
                var transforms = placements.map(\.matrix)
                if mesh.track != nil || mesh.glance != nil || material.reflection != nil {
                    guard transforms.count == 1, transforms[0] == matrix_identity_float4x4 else {
                        throw LoadError.invalidAsset
                    }
                }
                var groves: [WalkGrove] = []
                if layout == .painted && transforms.count > 1 {
                    let range = mesh.start..<(mesh.start + mesh.count)
                    let bounds = try layout.bounds(vertices: data, indices: indexData, range: range)
                    groves = try WalkGrove.partition(&transforms, bounds: bounds, wind: material.response.z)
                }
                let start = models.count
                models.append(contentsOf: transforms)
                draws.append(.init(part: id, placements: start..<models.count, groves: groves))
            }
            let buffer = models.withUnsafeBytes { values -> MTLBuffer? in
                guard let base = values.baseAddress else { return nil }
                return device.makeBuffer(bytes: base, length: values.count, options: .storageModeShared)
            }
            guard let matrices = buffer, let first = ids.first else { throw LoadError.allocationFailed }
            return Batch(part: first, matrices: matrices, draws: draws)
        }
        let daylight = try WalkDaylight(device: device, colorFormat: colorFormat, sky: sky, layout: layout.descriptor,
                                        vertices: buffer, indices: indexBuffer, materials: materials, parts: parts, batches: batches,
                                        springImpact: springImpact, isTrainingCourt: scene == "training_court",
                                        region: manifest.lighting, motion: manifest.motion)
        return Self(walkway: walkway, vertices: buffer, indices: indexBuffer,
                    materials: materials, parts: parts, batches: batches,
                    hasTrainingDummy: parts.contains { $0.anchor == .trainingDummy }, daylight: daylight,
                    inspections: inspections, mirror: mirror, faceGuard: faceGuard)
    }
}
