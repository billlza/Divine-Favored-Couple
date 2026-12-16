import MetalKit
import simd

/// Daylight for an authored walking scene. Stationary geometry casts once at load,
/// while the moving character contributes its current skinned shadow each frame.
final class WalkDaylight {
    static let sun = simd_normalize(SIMD3<Float>(-0.83, 0.46, 0.54))
    let sky: MTLTexture
    let shadow: MTLTexture
    let sunShadow: ShadowUniforms
    private let dummyMap: MTLTexture?
    private let dummyShadow: ShadowUniforms
    let geometry: MTLRenderPipelineState
    let depth: MTLDepthStencilState
    let tiles: MTLSamplerState
    private let skyPipeline: MTLRenderPipelineState
    private let skyDepth: MTLDepthStencilState

    struct Frame {
        var projection: simd_float4x4
        var eyeTime: SIMD4<Float>
        var sun = SIMD4(WalkDaylight.sun, 0)
        var anchor: SIMD4<Float> = .zero
    }

    struct Surface {
        var color: SIMD4<Float>
        var response: SIMD4<Float>
        var maps: SIMD4<UInt32>
        var glance: SIMD4<Float> = .zero
        // The fourth component is a closure in 0...1 on lids, -1 on all other surfaces.
        var lids: SIMD4<Float> = [0, 0, 0, -1]
    }

