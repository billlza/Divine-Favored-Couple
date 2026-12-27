import Foundation

/// A foot meeting the ground.
public struct Footstep: Equatable, Sendable {
    public let foot: Foot
    /// Ground speed in metres per second at the moment of contact.
    public let speed: Float

    public init(foot: Foot, speed: Float) {
        self.foot = foot
        self.speed = speed
    }
}

/// Keeps the travelling animation in step with the ground the body actually covers.
///
/// The gait phase is a function of distance, never of time: a body that does not move does not step,
/// and a foot lands exactly when the phase passes its contact.
public struct LocomotionAnimator: Equatable, Sendable {
    /// The furthest the body rolls into a turn, in radians.
    public static let maximumLean: Float = 6 * .pi / 180
    /// Radians of lean for each metre per second squared of sideways acceleration.
    public static let leanPerAcceleration: Float = 0.012
    /// How quickly the lean follows the turn, per second.
    public static let leanResponse: Float = 8
    /// Gait cycles one update may cover. Ground beyond that was not walked: the body was put somewhere else.
    public static let longestAdvance = 64.0
    /// How long the travelling pose takes to come in whole when she sets off from a stand, or to give way entirely when
    /// she stops, in seconds. There are no clips for setting off and stopping: the two poses blend over this time.
    public static let blendSeconds: Float = 0.2

    public let clips: LocomotionClipSet
    /// Position in the gait cycle, 0..<1. The left foot lands at 0.
    public var phase: Float {
        let narrowed = Float(position)
        // Just below a whole cycle the narrower type rounds up to 1, which is the start of the next.
        return narrowed < 1 ? narrowed : 0
    }
    /// The clips being blended for the current speed.
    public private(set) var cycle: LocomotionClipSet.Cycle
    /// The rate the blend plays at, held inside `LocomotionClipSet.playbackRates`.
    public private(set) var playbackRate: Float
    /// The travelling pose's share over the standing pose, 0...1. At each step it moves towards the share her pace
    /// asks for by no more than a step's part of `blendSeconds`. A pace the cycle plays at asks for the whole; below
    /// the slowest playable rate the cycle keeps that rate and the steps shorten instead, to the share that makes
    /// them as long as the ground covered.
    public private(set) var weight: Float = 0
    /// Roll into the turn in radians; positive leans towards a turn to the right.
    public private(set) var lean: Float = 0
    /// The phase at full precision. The feet are counted against this, so that rounding the phase
    /// for a picture can neither skip a contact nor hear one twice.
    private var position = 0.0

    public init(clips: LocomotionClipSet) {
        self.clips = clips
        cycle = clips.cycle(at: 0)
        playbackRate = LocomotionClipSet.playbackRates.lowerBound
    }

    /// Accounts for one simulation step in which the body covered `distance` metres at `speed` metres
    /// per second while turning at `turnRate` radians per second. Returns the feet that landed, in order.
    /// Values that are negative or not finite change nothing, and neither does a distance of more
    /// than `longestAdvance` cycles.
    public mutating func advance(distance: Float, speed: Float, turnRate: Float, reduceMotion: Bool) -> [Footstep] {
        guard distance.isFinite, distance >= 0, speed.isFinite, speed >= 0, turnRate.isFinite else { return [] }
        let rates = LocomotionClipSet.playbackRates
        let cycle = clips.cycle(at: speed)
        let rate = min(rates.upperBound, max(rates.lowerBound, cycle.rate))
        // Outside the playable rates the cycle keeps its limiting rate and the stride gives way.
        // Ground covered without any speed says nothing about a gait.
        let cycles = distance > 0 && cycle.rate > 0 ? Double(distance) / Double(cycle.stride * (cycle.rate / rate)) : 0
        guard cycles <= Self.longestAdvance else { return [] }

        self.cycle = cycle
        playbackRate = rate
        blend(towards: min(1, cycle.rate / rates.lowerBound))
        roll(speed: speed, turnRate: turnRate, reduceMotion: reduceMotion)
        guard cycles > 0 else { return [] }

        let start = position
        let end = start + cycles
        var landed: [Footstep] = []
        var lap = 0.0
        while lap <= end {
            for (foot, contact) in [(Foot.left, lap), (.right, lap + Double(cycle.rightContact))]
            where contact > start && contact <= end {
                landed.append(Footstep(foot: foot, speed: speed))
            }
            lap += 1
        }
        position = end - end.rounded(.down)
        return landed
    }

    /// The traveller at `position`, facing `facing` (yaw in radians: 0 faces -z and a positive angle turns towards +x),
    /// at this point of her gait: for a body that something besides `PlaySimulation` moves.
    public func pose(at position: SIMD3<Float>, facing: Float) -> TravellerPose {
        TravellerPose(position: position, facing: facing, gaitPhase: phase, cycle: cycle, playbackRate: playbackRate,
                      travelWeight: weight, lean: lean)
    }

    /// A seekable walk on a fixed trajectory. The caller integrates the
    /// distance and the ease at either end. No steps are emitted when the
    /// camera jumps to a different moment in a scene.
    public func stagedPose(at position: SIMD3<Float>, facing: Float, distance: Float,
                           pace: Float, travelWeight: Float) -> TravellerPose {
        precondition(distance.isFinite && distance >= 0 && pace.isFinite && pace > 0)
        precondition((0...1).contains(travelWeight))
        let cycle = clips.cycle(at: pace)
        let rates = LocomotionClipSet.playbackRates
        let rate = min(rates.upperBound, max(rates.lowerBound, cycle.rate))
        let cycles = distance / (cycle.stride * (cycle.rate / rate))
        return TravellerPose(position: position, facing: facing, gaitPhase: cycles - cycles.rounded(.down),
                             cycle: cycle, playbackRate: rate, travelWeight: travelWeight, lean: 0)
    }

    /// Moves `weight` towards `share` by a step's part of a whole blend, and onto it exactly once it is that near.
    private mutating func blend(towards share: Float) {
        let most = CharacterMotor.stepSeconds / Self.blendSeconds
        weight = share > weight ? min(share, weight + most) : max(share, weight - most)
    }

    private mutating func roll(speed: Float, turnRate: Float, reduceMotion: Bool) {
        guard !reduceMotion else {
            lean = 0
            return
        }
        let wanted = min(Self.maximumLean, max(-Self.maximumLean, speed * turnRate * Self.leanPerAcceleration))
        lean += (wanted - lean) * (1 - exp(-Self.leanResponse * CharacterMotor.stepSeconds))
    }
}
