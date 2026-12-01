import Metal
import simd

/// Renders the current skinned pose from its key light, in Metal's 0…1 depth range.
enum CharacterKeyShadow {
    static func encode(_ renderer: Character3DRenderer, on command: MTLCommandBuffer, texture: MTLTexture,
                       depthState: MTLDepthStencilState, strength: Float, biasMetres: Float,
                       pipeline: @escaping (MeshGroup) -> MTLRenderPipelineState?) {
        renderer.shadowMapTexture = nil
        renderer.shadowUniforms.strength = 0
        guard strength > 0, let light = renderer.lights.first, light.type == .directional,
              let direction = renderer.keyDirection, simd_length_squared(direction) > 0.0001 else { return }
        let axis = simd_normalize(direction)
        let up = abs(axis.y) < 0.96 ? SIMD3<Float>(0, 1, 0) : SIMD3<Float>(0, 0, 1)
        let side = simd_normalize(simd_cross(up, axis))
        let vertical = simd_cross(axis, side)
        let scale: Float = renderer.usesMetreCoordinates ? 1 : 2
        let point = renderer.modelMatrix * SIMD4<Float>(0, 0.90, 0, 1)
        let center = SIMD3(point.x, point.y, point.z)
        let right = side / (1.18 * scale), above = vertical / (1.18 * scale), depth = -axis / (3.4 * scale)
        let vp = simd_float4x4(rows: [
            SIMD4(right, -simd_dot(right, center)), SIMD4(above, -simd_dot(above, center)),
            SIMD4(depth, 0.5 - simd_dot(depth, center)), SIMD4(0, 0, 0, 1)
        ])
        let pass = MTLRenderPassDescriptor()
        pass.depthAttachment.texture = texture
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .store
        pass.depthAttachment.clearDepth = 1
        guard let encoder = command.makeRenderCommandEncoder(descriptor: pass) else { return }
        encoder.setDepthStencilState(depthState)
        renderer.render(encoder: encoder, viewProjection: vp, pipelineForGroup: pipeline)
        encoder.endEncoding()
        renderer.shadowMapTexture = texture
        renderer.shadowUniforms.lightViewProjectionMatrix = vp
        renderer.shadowUniforms.strength = min(1, strength)
        renderer.shadowUniforms.bias = max(0.0001, biasMetres) / (3.4 * scale)
    }
}
