import simd

/// Samples a line of dialogue without storing a cursor. Seeking, holding
/// and playing in reverse all visit the same mouth and eyelid poses.
private struct ExpressionClock {
    let time: Float
    typealias Syllable = (at: Float, width: Float, weight: Float)

    func ease(_ a: Float, _ b: Float) -> Float {
        let u = min(1, max(0, (time - a) / (b - a)))
        return u * u * (3 - 2 * u)
    }

    func hold(_ a: Float, _ b: Float, _ c: Float, _ d: Float) -> Float {
        ease(a, b) * (1 - ease(c, d))
    }

    func blink(_ at: Float) -> Float {
        hold(at - 0.087, at, at + 0.019, at + 0.157)
    }

    func opening(_ line: [Syllable]) -> Float {
        line.reduce(Float.zero) { value, beat in
            let (at, width, amount) = beat
            return max(value, amount * hold(at - width, at, at, at + width))
        }
    }
}

/// The first movement of her lips trails off. Only after the downward
/// glance does Qingran begin to answer. Sample the chapter clock directly
/// so seeking to either side of the pause never starts a new gesture.
struct ApologyExpression {
    let lids: Float
    let weights: SIMD3<Float>

    private static let reply: [ExpressionClock.Syllable] = [
        (7.103, 0.17, 0.23), (7.31, 0.13, 0.43), (7.53, 0.19, 0.31),
        (7.83, 0.16, 0.41), (7.99, 0.13, 0.21), (8.247, 0.17, 0.27),
        (8.531, 0.14, 0.37), (8.73, 0.18, 0.173),
        (9.157, 0.16, 0.297), (9.37, 0.13, 0.17), (9.51, 0.13, 0.217), (9.73, 0.19, 0.171)
    ]

    init(at t: Float) {
        let clock = ExpressionClock(time: t)
        let meet = clock.hold(3.63, 4.71, 5.31, 6.03)
        let down = clock.hold(5.51, 6.53, 10.41, 16.83)
        let attempt = 0.293 * clock.hold(4.827, 5.193, 5.377, 5.831)
        let spoken = clock.opening(Self.reply)
        let strain = 0.141 + 0.083 * meet + 0.217 * down
        let quiet = 0.81 + 0.143 * clock.ease(1.71, 4.13)
        weights = SIMD3(strain, max(attempt, spoken), quiet)
        let glances = max(clock.blink(0.87), clock.blink(2.173), clock.blink(3.71), clock.blink(5.917),
                          clock.blink(8.961), clock.blink(11.37), clock.blink(15.91), clock.blink(18.731))
        lids = max(glances, 0.11 - 0.11 * meet + 0.241 * down)
    }
}

/// Qingran sees through the boast. The second half of the question is
/// separated by a small breath before she asks about rescuing Suxin.
struct RescueQuestion {
    let lids: Float
    let weights: SIMD3<Float>

    private static let line: [ExpressionClock.Syllable] = [
        (5.357, 0.157, 0.31), (5.61, 0.161, 0.41),
        (6.03, 0.151, 0.39), (6.217, 0.177, 0.53), (6.41, 0.13, 0.17),
        (6.627, 0.17, 0.47), (6.837, 0.143, 0.317), (7.03, 0.13, 0.23),
        (7.21, 0.13, 0.281), (7.417, 0.163, 0.431), (7.59, 0.113, 0.271),
        (7.771, 0.137, 0.323), (7.99, 0.17, 0.441), (8.23, 0.17, 0.27),
        (8.793, 0.117, 0.21), (8.973, 0.151, 0.37), (9.217, 0.171, 0.413),
        (9.413, 0.157, 0.537), (9.61, 0.131, 0.31), (9.873, 0.151, 0.37),
        (10.113, 0.17, 0.491), (10.37, 0.163, 0.19), (10.617, 0.171, 0.293)
    ]

    init(at t: Float) {
        let clock = ExpressionClock(time: t)
        let asking = clock.hold(4.13, 5.31, 11.17, 13.37)
        let waiting = clock.hold(10.41, 11.37, 13.53, 15.21)
        let quiet = clock.hold(12.9, 14.57, 16.71, 18.137)
        weights = SIMD3(0.11 * asking + 0.173 * waiting, clock.opening(Self.line),
                        0.51 + 0.36 * asking + 0.217 * quiet)
        lids = max(0.057 * asking, 0.161 * quiet, clock.blink(0.671), clock.blink(2.917),
                   clock.blink(4.317), clock.blink(5.91), clock.blink(8.489), clock.blink(11.217),
                   clock.blink(14.71), clock.blink(17.371), clock.blink(19.117))
    }
}
