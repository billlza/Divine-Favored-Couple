import GameKernel
import XCTest

final class LocomotionAnimatorTests: XCTestCase {
    private let dt = CharacterMotor.stepSeconds

    /// A walking clip whose numbers are exact in binary, so that phases can be compared exactly.
    private func metreStride(rightContact: Float = 0.5) throws -> LocomotionAnimator {
        let clip = try LocomotionClip(gait: .walk, stride: 1, period: 0.75, rightContact: rightContact)
        return LocomotionAnimator(clips: try LocomotionClipSet([clip]))
    }

    private func feet(_ steps: [Footstep]) -> [Foot] { steps.map(\.foot) }

    /// Steps `animator` at `speed` on the spot for a little longer than a whole blend, so that its weight is the
    /// share that pace asks for.
    private func settle(_ animator: inout LocomotionAnimator, at speed: Float) {
        let steps = Int((LocomotionAnimator.blendSeconds / dt).rounded(.up)) + 1
        for _ in 0..<steps { _ = animator.advance(distance: 0, speed: speed, turnRate: 0, reduceMotion: false) }
    }

    // MARK: - Clips

    func testTheAuthoredClipsCarryTheSpecifiedStrideAndPeriod() throws {
        let expected: [(LocomotionClip, Gait, Float, Float)] = [
            (.walk, .walk, 1.34, 0.957), (.jog, .jog, 2.24, 0.679), (.sprint, .sprint, 3.10, 0.596),
        ]
        for (clip, gait, stride, period) in expected {
            XCTAssertEqual(clip.gait, gait)
            XCTAssertEqual(clip.stride, stride)
            XCTAssertEqual(clip.period, period)
            XCTAssertEqual(clip.rightContact, 0.5)
            XCTAssertEqual(clip.speed, stride / period)
            // Each clip covers its gait's speed at very nearly its own rate.
            XCTAssertEqual(clip.speed, CharacterMotor.speed(of: gait), accuracy: 0.002)
            XCTAssertEqual(try LocomotionClip(gait: gait, stride: stride, period: period), clip)
        }
        let authored = LocomotionClipSet.authored
        XCTAssertEqual(authored.clips, [.walk, .jog, .sprint])
        XCTAssertEqual(authored.gaitLimit, .sprint)
        XCTAssertEqual(try LocomotionClipSet([.sprint, .walk, .jog]), authored, "the order clips arrive in does not matter")
        XCTAssertEqual(LocomotionClipSet.playbackRates, 0.80...1.35)
        XCTAssertTrue(Gait.allCases.allSatisfy(authored.supports))
    }

    func testClipsWithImpossibleNumbersAreRefused() {
        for (stride, period) in [(Float(0), Float(1)), (-1.3, 1), (.nan, 1), (.infinity, 1), (1.3, 0), (1.3, -0.9),
                                 (1.3, .nan), (1.3, .infinity), (.greatestFiniteMagnitude, .leastNonzeroMagnitude)] {
            XCTAssertThrowsError(try LocomotionClip(gait: .jog, stride: stride, period: period), "\(stride) \(period)") {
                XCTAssertEqual($0 as? ClipError, .invalidMeasure(.jog))
            }
        }
        for contact: Float in [0, 1, -0.2, 1.2, .nan, .infinity] {
            XCTAssertThrowsError(try LocomotionClip(gait: .walk, stride: 1.34, period: 0.957, rightContact: contact), "\(contact)") {
                XCTAssertEqual($0 as? ClipError, .invalidContact(.walk))
            }
        }
        XCTAssertEqual(try LocomotionClip(gait: .walk, stride: 1.34, period: 0.957, rightContact: 0.47).rightContact, 0.47)
    }

    func testASetNeedsOneClipPerGaitInRisingSpeedAndHasToBeAbleToWalk() throws {
        XCTAssertThrowsError(try LocomotionClipSet([.walk, .jog, .walk])) {
            XCTAssertEqual($0 as? ClipError, .duplicateGait(.walk))
        }
        let slowJog = try LocomotionClip(gait: .jog, stride: 1.2, period: 0.9)
        XCTAssertThrowsError(try LocomotionClipSet([.walk, slowJog])) {
            XCTAssertEqual($0 as? ClipError, .unorderedSpeeds(.jog))
        }
        for clips in [[], [LocomotionClip.jog], [.jog, .sprint], [.sprint]] {
            XCTAssertThrowsError(try LocomotionClipSet(clips), "\(clips.map(\.gait))") {
                XCTAssertEqual($0 as? ClipError, .cannotWalk)
            }
        }
    }

