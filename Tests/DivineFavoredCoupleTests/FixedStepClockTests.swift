import GameKernel
import XCTest

final class FixedStepClockTests: XCTestCase {
    private let step = FixedStepClock.stepSeconds

    func testTheClockStepsOneHundredAndTwentyTimesPerSecond() {
        XCTAssertEqual(FixedStepClock.stepsPerSecond, 120)
        XCTAssertEqual(FixedStepClock.stepSeconds, 1.0 / 120)
        XCTAssertEqual(FixedStepClock.maximumStepsPerFrame, 6)
        XCTAssertEqual(FixedStepClock.longestInterval, 0.25)

        var clock = FixedStepClock()
        for frame in 1...120 {
            let advance = clock.advance(by: 1.0 / 120)
            XCTAssertEqual(advance, FixedStepClock.Advance(steps: 1, fraction: 0, restarted: false), "frame \(frame)")
        }
        XCTAssertEqual(clock.stepCount, 120)
        XCTAssertEqual(clock.droppedSeconds, 0)

        // A 60 Hz display runs two steps per frame and never leaves a remainder.
        for _ in 0..<60 {
            XCTAssertEqual(clock.advance(by: 1.0 / 60), FixedStepClock.Advance(steps: 2, fraction: 0, restarted: false))
        }
        XCTAssertEqual(clock.stepCount, 240)
    }

    func testFramesShorterThanAStepAccumulateAndReportHowFarTheyReach() {
        var clock = FixedStepClock()
        let first = clock.advance(by: step * 0.25)
        XCTAssertEqual(first.steps, 0)
        XCTAssertEqual(first.fraction, 0.25, accuracy: 1e-6)
        let second = clock.advance(by: step * 0.5)
        XCTAssertEqual(second.steps, 0)
        XCTAssertEqual(second.fraction, 0.75, accuracy: 1e-6)
        let third = clock.advance(by: step * 0.5)
        XCTAssertEqual(third.steps, 1)
        XCTAssertEqual(third.fraction, 0.25, accuracy: 1e-6)
        XCTAssertEqual(clock.stepCount, 1)

        // 2.5 steps of time: two steps now, half a step carried over.
        let longer = clock.advance(by: step * 2.25)
        XCTAssertEqual(longer.steps, 2)
        XCTAssertEqual(longer.fraction, 0.5, accuracy: 1e-6)
        XCTAssertEqual(clock.advance(by: 0), FixedStepClock.Advance(steps: 0, fraction: longer.fraction, restarted: false))
    }

    func testAFrameAHairShortOfWholeStepsNeverLeavesLessThanNothing() {
        // In binary, a frame the smallest amount shorter than 3/120 s still divides into three whole steps;
        // the remainder the arithmetic then leaves lies a hair below zero, and counts as nothing.
        for count in 1...30 {
            let whole = Double(count) * step
            for interval in [whole.nextDown, whole, whole.nextUp] where interval <= FixedStepClock.longestInterval {
                var clock = FixedStepClock()
                let advance = clock.advance(by: interval)
                XCTAssertTrue((0...1).contains(advance.fraction), "\(advance.fraction) after \(interval) s")
                let accounted = clock.stepCount + Int((clock.droppedSeconds / step).rounded())
                XCTAssertTrue((count - 1...count).contains(accounted), "\(accounted) steps for \(interval) s")
                XCTAssertEqual(Double(clock.stepCount) * step + clock.droppedSeconds + Double(advance.fraction) * step,
                               interval, accuracy: 1e-9)
            }
        }
    }

    func testCatchUpIsCappedAtSixStepsAndTheSurplusIsCountedAsDropped() {
        var clock = FixedStepClock()
        // 12.5 steps of time arrive at once.
        let slow = clock.advance(by: step * 12.5)
        XCTAssertEqual(slow.steps, 6)
        XCTAssertFalse(slow.restarted)
        XCTAssertEqual(slow.fraction, 0.5, accuracy: 1e-5, "only whole steps are dropped")
        XCTAssertEqual(clock.stepCount, 6)
        XCTAssertEqual(clock.droppedSeconds, step * 6, accuracy: 1e-12)

        // Exactly at the cap nothing is dropped.
        var atCap = FixedStepClock()
        XCTAssertEqual(atCap.advance(by: step * 6.5).steps, 6)
        XCTAssertEqual(atCap.droppedSeconds, 0)
        XCTAssertEqual(atCap.advance(by: step * 7).steps, 6)
        XCTAssertEqual(atCap.droppedSeconds, step, accuracy: 1e-12)

        // Dropped time adds up across frames.
        for _ in 0..<10 { XCTAssertEqual(clock.advance(by: step * 9).steps, 6) }
        XCTAssertEqual(clock.droppedSeconds, step * (6 + 30), accuracy: 1e-12)
        XCTAssertEqual(clock.stepCount, 66)
    }

