import Foundation
import XCTest
@testable import GameKernel

final class InteractionResolverTests: XCTestCase {
    private typealias Doc = ContentDocument

    private func item(_ document: [String: Any]) throws -> Interactable {
        try XCTUnwrap(Doc.content([document]).interactables.first)
    }

    private func score(_ item: Interactable, _ viewpoint: InteractionViewpoint, focused: Bool = false) throws -> Float? {
        try InteractionResolver.score(of: item, from: viewpoint, focused: focused)
    }

    private let origin = StoryTest.thirdPerson()

    // MARK: - Scores

    func testThirdPersonScoreWeighsReachViewFacingAndPriority() throws {
        // 0.45·(1−d/R) + 0.40·(1−θ/Θ) + 0.15·facing + 0.10·priority
        let ahead = try item(Doc.interactable("ahead", at: SIMD3(0, 0, -2), radius: 4, viewHalfAngleDegrees: 90, priority: 0.5))
        XCTAssertEqual(try XCTUnwrap(score(ahead, origin)), 0.825, accuracy: 1e-5)
        XCTAssertEqual(try XCTUnwrap(score(ahead, origin, focused: true)), 0.975, accuracy: 1e-5, "+0.15 while focused")

        let half = Float(2).squareRoot()
        let diagonal = try item(Doc.interactable("diagonal", at: SIMD3(half, 0, -half), radius: 4))
        XCTAssertEqual(try XCTUnwrap(score(diagonal, origin)), 0.225 + 0.2 + 0.15 * cos(Float.pi / 4), accuracy: 1e-5)

        // The camera still looks at it, but the character has turned its back.
        let turned = StoryTest.thirdPerson(facingYaw: .pi)
        XCTAssertEqual(try XCTUnwrap(score(ahead, turned)), 0.675, accuracy: 1e-5)

        // Height does not change the angle in third person, only the distance.
        let raised = try item(Doc.interactable("raised", at: SIMD3(0, 1.5, -2), radius: 4, viewHalfAngleDegrees: 10))
        XCTAssertEqual(try XCTUnwrap(score(raised, origin)), 0.45 * 0.375 + 0.4 + 0.15, accuracy: 1e-5)
    }

    func testDirectionsCountByWhereTheyPointNotByTheirLength() throws {
        let right = try item(Doc.interactable("right", at: SIMD3(2, 0, 0), radius: 4, viewHalfAngleDegrees: 30))
        let east = SIMD3<Float>(1, 0, 0)
        XCTAssertEqual(try XCTUnwrap(score(right, .thirdPerson(character: .zero, facing: east, look: east))), 0.775, accuracy: 1e-5)
        // Any length will do, and in third person so will any pitch: a camera above the character looks down at it.
        for look in [SIMD3<Float>(0.001, 0, 0), SIMD3(3e30, 0, 0), SIMD3(1e-30, 0, 0), SIMD3(1, -2, 0), SIMD3(2, 9, 0)] {
            let viewpoint = InteractionViewpoint.thirdPerson(character: .zero, facing: SIMD3(7, 0, 0), look: look)
            XCTAssertEqual(try XCTUnwrap(score(right, viewpoint)), 0.775, accuracy: 1e-5, "looking along \(look)")
        }
        XCTAssertNil(try score(right, .thirdPerson(character: .zero, facing: east, look: SIMD3(3e30, 0, -3e30))),
                     "a huge look 45° away")
        XCTAssertNil(try score(right, .thirdPerson(character: .zero, facing: east, look: -east)))
        XCTAssertNil(try score(right, .firstPerson(eye: .zero, look: -east)))
        XCTAssertEqual(try XCTUnwrap(score(right, .firstPerson(eye: .zero, look: SIMD3(5, 0, 0)))), 0.7 + 0.3 * 0.5, accuracy: 1e-5)
        // In first person the pitch is part of the angle, and the eyes may look straight down.
        XCTAssertNil(try score(right, .firstPerson(eye: .zero, look: SIMD3(1, -1, 0))), "45° below it")
        let below = try item(Doc.interactable("below", at: SIMD3(0, -1.5, 0), radius: 4, viewHalfAngleDegrees: 10))
        XCTAssertEqual(try XCTUnwrap(score(below, .firstPerson(eye: .zero, look: SIMD3(0, -3, 0)))), 0.7 + 0.3 * 0.625,
                       accuracy: 1e-5)
    }