    func testThePlaybackWindowDecidesWhichGaitsMayBeUsed() throws {
        // The walking clip alone would have to play at 2.4 times its rate to show a jog.
        let walkOnly = try LocomotionClipSet([.walk])
        XCTAssertEqual(walkOnly.gaitLimit, .walk)
        XCTAssertTrue(walkOnly.supports(.walk))
        XCTAssertFalse(walkOnly.supports(.jog))
        XCTAssertFalse(walkOnly.supports(.sprint))
        XCTAssertEqual(try LocomotionClipSet([.walk, .jog]).gaitLimit, .jog)

        // A walk of 1.4 m/s needs a clip between 1.4/1.35 and 1.4/0.80 metres per second.
        func walking(at speed: Float) throws -> LocomotionClipSet {
            try LocomotionClipSet([LocomotionClip(gait: .walk, stride: speed, period: 1)])
        }
        XCTAssertEqual(try walking(at: 1.70).gaitLimit, .walk, "played at 0.82")
        XCTAssertEqual(try walking(at: 1.05).gaitLimit, .walk, "played at 1.33")
        for unusable: Float in [1.80, 1.02] {
            XCTAssertThrowsError(try walking(at: unusable), "\(unusable)") { XCTAssertEqual($0 as? ClipError, .cannotWalk) }
        }

        // A jogging clip that would have to be rushed beyond the window leaves only the walk.
        let nearJog = try LocomotionClip(gait: .jog, stride: 2.5, period: 1)
        XCTAssertEqual(try LocomotionClipSet([.walk, nearJog]).gaitLimit, .jog, "played at 1.32")
        let farJog = try LocomotionClip(gait: .jog, stride: 2.4, period: 1)
        XCTAssertEqual(try LocomotionClipSet([.walk, farJog]).gaitLimit, .walk, "played at 1.375")
        // A gait without a clip of its own is shown by blending its neighbours.
        XCTAssertEqual(try LocomotionClipSet([.walk, .sprint]).gaitLimit, .sprint)
    }

    // MARK: - Phase

    func testThePhaseAdvancesByMetresOverTheStrideHoweverTheDistanceIsCutUp() {
        var bySteps = LocomotionAnimator(clips: .authored)
        XCTAssertEqual(bySteps.phase, 0)
        XCTAssertEqual(bySteps.weight, 0)
        // A new animator is one that stands.
        var stood = LocomotionAnimator(clips: .authored)
        XCTAssertEqual(stood.advance(distance: 0, speed: 0, turnRate: 0, reduceMotion: false), [])
        XCTAssertEqual(stood, bySteps)
        XCTAssertEqual(bySteps.playbackRate, 0.80)
        var landed: [Footstep] = []
        for _ in 0..<120 { landed += bySteps.advance(distance: 1.40 * dt, speed: 1.40, turnRate: 0, reduceMotion: false) }
        // One second of walking is 1.4 m, a little more than one 1.34 m cycle.
        XCTAssertEqual(bySteps.phase, 1.40 / 1.34 - 1, accuracy: 1e-4)
        XCTAssertEqual(feet(landed), [.right, .left])
        XCTAssertEqual(landed.map(\.speed), [1.40, 1.40])
        XCTAssertEqual(bySteps.weight, 1)
        XCTAssertEqual(bySteps.playbackRate, 1.40 * 0.957 / 1.34, accuracy: 1e-5)

        var atOnce = LocomotionAnimator(clips: .authored)
        XCTAssertEqual(feet(atOnce.advance(distance: 1.40, speed: 1.40, turnRate: 0, reduceMotion: false)), [.right, .left])
        XCTAssertEqual(atOnce.phase, bySteps.phase, accuracy: 1e-4)

        // Half the time step, same ground: same phase.
        var fine = LocomotionAnimator(clips: .authored)
        var fineLanded = 0
        for _ in 0..<240 { fineLanded += fine.advance(distance: 0.70 * dt, speed: 1.40, turnRate: 0, reduceMotion: false).count }
        XCTAssertEqual(fine.phase, bySteps.phase, accuracy: 1e-4)
        XCTAssertEqual(fineLanded, 2)
    }

