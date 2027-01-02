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

/// A silent frown. The eyes lift before the head and return to the
/// fabric before the second pull. No speech pose is mixed into the lips.
struct NeedleExpression {
    let lids: Float
    let press: Float
    let weights: SIMD3<Float>

    init(at t: Float) {
        let clock = ExpressionClock(time: t)
        let glance = clock.hold(8.13, 9.41, 11.07, 12.13)
        let strain = clock.hold(2.1, 4.03, 5.61, 6.91) + clock.hold(12.03, 14.13, 15.17, 17.71)
        let blink = max(clock.blink(1.731), clock.blink(6.713), clock.blink(8.481),
                        clock.blink(11.291), clock.blink(16.137), clock.blink(18.713))
        lids = max(blink, 0.26 + 0.041 * strain - 0.19 * glance)
        press = 0.49 + 0.131 * strain + 0.237 * glance
        weights = SIMD3(0.47 + 0.15 * strain + 0.19 * glance, 0, 0.89 + 0.11 * glance)
    }
}

/// Two short phrases with a closed-lip pause. Follow the downward gaze
/// slightly before the neck bends. The blush lingers after the first lift.
struct EmbroideryExpression {
    let lids: Float
    let press: Float
    let weights: SIMD3<Float>
    let blush: Float
    let irisTravel: SIMD2<Float>

    private static let reply: [ExpressionClock.Syllable] = [
        (5.951, 0.143, 0.231), (6.141, 0.173, 0.271),
        (6.561, 0.143, 0.417), (6.733, 0.119, 0.217),
        (6.927, 0.157, 0.277), (7.191, 0.191, 0.323)
    ]

    init(at time: Float) {
        let clock = ExpressionClock(time: time)
        let drop = clock.hold(3.57, 4.813, 9.37, 12.317)
        let again = clock.ease(15.51, 17.31)
        let quiet = clock.hold(4.73, 5.37, 5.69, 5.79) + clock.hold(7.39, 8.31, 10.97, 12.53)
        let blink = max(clock.blink(1.817), clock.blink(3.873), clock.blink(5.43),
                        clock.blink(7.517), clock.blink(10.313), clock.blink(13.173),
                        clock.blink(15.813), clock.blink(18.473))
        lids = max(blink, 0.057 + 0.263 * drop + 0.201 * again)
        press = 0.431 * quiet + 0.29 * again
        weights = SIMD3(0.113 + 0.229 * drop + 0.173 * again, clock.opening(Self.reply),
                        0.61 + 0.221 * drop + 0.171 * again)
        blush = 0.91 * clock.ease(3.391, 6.71) - 0.59 * clock.ease(8.13, 13.417) + 0.47 * again
        // Look at the pattern before lowering the head, then glance at
        // the speaker before straightening. U points towards the viewer's
        // right on a frontal view. Both eyes share one binocular aim.
        let fabric = clock.hold(3.391, 3.627, 9.113, 9.431)
        let mark = clock.ease(15.331, 15.573)
        let listen = clock.hold(9.113, 9.431, 12.71, 13.31)
        let follow = 0.00177 * fabric - 0.00063 * drop + 0.00147 * mark - 0.00051 * again
        irisTravel = [-0.00039 * fabric + 0.00051 * mark, 0.00041 * listen - follow]
    }
}

/// Qingran lowers her lids before shaking her head. Her glance leads
/// the motion over the gunwale and settles back on the group.
struct DeckResponse {
    let lids: Float
    let weights: SIMD3<Float>
    let press: Float
    let look: SIMD2<Float>

    init(at time: Float) {
        let clock = ExpressionClock(time: time)
        let omen = clock.hold(3.61, 4.13, 6.77, 7.317)
        let question = clock.hold(21.89, 22.531, 27.917, 29.31)
        let decline = clock.hold(25.417, 26.19, 27.713, 29.419)
        let over = clock.hold(31.137, 31.57, 32.11, 32.59)
        let below = clock.hold(32.17, 32.77, 33.47, 34.51)
        let blink = max(clock.blink(1.917), clock.blink(3.39), clock.blink(6.87), clock.blink(9.37),
                        clock.blink(12.47), clock.blink(15.73), clock.blink(17.917), clock.blink(20.31),
                        clock.blink(23.13), clock.blink(25.893), clock.blink(28.73), clock.blink(30.17),
                        clock.blink(32.813), clock.blink(34.71), clock.blink(36.53))
        lids = max(blink, 0.083 + 0.173 * decline + 0.107 * below)
        weights = [0.17 + 0.17 * question + 0.071 * omen, 0, 0.89 - 0.171 * decline]
        press = 0.137 + 0.23 * question
        look = [0.00071 * question - 0.00107 * over, 0.00091 * omen + 0.00131 * over - 0.00109 * below]
    }
}

/// A light explanation, a pause long enough to look back at the listener,
/// then the more important question. The eyes lead each change of support.
struct PraiseExpression {
    let lids: Float
    let press: Float
    let weights: SIMD3<Float>
    let irisTravel: SIMD2<Float>

    private static let line: [ExpressionClock.Syllable] = [
        (3.61, 0.137, 0.29), (3.81, 0.151, 0.32),
        (4.27, 0.151, 0.25), (4.45, 0.171, 0.34), (4.71, 0.151, 0.23),
        (4.91, 0.143, 0.39), (5.13, 0.171, 0.37), (5.37, 0.131, 0.21),
        (5.67, 0.149, 0.33), (5.83, 0.143, 0.23), (6.03, 0.151, 0.31),
        (6.31, 0.173, 0.37), (6.49, 0.117, 0.21),
        (6.91, 0.137, 0.41), (7.11, 0.151, 0.31), (7.31, 0.157, 0.23),
        (7.57, 0.163, 0.39), (7.79, 0.137, 0.29), (8.01, 0.173, 0.37),
        (8.29, 0.171, 0.31),
        (11.41, 0.179, 0.29), (11.61, 0.141, 0.31), (11.81, 0.151, 0.23),
        (12.17, 0.151, 0.37), (12.37, 0.133, 0.21), (12.53, 0.157, 0.23),
        (12.71, 0.131, 0.17), (12.93, 0.171, 0.33), (13.17, 0.157, 0.23),
        (13.45, 0.143, 0.31), (13.73, 0.173, 0.39), (14.07, 0.21, 0.31)
    ]

    init(at t: Float) {
        let clock = ExpressionClock(time: t)
        let smile = clock.hold(2.47, 3.513, 8.73, 9.617)
        let hopeful = clock.hold(10.713, 11.917, 15.31, 18.173)
        let rest = clock.hold(8.47, 8.93, 10.61, 11.17) + clock.hold(14.43, 15.13, 17.731, 19.73)
        let blinks = max(clock.blink(1.13), clock.blink(3.17), clock.blink(5.91),
                         clock.blink(8.641), clock.blink(10.89), clock.blink(14.593),
                         clock.blink(16.317), clock.blink(19.13))
        press = 0.29 * rest
        lids = max(blinks, 0.073 + 0.083 * smile - 0.039 * hopeful)
        weights = SIMD3(0.13 - 0.093 * hopeful, clock.opening(Self.line), 0.73 - 0.39 * smile - 0.23 * hopeful)
        let left = clock.hold(2.71, 3.17, 5.21, 6.637) + 0.73 * clock.hold(8.39, 8.91, 10.71, 11.91)
        let right = clock.hold(5.11, 5.47, 8.01, 9.337) + 0.61 * clock.hold(11.41, 12.13, 14.73, 17.713)
        irisTravel = [0.00079 * (right - left), 0.00037 * hopeful + 0.00023 * rest]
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
