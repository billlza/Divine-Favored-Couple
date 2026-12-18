import simd

/// Secondary motion of the damp robe, in metres. The sleeve pocket and
/// the two skirt returns follow different parts of the same movement.
/// Sample the warning clock directly so a seek, pause or handset repaint
/// cannot accumulate spring energy or inherit a previous take.
struct RefugeCloth {
    typealias Point = RetreatPath.Point

    let sleeve: Point
    let skirt: Point
    let turn: Float

    init(_ pose: RefugePath, side: Float) {
        let t = pose.time
        let delay: Float = side > 0 ? 0.105 : 0.152
        let pace = RetreatPath.ease(t, RefugePath.walk, 27.44) - RetreatPath.ease(t, 29.84, RefugePath.arrive)
        let beat = Float.pi * pose.stride.phase
        let step = pace * sin(beat - .pi * delay / RefugePath.stepDuration) * side
        let hand = pose.prayer?.placement(side) ?? 0
        let bow = Self.fold(t - delay, WindowSalute.descend, WindowSalute.low)
        let lift = Self.fold(t - delay, WindowSalute.rise, WindowSalute.upright)
        let kneel = Self.fold(t - delay, RefugePath.lower, WindowSalute.kneel)
        let stand = Self.fold(t - delay, RefugePath.lift, RefugePath.walk)
        let settle = Self.fold(t - delay, RefugePath.sit, RefugePath.seated)
        let spread = kneel + stand + settle
        let still = RetreatPath.ease(t, 32.69, RetreatPath.rest)
        let follow = Self.returnWave(t - 19.90) + Self.returnWave(t - 26.47)
            + Self.returnWave(t - 32.46) * (1 - still)
        let trail = Self.fold(t - delay, 29.24, 31.14)
        let tuck = side > 0 ? Self.fold(t - delay, 31.37, 32.34) : 0

        // Stitches and cuff seams share their original bind positions.
        // Let the pocket come down behind the wrist without sweeping
        // through the floor when her weight rests on the palms.
        let fall = 0.021 * (kneel - stand + settle) - 0.015 * pace + 0.012 * follow
        let swing = 0.032 * (bow - lift) - 0.039 * step - 0.025 * tuck
        sleeve = Point(side * (0.018 * spread + 0.016 * sin(.pi * hand) + 0.012 * trail),
                       (1 - hand) * fall + 0.006 * hand, swing)

        // Swirl about the waist as the hips turn, then let the heavier
        // back pleat catch up. Never raise a grounded hem during the bow.
        let open = 0.036 * spread + 0.014 * step + 0.015 * follow
        let billow = 0.019 * (spread + max(0, step)) + 0.011 * trail
        let drag = 0.029 * kneel - 0.032 * stand - 0.035 * pace + 0.031 * settle
        skirt = Point(side * open, billow, drag + 0.047 * step - 0.041 * side * trail)
        turn = 0.142 * trail - 0.073 * stand + side * (0.059 * spread + 0.052 * follow)
    }

    private static func fold(_ time: Float, _ start: Float, _ end: Float) -> Float {
        let phase = RetreatPath.ease(time, start, end)
        return 4 * phase * (1 - phase)
    }

    /// One damped return, windowed to zero at both ends.
    private static func returnWave(_ age: Float) -> Float {
        guard age > 0, age < 0.86 else { return 0 }
        return sin(11.7 * age) * exp(-3.1 * age) * fold(age, 0, 0.86)
    }
}