    func testFirstPersonScoreIsMostlyWhereTheEyesPoint() throws {
        // 0.7·(1−θ/Θ) + 0.3·(1−d/D), with D the interactable's radius; priority and facing play no part.
        let ahead = try item(Doc.interactable("ahead", at: SIMD3(0, 0, -3), radius: 4, viewHalfAngleDegrees: 30, priority: 1))
        let eye = StoryTest.firstPerson()
        XCTAssertEqual(try XCTUnwrap(score(ahead, eye)), 0.775, accuracy: 1e-5)
        XCTAssertEqual(try XCTUnwrap(score(ahead, eye, focused: true)), 0.925, accuracy: 1e-5)

        let above = try item(Doc.interactable("above", at: SIMD3(0, 1, -1), radius: 4, viewHalfAngleDegrees: 90))
        let nearness: Float = 0.3 * (1 - Float(2).squareRoot() / 4)
        XCTAssertEqual(try XCTUnwrap(score(above, eye)), 0.35 + nearness, accuracy: 1e-5)
        // A positive pitch looks up, straight at it.
        let raised = StoryTest.firstPerson(pitch: .pi / 4)
        XCTAssertEqual(try XCTUnwrap(score(above, raised)), 0.7 + nearness, accuracy: 1e-5)
    }

    func testLimitsWidenOnlyForTheFocus() throws {
        let beyond = try item(Doc.interactable("beyond", at: SIMD3(0, 0, -4.5), radius: 4, priority: 0.5))
        XCTAssertNil(try score(beyond, origin), "beyond R")
        // Past R the reach term goes below zero: 0.45·(1 − 4.5/4).
        XCTAssertEqual(try XCTUnwrap(score(beyond, origin, focused: true)), -0.05625 + 0.4 + 0.15 + 0.05 + 0.15, accuracy: 1e-5)
        let farther = try item(Doc.interactable("farther", at: SIMD3(0, 0, -4.81), radius: 4))
        XCTAssertNil(try score(farther, origin, focused: true), "beyond 1.2·R")

        let narrow = try item(Doc.interactable("narrow", radius: 4, viewHalfAngleDegrees: 30))
        func looking(_ angle: Float) -> InteractionViewpoint {
            StoryTest.thirdPerson(lookYaw: StoryTest.radians(angle))
        }
        XCTAssertNil(try score(narrow, looking(35)), "beyond Θ")
        XCTAssertEqual(try XCTUnwrap(score(narrow, looking(35), focused: true)),
                       0.225 + 0.4 * (1 - 35.0 / 30) + 0.15 + 0.15, accuracy: 1e-4)
        XCTAssertNil(try score(narrow, looking(38), focused: true), "beyond 1.25·Θ")

        // The same limits in first person: 0.7·(1−θ/Θ) + 0.3·(1−d/R) + 0.15.
        let eye = StoryTest.firstPerson()
        let deep = try item(Doc.interactable("deep", at: SIMD3(0, 0, -4.5), radius: 4, viewHalfAngleDegrees: 30))
        XCTAssertNil(try score(deep, eye), "beyond R")
        XCTAssertEqual(try XCTUnwrap(score(deep, eye, focused: true)), 0.8125, accuracy: 1e-5)
        let deeper = try item(Doc.interactable("deeper", at: SIMD3(0, 0, -4.81), radius: 4, viewHalfAngleDegrees: 30))
        XCTAssertNil(try score(deeper, eye, focused: true), "beyond 1.2·R")
        let glance = StoryTest.firstPerson(yaw: StoryTest.radians(35))
        XCTAssertNil(try score(narrow, glance), "beyond Θ")
        XCTAssertEqual(try XCTUnwrap(score(narrow, glance, focused: true)), 0.7 * (1 - 35.0 / 30) + 0.15 + 0.15, accuracy: 1e-4)
        XCTAssertNil(try score(narrow, StoryTest.firstPerson(yaw: StoryTest.radians(38)), focused: true), "beyond 1.25·Θ")

        // A half-angle of 180° takes in what is straight behind.
        let behind = try item(Doc.interactable("behind", at: SIMD3(0, 0, 2), radius: 4, viewHalfAngleDegrees: 180))
        XCTAssertEqual(try XCTUnwrap(score(behind, origin)), 0.225, accuracy: 1e-5)
        XCTAssertEqual(try XCTUnwrap(score(behind, eye)), 0.15, accuracy: 1e-5)
    }

    // MARK: - Choosing a focus

    func testThirdAndFirstPersonDisagreeAboutAFarCentredAndANearSideInteractable() throws {
        let side = SIMD3<Float>(0.8 * sin(StoryTest.radians(40)), 0, -0.8 * cos(StoryTest.radians(40)))
        let items = [Doc.interactable("far", at: SIMD3(0, 0, -3.6)), Doc.interactable("near", at: side)]
        var third = try InteractionRig(items)
        try third.step()
        XCTAssertEqual(third.focusID, "near", "0.697 against 0.595")

        var first = try InteractionRig(items)
        first.viewpoint = StoryTest.firstPerson()
        try first.step()
        XCTAssertEqual(first.focusID, "far", "0.730 against 0.629")
    }

