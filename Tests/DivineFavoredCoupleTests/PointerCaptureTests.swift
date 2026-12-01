import AppKit
import XCTest
@testable import DivineFavoredCoupleApp

final class PointerCaptureTests: XCTestCase {
    private let refusal = PointerFailure(step: .detach, code: 1002)

    func testThePointerMayBeHeldOnlyWhileNothingStandsInTheWay() {
        XCTAssertTrue(HostFocus.playing.allowsCapture)
        XCTAssertFalse(HostFocus().allowsCapture, "nothing is known about the host yet")
        XCTAssertEqual(HostFocus.interruptions.count, 8)
        for interruption in HostFocus.interruptions {
            XCTAssertFalse(interruption.focus.allowsCapture, interruption.name)
        }
    }

    /// Every combination of the eight conditions: the player's attention needs the first six; what the devices report
    /// is input only with that attention and no change to or from full screen under way; and the pointer needs that
    /// with no system chord either. The window's own events, which their source vets one by one as they come, act
    /// whenever no change of screen is under way.
    func testTheWindowHasThePlayersAttentionUnlessItIsAwayOrCovered() {
        for bits in 0..<(1 << 8) {
            let condition = { (bit: Int) in bits & (1 << bit) != 0 }
            let focus = HostFocus(
                applicationActive: condition(0), windowKey: condition(1), windowMain: condition(2), windowVisible: condition(3),
                windowMiniaturised: condition(4), sheetAttached: condition(5), commandOrControlHeld: condition(6),
                fullScreenTransition: condition(7))
            let attended = condition(0) && condition(1) && condition(2) && condition(3) && !condition(4) && !condition(5)
            XCTAssertEqual(focus.attended, attended, "\(focus)")
            XCTAssertEqual(focus.acceptsInput, attended && !condition(7), "\(focus)")
            XCTAssertEqual(focus.windowEventsAct, !condition(7), "\(focus)")
            // The rule for the pointer as it stood before attention had a name of its own.
            let formerAllowsCapture = focus.applicationActive && focus.windowKey && focus.windowMain && focus.windowVisible
                && !focus.windowMiniaturised && !focus.sheetAttached && !focus.commandOrControlHeld && !focus.fullScreenTransition
            XCTAssertEqual(focus.allowsCapture, formerAllowsCapture, "\(focus)")
        }
        XCTAssertTrue(HostFocus.playing.attended)
        XCTAssertTrue(HostFocus.playing.acceptsInput)
        XCTAssertFalse(HostFocus().acceptsInput, "nothing is known about the host yet")
        // The interruptions that only free the pointer keep the player's attention; a system chord alone leaves the
        // devices' input the game's, a change of screen does not.
        XCTAssertEqual(HostFocus.interruptions.map(\.focus.attended), [false, false, false, false, false, false, true, true])
        XCTAssertEqual(HostFocus.interruptions.map(\.focus.acceptsInput), [false, false, false, false, false, false, true, false])
    }

    @MainActor
    func testTheSystemIsToldOnlyWhenTheAnswerChanges() {
        let system = RecordingPointerSystem()
        let pointer = PointerCapture(system: system)
        XCTAssertFalse(pointer.isCaptured)
        pointer.reconcile(wanted: false)
        XCTAssertEqual(system.calls, [])

        for _ in 0..<3 { pointer.reconcile(wanted: true) }
        XCTAssertTrue(pointer.isCaptured)
        XCTAssertEqual(system.calls, [.capture])
        XCTAssertNil(pointer.failure)

        for _ in 0..<3 { pointer.reconcile(wanted: false) }
        XCTAssertFalse(pointer.isCaptured)
        XCTAssertEqual(system.calls, [.capture, .release])

        pointer.reconcile(wanted: true)
        XCTAssertTrue(pointer.isCaptured)
        XCTAssertEqual(system.calls, [.capture, .release, .capture])
    }

    @MainActor
    func testARefusedCaptureLeavesThePointerFreeAndIsNotRepeatedEveryFrame() {
        let system = RecordingPointerSystem()
        system.captureRefusal = refusal
        let pointer = PointerCapture(system: system)
        for _ in 0..<5 { pointer.reconcile(wanted: true) }
        XCTAssertFalse(pointer.isCaptured)
        XCTAssertEqual(pointer.failure, refusal)
        XCTAssertEqual(system.calls, [.capture], "one refusal is the answer until the demand has gone away")
        XCTAssertFalse(pointer.admitsTravel())

        // Nothing was taken, so nothing is returned, and the refusal no longer explains anything.
        pointer.reconcile(wanted: false)
        XCTAssertEqual(system.calls, [.capture])
        XCTAssertNil(pointer.failure)

        pointer.reconcile(wanted: true)
        XCTAssertEqual(system.calls, [.capture, .capture])
        XCTAssertEqual(pointer.failure, refusal)

        pointer.reconcile(wanted: false)
        system.captureRefusal = nil
        pointer.reconcile(wanted: true)
        XCTAssertTrue(pointer.isCaptured)
        XCTAssertNil(pointer.failure)
        XCTAssertEqual(system.calls, [.capture, .capture, .capture])
    }

