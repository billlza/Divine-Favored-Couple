import simd

/// Fixed-width GPU representation. A Swift enum's storage is not its raw-value
/// type, and its padding must never be interpreted as a Metal `int`.
public struct LightUniforms: Sendable {
    public var type: Int32
    public var position: SIMD3<Float>
    public var color: SIMD3<Float>
    public var intensity: Float
    public var radius: Float

    public init(_ light: Light) {
        type = Int32(light.type.rawValue)
        position = light.position
        color = light.color
        intensity = light.intensity
        radius = light.radius
    }
}