    func testBetweenTwoClipsTheStrideIsTheirBlend() {
        var animator = LocomotionAnimator(clips: .authored)
        let walk = LocomotionClip.walk, jog = LocomotionClip.jog
        let speed = (walk.speed + jog.speed) / 2
        settle(&animator, at: speed)
        XCTAssertEqual(animator.cycle.slower, .walk)
        XCTAssertEqual(animator.cycle.faster, .jog)
        XCTAssertEqual(animator.cycle.blend, 0.5, accuracy: 1e-5)
        XCTAssertEqual(animator.cycle.stride, (1.34 + 2.24) / 2, accuracy: 1e-5)
        XCTAssertEqual(animator.cycle.period, (0.957 + 0.679) / 2, accuracy: 1e-5)
        XCTAssertEqual(animator.cycle.rightContact, 0.5)
        XCTAssertEqual(animator.weight, 1)
        XCTAssertTrue(LocomotionClipSet.playbackRates.contains(animator.playbackRate))
        XCTAssertEqual(animator.playbackRate, animator.cycle.rate)

        // One blended stride of ground is one cycle.
        let landed = animator.advance(distance: 1.79, speed: speed, turnRate: 0, reduceMotion: false)
        XCTAssertEqual(feet(landed), [.right, .left])
        XCTAssertEqual(animator.phase, 0, accuracy: 1e-5)

        // At and beyond the ends of the range a single clip is used.
        for (speed, gait) in [(Float(0.5), Gait.walk), (walk.speed, .walk), (LocomotionClip.sprint.speed, .sprint), (6, .sprint)] {
            _ = animator.advance(distance: 0, speed: speed, turnRate: 0, reduceMotion: false)
            XCTAssertEqual(animator.cycle.slower, gait, "\(speed)")
            XCTAssertEqual(animator.cycle.faster, gait, "\(speed)")
            XCTAssertEqual(animator.cycle.blend, 0, "\(speed)")
        }
        _ = animator.advance(distance: 0, speed: 4.25, turnRate: 0, reduceMotion: false)
        XCTAssertEqual(animator.cycle.slower, .jog)
        XCTAssertEqual(animator.cycle.faster, .sprint)
    }

    func testThePhaseWrapsExactlyAndEachContactIsHeardOnce() throws {
        var animator = try metreStride()
        func walk(_ metres: Float) -> [Foot] {
            feet(animator.advance(distance: metres, speed: 1.4, turnRate: 0, reduceMotion: false))
        }
        XCTAssertEqual(walk(0.25), [])
        XCTAssertEqual(animator.phase, 0.25)
        XCTAssertEqual(walk(0.25), [.right], "landing exactly on a contact counts")
        XCTAssertEqual(animator.phase, 0.5)
        XCTAssertEqual(walk(0), [], "standing on a contact does not repeat it")
        XCTAssertEqual(walk(0.25), [])
        XCTAssertEqual(animator.phase, 0.75)
        XCTAssertEqual(walk(0.25), [.left])
        XCTAssertEqual(animator.phase, 0, "a full cycle is phase 0, not phase 1")
        XCTAssertEqual(walk(0.125), [], "the contact the cycle ended on is not heard again")
        XCTAssertEqual(animator.phase, 0.125)
        XCTAssertEqual(walk(0.875), [.right, .left])
        XCTAssertEqual(animator.phase, 0)

        // Whole cycles and more in one update.
        XCTAssertEqual(walk(1), [.right, .left])
        XCTAssertEqual(animator.phase, 0)
        XCTAssertEqual(walk(2.5), [.right, .left, .right, .left, .right])
        XCTAssertEqual(animator.phase, 0.5)
        XCTAssertEqual(walk(2), [.left, .right, .left, .right])
        XCTAssertEqual(animator.phase, 0.5)
        XCTAssertEqual(walk(0.5), [.left])
        XCTAssertEqual(animator.phase, 0)

        // A hair short of a whole cycle the phase reads as the start of the next one, and the foot that
        // lands there is still heard, once: rounding the phase for the picture loses nothing.
        var close = try metreStride()
        XCTAssertEqual(feet(close.advance(distance: 0.5, speed: 1.4, turnRate: 0, reduceMotion: false)), [.right])
        XCTAssertEqual(feet(close.advance(distance: Float(0.5).nextDown, speed: 1.4, turnRate: 0, reduceMotion: false)), [])
        XCTAssertEqual(close.phase, 0)
        XCTAssertEqual(feet(close.advance(distance: 0.25, speed: 1.4, turnRate: 0, reduceMotion: false)), [.left])
        XCTAssertEqual(close.phase, 0.25, accuracy: 1e-6)

        // The right foot lands where its clip says it does.
        var uneven = try metreStride(rightContact: 0.375)
        XCTAssertEqual(feet(uneven.advance(distance: 0.375, speed: 1.4, turnRate: 0, reduceMotion: false)), [.right])
        XCTAssertEqual(feet(uneven.advance(distance: 0.5, speed: 1.4, turnRate: 0, reduceMotion: false)), [])
        XCTAssertEqual(feet(uneven.advance(distance: 0.5, speed: 1.4, turnRate: 0, reduceMotion: false)), [.left, .right])
        XCTAssertEqual(uneven.phase, 0.375)
    }

