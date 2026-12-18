import simd

/// The last reverse shot follows the light from the trees back to the
/// window. The next angle picks up the kneeling pose, facing the sky.
/// Distances are in the unscaled hut, Y up. All motion is sampled from
/// the warning clock so a pause or a late frame cannot skip a contact.
struct WindowSalute {
    typealias Path = RetreatPath
    typealias Point = Path.Point

    static let watch: Float = 16.66
    static let kneel: Float = 18.75
    static let descend: Float = 19.87
    static let low: Float = 21.25
    static let rise: Float = 21.92
    static let upright: Float = 23.24

    // The bed is north of her hands and the displaced table is behind
    // her right shoulder. Keep the lower folds fixed on the dry boards.
    static let anchor = Point(-0.855, 0.456, 0.018)
    static let direction: Float = 1.855
    static let heading = Path.yaw(direction)

    let body: Path.Pose
    let depth: Float
    let hands: Float

    init?(_ t: Float) {
        guard t >= Self.kneel, t < Path.fold else { return nil }
        let settle = Path.ease(t, Self.kneel, 19.42)
        let down = Path.ease(t, Self.descend, Self.low)
        let up = Path.ease(t, Self.rise, Self.upright)
        depth = down - up
        hands = Path.ease(t, 19.54, 20.94) - Path.ease(t, 22.13, 23.39)
        let inhale = sin(.pi * Path.ease(t, 19.05, 19.95))
        let lean = 0.125 - 0.106 * settle - 0.079 * inhale + 1.866 * depth + 0.08 * up
        let hip = Self.anchor + Self.heading.act(Point(0, 0.069 * (1 - settle) - 0.091 * depth,
                                                       0.041 * (1 - settle) - 0.052 * depth))
        let rotation = Self.heading * Path.pitch(lean)
        body = Path.Pose(position: hip - rotation.act(Path.hip), rotation: rotation)
    }

    /// A point on the planted skirt, expressed relative to the torso.
    func fixed(_ local: Point) -> Point {
        body.local(Self.anchor + Self.heading.act(local - Path.hip))
    }

    func wrist(_ sign: Float) -> Point {
        let lap = Point(0.155 * sign, 0.909, 0.163)
        let ground = Point(0.169 * sign, 0.538 + 0.032 * (1 - depth), 0.631 + 0.013 * sign)
        return fixed(lap + hands * (ground - lap))
    }

    // A small, diminishing shake precedes the bow. Return to neutral
    // before looking upwards, including on the last sample before a cut.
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

    static func camera(at t: Float) -> ShelterDefence.Shot {
        if t < kneel {
            let ease = Path.ease(t, watch, kneel)
            return (Point(0.63, 1.42, 0.394) + ease * Point(-0.39, -0.01, 0.16),
                    Point(-0.697, 1.381, -0.242), 52 - ease * 2)
        }
        let move = Path.ease(t, kneel, upright)
        let lower = Path.ease(t, descend, low) - Path.ease(t, rise, upright)
        return (Point(0.78, 1.169, 0.352) + move * Point(0.31, -0.215, -0.152),
                Point(-0.717 + 0.175 * lower, 0.631 - 0.35 * lower, -0.052), 22.6 + 8.2 * lower)
    }
}
