/// Chooses how finely each frame is drawn from how long the GPU took over the frames before it.
///
/// A frame is drawn at 1.00 down to 0.60 of the drawable's width and height, in steps of 0.05. The GPU's time decides
/// the step: smoothed, more than 90% of the frame's budget takes a step down and less than 72% a step up. The CPU only
/// stops a step up, while it takes more than 90% of the budget itself: the scale changes nothing of its work, so a step
/// down would not help it, and a frame that is already late should not be given more to draw. After each change the
/// step holds for a quarter of a second, and only the GPU times of frames drawn at the new step count.
///
/// A GPU time that is missing, not positive or not a number, and a budget outside 1/240–1/24 s, hold the step and are
/// counted. They are never taken for a cheap frame.
struct ResolutionGovernor: Sendable {
    /// One of the scales a frame is drawn at.
    struct Step: Comparable, Hashable, Sendable {
        /// How many steps of 0.05 below the whole drawable: 0 to 8.
        let below: Int

        static let full = Step(validBelow: 0)
        static let coarsest = Step(validBelow: 8)

        private init(validBelow below: Int) {
            self.below = below
        }

        /// The step `below` steps below the whole drawable; nil when there is none so far below or above it.
        init?(below: Int) {
            guard (Self.full.below...Self.coarsest.below).contains(below) else { return nil }
            self.init(validBelow: below)
        }

        /// The share of the drawable's width and height a frame at this step is drawn at.
        var scale: Float { 1 - 0.05 * Float(below) }
        var coarser: Step? { Step(below: below + 1) }
        var finer: Step? { Step(below: below - 1) }

        /// A step is less than another when it draws fewer pixels.
        static func < (a: Step, b: Step) -> Bool { a.below > b.below }
    }

    /// What the GPU said of a frame it finished.
    struct GPUTime: Equatable, Sendable {
        /// The step the frame was drawn at; nil for a frame drawn at a scale the settings fixed.
        let step: Step?
        /// How long the GPU worked on the frame; nil when it reported an error instead, or when the frame reached no
        /// drawable.
        let seconds: Double?

        /// The GPU's time when it is one: a positive number of seconds.
        var usableSeconds: Double? {
            guard let seconds, seconds.isFinite, seconds > 0 else { return nil }
            return seconds
        }
    }

    /// The share of a frame's budget above which the GPU steps the scale down, and above which the CPU keeps it from
    /// stepping up.
    static let stepDownShare = 0.90
    /// The share of a frame's budget below which the GPU steps the scale up.
    static let stepUpShare = 0.72
    /// How long the step holds after each change, in seconds of frame budgets.
    static let hold = 0.25
    /// The budgets a frame can have: from a display at 240 frames a second to one at 24.
    static let budgets = (1.0 / 240)...(1.0 / 24)
    /// How many of the latest times are smoothed: the median of nine is untouched by a frame or four the system
    /// delays.
    static let window = 9

    /// The step frames are drawn at now.
    private(set) var step = Step.full
    /// GPU times that could not be used: missing, not positive or not a number. Each held the step.
    private(set) var unusableGPUTimes = 0
    /// Frames whose budget was outside `budgets` or not a number. Each held the step.
    private(set) var unusableBudgets = 0
    /// The latest usable GPU times of frames drawn at the current step, oldest first; at most `window` of them.
    private var gpuTimes: [Double] = []
    /// The latest known CPU times, oldest first; at most `window` of them.
    private var cpuTimes: [Double] = []
    /// How much longer the step holds, in seconds of frame budgets.
    private var holding = 0.0

    /// Takes in one frame's timing and settles the step it is drawn at.
    ///
    /// - Parameters:
    ///   - gpu: The latest GPU time that came in since the previous frame, if one did.
    ///   - cpuSeconds: How long the main thread worked on the previous frame; nil when that is not known.
    ///   - budget: How long this frame has until it is shown: the display link's target timestamp less its timestamp.
    mutating func observe(gpu: GPUTime?, cpuSeconds: Double?, budget: Double) {
        // A budget that is not a number lies in no range either.
        guard Self.budgets.contains(budget) else {
            unusableBudgets += 1
            return
        }
        holding = max(0, holding - budget)
        let cpuKnown = cpuSeconds.map { $0.isFinite && $0 >= 0 } ?? false
        if cpuKnown, let cpuSeconds { Self.keep(cpuSeconds, in: &cpuTimes) }
        guard let gpu else { return }
        guard let seconds = gpu.usableSeconds else {
            unusableGPUTimes += 1
            return
        }
        guard gpu.step == step else { return }
        Self.keep(seconds, in: &gpuTimes)
        guard holding == 0, gpuTimes.count == Self.window else { return }
        let gpuTime = Self.median(gpuTimes)
        if gpuTime > Self.stepDownShare * budget, let coarser = step.coarser {
            change(to: coarser)
        } else if gpuTime < Self.stepUpShare * budget, cpuKnown, Self.median(cpuTimes) <= Self.stepDownShare * budget,
                  let finer = step.finer {
            change(to: finer)
        }
    }

    /// Forgets every time it has taken in and goes back to the whole picture, keeping its counts, as while the settings
    /// fix the scale: when they leave it to the governor again, it starts from what it measures then.
    mutating func startOver() {
        step = .full
        gpuTimes.removeAll()
        cpuTimes.removeAll()
        holding = 0
    }

    private mutating func change(to next: Step) {
        step = next
        gpuTimes.removeAll()
        holding = Self.hold
    }

    private static func keep(_ time: Double, in times: inout [Double]) {
        times.append(time)
        if times.count > window { times.removeFirst() }
    }

    /// The middle one of `times`, or the later of the two in the middle; `times` is not empty.
    private static func median(_ times: [Double]) -> Double {
        times.sorted()[times.count / 2]
    }
}