    func testAFastBodyCanLandSeveralStepsInOneUpdateAndAStandingOneNeverSteps() {
        var sprinter = LocomotionAnimator(clips: .authored)
        let pace = LocomotionClip.sprint.speed
        let landed = sprinter.advance(distance: 3.10 * 2.75, speed: pace, turnRate: 0, reduceMotion: false)
        XCTAssertEqual(feet(landed), [.right, .left, .right, .left, .right])
        XCTAssertEqual(sprinter.phase, 0.75, accuracy: 1e-4)
        XCTAssertTrue(landed.allSatisfy { $0.speed == pace })

        // However long a body stands, and whatever it stood on, no time-driven step may sound.
        let resting = sprinter
        var steps = 0
        for _ in 0..<12_000 { steps += sprinter.advance(distance: 0, speed: 0, turnRate: 0, reduceMotion: false).count }
        XCTAssertEqual(steps, 0)
        XCTAssertEqual(sprinter.phase, resting.phase)
        XCTAssertEqual(sprinter.weight, 0)
        // Turning on the spot is not travelling either.
        for _ in 0..<1200 { steps += sprinter.advance(distance: 0, speed: 0, turnRate: 12, reduceMotion: false).count }
        XCTAssertEqual(steps, 0)
        XCTAssertEqual(sprinter.phase, resting.phase)
    }

    func testStepsFollowTheGroundCoveredNotTheTimeTaken() {
        // 8600 steps of walking are 100.3 m or 74.9 cycles: 75 right and 74 left contacts,
        // whether they take a little over a minute or the same ground is covered in a few large updates.
        var steady = LocomotionAnimator(clips: .authored)
        var counted: [Foot: Int] = [.left: 0, .right: 0]
        var previous: Foot?
        let pace: Float = 1.40 * dt
        for _ in 0..<8600 {
            for step in steady.advance(distance: pace, speed: 1.40, turnRate: 0, reduceMotion: false) {
                XCTAssertNotEqual(step.foot, previous, "feet alternate")
                previous = step.foot
                counted[step.foot, default: 0] += 1
            }
        }
        XCTAssertEqual(counted, [.left: 74, .right: 75])
        let cycles = 8600 * Double(pace) / Double(Float(1.34))
        XCTAssertEqual(Double(steady.phase), cycles - cycles.rounded(.down), accuracy: 1e-3)

        var leaps = LocomotionAnimator(clips: .authored)
        var leapt = 0
        for _ in 0..<8 { leapt += leaps.advance(distance: pace * 1075, speed: 1.40, turnRate: 0, reduceMotion: false).count }
        XCTAssertEqual(leapt, 149)
        XCTAssertEqual(leaps.phase, steady.phase, accuracy: 1e-3)
    }

    // MARK: - Playback rate