    @MainActor
    func testARefusedReleaseIsRepeatedUntilTheSystemLetsGo() {
        let system = RecordingPointerSystem()
        let pointer = PointerCapture(system: system)
        pointer.reconcile(wanted: true)
        let stuck = PointerFailure(step: .show, code: 1001)
        system.releaseRefusal = stuck

        pointer.reconcile(wanted: false)
        pointer.reconcile(wanted: false)
        XCTAssertTrue(pointer.isCaptured, "the system still holds the pointer")
        XCTAssertEqual(pointer.failure, stuck)
        XCTAssertEqual(system.calls, [.capture, .release, .release])

        // Wanting it back while it was never returned needs no call at all, and nothing is wrong any more.
        pointer.reconcile(wanted: true)
        XCTAssertEqual(system.calls, [.capture, .release, .release])
        XCTAssertTrue(pointer.isCaptured)
        XCTAssertNil(pointer.failure)

        pointer.reconcile(wanted: false)
        XCTAssertEqual(pointer.failure, stuck)
        system.releaseRefusal = nil
        pointer.reconcile(wanted: false)
        XCTAssertFalse(pointer.isCaptured)
        XCTAssertNil(pointer.failure)
        XCTAssertEqual(system.calls, [.capture, .release, .release, .release, .release])
    }

    @MainActor
    func testTheFirstMovementAfterEachCaptureIsNotTheHand() {
        let pointer = PointerCapture(system: RecordingPointerSystem())
        XCTAssertFalse(pointer.admitsTravel(), "a free pointer moves the cursor, not the camera")
        pointer.reconcile(wanted: true)
        XCTAssertFalse(pointer.admitsTravel())
        XCTAssertTrue(pointer.admitsTravel())
        XCTAssertTrue(pointer.admitsTravel())
        // Asking again without a change is not a new capture.
        pointer.reconcile(wanted: true)
        XCTAssertTrue(pointer.admitsTravel())

        pointer.reconcile(wanted: false)
        XCTAssertFalse(pointer.admitsTravel())
        pointer.reconcile(wanted: true)
        XCTAssertFalse(pointer.admitsTravel())
        XCTAssertTrue(pointer.admitsTravel())
    }

    /// A window that was never shown is none of the things capture needs; the modifiers and the
    /// transition come from the caller.
    @MainActor
    func testAWindowThatIsNotOnScreenReportsNoStanding() {
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 320, height: 200), styleMask: [.titled],
                              backing: .buffered, defer: true)
        let idle = HostFocus(window: window, application: .shared, modifiers: [], fullScreenTransition: false)
        XCTAssertFalse(idle.windowKey)
        XCTAssertFalse(idle.windowMain)
        XCTAssertFalse(idle.windowVisible)
        XCTAssertFalse(idle.windowMiniaturised)
        XCTAssertFalse(idle.sheetAttached)
        XCTAssertFalse(idle.commandOrControlHeld)
        XCTAssertFalse(idle.fullScreenTransition)
        XCTAssertFalse(idle.allowsCapture)

        func held(_ modifiers: NSEvent.ModifierFlags) -> Bool {
            HostFocus(window: window, application: .shared, modifiers: modifiers, fullScreenTransition: false)
                .commandOrControlHeld
        }
        XCTAssertTrue(held(.command))
        XCTAssertTrue(held(.control))
        XCTAssertTrue(held([.shift, .control]))
        XCTAssertFalse(held([.shift, .option, .capsLock, .function]))
        XCTAssertTrue(HostFocus(window: window, application: .shared, modifiers: [], fullScreenTransition: true)
            .fullScreenTransition)
    }

    /// Each fact is read from its own place: changing one of them changes that field and no other.
    @MainActor
    func testAWindowsStandingIsReadFactByFact() {
        let window = StandInWindow.offScreen()
        func standing() -> HostFocus {
            HostFocus(window: window, application: .shared, modifiers: [], fullScreenTransition: false)
        }
        // The test process is never the application in front.
        var expected = HostFocus()
        XCTAssertEqual(standing(), expected)

        window.hasKeyboard = true
        expected.windowKey = true
        XCTAssertEqual(standing(), expected)
        window.isFront = true
        expected.windowMain = true
        XCTAssertEqual(standing(), expected)
        window.inDock = true
        expected.windowMiniaturised = true
        XCTAssertEqual(standing(), expected)
        window.covering = StandInWindow.offScreen()
        expected.sheetAttached = true
        XCTAssertEqual(standing(), expected)

        // Shown is not enough, and neither is being unobscured: a window counts as visible when it is both.
        window.isShown = true
        XCTAssertEqual(standing(), expected)
        window.isShown = false
        window.occlusion = .visible
        XCTAssertEqual(standing(), expected)
        window.isShown = true
        expected.windowVisible = true
        XCTAssertEqual(standing(), expected)
        XCTAssertFalse(standing().allowsCapture)

        window.isShown = false
        window.covering = nil
    }

    func testAStepSaysWhetherThePointerWasBeingTakenOrReturned() {
        XCTAssertEqual(PointerFailure.Step.allCases.filter(\.returnsPointer), [.attach, .show])
        XCTAssertEqual(PointerFailure.Step.allCases.count, 6)
    }

    /// Without a window there is nowhere to hold the pointer, and the system is left alone.
    @MainActor
    func testTheWindowSystemRefusesWithoutAWindow() {
        let system = WindowPointerSystem()
        XCTAssertThrowsError(try system.capture()) { error in
            XCTAssertEqual(error as? PointerFailure, PointerFailure(step: .anchor, code: 0))
        }
        let pointer = PointerCapture(system: system)
        pointer.reconcile(wanted: true)
        XCTAssertFalse(pointer.isCaptured)
        XCTAssertEqual(pointer.failure, PointerFailure(step: .anchor, code: 0))
    }
}
