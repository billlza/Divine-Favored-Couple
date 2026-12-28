import MetalKit
import simd

/// Daylight for an authored walking scene. Stationary geometry casts once at load,
/// while the moving character contributes its current skinned shadow each frame.
final class WalkDaylight {
    static let sun = simd_normalize(SIMD3<Float>(-0.83, 0.46, 0.54))
    let region: JourneyLighting?
    let motion: JourneyMotion?
    let seatedVertices: MTLBuffer?
    let direction: SIMD3<Float>
    let springImpact: SIMD4<Float>
    let isTrainingCourt: Bool
    let sky: MTLTexture
    let shadow: MTLTexture
    let sunShadow: ShadowUniforms
    private let dummyMap: MTLTexture?
    let actorMap: MTLTexture?
    let actorDetailMap: MTLTexture?
    let actorPipeline: MTLRenderPipelineState?
    private let valleyMap: MTLTexture?
    let valleyShadow: ShadowUniforms
    private let dummyShadow: ShadowUniforms
    let geometry: MTLRenderPipelineState
    typealias BlendPass = (pipeline: MTLRenderPipelineState, depth: MTLDepthStencilState)
    let blend: [JourneySurface.Layer: BlendPass]
    let depth: MTLDepthStencilState
    let tiles: MTLSamplerState
    private let skyPipeline: MTLRenderPipelineState
    private let skyDepth: MTLDepthStencilState
    private let cranes: RidgeCranes?

    struct Frame {
        var projection: simd_float4x4
        var eyeTime: SIMD4<Float>
        var sun = SIMD4(WalkDaylight.sun, 0)
        var anchor: SIMD4<Float> = .zero
        var springImpact: SIMD4<Float> = .zero
        var region = JourneyLighting.Uniforms()
        var escort: SIMD4<Float> = .zero
        var escortGround: SIMD4<Float> = .zero
        var morph = JourneyMorph.Uniforms()
        var backGround: SIMD4<Float> = .zero
        var water: SIMD4<Float> = .zero
        var soleCount: UInt32 = 0
    }

    struct Surface {
        var color: SIMD4<Float>
        var response: SIMD4<Float>
        var maps: SIMD4<UInt32>
        var glance: SIMD4<Float> = .zero
        // The fourth component is a closure in 0...1 on lids, -1 on all other surfaces.
        var lids: SIMD4<Float> = [0, 0, 0, -1]
        var emission: SIMD4<Float> = .zero
    }

