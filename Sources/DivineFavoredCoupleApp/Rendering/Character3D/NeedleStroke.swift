import simd

/// The two authored thread keys. Sampling the absolute clip time also
/// keeps delayed cuff motion identical across pauses and backward seeks.
struct NeedleStroke {
    let draw: Float
    let slack: Float

    init(at t: Float) {
        func pulse(_ a: Float, _ b: Float, _ c: Float, _ d: Float) -> Float {
            simd_smoothstep(a, b, t) * (1 - simd_smoothstep(c, d, t))
        }
        draw = pulse(2.13, 5.31, 6.47, 9.17) + 0.81 * pulse(12.13, 14.71, 15.43, 18.91)
        let loops = pulse(1.17, 2.93, 3.37, 5.31) + pulse(6.71, 8.73, 11.93, 14.71)
            + pulse(15.73, 18.91, 19.7, 21.13)
        slack = loops * (1 - draw)
    }
}
