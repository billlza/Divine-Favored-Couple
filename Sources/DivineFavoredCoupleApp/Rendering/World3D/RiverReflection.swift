import Metal
import simd

/// A planar view of the channel. Reflection and colour reuse the current
/// poses, sun map and wind time. The reflection pass never draws the water.
final class RiverReflection {
    private typealias Failure = CangyunRuntimeScene.LoadError

    enum Pass {
        case off
        case reflected(Float)
        case surface(RiverReflection)

        var uniform: SIMD4<Float> {
            switch self {
            case .off: .zero
            case .reflected(let height): SIMD4(height, 0, 0, -1)
            case .surface(let river): SIMD4(river.level, RiverReflection.border, 0, 1)
            }
        }
    }

    /// Leave a gutter for the slanted ripple samples at the screen edges.
    static let border: Float = 0.88
    let level: Float
    let reflectsHeroine: Bool
    let image: MTLTexture
    private let depth: MTLTexture
    private let extent: WalkBounds

    init(bounds: WalkBounds, device: MTLDevice, format: MTLPixelFormat, displaced: Bool = false,
         reflectsHeroine: Bool = false) throws {
        try Task.checkCancellation()
        let span = bounds.high - bounds.low
        guard span.y >= 0, span.y < 0.25, span.x > 1, span.z > 1, abs(bounds.high.y) < 1000
        else { throw Failure.invalidAsset }
        // Reflect at the still plane. The exposed crest and the centre of
        // the depression must remain visible even if that plane is offscreen.
        var visible = bounds
        if displaced {
            visible.include(bounds.low - [0, 2.8, 0])
            visible.include(bounds.high + [0, 0.8, 0])
        }
        extent = visible
        level = bounds.high.y
        self.reflectsHeroine = reflectsHeroine
        func target(_ type: MTLPixelFormat, sampled: Bool) throws -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: type, width: 768, height: 480,
                                                              mipmapped: sampled)
            d.storageMode = .private
            d.usage = sampled ? [.renderTarget, .shaderRead] : .renderTarget
            guard let texture = device.makeTexture(descriptor: d) else { throw Failure.allocationFailed }
            return texture
        }
        image = try target(format, sampled: true)
        depth = try target(.depth32Float, sampled: false)
    }

    /// Reflection leaves every point of the water plane projectively fixed.
    /// Multiplying the whole view avoids roll and aspect errors on a bank.
    func reflected(_ projection: simd_float4x4, eye: SIMD3<Float>) -> (simd_float4x4, SIMD3<Float>) {
        var flip = matrix_identity_float4x4
        flip.columns.1.y = -1
        flip.columns.3.y = 2 * level
        let crop = simd_float4x4(diagonal: SIMD4(Self.border, Self.border, 1, 1))
        return (crop * projection * flip, SIMD3(eye.x, 2 * level - eye.y, eye.z))
    }

    func prepare(on buffer: MTLCommandBuffer, scene: CangyunRuntimeScene, view: simd_float4x4,
                 frame: WorldFrame, actor: JourneyActor?, character: Character3DRenderer?,
                 reflect: (MTLRenderCommandEncoder, simd_float4x4, SIMD3<Float>, JourneyLighting.Uniforms) -> Void
    ) throws -> Pass {
        let eye = frame.camera.eye
        guard eye.y > level, WalkFrustum(view).intersects(extent) else { return .off }
        let (projection, source) = reflected(view, eye: eye)
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = image
        pass.colorAttachments[0].loadAction = .dontCare
        pass.colorAttachments[0].storeAction = .store
        pass.depthAttachment.texture = depth
        pass.depthAttachment.clearDepth = 1
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .dontCare
        guard let encoder = buffer.makeRenderCommandEncoder(descriptor: pass) else { throw Failure.allocationFailed }
        encoder.label = "River reflection"
        let light = scene.encode(encoder, viewProjection: projection, eye: source,
                                 time: frame.reduceMotion ? 0 : Float(frame.ambienceTime),
                                 event: frame.performance?.phase(reduceMotion: frame.reduceMotion),
                                 actor: actor, water: .reflected(level), character: character)
        if character != nil { reflect(encoder, projection, source, light) }
        encoder.endEncoding()
        guard let blit = buffer.makeBlitCommandEncoder() else { throw Failure.allocationFailed }
        blit.generateMipmaps(for: image)
        blit.endEncoding()
        return .surface(self)
    }
}