    func testPriorityFacingAndThenListOrderBreakTies() throws {
        var rig = try InteractionRig([
            Doc.interactable("low", priority: 0.2), Doc.interactable("high", priority: 0.6),
        ])
        try rig.step()
        XCTAssertEqual(rig.focusID, "high")

        let left = SIMD3<Float>(-2 * sin(StoryTest.radians(20)), 0, -2 * cos(StoryTest.radians(20)))
        let right = SIMD3<Float>(2 * sin(StoryTest.radians(20)), 0, -2 * cos(StoryTest.radians(20)))
        for (facing, expected) in [(Float(30), "right"), (-30, "left")] {
            var turned = try InteractionRig([Doc.interactable("left", at: left), Doc.interactable("right", at: right)])
            turned.stand(at: .zero, facingYaw: StoryTest.radians(facing), lookYaw: 0)
            try turned.step()
            XCTAssertEqual(turned.focusID, expected, "the body faces \(expected)")
        }

        var twins = try InteractionRig([Doc.interactable("first"), Doc.interactable("second")])
        try twins.step()
        XCTAssertEqual(twins.focusID, "first", "equal scores go to the earlier entry")
    }

    func testNothingOutOfReachOutOfViewOrInAnotherContextIsFocused() throws {
        var far = try InteractionRig([Doc.interactable("far", at: SIMD3(0, 0, -4.5), radius: 4)])
        try far.step()
        XCTAssertNil(far.focusID)

        var aside = try InteractionRig([Doc.interactable("aside", at: SIMD3(2, 0, -2), viewHalfAngleDegrees: 30)])
        try aside.step()
        XCTAssertNil(aside.focusID, "45° off a 30° view")

        var indoors = try InteractionRig([Doc.interactable("desk", context: "room")])
        try indoors.step()
        XCTAssertNil(indoors.focusID, "a room interactable on the road")
        indoors.context = .room
        try indoors.step()
        XCTAssertEqual(indoors.focusID, "desk")
        indoors.context = .dialogue
        try indoors.step()
        XCTAssertNil(indoors.focusID, "nothing is offered during a conversation")
    }

    func testFocusIsTakenAtOnceWhenNothingHoldsIt() throws {
        var rig = try InteractionRig([
            Doc.interactable("north", at: SIMD3(0, 0, -2), radius: 2.5), Doc.interactable("south", at: SIMD3(0, 0, 2), radius: 2.5),
        ])
        try rig.step()
        XCTAssertEqual(rig.focusID, "north", "the first step already has a focus")

        // Walking south takes "north" out of its widened reach, so "south" is chosen in the same step.
        rig.stand(at: SIMD3(0, 0, 1.2), facingYaw: .pi, lookYaw: .pi)
        try rig.step()
        XCTAssertEqual(rig.focusID, "south")
    }

    func testAFocusedInteractableHoldsOnToWidenedLimits() throws {
        var reach = try InteractionRig([Doc.interactable("well", at: SIMD3(0, 0, -5), radius: 2)])
        for (z, expected) in [(Float(-3.1), "well"), (-2.7, "well"), (-2.5, nil), (-2.7, nil), (-3.05, "well")] as [(Float, String?)] {
            reach.stand(at: SIMD3(0, 0, z))
            try reach.step()
            XCTAssertEqual(reach.focusID, expected, "standing \(z + 5) m from it")
        }

        var view = try InteractionRig([Doc.interactable("lantern", viewHalfAngleDegrees: 40)])
        for (angle, expected) in [(Float(30), "lantern"), (49, "lantern"), (52, nil), (45, nil), (38, "lantern")] as [(Float, String?)] {
            view.stand(at: .zero, lookYaw: StoryTest.radians(angle))
            try view.step()
            XCTAssertEqual(view.focusID, expected, "looking \(angle)° away")
        }
    }

