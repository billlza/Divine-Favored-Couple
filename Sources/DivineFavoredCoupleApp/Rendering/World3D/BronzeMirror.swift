import simd

/// A second view of the current scene. Its projection need not be centred
/// on the optical axis of the player's camera.
struct SceneCapture {
    let eye: SIMD3<Float>
    let projection: simd_float4x4

    /// Reflect the eye across the disk's tangent plane. The two axes
    /// follow increasing U and decreasing V in the exported texture.
    static func reflection(from eye: SIMD3<Float>, centre: SIMD3<Float>, right: SIMD3<Float>,
                           up: SIMD3<Float>, radius: Float, clearance: Float) -> SceneCapture? {
        let front = simd_cross(right, up)
        let delta = eye - centre
        let distance = simd_dot(delta, front)
        guard distance > 0.01, distance < 1_000, simd_length_squared(delta).isFinite else { return nil }
        let origin = eye - 2 * distance * front
        let near = distance + clearance
        let far: Float = 1_900
        let depth = far / (far - near)
        func row(_ axis: SIMD3<Float>, _ shift: Float = 0) -> SIMD4<Float> {
            SIMD4(axis, shift - simd_dot(axis, origin))
        }
        func projected(_ axis: SIMD3<Float>) -> SIMD4<Float> {
            row((distance * axis + simd_dot(delta, axis) * front) / radius)
        }
        let projection = simd_float4x4(rows: [
            projected(right), projected(up), row(depth * front, -near * depth), row(front)
        ])
        return SceneCapture(eye: origin, projection: projection)
    }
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
        SceneCapture.reflection(from: eye, centre: centre, right: [1, 0, 0], up: [0, 1, 0],
                                radius: radius, clearance: 0.001)
    }
}
