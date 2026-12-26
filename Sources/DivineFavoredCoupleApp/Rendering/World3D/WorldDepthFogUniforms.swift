import simd

/// Metres and the camera's actual projection range, shared by world rendering
/// and the offscreen integration check. Two float4 fields have an explicit ABI.
struct WorldDepthFogUniforms {
    var colorAndDensity = SIMD4<Float>(0.51, 0.57, 0.60, 0.0045)
    var depthRange = SIMD4<Float>(0.1, 900, 18, 0.95)
    // The valley already integrates an altitude-dependent air column and
    // separate bands of moving mist. Leave only a light depth veil on top.
    init(pingxi: Bool = false) {
        if pingxi {
            colorAndDensity.w = 0.00082
            depthRange.w = 0.32
        }
    }
}