    func testAChallengerTakesFocusOnlyAfterLeadingForPoint12Seconds() throws {
        let towardA = -atan(Float(0.5)), towardB = atan(Float(0.5))
        var rig = try InteractionRig([Doc.interactable("a", at: SIMD3(-1, 0, -2)), Doc.interactable("b", at: SIMD3(1, 0, -2))])
        rig.stand(at: .zero, lookYaw: towardA)
        try rig.step()
        XCTAssertEqual(rig.focusID, "a")

        // Looking at "b" puts it ahead of "a" even with the bonus: 0.733 against 0.646.
        rig.stand(at: .zero, lookYaw: towardB)
        _ = try rig.steps(10)
        XCTAssertEqual(rig.focusID, "a")
        // One step of "a" leading again starts the challenger's count over.
        rig.stand(at: .zero, lookYaw: towardA)
        try rig.step()
        rig.stand(at: .zero, lookYaw: towardB)
        _ = try rig.steps(14)
        XCTAssertEqual(rig.focusID, "a", "14 steps are 0.117 s")
        try rig.step()
        XCTAssertEqual(rig.focusID, "b", "the 15th step reaches 0.12 s")
    }

    func testTheFocusBonusKeepsACloseChallengerWaiting() throws {
        let items = [Doc.interactable("a", at: SIMD3(-1, 0, -2)), Doc.interactable("b", at: SIMD3(1, 0, -2), priority: 1)]
        var fresh = try InteractionRig(items)
        try fresh.step()
        XCTAssertEqual(fresh.focusID, "b", "unfocused, priority decides")

        var rig = try InteractionRig(items)
        rig.stand(at: .zero, lookYaw: -atan(Float(0.5)))
        try rig.step()
        XCTAssertEqual(rig.focusID, "a")
        // Straight ahead "b" leads by 0.10, which the focus bonus of 0.15 outweighs.
        rig.stand(at: .zero)
        _ = try rig.steps(600)
        XCTAssertEqual(rig.focusID, "a")
    }

    // MARK: - Confirming

    func testAPressConfirmsTheFocusOnceAndEveryPressAgain() throws {
        var rig = try InteractionRig([Doc.interactable("talk")])
        try rig.step()
        XCTAssertEqual(try rig.step(pressed: true)?.id.rawValue, "talk")
        XCTAssertEqual(try rig.steps(30, held: true), 0, "holding a press does not repeat it")
        XCTAssertEqual(try rig.step(pressed: true)?.id.rawValue, "talk")
        XCTAssertEqual(rig.focusID, "talk", "a repeatable interactable stays offered")
        XCTAssertTrue(rig.record.usedInteractions.isEmpty)
        XCTAssertEqual(rig.resolver.holdProgress, 0)
    }

    func testAPressGoesToThePromptOnScreenEvenIfFocusMovesOnThatStep() throws {
        let towardA = -atan(Float(0.5)), towardB = atan(Float(0.5))
        var rig = try InteractionRig([Doc.interactable("a", at: SIMD3(-1, 0, -2)), Doc.interactable("b", at: SIMD3(1, 0, -2))])
        rig.stand(at: .zero, lookYaw: towardA)
        try rig.step()
        rig.stand(at: .zero, lookYaw: towardB)
        _ = try rig.steps(14)
        XCTAssertEqual(rig.focusID, "a", "b has led for 0.117 s")
        // The press was made while the prompt said "a"; that b takes the focus on the same step changes nothing.
        XCTAssertEqual(try rig.step(pressed: true)?.id.rawValue, "a")
        XCTAssertEqual(rig.focusID, "b")
        XCTAssertNil(try rig.step(), "the press was used up by a")

        // The same when the prompt's interactable is left behind on the step of the press.
        var walking = try InteractionRig([
            Doc.interactable("north", at: SIMD3(0, 0, -2), radius: 2.5), Doc.interactable("south", at: SIMD3(0, 0, 2), radius: 2.5),
        ])
        try walking.step()
        XCTAssertEqual(walking.focusID, "north")
        walking.stand(at: SIMD3(0, 0, 1.2), facingYaw: .pi, lookYaw: .pi)
        XCTAssertEqual(try walking.step(pressed: true)?.id.rawValue, "north")
        XCTAssertEqual(walking.focusID, "south")
        XCTAssertNil(try walking.step())
    }

