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
        let delay: Float = side > 0 ? 0.113 : 0.161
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
        // The turn pulls the outside seam first. On the return step,
        // let the heavier panel rebound after the wrist has stopped.
        let recoil = WindowSalute.recoil(t - delay)
        let follow = Self.returnWave(t - 19.90 - delay) + Self.returnWave(t - 26.47 - delay)
            + Self.returnWave(t - 32.46) * (1 - still)
        let trail = Self.fold(t - delay, 29.24, 31.14)
        let tuck = side > 0 ? Self.fold(t - delay, 31.37, 32.34) : 0

        // Stitches and cuff seams share their original bind positions.
        // Let the pocket come down behind the wrist without sweeping
        // through the floor when her weight rests on the palms.
        let fall = 0.026 * (kneel - stand + settle) - 0.015 * pace + 0.012 * follow
        let swing = 0.039 * (bow - lift) - 0.045 * step - 0.025 * tuck - 0.016 * recoil
        sleeve = Point(side * (0.023 * spread + 0.016 * sin(.pi * hand) + 0.012 * trail),
                       (1 - hand) * fall + 0.006 * hand, swing)

        // Swirl about the waist as the hips turn, then let the heavier
        // back pleat catch up. Never raise a grounded hem during the bow.
        let opening = Self.fold(t - delay * 1.75, RefugePath.lift, RefugePath.walk)
        let open = 0.040 * spread + 0.016 * step + 0.019 * follow + 0.014 * opening
        let billow = 0.022 * (spread + max(0, step)) + 0.011 * trail + 0.009 * abs(follow)
        let drag = 0.035 * kneel - 0.039 * opening - 0.035 * pace + 0.031 * settle
        skirt = Point(side * open, billow, drag + 0.053 * step - 0.048 * side * trail)
        turn = 0.168 * trail - 0.087 * opening + side * (0.059 * spread + 0.052 * follow)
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
