import XCTest
@testable import DivineFavoredCoupleApp

/// How the scale frames are drawn at follows the GPU's times.
final class ResolutionGovernorTests: XCTestCase {
    private typealias Step = ResolutionGovernor.Step

    /// A frame's budget at 128 frames a second, which sums to a quarter of a second without rounding: 32 frames.
    private let budget = 1.0 / 128

    /// Runs `count` frames, each `budget` long, through `governor` and returns the step each was drawn at. The GPU's
    /// time for a frame, `gpuSeconds` of it, comes in two frames later, as with two frames in flight; the CPU takes
    /// `cpuSeconds` of each frame.
    private func steps(_ governor: inout ResolutionGovernor, frames count: Int, gpuSeconds: Double?,
                       cpuSeconds: Double? = 0.001, budget: Double? = nil) -> [Step] {
        let budget = budget ?? self.budget
        var drawn: [Step] = []
        for frame in 0..<count {
            let finished = frame >= 2 ? ResolutionGovernor.GPUTime(step: drawn[frame - 2], seconds: gpuSeconds) : nil
            governor.observe(gpu: finished, cpuSeconds: cpuSeconds, budget: budget)
            drawn.append(governor.step)
        }
        return drawn
    }

    /// The frames at which the step changed, with the step each changed to.
    private func changes(_ steps: [Step], from first: Step = .full) -> [(frame: Int, step: Step)] {
        var previous = first, found: [(frame: Int, step: Step)] = []
        for (frame, step) in steps.enumerated() where step != previous {
            found.append((frame, step))
            previous = step
        }
        return found
    }

    /// Drives `governor` down to the coarsest step.
    private func coarsest(_ governor: inout ResolutionGovernor) {
        _ = steps(&governor, frames: 400, gpuSeconds: 2 * budget)
        XCTAssertEqual(governor.step, .coarsest)
    }

    func testTheStepsRunFromTheWholeDrawableToSixTenthsByTwentieths() {
        var scales: [Float] = []
        var step: Step? = .full
        while let next = step {
            scales.append(next.scale)
            step = next.coarser
        }
        XCTAssertEqual(scales, [1.00, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60].map { Float($0) })
        XCTAssertNil(Step.full.finer)
        XCTAssertNil(Step(below: -1))
        XCTAssertNil(Step(below: 9))
        XCTAssertEqual(Step(below: 8), .coarsest)
        XCTAssertLessThan(Step.coarsest, Step.full)
    }

    /// Over budget the scale steps down, a quarter of a second apart, and no lower than 0.60.
    func testOverBudgetTheScaleStepsDownAQuarterOfASecondApartAndNoLowerThanSixTenths() {
        var governor = ResolutionGovernor()
        let drawn = steps(&governor, frames: 600, gpuSeconds: 0.95 * budget)
        let found = changes(drawn)
        XCTAssertEqual(found.map(\.step.scale), [0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60].map { Float($0) })
        // The ninth time decides, and the first one comes in on the third frame.
        XCTAssertEqual(found.first?.frame, 10)
        XCTAssertEqual(zip(found, found.dropFirst()).map { $1.frame - $0.frame }, Array(repeating: 32, count: 7),
                       "a quarter of a second of frames between changes")
        XCTAssertEqual(drawn.last, .coarsest)
        XCTAssertEqual(governor.unusableGPUTimes, 0)
        XCTAssertEqual(governor.unusableBudgets, 0)
    }

    /// Well under budget the scale steps back up to the whole drawable, and no further.
    func testUnderBudgetTheScaleStepsBackUpToTheWholeDrawable() {
        var governor = ResolutionGovernor()
        coarsest(&governor)
        let drawn = steps(&governor, frames: 600, gpuSeconds: 0.5 * budget)
        let found = changes(drawn, from: .coarsest)
        XCTAssertEqual(found.map(\.step.scale), [0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00].map { Float($0) })
        XCTAssertEqual(zip(found, found.dropFirst()).map { $1.frame - $0.frame }, Array(repeating: 32, count: 7))
        XCTAssertEqual(drawn.last, .full)
    }