    func testAPromptThatCanNoLongerBeUsedTakesItsPressAndItsHoldWithIt() throws {
        let items = [Doc.interactable("letter", at: SIMD3(0, 0, -2), onceOnly: true), Doc.interactable("friend", at: SIMD3(0, 0, -2.5))]
        var rig = try InteractionRig(items)
        try rig.step()
        XCTAssertEqual(rig.focusID, "letter")
        // A save restored between two steps already has the letter used; the press was made at the letter's prompt.
        var restored = InteractionRecord()
        restored.recordUse(of: try XCTUnwrap(ContentID("letter")))
        rig.record = restored
        XCTAssertNil(try rig.step(pressed: true))
        XCTAssertEqual(rig.focusID, "friend")
        XCTAssertEqual(try rig.step(pressed: true)?.id.rawValue, "friend", "a new press for the new prompt")

        // A hold ends with its context, even with interact still down.
        var crank = try InteractionRig([Doc.interactable("crank", holdSeconds: 0.5)])
        try crank.step(pressed: true, held: true)
        _ = try crank.steps(30, held: true)
        crank.context = .dialogue
        XCTAssertEqual(try crank.steps(60, held: true), 0, "nothing is confirmed during a conversation")
        XCTAssertNil(crank.focusID)
        crank.context = .world
        XCTAssertEqual(try crank.steps(120, held: true), 0, "the hold does not come back")
        XCTAssertEqual(crank.focusID, "crank")
        XCTAssertEqual(crank.resolver.holdProgress, 0)
    }

    func testAHeldInteractionConfirmsWhenItsDurationIsReached() throws {
        var rig = try InteractionRig([Doc.interactable("gate", holdSeconds: 0.5)])
        XCTAssertNil(try rig.step(pressed: true, held: true))
        XCTAssertEqual(try rig.steps(28, held: true), 0)
        XCTAssertEqual(rig.resolver.holdProgress, 29.0 / 60, accuracy: 1e-9)
        XCTAssertEqual(try rig.steps(30, held: true), 0, "59 steps are 0.4917 s")
        XCTAssertEqual(try rig.step(held: true)?.id.rawValue, "gate", "the 60th step reaches 0.5 s")
        XCTAssertEqual(rig.resolver.holdProgress, 0)
        XCTAssertEqual(try rig.steps(200, held: true), 0, "another hold needs another press")
    }

    func testReleasingEarlyDrainsTheHoldTwoAndAHalfTimesAsFast() throws {
        var rig = try InteractionRig([Doc.interactable("bell", holdSeconds: 1)])
        try rig.step(pressed: true, held: true)
        _ = try rig.steps(59, held: true)
        XCTAssertEqual(rig.resolver.holdProgress, 0.5, accuracy: 1e-9)
        _ = try rig.steps(12)
        XCTAssertEqual(rig.resolver.holdProgress, 0.25, accuracy: 1e-9, "0.1 s released takes back 0.25 s")

        // Pressing again carries on from what is left: 0.75 s more.
        try rig.step(pressed: true, held: true)
        XCTAssertEqual(try rig.steps(88, held: true), 0)
        XCTAssertEqual(try rig.step(held: true)?.id.rawValue, "bell", "the 90th step")

        try rig.step(pressed: true, held: true)
        _ = try rig.steps(59, held: true)
        _ = try rig.steps(24)
        XCTAssertEqual(rig.resolver.holdProgress, 0, accuracy: 1e-9, "0.2 s released empties 0.5 s")
        _ = try rig.steps(10)
        XCTAssertEqual(rig.resolver.holdProgress, 0, "and it stops at empty")
    }

    func testAHoldMustBeginWithAPress() throws {
        var rig = try InteractionRig([Doc.interactable("chest", at: SIMD3(0, 0, -6), radius: 3, holdSeconds: 0.5)])
        try rig.step(pressed: true, held: true)
        _ = try rig.steps(30, held: true)
        rig.stand(at: SIMD3(0, 0, -4))
        XCTAssertEqual(try rig.steps(200, held: true), 0, "a button held since before the focus does nothing")
        XCTAssertEqual(rig.focusID, "chest")
        XCTAssertEqual(rig.resolver.holdProgress, 0)
        try rig.step()
        try rig.step(pressed: true, held: true)
        XCTAssertEqual(try rig.steps(59, held: true), 1)
    }

    func testChangingFocusClearsTheHold() throws {
        var rig = try InteractionRig([
            Doc.interactable("crate", at: SIMD3(0, 0, -2), radius: 2.5, holdSeconds: 1),
            Doc.interactable("door", at: SIMD3(0, 0, 2), radius: 2.5),
        ])
        try rig.step(pressed: true, held: true)
        _ = try rig.steps(59, held: true)
        XCTAssertEqual(rig.resolver.holdProgress, 0.5, accuracy: 1e-9)
        rig.stand(at: SIMD3(0, 0, 1.2), facingYaw: .pi, lookYaw: .pi)
        try rig.step(held: true)
        XCTAssertEqual(rig.focusID, "door")
        rig.stand(at: .zero)
        try rig.step(held: true)
        XCTAssertEqual(rig.focusID, "crate")
        XCTAssertEqual(rig.resolver.holdProgress, 0, "the crate starts over")
    }

