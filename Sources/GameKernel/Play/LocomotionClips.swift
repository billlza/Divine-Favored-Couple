import Foundation

public enum Foot: String, CaseIterable, Sendable { case left, right }

public enum ClipError: Error, Equatable, Sendable {
    /// A stride or a period that is not a positive, finite number.
    case invalidMeasure(Gait)
    /// A right-foot contact that does not lie strictly inside the cycle.
    case invalidContact(Gait)
    case duplicateGait(Gait)
    /// A clip that is not faster than the clip of the gait below it.
    case unorderedSpeeds(Gait)
    /// The clips cannot show a walk inside the playback window, so they can show nothing.
    case cannotWalk
}

/// What has to be known about a travelling clip to play it without the feet sliding.
public struct LocomotionClip: Equatable, Sendable {
    public static let walk = LocomotionClip(authored: .walk, stride: 1.34, period: 0.957)
    public static let jog = LocomotionClip(authored: .jog, stride: 2.24, period: 0.679)
    public static let sprint = LocomotionClip(authored: .sprint, stride: 3.10, period: 0.596)

    public let gait: Gait
    /// Metres the body travels during one cycle, which is one step with each foot.
    public let stride: Float
    /// Seconds one cycle lasts when the clip plays at its own rate.
    public let period: Float
    /// The phase at which the right foot lands. The left foot lands at phase 0 in every travelling clip.
    public let rightContact: Float

    /// Metres per second the clip covers at its own rate.
    public var speed: Float { stride / period }

    public init(gait: Gait, stride: Float, period: Float, rightContact: Float = 0.5) throws(ClipError) {
        guard stride.isFinite, stride > 0, period.isFinite, period > 0, (stride / period).isFinite else {
            throw .invalidMeasure(gait)
        }
        // NaN fails both comparisons.
        guard rightContact > 0, rightContact < 1 else { throw .invalidContact(gait) }
        self.gait = gait
        self.stride = stride
        self.period = period
        self.rightContact = rightContact
    }

    private init(authored gait: Gait, stride: Float, period: Float) {
        self.gait = gait
        self.stride = stride
        self.period = period
        rightContact = 0.5
    }
}

/// The travelling clips a character has, and what can be shown with them.
public struct LocomotionClipSet: Equatable, Sendable {
    /// How much slower or faster than authored a cycle may play and still look like its gait.
    public static let playbackRates: ClosedRange<Float> = 0.80...1.35
    /// The clips the character track is authored to.
    public static let authored = LocomotionClipSet(authored: [.walk, .jog, .sprint], gaitLimit: .sprint)

    /// The cycle that shows travel at one speed: a blend of the two clips whose speeds lie around it.
    public struct Cycle: Equatable, Sendable {
        public let slower: Gait
        public let faster: Gait
        /// The faster clip's share of the blend, 0...1.
        public let blend: Float
        /// Metres per cycle of the blend.
        public let stride: Float
        /// Seconds per cycle of the blend at its own rate.
        public let period: Float
        public let rightContact: Float
        /// How much faster than its own rate the blend would have to play to cover the speed asked for.
        public let rate: Float
    }

    /// Slowest first, at most one per gait.
    public let clips: [LocomotionClip]
    /// The fastest gait that can be shown, along with every slower one.
    public let gaitLimit: Gait

    public init(_ clips: [LocomotionClip]) throws(ClipError) {
        let ordered = clips.sorted { $0.gait < $1.gait }
        for (slower, faster) in zip(ordered, ordered.dropFirst()) {
            guard slower.gait != faster.gait else { throw .duplicateGait(faster.gait) }
            guard slower.speed < faster.speed else { throw .unorderedSpeeds(faster.gait) }
        }
        guard !ordered.isEmpty else { throw .cannotWalk }
        var limit: Gait?
        for gait in Gait.allCases {
            let rate = Self.cycle(in: ordered, at: CharacterMotor.speed(of: gait)).rate
            guard Self.playbackRates.contains(rate) else { break }
            limit = gait
        }
        guard let limit else { throw .cannotWalk }
        self.clips = ordered
        gaitLimit = limit
    }

    private init(authored clips: [LocomotionClip], gaitLimit: Gait) {
        self.clips = clips
        self.gaitLimit = gaitLimit
    }

    /// Whether the body may travel in `gait` with these clips.
    public func supports(_ gait: Gait) -> Bool {
        gait <= gaitLimit
    }

    /// The cycle for travel at `speed`, which is finite and not negative.
    func cycle(at speed: Float) -> Cycle {
        Self.cycle(in: clips, at: speed)
    }

    /// `clips` holds at least one clip, slowest first.
    private static func cycle(in clips: [LocomotionClip], at speed: Float) -> Cycle {
        var slower = clips[0]
        guard speed > slower.speed else { return cycle(slower, slower, blend: 0, at: speed) }
        for faster in clips.dropFirst() {
            if speed < faster.speed {
                return cycle(slower, faster, blend: (speed - slower.speed) / (faster.speed - slower.speed), at: speed)
            }
            slower = faster
        }
        return cycle(slower, slower, blend: 0, at: speed)
    }

    private static func cycle(_ slower: LocomotionClip, _ faster: LocomotionClip, blend: Float, at speed: Float) -> Cycle {
        let stride = slower.stride + (faster.stride - slower.stride) * blend
        let period = slower.period + (faster.period - slower.period) * blend
        return Cycle(slower: slower.gait, faster: faster.gait, blend: blend, stride: stride, period: period,
                     rightContact: slower.rightContact + (faster.rightContact - slower.rightContact) * blend,
                     rate: speed * period / stride)
    }
}