    func testInsideTheWindowTheCyclePlaysAtTheBodysSpeedAndTheStrideIsTheClips() throws {
        var animator = LocomotionAnimator(clips: .authored)
        let own = LocomotionClip.walk.speed
        let walkOnly = try LocomotionClipSet([.walk])
        for factor: Float in [0.80001, 0.9, 1, 1.2, 1.34] {
            // With the walking clip alone, every speed is shown by that clip played faster or slower.
            var single = LocomotionAnimator(clips: walkOnly)
            settle(&single, at: own * factor)
            XCTAssertEqual(single.playbackRate, factor, accuracy: 1e-5)
            XCTAssertEqual(single.weight, 1)
            let landed = single.advance(distance: 1.34, speed: own * factor, turnRate: 0, reduceMotion: false)
            XCTAssertEqual(landed.count, 2, "\(factor)")
            XCTAssertEqual(single.phase, 0, accuracy: 1e-5, "one authored stride is one cycle at \(factor)")
        }
        _ = animator.advance(distance: 0, speed: 1.40, turnRate: 0, reduceMotion: false)
        XCTAssertEqual(animator.playbackRate, 1.40 / own, accuracy: 1e-6)
    }

    func testBelowTheWindowTheCycleKeepsItsSlowestRateAndTheStepsShorten() throws {
        var animator = LocomotionAnimator(clips: try LocomotionClipSet([.walk]))
        let own = LocomotionClip.walk.speed
        settle(&animator, at: own * 0.4)
        XCTAssertEqual(animator.cycle.rate, 0.4, accuracy: 1e-6)
        XCTAssertEqual(animator.playbackRate, 0.80)
        XCTAssertEqual(animator.weight, 0.5, accuracy: 1e-6, "half the travelling pose makes half the stride")

        // Half a stride of ground is then a whole cycle, so the feet still do not slide.
        let landed = animator.advance(distance: 0.67, speed: own * 0.4, turnRate: 0, reduceMotion: false)
        XCTAssertEqual(feet(landed), [.right, .left])
        XCTAssertEqual(animator.phase, 0, accuracy: 1e-5)

        settle(&animator, at: 0)
        XCTAssertEqual(animator.playbackRate, 0.80)
        XCTAssertEqual(animator.weight, 0)
    }

    func testAboveTheWindowTheRateIsHeldAtItsCeiling() throws {
        // A speed the clips cannot show; the motor's gait limit exists to keep the body away from it.
        var animator = LocomotionAnimator(clips: try LocomotionClipSet([.walk]))
        let own = LocomotionClip.walk.speed
        settle(&animator, at: own * 2.7)
        XCTAssertEqual(animator.cycle.rate, 2.7, accuracy: 1e-5)
        XCTAssertEqual(animator.playbackRate, 1.35)
        XCTAssertEqual(animator.weight, 1)
        // The cycle cannot turn over faster than 1.35 times its rate: two strides of ground are one cycle.
        let landed = animator.advance(distance: 2.68, speed: own * 2.7, turnRate: 0, reduceMotion: false)
        XCTAssertEqual(feet(landed), [.right, .left])
        XCTAssertEqual(animator.phase, 0, accuracy: 1e-5)
    }

    // MARK: - Lean

    func testTheBodyLeansIntoATurnUpToSixDegreesAndNotAtAllWhenMotionIsReduced() {
        XCTAssertEqual(LocomotionAnimator.maximumLean, 6 * degrees, accuracy: 1e-6)
        XCTAssertEqual(LocomotionAnimator.leanPerAcceleration, 0.012)
        XCTAssertEqual(LocomotionAnimator.leanResponse, 8)
        var animator = LocomotionAnimator(clips: .authored)
        var previous: Float = 0
        for _ in 0..<240 {
            _ = animator.advance(distance: 3.3 * dt, speed: 3.3, turnRate: 1, reduceMotion: false)
            XCTAssertGreaterThanOrEqual(animator.lean, previous, "the lean eases in")
            previous = animator.lean
        }
        // 3.3 m/s turning at 1 rad/s is 3.3 m/s² sideways.
        XCTAssertEqual(animator.lean, 3.3 * LocomotionAnimator.leanPerAcceleration, accuracy: 1e-4)
        XCTAssertLessThan(animator.lean, LocomotionAnimator.maximumLean)

        for _ in 0..<240 { _ = animator.advance(distance: 5.2 * dt, speed: 5.2, turnRate: -5, reduceMotion: false) }
        XCTAssertEqual(animator.lean, -LocomotionAnimator.maximumLean, accuracy: 1e-4, "a hard left turn leans left as far as allowed")

        // Straightening out brings the body upright again; turning on the spot never leans.
        for _ in 0..<240 { _ = animator.advance(distance: 5.2 * dt, speed: 5.2, turnRate: 0, reduceMotion: false) }
        XCTAssertEqual(animator.lean, 0, accuracy: 1e-4)
        for _ in 0..<240 { _ = animator.advance(distance: 0, speed: 0, turnRate: 12, reduceMotion: false) }
        XCTAssertEqual(animator.lean, 0, accuracy: 1e-4)

        for _ in 0..<60 { _ = animator.advance(distance: 5.2 * dt, speed: 5.2, turnRate: 5, reduceMotion: false) }
        XCTAssertGreaterThan(animator.lean, 0.05)
        var reduced = animator
        _ = reduced.advance(distance: 5.2 * dt, speed: 5.2, turnRate: 5, reduceMotion: true)
        XCTAssertEqual(reduced.lean, 0, "reduced motion removes the lean at once")
        XCTAssertGreaterThan(reduced.phase, animator.phase, "and nothing else")
    }

