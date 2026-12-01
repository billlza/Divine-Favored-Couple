import Foundation

/// Turns the varying time between rendered frames into whole simulation steps of 1/120 s.
///
/// The simulation always advances by the same step, so the same input produces the same result
/// at any frame rate. What a frame cannot catch up on is dropped, not owed.
public struct FixedStepClock: Equatable, Sendable {
    public static let stepsPerSecond = 120
    public static let stepSeconds = 1.0 / Double(stepsPerSecond)
    /// A frame never runs more steps than this, 50 ms of simulation; whole steps beyond it are dropped.
    public static let maximumStepsPerFrame = 6
    /// A longer interval is a stall or a suspension, not a slow frame, and starts the clock afresh.
    public static let longestInterval = 0.25

    /// What one rendered frame has to do.
    public struct Advance: Equatable, Sendable {
        /// Simulation steps to run before drawing.
        public let steps: Int
        /// Where the frame lies between the step before the latest (0) and the latest one (1).
        public let fraction: Float
        /// The interval was too long to simulate: draw the latest state without interpolating.
        public let restarted: Bool
        /// The interval was not a duration, so nothing was accounted for: the frame did not happen.
        public let ignored: Bool

        public init(steps: Int, fraction: Float, restarted: Bool, ignored: Bool = false) {
            self.steps = steps
            self.fraction = fraction
            self.restarted = restarted
            self.ignored = ignored
        }
    }

    /// Steps handed out since the clock was made.
    public private(set) var stepCount = 0
    /// Time that arrived but was never simulated because frames took longer than the catch-up limit.
    public private(set) var droppedSeconds = 0.0
    /// Time that has arrived but does not yet fill a step.
    private var pending = 0.0

    public init() {}

    /// Accounts for the time since the previous frame. A non-finite or negative interval changes nothing.
    public mutating func advance(by frameSeconds: Double) -> Advance {
        guard frameSeconds.isFinite, frameSeconds >= 0 else {
            return Advance(steps: 0, fraction: fraction, restarted: false, ignored: true)
        }
        guard frameSeconds <= Self.longestInterval else {
            pending = 0
            return Advance(steps: 0, fraction: 0, restarted: true)
        }
        pending += frameSeconds
        let due = Int((pending / Self.stepSeconds).rounded(.down))
        let steps = min(due, Self.maximumStepsPerFrame)
        // Rounding can leave the remainder a hair below zero.
        pending = max(0, pending - Double(due) * Self.stepSeconds)
        droppedSeconds += Double(due - steps) * Self.stepSeconds
        stepCount += steps
        return Advance(steps: steps, fraction: fraction, restarted: false)
    }

    /// Forgets the partial step. Call it when the simulation continues after having been held.
    public mutating func resume() {
        pending = 0
    }

    private var fraction: Float {
        Float(pending / Self.stepSeconds)
    }
}
