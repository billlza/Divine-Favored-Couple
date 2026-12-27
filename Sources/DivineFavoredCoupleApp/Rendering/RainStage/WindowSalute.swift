import simd

/// The planted portion of the bow. RefugePath lowers the hips onto
/// this support and picks them up at the same position after the bow.
/// Distances are in the unscaled hut, Y up. All motion is sampled from
/// the warning clock so a pause or a late frame cannot skip a contact.
struct WindowSalute {
    typealias Path = RetreatPath
    typealias Point = Path.Point

    static let watch: Float = 16.66
    static let kneel: Float = 20.25
    static let descend: Float = 21.37
    static let low: Float = 22.75
    static let rise: Float = 23.42
    static let upright: Float = 24.74

    // The bed is north of her hands and the displaced table is behind
    // her right shoulder. Keep the lower folds fixed on the dry boards.
    static let anchor = Point(-0.855, 0.456, 0.018)
    static let direction: Float = 1.855
    static let heading = Path.yaw(direction)

    let body: Path.Pose
    let depth: Float
    private let time: Float

    init?(_ t: Float) {
        guard t >= Self.kneel, t < RefugePath.lift else { return nil }
        let down = Path.ease(t, Self.descend, Self.low)
        let up = Path.ease(t, Self.rise, Self.upright)
        depth = down - up
        time = t
        let inhale = sin(.pi * Path.ease(t, 20.55, 21.45))
        let lean = 0.019 - 0.079 * inhale + 1.866 * depth + 0.08 * up
        // The hips shift back before the shoulders go down. On the
        // return the hands take the first load while the pelvis stays low.
        let weight = Path.ease(t, 21.19, 22.66) - Path.ease(t, 23.54, Self.upright)
        let hip = Self.anchor + Self.heading.act(Point(0, -0.091 * weight, -0.084 * weight))
        let rotation = Self.heading * Path.pitch(lean)
        body = Path.Pose(position: hip - rotation.act(Path.hip), rotation: rotation)
    }

    /// A point on the planted skirt, expressed relative to the torso.
    func fixed(_ local: Point) -> Point {
        body.local(Self.anchor + Self.heading.act(local - Path.hip))
    }

    /// Her left palm takes weight first and releases last, sparing
    /// the injured right wrist. Use the same phase for finger extension.
    func placement(_ sign: Float) -> Float {
        let lead: Float = sign > 0 ? 0.083 : -0.124
        return Path.ease(time + lead, 21.06, 22.43) - Path.ease(time - lead, 23.66, 24.92)
    }

    /// On the knee, ahead of both gathered folds. Shared by the
    /// descending and rising arms so the wrists never cross the skirt.
    static func lap(_ sign: Float) -> Point {
        Point(0.205 * sign, 0.976, 0.321)
    }

    func wrist(_ sign: Float) -> Point {
        let hands = placement(sign)
        let lap = Self.lap(sign)
        // Once the left hand is down, let the shoulders finish their
        // descent around it. The right hand remains free a little longer.
        let contact = sign > 0 ? Path.ease(time, Self.descend, 22.44) - Path.ease(time, 23.57, Self.upright) : depth
        let ground = Point(0.169 * sign, 0.538 + 0.032 * (1 - contact), 0.557 + 0.013 * sign)
        let clear = sin(.pi * hands)
        let cushion: Float = sign < 0 ? 0.037 : 0.008
        let sweep = Point(0.026 * sign, cushion, 0.045) * clear
        return fixed(lap + hands * (ground - lap) + sweep)
    }

    // Draw back from the last flash. Hold the breath for a beat;
    // the lids reopen first, the neck follows, then the shoulders.
    static func recoil(_ t: Float) -> Float {
        Path.ease(t, 16.87, 17.28) - Path.ease(t, 17.52, 18.06)
    }

    // A small, diminishing shake precedes the bow. Return to neutral
    // before the first knee takes weight and she looks up.
    static func hesitation(_ t: Float) -> Float {
        let phase = Path.ease(t, 17.26, 18.43)
        return sin(3 * .pi * phase) * sin(.pi * phase) * (1 - 0.46 * phase)
    }

    /// The tied section follows the head. Its loose ends overshoot on
    /// the way down, then settle along the back as she straightens.
    static func hair(at t: Float, segment: Int) -> simd_quatf {
        let rank = Float(segment)
        let time = t - 0.085 * rank
        let bow = Path.ease(time, descend, low) - Path.ease(time, rise, upright)
        let swing = sin(.pi * Path.ease(time, descend, low)) - sin(.pi * Path.ease(time, rise, upright))
        let lag = recoil(time - 0.045) - 0.72 * recoil(time - 0.24)
        let bend = 0.057 * lag + (0.035 + 0.028 * rank) * swing + (0.030 - 0.087 * rank) * bow
        let sway = 0.067 * hesitation(time) + (0.063 + 0.062 * rank) * bow
        return Path.pitch(bend) * Path.roll(sway)
    }
}