    func testTheLongestIntervalStillStepsButALongerOneRestartsTheClock() {
        var clock = FixedStepClock()
        XCTAssertEqual(clock.advance(by: step * 0.5).fraction, 0.5, accuracy: 1e-6)

        // 0.25 s is a slow frame: six steps, the rest dropped.
        let slowest = clock.advance(by: 0.25)
        XCTAssertEqual(slowest.steps, 6)
        XCTAssertFalse(slowest.restarted)
        XCTAssertEqual(slowest.fraction, 0.5, accuracy: 1e-5)
        XCTAssertEqual(clock.droppedSeconds, step * 24, accuracy: 1e-12)

        // Anything longer is a stall: no steps, no dropped time, and the partial step is forgotten.
        let dropped = clock.droppedSeconds
        let stall = clock.advance(by: 0.2501)
        XCTAssertEqual(stall, FixedStepClock.Advance(steps: 0, fraction: 0, restarted: true))
        XCTAssertEqual(clock.droppedSeconds, dropped)
        XCTAssertEqual(clock.stepCount, 6)
        XCTAssertEqual(clock.advance(by: 3600), FixedStepClock.Advance(steps: 0, fraction: 0, restarted: true))
        let next = clock.advance(by: step * 0.5)
        XCTAssertEqual(next.steps, 0)
        XCTAssertFalse(next.restarted)
        XCTAssertEqual(next.fraction, 0.5, accuracy: 1e-6)
    }

    func testResumeForgetsThePartialStepAndKeepsTheTotals() {
        var clock = FixedStepClock()
        XCTAssertEqual(clock.advance(by: step * 8.75).steps, 6)
        let steps = clock.stepCount, dropped = clock.droppedSeconds
        clock.resume()
        XCTAssertEqual(clock.stepCount, steps)
        XCTAssertEqual(clock.droppedSeconds, dropped)
        XCTAssertEqual(clock.advance(by: 0), FixedStepClock.Advance(steps: 0, fraction: 0, restarted: false))
        let first = clock.advance(by: step * 0.5)
        XCTAssertEqual(first.steps, 0)
        XCTAssertEqual(first.fraction, 0.5, accuracy: 1e-6)
    }

    func testNonFiniteAndNegativeIntervalsChangeNothing() {
        var clock = FixedStepClock()
        _ = clock.advance(by: step * 8.5)
        let before = clock
        for interval in [Double.nan, -.infinity, .infinity, -step, -.leastNonzeroMagnitude, .signalingNaN] {
            let advance = clock.advance(by: interval)
            XCTAssertEqual(advance.steps, 0, "\(interval)")
            XCTAssertFalse(advance.restarted, "\(interval)")
            XCTAssertTrue(advance.ignored, "\(interval)")
            XCTAssertEqual(advance.fraction, 0.5, accuracy: 1e-5, "\(interval)")
            XCTAssertEqual(clock, before, "\(interval)")
        }
        // A frame that took no time at all is still a frame, and so are a slow one and a stall.
        for interval in [0, step, 0.25, 0.3, 3600] {
            XCTAssertFalse(clock.advance(by: interval).ignored, "\(interval)")
        }
    }

    func testEveryAcceptedSecondIsSteppedDroppedOrPending() {
        var first = FixedStepClock(), second = FixedStepClock()
        var random = SeededRNG(seed: 0x51A7_2026)
        var accepted = 0.0
        for _ in 0..<20_000 {
            // Mostly ordinary frames, sometimes a hitch, rarely a stall or a broken timestamp.
            let roll = random.nextDouble()
            let interval: Double
            switch roll {
            case ..<0.90: interval = 0.002 + random.nextDouble() * 0.02
            case ..<0.97: interval = 0.05 + random.nextDouble() * 0.2
            case ..<0.99: interval = 0.26 + random.nextDouble() * 3
            default: interval = roll < 0.995 ? .nan : -random.nextDouble()
            }
            let advance = first.advance(by: interval)
            XCTAssertEqual(second.advance(by: interval), advance)
            XCTAssertLessThanOrEqual(advance.steps, FixedStepClock.maximumStepsPerFrame)
            XCTAssertTrue((0...1).contains(advance.fraction))
            XCTAssertEqual(advance.ignored, !(interval.isFinite && interval >= 0), "\(interval)")
            if advance.restarted {
                accepted = Double(first.stepCount) * step + first.droppedSeconds
            } else if interval.isFinite, interval >= 0 {
                accepted += interval
            }
            let pending = Double(advance.fraction) * step
            XCTAssertEqual(Double(first.stepCount) * step + first.droppedSeconds + pending, accepted, accuracy: 1e-6)
        }
        XCTAssertEqual(first, second)
        XCTAssertGreaterThan(first.stepCount, 20_000)
        XCTAssertGreaterThan(first.droppedSeconds, 1)
    }
}