    func testAPressUpToPoint15SecondsBeforeFocusStillCounts() throws {
        for (wait, counts) in [(18, true), (19, false)] {
            var rig = try InteractionRig([Doc.interactable("well", at: SIMD3(0, 0, -6), radius: 3)])
            try rig.step(pressed: true)
            _ = try rig.steps(wait - 1)
            rig.stand(at: SIMD3(0, 0, -4))
            let confirmed = try rig.step()
            XCTAssertEqual(rig.focusID, "well")
            XCTAssertEqual(confirmed?.id.rawValue, counts ? "well" : nil, "pressed \(wait) steps before the focus")
        }

        // A held button pressed shortly before the focus starts a hold at the focus.
        var rig = try InteractionRig([Doc.interactable("lever", at: SIMD3(0, 0, -6), radius: 3, holdSeconds: 0.5)])
        try rig.step(pressed: true, held: true)
        _ = try rig.steps(11, held: true)
        rig.stand(at: SIMD3(0, 0, -4))
        XCTAssertEqual(try rig.steps(59, held: true), 0)
        XCTAssertEqual(try rig.step(held: true)?.id.rawValue, "lever", "0.5 s from the focus, not from the press")
    }

    // MARK: - Once only

    func testAOnceOnlyInteractionIsGoneAfterUseAndAfterASaveRoundTrip() async throws {
        let items = [
            Doc.interactable("letter", at: SIMD3(0, 0, -2), onceOnly: true),
            Doc.interactable("friend", at: SIMD3(0, 0, -2.5)),
        ]
        var rig = try InteractionRig(items)
        try rig.step()
        XCTAssertEqual(rig.focusID, "letter")
        XCTAssertEqual(try rig.step(pressed: true)?.id.rawValue, "letter")
        XCTAssertEqual(rig.focusID, "friend", "the prompt moves on at once")
        XCTAssertEqual(rig.record.usedInteractions, [try XCTUnwrap(ContentID("letter"))])
        XCTAssertNil(try rig.step(), "the press was used up by the letter")
        XCTAssertEqual(rig.focusID, "friend")
        for _ in 0..<5 {
            XCTAssertEqual(try rig.step(pressed: true)?.id.rawValue, "friend")
            _ = try rig.steps(3)
        }
        XCTAssertEqual(rig.record.usedInteractions.count, 1, "a repeatable interactable is not recorded")

        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("interaction-\(UUID().uuidString)", isDirectory: true).appendingPathComponent("save.json")
        addTeardownBlock { try FileManager.default.removeItem(at: url.deletingLastPathComponent()) }
        var state = SaveState(saveId: "once-only", lastSaveTimestamp: 1)
        state.interactions = rig.record
        try await SaveManager().save(state: state, to: url)
        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded.interactions, rig.record)

        var restored = try InteractionRig(items, record: loaded.interactions)
        for _ in 0..<3 {
            try restored.step()
            XCTAssertEqual(restored.focusID, "friend")
        }
        var forgetful = try InteractionRig(items)
        try forgetful.step()
        XCTAssertEqual(forgetful.focusID, "letter", "only the record keeps it away")