    // MARK: - Broken input

    func testValuesThatAreNegativeOrNotNumbersChangeNothing() {
        var animator = LocomotionAnimator(clips: .authored)
        settle(&animator, at: 3.3)
        _ = animator.advance(distance: 0.4, speed: 3.3, turnRate: 2, reduceMotion: false)
        let before = animator
        XCTAssertEqual(before.weight, 1)
        let broken: [(Float, Float, Float)] = [
            (.nan, 3.3, 0), (.infinity, 3.3, 0), (-0.1, 3.3, 0), (0.1, .nan, 0), (0.1, -.infinity, 0),
            (0.1, -1, 0), (0.1, 3.3, .nan), (0.1, 3.3, .infinity),
        ]
        for (distance, speed, turnRate) in broken {
            XCTAssertEqual(animator.advance(distance: distance, speed: speed, turnRate: turnRate, reduceMotion: false), [])
            XCTAssertEqual(animator, before, "\(distance) \(speed) \(turnRate)")
            XCTAssertEqual(animator.phase.bitPattern, before.phase.bitPattern)
            XCTAssertEqual(animator.lean.bitPattern, before.lean.bitPattern)
        }
        // Ground covered without any speed says nothing about a gait: it is a body that stands.
        var stood = before
        _ = stood.advance(distance: 0, speed: 0, turnRate: 0, reduceMotion: false)
        XCTAssertEqual(animator.advance(distance: 3, speed: 0, turnRate: 0, reduceMotion: false), [])
        XCTAssertEqual(animator, stood)
        XCTAssertEqual(animator.phase, before.phase)
        XCTAssertLessThan(animator.weight, before.weight, "her stride begins to give way")
        XCTAssertEqual(animator.playbackRate, 0.80)
    }

    // MARK: - Setting off and stopping

