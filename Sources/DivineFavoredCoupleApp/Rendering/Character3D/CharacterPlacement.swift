import simd

/// The neutral H figure measures 1.66513 from the soles to the scalp.
/// Chapter 1 gives Qingran's standing height without her bun or hairpin.
/// Change units at the scene boundary so that skinning and contacts stay in bind space.
enum CharacterPlacement {
    static let metresPerUnit: Float = 1.69 / 1.66513

    static func model(at origin: SIMD3<Float>, facing: Float, metreCoordinates: Bool) -> simd_float4x4 {
        // The older, centred mesh faces +Z. The fitted rig faces -Z and is grounded at the feet.
        let scale = metreCoordinates ? metresPerUnit : 1.65
        let yaw = metreCoordinates ? -facing : facing
        let translation = metreCoordinates ? origin : origin + SIMD3(0, 0.74, 0)
        let c = cos(yaw) * scale
        let s = sin(yaw) * scale
        return simd_float4x4(
            SIMD4(c, 0, -s, 0), SIMD4(0, scale, 0, 0), SIMD4(s, 0, c, 0), SIMD4(translation, 1)
        )
    }
}