    /// Between 72% and 90% of the budget the scale stays where it is, wherever that is.
    func testBetweenTheThresholdsTheScaleStays() {
        var governor = ResolutionGovernor()
        XCTAssertEqual(Set(steps(&governor, frames: 600, gpuSeconds: 0.8 * budget)), [.full])
        coarsest(&governor)
        XCTAssertEqual(Set(steps(&governor, frames: 600, gpuSeconds: 0.8 * budget)), [.coarsest])
        _ = steps(&governor, frames: 400, gpuSeconds: 0.5 * budget)
        XCTAssertEqual(governor.step, .full)
    }

    /// The thresholds are exactly 90% and 72%: a GPU time at either one is not past it.
    func testTheThresholdsAreNinetyAndSeventyTwoPercentOfTheBudget() {
        var governor = ResolutionGovernor()
        XCTAssertEqual(Set(steps(&governor, frames: 200, gpuSeconds: 0.9 * budget)), [.full])
        _ = steps(&governor, frames: 20, gpuSeconds: (0.9 * budget).nextUp)
        XCTAssertEqual(governor.step.scale, 0.95)

        _ = steps(&governor, frames: 200, gpuSeconds: 0.8 * budget)
        XCTAssertEqual(Set(steps(&governor, frames: 200, gpuSeconds: 0.72 * budget).map(\.scale)), [0.95])
        _ = steps(&governor, frames: 20, gpuSeconds: (0.72 * budget).nextDown)
        XCTAssertEqual(governor.step, .full)
    }

    /// After a change the step holds for a quarter of a second of frame budgets, however long the frames are, and
    /// until nine times have come in from the new step: at 32 frames a second those take longer than the hold.
    func testAfterAChangeTheStepHoldsForAQuarterOfASecond() {
        for (budget, frames) in [(1.0 / 128, 32), (1.0 / 64, 16), (1.0 / 32, 10)] {
            var governor = ResolutionGovernor()
            let found = changes(steps(&governor, frames: 300, gpuSeconds: 3 * budget, budget: budget))
            XCTAssertEqual(found.count, 8, "\(budget)")
            XCTAssertEqual(zip(found, found.dropFirst()).map { $1.frame - $0.frame }, Array(repeating: frames, count: 7),
                           "\(budget)")
        }
    }

    /// The times of frames drawn before a change, which come in after it, say nothing of the new step.
    func testTimesFromBeforeAChangeDoNotCountAfterIt() {
        var governor = ResolutionGovernor()
        let drawn = steps(&governor, frames: 11, gpuSeconds: 0.95 * budget)
        XCTAssertEqual(drawn.last?.scale, 0.95)
        // Cheap frames drawn whole keep coming in, long after the hold: they move nothing.
        for _ in 0..<200 {
            governor.observe(gpu: ResolutionGovernor.GPUTime(step: .full, seconds: 0.1 * budget), cpuSeconds: 0.001,
                             budget: budget)
            governor.observe(gpu: ResolutionGovernor.GPUTime(step: nil, seconds: 0.1 * budget), cpuSeconds: 0.001,
                             budget: budget)
        }
        XCTAssertEqual(governor.step.scale, 0.95)
        XCTAssertEqual(governor.unusableGPUTimes, 0, "an old time is not an unusable one")
        // Nine times from the new step decide.
        let next = ResolutionGovernor.GPUTime(step: governor.step, seconds: 0.95 * budget)
        for _ in 0..<8 { governor.observe(gpu: next, cpuSeconds: 0.001, budget: budget) }
        XCTAssertEqual(governor.step.scale, 0.95)
        governor.observe(gpu: next, cpuSeconds: 0.001, budget: budget)
        XCTAssertEqual(governor.step.scale, 0.90)
    }