    init(device: MTLDevice, colorFormat: MTLPixelFormat, sky: MTLTexture, layout: MTLVertexDescriptor,
         vertices: MTLBuffer, indices: MTLBuffer, materials: [CangyunRuntimeScene.Material],
         parts: [CangyunRuntimeScene.Part], batches: [CangyunRuntimeScene.Batch],
         springImpact: SIMD3<Float>?, isTrainingCourt: Bool, region: JourneyLighting?, motion: JourneyMotion? = nil) throws {
        typealias Failure = CangyunRuntimeScene.LoadError
        self.sky = sky
        self.region = region
        self.motion = motion
        seatedVertices = try motion?.heroine?.costume?.buffer(device: device)
        let key = region?.sun ?? Self.sun
        direction = key
        self.springImpact = springImpact.map { SIMD4($0, 1) } ?? .zero
        self.isTrainingCourt = isTrainingCourt
        guard let library = MetalLibraryLoader.loadLibrary(device: device) else { throw Failure.invalidAsset }
        func pipeline(_ vertex: String, _ fragment: String?, mesh: Bool,
                      depthOnly: Bool = false, blend: Bool = false) throws -> MTLRenderPipelineState {
            let pass = MTLRenderPipelineDescriptor()
            guard let function = library.makeFunction(name: vertex) else { throw Failure.invalidAsset }
            pass.vertexFunction = function
            if let fragment {
                guard let function = library.makeFunction(name: fragment) else { throw Failure.invalidAsset }
                pass.fragmentFunction = function
                if !depthOnly { pass.colorAttachments[0].pixelFormat = colorFormat }
            }
            if blend {
                guard let color = pass.colorAttachments[0] else { throw Failure.invalidAsset }
                // The opaque pass stores fog transmission in alpha for the
                // depth composite. Blend the translucent colour only.
                color.writeMask = [.red, .green, .blue]
                color.isBlendingEnabled = true
                color.sourceRGBBlendFactor = .sourceAlpha
                color.destinationRGBBlendFactor = .oneMinusSourceAlpha
            }
            pass.vertexDescriptor = mesh ? layout : nil
            pass.depthAttachmentPixelFormat = .depth32Float
            return try device.makeRenderPipelineState(descriptor: pass)
        }
        geometry = try pipeline("walkSurfaceVertex", "walkSurfaceFragment", mesh: true)
        skyPipeline = try pipeline("walkSkyVertex", "walkSkyFragment", mesh: false)
        cranes = isTrainingCourt || region != nil ? nil : try RidgeCranes(
            device: device, pipeline: pipeline("ridgeCraneVertex", "ridgeCraneFragment", mesh: false))
        if parts.contains(where: { $0.anchor?.isActor == true }) {
            func depthMap(_ size: Int) throws -> MTLTexture {
                let descriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,
                    width: size, height: size, mipmapped: false)
                descriptor.usage = [.renderTarget, .shaderRead]
                descriptor.storageMode = .private
                guard let map = device.makeTexture(descriptor: descriptor) else { throw Failure.allocationFailed }
                return map
            }
            actorMap = try depthMap(JourneyActor.resolution)
            if let motion, JourneyShadowDetail.needed(radius: motion.radius) {
                actorDetailMap = try depthMap(JourneyShadowDetail.resolution)
            } else {
                actorDetailMap = nil
            }
            actorPipeline = try pipeline("walkActorDepth", nil, mesh: true, depthOnly: true)
        } else {
            actorMap = nil
            actorDetailMap = nil
            actorPipeline = nil
        }
        let shadowPipeline = try pipeline("walkSunDepth", nil, mesh: true)
        let foliageDepth = try pipeline("walkFoliageSunVertex", "walkFoliageSunFragment", mesh: true, depthOnly: true)
        let descriptor = MTLDepthStencilDescriptor()
        descriptor.depthCompareFunction = .less
        descriptor.isDepthWriteEnabled = true
        guard let depth = device.makeDepthStencilState(descriptor: descriptor) else { throw Failure.allocationFailed }
        self.depth = depth
        descriptor.isDepthWriteEnabled = false
        var passes: [JourneySurface.Layer: BlendPass] = [:]
        let layers = Set(materials.compactMap { $0.journeySurface.layer })
        if !layers.isEmpty {
            guard let readOnly = device.makeDepthStencilState(descriptor: descriptor)
            else { throw Failure.allocationFailed }
            for layer in JourneySurface.Layer.allCases where layers.contains(layer) {
                passes[layer] = (try pipeline(layer.vertex, "walkSurfaceFragment", mesh: true, blend: true), readOnly)
            }
        }
        blend = passes
        descriptor.depthCompareFunction = .always
        guard let skyDepth = device.makeDepthStencilState(descriptor: descriptor) else { throw Failure.allocationFailed }
        self.skyDepth = skyDepth

        let sampler = MTLSamplerDescriptor()
        sampler.sAddressMode = .repeat
        sampler.tAddressMode = .repeat
        sampler.minFilter = .linear
        sampler.magFilter = .linear
        sampler.mipFilter = .linear
        sampler.maxAnisotropy = 4
        guard let tiles = device.makeSamplerState(descriptor: sampler) else { throw Failure.allocationFailed }
        self.tiles = tiles

