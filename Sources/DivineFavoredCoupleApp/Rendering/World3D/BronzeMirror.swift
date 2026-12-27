import simd

/// A second view of the current scene. Its projection need not be centred
/// on the optical axis of the player's camera.
struct SceneCapture {
    let eye: SIMD3<Float>
    let projection: simd_float4x4
}

/// An upright, circular mirror whose local X and Y axes lie in the guest
/// room's east-west and vertical directions. The chart is validated at load.
struct BronzeMirror {
    let centre: SIMD3<Float>
    let radius: Float

    init(aperture: SIMD4<Float>) throws {
        let size = aperture.w - WalkVertexLayout.aperturePadding
        guard (0.3...0.51).contains(size),
              aperture.x.isFinite, aperture.y.isFinite, aperture.z.isFinite else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        centre = [aperture.x, aperture.y, aperture.z]
        radius = size
    }

    /// An off-axis frustum. Rays pass from the reflected eye through the
    /// exact points of the disk. Clip the backing and the furniture behind
    /// the glass at the mirror plane. Positive Z travels back into the room.
    func view(from eye: SIMD3<Float>) -> SceneCapture? {
        let delta = eye - centre
        let d = delta.z
        guard d > 0.01, d < 1_000, delta.x.isFinite, delta.y.isFinite else { return nil }
        let origin = SIMD3(eye.x, eye.y, centre.z - d)
        let near = d + 0.001
        let far: Float = 1_900
        let depth = far / (far - near)
        let scale = d / radius
        let a = delta.x / radius, b = delta.y / radius
        let projection = simd_float4x4(rows: [
            [scale, 0, a, -scale * origin.x - a * origin.z],
            [0, scale, b, -scale * origin.y - b * origin.z],
            [0, 0, depth, -depth * (centre.z + 0.001)],
            [0, 0, 1, -origin.z]
        ])
        return SceneCapture(eye: origin, projection: projection)
    }
}