    /// A GPU time that is missing, not positive or not a number holds the step and is counted. It is never taken for
    /// a cheap frame nor for an expensive one, and it does not cost the times already in.
    func testAGPUTimeThatCannotBeUsedHoldsTheStepAndIsCounted() {
        let unusable: [Double?] = [nil, 0, -0.001, .nan, .infinity, -.infinity]
        var governor = ResolutionGovernor()
        coarsest(&governor)
        for seconds in unusable {
            XCTAssertEqual(Set(steps(&governor, frames: 100, gpuSeconds: seconds)), [.coarsest], "\(String(describing: seconds))")
        }
        XCTAssertEqual(governor.unusableGPUTimes, 98 * unusable.count)

        var whole = ResolutionGovernor()
        for seconds in unusable {
            XCTAssertEqual(Set(steps(&whole, frames: 100, gpuSeconds: seconds)), [.full], "\(String(describing: seconds))")
        }
        // Eight times over budget, then one that cannot be used: the ninth usable one decides.
        let over = ResolutionGovernor.GPUTime(step: .full, seconds: 0.95 * budget)
        for _ in 0..<8 { whole.observe(gpu: over, cpuSeconds: 0.001, budget: budget) }
        whole.observe(gpu: ResolutionGovernor.GPUTime(step: .full, seconds: nil), cpuSeconds: 0.001, budget: budget)
        XCTAssertEqual(whole.step, .full)
        whole.observe(gpu: over, cpuSeconds: 0.001, budget: budget)
        XCTAssertEqual(whole.step.scale, 0.95)
        XCTAssertEqual(whole.unusableGPUTimes, 98 * unusable.count + 1)
    }

    /// The CPU keeps the scale from stepping up while it is over 90% of the budget or its time is not known, and never
    /// keeps it from stepping down.
    func testTheCPUOnlyKeepsTheScaleFromSteppingUp() {
        var governor = ResolutionGovernor()
        coarsest(&governor)
        /// Nine GPU times between the thresholds and nine CPU times of `cpuSeconds` come in, and decide nothing: a
        /// CPU time that is not known keeps the GPU's from stepping up, and without a GPU time nothing is decided.
        func settle(cpuSeconds: Double) {
            XCTAssertEqual(Set(steps(&governor, frames: 20, gpuSeconds: 0.8 * budget, cpuSeconds: nil)), [.coarsest])
            for _ in 0..<ResolutionGovernor.window { governor.observe(gpu: nil, cpuSeconds: cpuSeconds, budget: budget) }
            XCTAssertEqual(governor.step, .coarsest)
        }
        for cpu in [0.95 * budget, (0.9 * budget).nextUp, nil, .nan, .infinity, -0.001] {
            // With room on the main thread before, only the time tried can keep the scale from stepping up.
            settle(cpuSeconds: 0.001)
            XCTAssertEqual(Set(steps(&governor, frames: 200, gpuSeconds: 0.5 * budget, cpuSeconds: cpu)), [.coarsest],
                           "\(String(describing: cpu))")
        }
        settle(cpuSeconds: 0.9 * budget)
        _ = steps(&governor, frames: 20, gpuSeconds: 0.5 * budget, cpuSeconds: 0.9 * budget)
        XCTAssertEqual(governor.step.scale, 0.65, "at 90% the CPU lets it step up")

        var busy = ResolutionGovernor()
        _ = steps(&busy, frames: 11, gpuSeconds: 0.95 * budget, cpuSeconds: 2 * budget)
        XCTAssertEqual(busy.step.scale, 0.95, "a busy CPU lets the GPU step the scale down")
    }