    init(device: MTLDevice, colorFormat: MTLPixelFormat, sky: MTLTexture, layout: MTLVertexDescriptor,
         vertices: MTLBuffer, indices: MTLBuffer, materials: [CangyunRuntimeScene.Material],
         parts: [CangyunRuntimeScene.Part], batches: [CangyunRuntimeScene.Batch]) throws {
        typealias Failure = CangyunRuntimeScene.LoadError
        self.sky = sky
        guard let library = MetalLibraryLoader.loadLibrary(device: device) else { throw Failure.invalidAsset }
        func pipeline(_ vertex: String, _ fragment: String?, mesh: Bool, depthOnly: Bool = false) throws -> MTLRenderPipelineState {
            let pass = MTLRenderPipelineDescriptor()
            guard let function = library.makeFunction(name: vertex) else { throw Failure.invalidAsset }
            pass.vertexFunction = function
            if let fragment {
                guard let function = library.makeFunction(name: fragment) else { throw Failure.invalidAsset }
                pass.fragmentFunction = function
                if !depthOnly { pass.colorAttachments[0].pixelFormat = colorFormat }
            }
            pass.vertexDescriptor = mesh ? layout : nil
            pass.depthAttachmentPixelFormat = .depth32Float
            return try device.makeRenderPipelineState(descriptor: pass)
        }
        geometry = try pipeline("walkSurfaceVertex", "walkSurfaceFragment", mesh: true)
        skyPipeline = try pipeline("walkSkyVertex", "walkSkyFragment", mesh: false)
        let shadowPipeline = try pipeline("walkSunDepth", nil, mesh: true)
        let foliageDepth = try pipeline("walkFoliageSunVertex", "walkFoliageSunFragment", mesh: true, depthOnly: true)
        let descriptor = MTLDepthStencilDescriptor()
        descriptor.depthCompareFunction = .less
        descriptor.isDepthWriteEnabled = true
        guard let depth = device.makeDepthStencilState(descriptor: descriptor) else { throw Failure.allocationFailed }
        self.depth = depth
        descriptor.depthCompareFunction = .always
        descriptor.isDepthWriteEnabled = false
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

        // The projection covers the entire 44 m lane and the trees and houses casting onto it.
        let center = SIMD3<Float>(0, 1, -17)
        let side = simd_normalize(simd_cross(SIMD3<Float>(0,1,0), Self.sun))
        let up = simd_cross(Self.sun, side)
        let r = side / 42, u = up / 29, z = -Self.sun / 114
        var sun = ShadowUniforms()
        sun.lightViewProjectionMatrix = simd_float4x4(rows: [
            SIMD4(r, -simd_dot(r, center)), SIMD4(u, -simd_dot(u, center)),
            SIMD4(z, 0.5 - simd_dot(z, center)), SIMD4(0,0,0,1)
        ])
        sun.strength = 1
        sun.bias = 0.00042
        let resolution = 2048
        sun.texelSize = SIMD2(repeating: 1 / Float(resolution))
        sunShadow = sun
        guard let queue = device.makeCommandQueue(), let command = queue.makeCommandBuffer() else {
            throw Failure.allocationFailed
        }
        func bake(_ projection: simd_float4x4, size: Int, anchor: CangyunRuntimeScene.Anchor?) throws -> MTLTexture {
            let descriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,
                width: size, height: size, mipmapped: false)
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
                guard part.anchor == anchor else { continue }
                let material = materials[part.material]
                encoder.setRenderPipelineState(material.cutout ? foliageDepth : shadowPipeline)
                if material.cutout { encoder.setFragmentTexture(material.texture, index: 0) }
                encoder.setVertexBuffer(batch.matrices, offset: 0, index: 2)
                encoder.drawIndexedPrimitives(type: .triangle, indexCount: part.count, indexType: .uint32,
                    indexBuffer: indices, indexBufferOffset: part.start * 4, instanceCount: batch.count)
            }
            encoder.endEncoding()
            return map
        }
        shadow = try bake(sun.lightViewProjectionMatrix, size: resolution, anchor: nil)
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
            ? try bake(post.lightViewProjectionMatrix, size: 256, anchor: .trainingDummy) : nil
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
    }

    func begin(_ encoder: MTLRenderCommandEncoder, projection: simd_float4x4, eye: SIMD3<Float>,
               time: Float, character: Character3DRenderer?, dummyPosition: SIMD3<Float>?) {
        var inverse = projection.inverse
        var frame = Frame(projection: projection, eyeTime: SIMD4(eye, time))
        encoder.setRenderPipelineState(skyPipeline)
        encoder.setDepthStencilState(skyDepth)
        encoder.setFragmentBytes(&inverse, length: MemoryLayout<simd_float4x4>.stride, index: 0)
        encoder.setFragmentBytes(&frame.eyeTime, length: MemoryLayout<SIMD4<Float>>.stride, index: 1)
        encoder.setFragmentTexture(sky, index: 0)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)

        encoder.setRenderPipelineState(geometry)
        encoder.setDepthStencilState(depth)
        encoder.setVertexBytes(&frame, length: MemoryLayout<Frame>.stride, index: 1)
        encoder.setFragmentBytes(&frame, length: MemoryLayout<Frame>.stride, index: 0)
        var fixed = sunShadow
        var moving = character?.shadowUniforms ?? ShadowUniforms()
        if character?.shadowMapTexture == nil { moving.strength = 0 }
        encoder.setFragmentBytes(&fixed, length: MemoryLayout<ShadowUniforms>.stride, index: 2)
        encoder.setFragmentBytes(&moving, length: MemoryLayout<ShadowUniforms>.stride, index: 3)
        encoder.setFragmentTexture(shadow, index: 2)
        encoder.setFragmentTexture(character?.shadowMapTexture ?? shadow, index: 3)
        var feet = TravelFooting.Shadows()
        if let character, let (pose, grade) = character.travelGround {
            feet = pose.shadows(model: character.modelMatrix, grade: grade, strength: character.contactShadow)
        }
        encoder.setFragmentBytes(&feet, length: MemoryLayout<TravelFooting.Shadows>.stride, index: 6)
        var post = dummyShadow
        if let dummyPosition, dummyMap != nil {
            let displacement = post.lightViewProjectionMatrix * SIMD4(dummyPosition, 0)
            post.lightViewProjectionMatrix.columns.3 -= displacement
        } else {
            post.strength = 0
        }
        encoder.setFragmentBytes(&post, length: MemoryLayout<ShadowUniforms>.stride, index: 4)
        encoder.setFragmentTexture(dummyMap ?? shadow, index: 5)
        encoder.setFragmentTexture(sky, index: 4)
        encoder.setFragmentSamplerState(tiles, index: 0)
    }
}