    func testSettingOffAndStoppingBlendOverAFifthOfASecond() throws {
        XCTAssertEqual(LocomotionAnimator.blendSeconds, 0.2)
        let part = dt / LocomotionAnimator.blendSeconds
        /// The weight after each of `steps` steps covering `distance` at `speed`, checked to stay inside 0...1.
        func weights(_ animator: inout LocomotionAnimator, steps: Int, distance: Float, speed: Float) -> [Float] {
            (0..<steps).map { _ in
                _ = animator.advance(distance: distance, speed: speed, turnRate: 0, reduceMotion: false)
                XCTAssertTrue((0...1).contains(animator.weight))
                return animator.weight
            }
        }

        // Setting off at a walk, the travelling pose comes in by an equal part at every step and is whole after a
        // fifth of a second, to within a step.
        var animator = LocomotionAnimator(clips: .authored)
        let rising = weights(&animator, steps: 30, distance: 1.40 * dt, speed: 1.40)
        for (step, weight) in rising.prefix(23).enumerated() {
            XCTAssertEqual(weight, Float(step + 1) * part, accuracy: 1e-5, "step \(step + 1)")
        }
        let whole = try XCTUnwrap(rising.firstIndex(of: 1))
        XCTAssertTrue((23...24).contains(whole), "whole after step \(whole + 1)")
        XCTAssertTrue(rising[whole...].allSatisfy { $0 == 1 })

        // Stopping, it gives way just as steadily while her gait stays where it stopped, and no foot lands.
        let stopped = animator.phase
        var landed = 0
        let falling = (0..<30).map { _ in
            landed += animator.advance(distance: 0, speed: 0, turnRate: 0, reduceMotion: false).count
            XCTAssertEqual(animator.phase, stopped)
            return animator.weight
        }
        XCTAssertEqual(landed, 0)
        for (step, weight) in falling.prefix(23).enumerated() {
            XCTAssertEqual(weight, 1 - Float(step + 1) * part, accuracy: 1e-5, "step \(step + 1)")
        }
        let none = try XCTUnwrap(falling.firstIndex(of: 0))
        XCTAssertTrue((23...24).contains(none), "standing after step \(none + 1)")
        XCTAssertTrue(falling[none...].allSatisfy { $0 == 0 })

        // A slower pace asks for less of the pose: the weight comes down to that share by the same parts and rests on
        // it exactly, never below it. Paces that each ask for the whole change nothing.
        var slowing = LocomotionAnimator(clips: try LocomotionClipSet([.walk]))
        settle(&slowing, at: LocomotionClip.walk.speed)
        XCTAssertEqual(slowing.weight, 1)
        _ = weights(&slowing, steps: 10, distance: 0, speed: LocomotionClip.walk.speed * 1.3)
        XCTAssertEqual(slowing.weight, 1)
        let easing = weights(&slowing, steps: 30, distance: 0, speed: LocomotionClip.walk.speed * 0.6)
        XCTAssertEqual(easing[0], 1 - part, accuracy: 1e-6)
        XCTAssertTrue(easing.allSatisfy { $0 >= 0.75 - 1e-6 })
        for weight in easing[7...] { XCTAssertEqual(weight, 0.75, accuracy: 1e-6) }
    }

    /// The pose it gives a body moved by something else is where its gait has got to, at the place and facing given.
    func testThePoseItGivesIsWhereItsGaitHasGot() {
        var animator = LocomotionAnimator(clips: .authored)
        for _ in 0..<10 { _ = animator.advance(distance: 3.3 * dt, speed: 3.3, turnRate: 1.5, reduceMotion: false) }
        XCTAssertGreaterThan(animator.weight, 0)
        XCTAssertLessThan(animator.weight, 1, "still setting off")
        XCTAssertGreaterThan(animator.phase, 0)
        XCTAssertGreaterThan(animator.lean, 0)
        let pose = animator.pose(at: SIMD3(1, 2, 3), facing: 0.4)
        XCTAssertEqual(pose.position, SIMD3(1, 2, 3))
        XCTAssertEqual(pose.facing, 0.4)
        XCTAssertEqual(pose.gaitPhase, animator.phase)
        XCTAssertEqual(pose.cycle, animator.cycle)
        XCTAssertEqual(pose.playbackRate, animator.playbackRate)
        XCTAssertEqual(pose.travelWeight, animator.weight)
        XCTAssertEqual(pose.lean, animator.lean)
    }

    func testGroundThatWasNotWalkedIsNotCountedInSteps() throws {
        XCTAssertEqual(LocomotionAnimator.longestAdvance, 64)
        var animator = try metreStride()
        _ = animator.advance(distance: 0.25, speed: 1.4, turnRate: 0.5, reduceMotion: false)
        // Sixty-four cycles are the most one update covers: 128 feet land.
        var longest = animator
        XCTAssertEqual(longest.advance(distance: 64, speed: 1.4, turnRate: 0.5, reduceMotion: false).count, 128)
        XCTAssertEqual(longest.phase, 0.25)

        // More than that is a body put somewhere else, however the numbers come about.
        let before = animator
        for (distance, speed) in [(Float(64.5), Float(1.4)), (1e9, 1.4), (.greatestFiniteMagnitude, 1.4), (10, 1e-6),
                                  (1, .leastNonzeroMagnitude)] {
            XCTAssertEqual(animator.advance(distance: distance, speed: speed, turnRate: 0.5, reduceMotion: false), [],
                           "\(distance) m at \(speed) m/s")
            XCTAssertEqual(animator, before, "\(distance) m at \(speed) m/s")
        }
    }
}
