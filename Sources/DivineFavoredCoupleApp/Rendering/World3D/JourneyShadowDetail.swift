import GameKernel
import simd

/// Two scales in the same light space. Keep the entire cast in the wide
/// map and only add the second pass when the coarse footprint exceeds 5 cm.
/// The near map inherits the wide map's depth interval, so even an actor
/// outside the close shot can occlude the light at low sun angles.
enum JourneyShadowDetail {
    static let resolution = 1024
    static let halfWidth: Float = 6
    static let spacing = 2 * halfWidth / Float(resolution)

    static func needed(radius: Float) -> Bool {
        2 * radius / Float(JourneyActor.resolution) > 0.05
    }

    static func local(wide: ShadowUniforms, radius: Float, camera: CameraPose) -> ShadowUniforms? {
        guard needed(radius: radius) else { return nil }
        let ray = camera.target - camera.eye
        // The walk, study, and replay lenses are validated before presentation.
        // Look just ahead of the eye, including the ground below the viewer.
        let focus = camera.eye + ray * (3.5 / max(simd_length(ray), 0.001))
        let scale = radius / halfWidth
        let grid = Float(resolution) * 0.5
        var result = wide
        var rows = wide.lightViewProjectionMatrix.transpose
        // Snap the *translation* in light space. The orientation and scale
        // stay fixed while the camera moves or turns about its subject.
        for i in 0..<2 {
            var row = rows[i] * scale
            row.w = (-simd_dot(SIMD3(row.x, row.y, row.z), focus) * grid).rounded() / grid
            rows[i] = row
        }
        result.lightViewProjectionMatrix = rows.transpose
        result.texelSize = SIMD2(repeating: 1 / Float(resolution))
        result.bias *= spacing / (radius * 2 * wide.texelSize.x)
        return result
    }
}