        // A use in the record only keeps a once-only interactable away.
        var record = InteractionRecord()
        record.recordUse(of: try XCTUnwrap(ContentID("friend")))
        var unaffected = try InteractionRig([Doc.interactable("friend")], record: record)
        try unaffected.step()
        XCTAssertEqual(unaffected.focusID, "friend")
    }

    // MARK: - Bad input

    func testNonFiniteOrOversizedInputIsRejectedWithoutDisturbingAnything() throws {
        var rig = try InteractionRig([
            Doc.interactable("crank", holdSeconds: 1), Doc.interactable("sign", at: SIMD3(0, 0, -6), radius: 3),
        ])
        try rig.step(pressed: true, held: true)
        _ = try rig.steps(29, held: true)
        let before = rig.resolver
        let progress = rig.resolver.holdProgress
        XCTAssertEqual(progress, 0.25, accuracy: 1e-9)

        let nan = Float.nan, infinity = Float.infinity
        let ahead = SIMD3<Float>(0, 0, -1), up = SIMD3<Float>(0, 1, 0)
        let viewpoints: [(InteractionViewpoint, String)] = [
            (.thirdPerson(character: SIMD3(nan, 0, 0), facing: ahead, look: ahead), "character"),
            (.thirdPerson(character: SIMD3(0, infinity, 0), facing: ahead, look: ahead), "character"),
            (.thirdPerson(character: .zero, facing: SIMD3(nan, 0, -1), look: ahead), "facing"),
            // The height of a third-person direction plays no part, but it still has to be a number.
            (.thirdPerson(character: .zero, facing: SIMD3(0, nan, -1), look: ahead), "facing"),
            (.thirdPerson(character: .zero, facing: up, look: ahead), "facing"),
            (.thirdPerson(character: .zero, facing: .zero, look: ahead), "facing"),
            (.thirdPerson(character: .zero, facing: ahead, look: SIMD3(0, 0, -infinity)), "look"),
            (.thirdPerson(character: .zero, facing: ahead, look: -up), "look"),
            (.firstPerson(eye: SIMD3(0, 0, nan), look: ahead), "eye"),
            (.firstPerson(eye: .zero, look: .zero), "look"),
            (.firstPerson(eye: .zero, look: SIMD3(infinity, 0, 0)), "look"),
            (.firstPerson(eye: .zero, look: SIMD3(0, nan, -1)), "look"),
        ]
        let held = TickInput(down: [.interact])
        for (viewpoint, field) in viewpoints {
            XCTAssertThrowsError(try rig.resolver.step(dt: StoryTest.step, context: .world, viewpoint: viewpoint, input: held,
                                                       presses: &rig.presses, record: &rig.record)) { error in
                XCTAssertEqual(error as? InteractionStepError, .invalidViewpoint(field))
            }
        }
        for dt in [Double.nan, .infinity, 0, -StoryTest.step, 0.2, 0.1.nextUp] {
            XCTAssertThrowsError(try rig.resolver.step(dt: dt, context: .world, viewpoint: rig.viewpoint, input: held,
                                                       presses: &rig.presses, record: &rig.record)) { error in
                guard case .invalidStep(let rejected) = error as? InteractionStepError else {
                    return XCTFail("\(error)")
                }
                XCTAssertTrue(rejected == dt || (rejected.isNaN && dt.isNaN))
            }
        }
        XCTAssertEqual(rig.resolver.focus?.id.rawValue, before.focus?.id.rawValue)
        XCTAssertEqual(rig.resolver.holdProgress, progress, "rejected steps neither fill nor drain the hold")
        XCTAssertTrue(rig.record.usedInteractions.isEmpty)
        _ = try rig.steps(89, held: true)
        XCTAssertEqual(try rig.step(held: true)?.id.rawValue, "crank", "the hold carries on where it was")

        // A press that arrives with a rejected step is not used up by it.
        var waiting = try InteractionRig([Doc.interactable("sign")])
        try waiting.step()
        var frame = InputFrame(context: .world)
        frame.pressed = [.interact]
        waiting.presses.ingest(frame)
        let pressed = waiting.presses.nextTick()
        XCTAssertThrowsError(try waiting.resolver.step(dt: .nan, context: .world, viewpoint: waiting.viewpoint, input: pressed,
                                                       presses: &waiting.presses, record: &waiting.record))
        XCTAssertEqual(try waiting.step()?.id.rawValue, "sign")
    }

    func testTheSameStepsAlwaysChooseTheSameWay() throws {
        struct Walk: Equatable {
            var trace: [String] = []
            var confirmations: [String] = []
            var focusEvery100Steps: [String] = []
        }
        func run() throws -> Walk {
            var rig = try InteractionRig([
                Doc.interactable("a", at: SIMD3(-1, 0, -3)), Doc.interactable("b", at: SIMD3(1.2, 0, -3.5), holdSeconds: 0.3),
                Doc.interactable("c", at: SIMD3(0, 0, -9), radius: 2, onceOnly: true),
            ])
            var walk = Walk()
            for index in 0..<900 {
                let t = Float(index) / 120
                rig.stand(at: SIMD3(0.4 * sin(t * 3), 0, -t), facingYaw: 0.3 * sin(t * 2), lookYaw: 0.6 * sin(t * 1.3))
                let pressed = index % 37 == 0
                let confirmed = try rig.step(pressed: pressed, held: pressed || index % 37 < 30)
                walk.trace.append("\(rig.focusID ?? "-") \(rig.resolver.holdProgress) \(confirmed?.id.rawValue ?? "")")
                if let confirmed { walk.confirmations.append("\(index) \(confirmed.id)") }
                if index % 100 == 0 { walk.focusEvery100Steps.append(rig.focusID ?? "-") }
            }
            return walk
        }
        let first = try run()
        XCTAssertEqual(try run(), first)
        // Pinned, so that a choice resting on anything but the steps, such as the order of a Set, which changes
        // from one run of the program to the next, cannot pass unseen.
        // "b" is a 0.3 s hold under 0.25 s presses, so it confirms only on a press that carries on from what is left.
        XCTAssertEqual(first.confirmations, ["0 a", "37 a", "134 b", "208 b", "282 b", "356 b", "407 a", "444 a", "481 a", "851 c"])
        XCTAssertEqual(first.focusEvery100Steps, ["a", "b", "b", "b", "a", "-", "-", "-", "-"])
    }

    func testLettingGoEndsTheHoldUntilTheNextPress() throws {
        var rig = try InteractionRig([Doc.interactable("lever", holdSeconds: 0.5)])
        try rig.step(pressed: true, held: true)
        _ = try rig.steps(29, held: true)
        _ = try rig.steps(6)
        XCTAssertEqual(rig.resolver.holdProgress, 0.125 / 0.5, accuracy: 1e-9)
        XCTAssertEqual(try rig.steps(200, held: true), 0, "held again without a press")
        XCTAssertEqual(rig.resolver.holdProgress, 0)
    }

    func testANewChallengerStartsItsOwnCount() throws {
        var rig = try InteractionRig([
            Doc.interactable("a", at: SIMD3(-1, 0, -2)), Doc.interactable("b", at: SIMD3(0, 0, -2)),
            Doc.interactable("c", at: SIMD3(1, 0, -2)),
        ])
        rig.stand(at: .zero, lookYaw: -atan(Float(0.5)))
        try rig.step()
        XCTAssertEqual(rig.focusID, "a")
        // Straight ahead "b" leads "a" (0.775 against 0.765); turned to "c", "c" leads (0.733 against 0.657 and 0.647).
        rig.stand(at: .zero)
        _ = try rig.steps(10)
        rig.stand(at: .zero, lookYaw: atan(Float(0.5)))
        _ = try rig.steps(14)
        XCTAssertEqual(rig.focusID, "a", "c has led for 14 steps; the 10 that b led do not count for it")
        try rig.step()
        XCTAssertEqual(rig.focusID, "c")
    }

    func testAnInteractableAtTheViewpointCountsAsStraightAhead() throws {
        let lamp = try item(Doc.interactable("lamp", at: SIMD3(0, 1, 0), radius: 4, viewHalfAngleDegrees: 30))
        // Right above the character it is ahead, whichever way the body and the camera turn.
        XCTAssertEqual(try XCTUnwrap(score(lamp, StoryTest.thirdPerson(facingYaw: .pi, lookYaw: .pi / 2))), 0.8875, accuracy: 1e-5)
        XCTAssertEqual(try XCTUnwrap(score(lamp, StoryTest.firstPerson(at: SIMD3(0, 1, 0), yaw: 2))), 1, accuracy: 1e-6)
    }

    func testTheLongestStepIsATenthOfASecond() throws {
        var rig = try InteractionRig([Doc.interactable("crank", holdSeconds: 0.5)])
        rig.presses.ingest(InputFrame(context: .world))
        let input = TickInput(down: [.interact])
        XCTAssertNil(try rig.resolver.step(dt: 0.1, context: .world, viewpoint: rig.viewpoint, input: input,
                                           presses: &rig.presses, record: &rig.record))
        XCTAssertEqual(rig.focusID, "crank")
    }

    func testTheRulesKeepTheirTimesAtAFinerStep() throws {
        let towardA = -atan(Float(0.5)), towardB = atan(Float(0.5))
        let pair = [Doc.interactable("a", at: SIMD3(-1, 0, -2)), Doc.interactable("b", at: SIMD3(1, 0, -2))]
        var rig = try InteractionRig(pair, ticksPerSecond: 1_000)
        rig.stand(at: .zero, lookYaw: towardA)
        try rig.step()
        rig.stand(at: .zero, lookYaw: towardB)
        _ = try rig.steps(119)
        XCTAssertEqual(rig.focusID, "a", "0.119 s")
        try rig.step()
        XCTAssertEqual(rig.focusID, "b", "0.120 s")

        var lever = try InteractionRig([Doc.interactable("lever", holdSeconds: 0.5)], ticksPerSecond: 1_000)
        try lever.step(pressed: true, held: true)
        XCTAssertEqual(try lever.steps(498, held: true), 0)
        XCTAssertEqual(try lever.step(held: true)?.id.rawValue, "lever", "the 500th step")

        for (wait, counts) in [(150, true), (151, false)] {
            var well = try InteractionRig([Doc.interactable("well", at: SIMD3(0, 0, -6), radius: 3)], ticksPerSecond: 1_000)
            try well.step(pressed: true)
            _ = try well.steps(wait - 1)
            well.stand(at: SIMD3(0, 0, -4))
            XCTAssertEqual(try well.step()?.id.rawValue, counts ? "well" : nil, "pressed \(wait) ms before the focus")
        }
    }
}
