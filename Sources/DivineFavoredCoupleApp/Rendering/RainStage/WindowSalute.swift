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
    let hands: Float

    init?(_ t: Float) {
        guard t >= Self.kneel, t < RefugePath.lift else { return nil }
        let down = Path.ease(t, Self.descend, Self.low)
        let up = Path.ease(t, Self.rise, Self.upright)
        depth = down - up
        hands = Path.ease(t, 21.04, 22.44) - Path.ease(t, 23.63, 24.89)
        let inhale = sin(.pi * Path.ease(t, 20.55, 21.45))
        let lean = 0.019 - 0.079 * inhale + 1.866 * depth + 0.08 * up
        let hip = Self.anchor + Self.heading.act(Point(0, -0.091 * depth, -0.126 * depth))
        let rotation = Self.heading * Path.pitch(lean)
        body = Path.Pose(position: hip - rotation.act(Path.hip), rotation: rotation)
    }

    /// A point on the planted skirt, expressed relative to the torso.
    func fixed(_ local: Point) -> Point {
        body.local(Self.anchor + Self.heading.act(local - Path.hip))
    }

    func wrist(_ sign: Float) -> Point {
        let lap = Point(0.155 * sign, 0.909, 0.163)
        let ground = Point(0.169 * sign, 0.538 + 0.032 * (1 - depth), 0.557 + 0.013 * sign)
        return fixed(lap + hands * (ground - lap))
    }

    // A small, diminishing shake precedes the bow. Return to neutral
    // before the first knee takes weight and she looks up.
    static func hesitation(_ t: Float) -> Float {
        let phase = Path.ease(t, 17.22, 18.67)
        return sin(3 * .pi * phase) * sin(.pi * phase) * (1 - 0.46 * phase)
    }

    /// The tied section follows the head. Its loose ends overshoot on
    /// the way down, then settle along the back as she straightens.
    static func hair(at t: Float, segment: Int) -> simd_quatf {
        let rank = Float(segment)
        let time = t - 0.085 * rank
        let bow = Path.ease(time, descend, low) - Path.ease(time, rise, upright)
        let swing = sin(.pi * Path.ease(time, descend, low)) - sin(.pi * Path.ease(time, rise, upright))
        let bend = (0.035 + 0.028 * rank) * swing + (0.030 - 0.087 * rank) * bow
        let sway = 0.067 * hesitation(time) + (0.063 + 0.062 * rank) * bow
        return Path.pitch(bend) * Path.roll(sway)
    }
}