        // The lane now runs up to the ridge. Its long axis projects across
        // the shadow map, so only that dimension needs a second 2048 pixels.
        let center = region?.centre ?? (isTrainingCourt ? SIMD3<Float>(0, 1, -1.9) : SIMD3<Float>(0, 8, -79))
        let side = simd_normalize(simd_cross(SIMD3<Float>(0,1,0), key))
        let up = simd_cross(key, side)
        let extent = region?.span ?? (isTrainingCourt ? SIMD3<Float>(25, 19, 114) : SIMD3<Float>(94, 43, 158))
        let r = side / extent.x
        let u = up / extent.y
        let depthMetres = extent.z
        let z = -key / depthMetres
        var sun = ShadowUniforms()
        sun.lightViewProjectionMatrix = simd_float4x4(rows: [
            SIMD4(r, -simd_dot(r, center)), SIMD4(u, -simd_dot(u, center)),
            SIMD4(z, 0.5 - simd_dot(z, center)), SIMD4(0,0,0,1)
        ])
        sun.strength = 1
        sun.bias = 0.00042 * (114 / depthMetres)
        let width = isTrainingCourt ? 2048 : 4096
        let height = 2048
        sun.texelSize = SIMD2(1 / Float(width), 1 / Float(height))
        sunShadow = sun
        guard let queue = device.makeCommandQueue(), let command = queue.makeCommandBuffer() else {
            throw Failure.allocationFailed
        }
        func bake(_ projection: simd_float4x4, width: Int, height: Int, anchor: CangyunRuntimeScene.Anchor?) throws -> MTLTexture {
            let descriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,
                width: width, height: height, mipmapped: false)
            descriptor.usage = [.renderTarget, .shaderRead]
            descriptor.storageMode = .private
            guard let map = device.makeTexture(descriptor: descriptor) else { throw Failure.allocationFailed }
            let pass = MTLRenderPassDescriptor()
            pass.depthAttachment.texture = map
            pass.depthAttachment.loadAction = .clear
            pass.depthAttachment.storeAction = .store
            pass.depthAttachment.clearDepth = 1
            guard let encoder = command.makeRenderCommandEncoder(descriptor: pass) else { throw Failure.allocationFailed }
            encoder.setDepthStencilState(depth)
            encoder.setVertexBuffer(vertices, offset: 0, index: 0)
            var projection = projection
            encoder.setVertexBytes(&projection, length: MemoryLayout<simd_float4x4>.stride, index: 1)
            encoder.setFragmentSamplerState(tiles, index: 0)
            for batch in batches {
                let part = parts[batch.part]
                guard part.anchor == anchor, materials[part.material].journeySurface.castsShadow else { continue }
                let material = materials[part.material]
                encoder.setRenderPipelineState(material.cutout ? foliageDepth : shadowPipeline)
                if material.cutout { encoder.setFragmentTexture(material.texture, index: 0) }
                batch.encode(encoder, parts: parts, indices: indices)
            }
            encoder.endEncoding()
            return map
        }
        shadow = try bake(sun.lightViewProjectionMatrix, width: width, height: height, anchor: nil)
        // The road map is deliberately tight around the player. A second,
        // static, lower-resolution map covers the basin and distant tree roots.
        var hills = ShadowUniforms()
        if materials.contains(where: { $0.surface == .cliff }) {
            let focus = SIMD3<Float>(0, 23, -139)
            let right = side / 164
            let rise = up / 90
            let along = -Self.sun / 356
            hills.lightViewProjectionMatrix = simd_float4x4(rows: [
                SIMD4(right, -simd_dot(right, focus)), SIMD4(rise, -simd_dot(rise, focus)),
                SIMD4(along, 0.5 - simd_dot(along, focus)), SIMD4(0, 0, 0, 1)
            ])
            hills.texelSize = SIMD2(repeating: 1.0 / 2048)
            hills.strength = 0.89
            hills.bias = 0.13 / 356
            valleyMap = try bake(hills.lightViewProjectionMatrix, width: 2048, height: 2048, anchor: nil)
        } else {
            valleyMap = nil
        }
        valleyShadow = hills
        // Bake the rigid post in socket coordinates once. World-space receivers
        // move through this projection only while the encounter supplies a post.
        var post = ShadowUniforms()
        post.lightViewProjectionMatrix = simd_float4x4(rows: [
            SIMD4(side / 1.6, 0), SIMD4(up / 1.7, -0.48), SIMD4(-Self.sun / 8, 0.55), SIMD4(0,0,0,1)
        ])
        post.bias = 0.001
        post.strength = 1
        post.texelSize = SIMD2(repeating: 1.0 / 256)
        dummyShadow = post
        dummyMap = parts.contains { $0.anchor == .trainingDummy }
            ? try bake(post.lightViewProjectionMatrix, width: 256, height: 256, anchor: .trainingDummy) : nil
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
    }

    func frame(projection: simd_float4x4, eye: SIMD3<Float>, time: Float) -> Frame {
        Frame(projection: projection, eyeTime: SIMD4(eye, time), sun: SIMD4(direction, 0),
              springImpact: springImpact, region: region?.uniforms(eye: eye) ?? .init())
    }

    func begin(_ encoder: MTLRenderCommandEncoder, frame source: Frame,
               character: Character3DRenderer?, dummyPosition: SIMD3<Float>?, actor: JourneyActor? = nil) {
        var inverse = source.projection.inverse
        var frame = source
        encoder.setRenderPipelineState(skyPipeline)
        encoder.setDepthStencilState(skyDepth)
        encoder.setFragmentBytes(&inverse, length: MemoryLayout<simd_float4x4>.stride, index: 0)
        encoder.setFragmentBytes(&frame.eyeTime, length: MemoryLayout<SIMD4<Float>>.stride, index: 1)
        var skySun = SIMD4(direction, isTrainingCourt ? Float(1) : (region == nil ? 0 : 2))
        encoder.setFragmentBytes(&skySun, length: MemoryLayout<SIMD4<Float>>.stride, index: 2)
        encoder.setFragmentBytes(&frame.region, length: MemoryLayout<JourneyLighting.Uniforms>.stride, index: 3)
        encoder.setFragmentTexture(sky, index: 0)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)

        encoder.setDepthStencilState(depth)
        cranes?.encode(encoder, frame: frame)
        encoder.setRenderPipelineState(geometry)
        encoder.setVertexBytes(&frame, length: MemoryLayout<Frame>.stride, index: 1)
        encoder.setFragmentBytes(&frame, length: MemoryLayout<Frame>.stride, index: 0)
        var fixed = sunShadow
        var moving = character?.shadowUniforms ?? ShadowUniforms()
        if character?.shadowMapTexture == nil { moving.strength = 0 }
        encoder.setFragmentBytes(&fixed, length: MemoryLayout<ShadowUniforms>.stride, index: 2)
        encoder.setFragmentBytes(&moving, length: MemoryLayout<ShadowUniforms>.stride, index: 3)
        var hills = valleyShadow
        encoder.setFragmentBytes(&hills, length: MemoryLayout<ShadowUniforms>.stride, index: 5)
        encoder.setFragmentTexture(valleyMap ?? shadow, index: 6)
        encoder.setFragmentTexture(shadow, index: 2)
        encoder.setFragmentTexture(character?.shadowMapTexture ?? shadow, index: 3)
        var feet = TravelFooting.Shadows()
        if let character, let (pose, grade) = character.travelGround {
            feet = pose.shadows(model: character.modelMatrix, grade: grade, strength: character.contactShadow)
        }
        encoder.setFragmentBytes(&feet, length: MemoryLayout<TravelFooting.Shadows>.stride, index: 6)
        var post = dummyShadow
        if let actor {
            post = actor.shadow
        } else if let dummyPosition, dummyMap != nil {
            let displacement = post.lightViewProjectionMatrix * SIMD4(dummyPosition, 0)
            post.lightViewProjectionMatrix.columns.3 -= displacement
        } else {
            post.strength = 0
        }
        encoder.setFragmentBytes(&post, length: MemoryLayout<ShadowUniforms>.stride, index: 4)
        encoder.setFragmentTexture(actor == nil ? (dummyMap ?? shadow) : actorMap, index: 5)
        // A missing close cascade has zero strength. Metal still requires
        // a compatible depth binding even when the branch is inactive.
        var detail = actor?.detailShadow ?? ShadowUniforms()
        encoder.setFragmentBytes(&detail, length: MemoryLayout<ShadowUniforms>.stride, index: 9)
        encoder.setFragmentTexture(actorDetailMap ?? shadow, index: 7)
        encoder.setFragmentTexture(sky, index: 4)
        encoder.setFragmentSamplerState(tiles, index: 0)
    }
}
