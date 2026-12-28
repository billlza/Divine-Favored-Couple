import simd

/// Qingran's soft warning. A single, seekable chapter clock controls the
/// brow, lids and jaw, including the pause while she turns to the pillar.
struct WarningExpression {
    let lids: Float
    let weights: SIMD3<Float>

    private static let syllables: [(Float, Float, Float)] = [
        (2.39, 0.167, 0.33), (2.57, 0.153, 0.54),
        (3.13, 0.171, 0.41), (3.39, 0.143, 0.247), (3.59, 0.157, 0.517),
        (3.81, 0.137, 0.29), (4.13, 0.219, 0.611), (4.41, 0.17, 0.317),
        (4.61, 0.193, 0.531), (4.83, 0.151, 0.31), (5.17, 0.21, 0.487),
        (5.41, 0.147, 0.23), (5.77, 0.19, 0.54), (6.04, 0.21, 0.43),
        (6.29, 0.19, 0.217),
        (8.57, 0.147, 0.34), (8.83, 0.213, 0.491), (9.07, 0.174, 0.35),
        (9.33, 0.187, 0.61), (9.54, 0.147, 0.17), (9.77, 0.17, 0.41),
        (10.31, 0.153, 0.317), (10.54, 0.157, 0.53), (10.77, 0.173, 0.31),
        (10.967, 0.173, 0.47), (11.213, 0.19, 0.57), (11.57, 0.147, 0.31),
        (11.77, 0.183, 0.407), (12.03, 0.17, 0.519), (12.297, 0.179, 0.329),
        (12.581, 0.19, 0.47), (12.911, 0.149, 0.37), (13.187, 0.211, 0.267)
    ]

    init(at t: Float) {
        func ease(_ a: Float, _ b: Float) -> Float {
            simd_smoothstep(a, b, t)
        }
        func blink(_ middle: Float) -> Float {
            ease(middle - 0.091, middle) * (1 - ease(middle + 0.013, middle + 0.177))
        }
        let draw = ease(0.57, 1.837) * (1 - ease(14.21, 19.41))
        let crease = 0.66 * draw + 0.147 * ease(2.97, 3.91) * (1 - ease(4.71, 5.73))
        let turn = ease(7.09, 8.37) * (1 - ease(11.77, 13.01))
        let speech = Self.syllables.reduce(Float.zero) { opening, beat in
            let (start, width, amount) = beat
            return max(opening, amount * ease(start - width, start) * (1 - ease(start, start + width)))
        }
        // Put away the idle smile as she notices the danger. Hold the
        // corners between syllables until Chen has heard the warning.
        let composed = ease(0.17, 1.137) * (1 - ease(16.67, 19.81))
        weights = SIMD3(crease - 0.17 * turn, speech, composed)
        lids = max(0.11 * draw, blink(0.43), blink(1.93), blink(5.72), blink(7.53),
                   blink(10.09), blink(12.84), blink(15.73), blink(18.43))
    }
}