    /// A budget outside a frame of 1/240 to 1/24 of a second, or one that is not a number, holds the step, is counted,
    /// and does not count towards the hold.
    func testABudgetOutOfReasonHoldsTheStepAndIsCounted() throws {
        var governor = ResolutionGovernor()
        _ = steps(&governor, frames: 11, gpuSeconds: 0.95 * budget)
        XCTAssertEqual(governor.step.scale, 0.95)
        let wrong = [1.0 / 300, 1.0 / 20, 0, -budget, .nan, .infinity, -.infinity]
        for budget in wrong {
            for _ in 0..<100 {
                governor.observe(gpu: ResolutionGovernor.GPUTime(step: governor.step, seconds: 10), cpuSeconds: 0.001,
                                 budget: budget)
            }
        }
        XCTAssertEqual(governor.step.scale, 0.95)
        XCTAssertEqual(governor.unusableBudgets, 100 * wrong.count)
        // The hold is still to run: 31 more frames of it, after the one that changed the step.
        let held = steps(&governor, frames: 40, gpuSeconds: 0.95 * budget)
        XCTAssertEqual(changes(held, from: try XCTUnwrap(Step(below: 1))).map(\.frame), [31])

        var edges = ResolutionGovernor()
        _ = steps(&edges, frames: 50, gpuSeconds: 0.8 / 240, budget: 1.0 / 240)
        _ = steps(&edges, frames: 50, gpuSeconds: 0.8 / 24, budget: 1.0 / 24)
        XCTAssertEqual(edges.unusableBudgets, 0, "a display at 240 or at 24 frames a second has budgets")
    }

    /// Without any GPU time the scale stays whole.
    func testWithoutGPUTimesNothingIsDecided() {
        var governor = ResolutionGovernor()
        for _ in 0..<500 { governor.observe(gpu: nil, cpuSeconds: 0.001, budget: budget) }
        XCTAssertEqual(governor.step, .full)
        XCTAssertEqual(governor.unusableGPUTimes, 0)
    }

    /// The median of the latest nine times decides: four slow frames among them move nothing, five do.
    func testFourSlowFramesInNineMoveNothing() {
        var governor = ResolutionGovernor()
        func feed(_ shares: [Double]) {
            for share in shares {
                governor.observe(gpu: ResolutionGovernor.GPUTime(step: governor.step, seconds: share * budget),
                                 cpuSeconds: 0.001, budget: budget)
            }
        }
        for _ in 0..<40 { feed([0.8, 0.8, 0.8, 0.8, 0.8, 10, 10, 10, 10]) }
        XCTAssertEqual(governor.step, .full)
        feed([10])
        XCTAssertEqual(governor.step.scale, 0.95)
    }

    /// Starting over goes back to the whole drawable and needs nine new times to decide; the counts stay.
    func testStartingOverForgetsTheTimesAndKeepsTheCounts() {
        var governor = ResolutionGovernor()
        _ = steps(&governor, frames: 100, gpuSeconds: 0.95 * budget)
        governor.observe(gpu: ResolutionGovernor.GPUTime(step: governor.step, seconds: nil), cpuSeconds: 0.001,
                         budget: budget)
        governor.observe(gpu: nil, cpuSeconds: 0.001, budget: .nan)
        XCTAssertEqual(governor.step.scale, 0.85)
        governor.startOver()
        XCTAssertEqual(governor.step, .full)
        XCTAssertEqual(governor.unusableGPUTimes, 1)
        XCTAssertEqual(governor.unusableBudgets, 1)
        let over = ResolutionGovernor.GPUTime(step: .full, seconds: 0.95 * budget)
        for _ in 0..<8 { governor.observe(gpu: over, cpuSeconds: 0.001, budget: budget) }
        XCTAssertEqual(governor.step, .full, "nothing held over from before")
        governor.observe(gpu: over, cpuSeconds: 0.001, budget: budget)
        XCTAssertEqual(governor.step.scale, 0.95)

        // The CPU's times go too: a main thread that was busy before starting over keeps nothing from stepping up
        // after it.
        var busy = ResolutionGovernor()
        _ = steps(&busy, frames: 20, gpuSeconds: 0.8 * budget, cpuSeconds: 2 * budget)
        busy.startOver()
        _ = steps(&busy, frames: 11, gpuSeconds: 0.95 * budget, cpuSeconds: nil)
        XCTAssertEqual(busy.step.scale, 0.95)
        _ = steps(&busy, frames: 40, gpuSeconds: 0.5 * budget, cpuSeconds: nil)
        XCTAssertEqual(busy.step.scale, 0.95, "past the hold, but the CPU's time is not known")
        busy.observe(gpu: ResolutionGovernor.GPUTime(step: busy.step, seconds: 0.5 * budget), cpuSeconds: 0.001,
                     budget: budget)
        XCTAssertEqual(busy.step, .full)
    }
}
