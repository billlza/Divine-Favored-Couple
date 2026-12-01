import Foundation
import GameController
import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

/// Synthetic controllers are read once per frame and turned into the frames the game sees.
final class GamepadSourceTests: XCTestCase {
    private let frame: Float = 1 / 60
    private let yawRate: Float = 150 * .pi / 180

    @MainActor
    private func rig(in context: InputContext = .world) -> (hub: InputHub, pads: SyntheticGamepads, source: GamepadSource) {
        let hub = makeHub(in: context)
        let pads = SyntheticGamepads()
        return (hub, pads, GamepadSource(hub: hub, system: pads))
    }

    /// One frame as the play session runs it: the controller is read, then the frame is resolved.
    @MainActor
    private func step(_ rig: (hub: InputHub, pads: SyntheticGamepads, source: GamepadSource)) -> InputFrame {
        rig.source.poll()
        return rig.hub.advance(by: frame)
    }

    // MARK: - Buttons

    @MainActor
    func testEachButtonIsReportedOnceGoingDownAndOnceComingUp() {
        let rig = rig()
        let pad = NSObject()
        rig.pads.hold(pad)
        var input = step(rig)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(rig.hub.activeDevice, .keyboardMouse, "a controller at rest is nobody's input")

        rig.pads.hold(pad, [.south: 1])
        input = step(rig)
        XCTAssertEqual(input.pressed, [.interact])
        XCTAssertEqual(input.down, [.interact])
        XCTAssertEqual(input.device, .gamepad)
        for _ in 0..<3 {
            input = step(rig)
            XCTAssertEqual(input.pressed, [], "read again, still the same press")
            XCTAssertEqual(input.down, [.interact])
        }

        rig.pads.hold(pad, [.south: 1, .east: 1])
        input = step(rig)
        XCTAssertEqual(input.pressed, [.sprint])
        XCTAssertEqual(input.down, [.interact, .sprint])
        rig.pads.hold(pad, [.east: 1])
        input = step(rig)
        XCTAssertEqual(input.released, [.interact])
        XCTAssertEqual(input.down, [.sprint])
        rig.pads.hold(pad)
        input = step(rig)
        XCTAssertEqual(input.released, [.sprint])
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(step(rig).released, [])
    }

    @MainActor
    func testEveryPositionReachesItsOwnAction() {
        let positions: [(GamepadButton, InputContext, InputAction)] = [
            (.south, .arena, .arenaJump), (.east, .arena, .arenaDodge), (.west, .arena, .arenaAttack),
            (.north, .arena, .arenaUltimate), (.leftShoulder, .arena, .arenaSkill1), (.rightShoulder, .arena, .arenaSkill2),
            (.leftTrigger, .arena, .arenaSkill3), (.rightTrigger, .arena, .arenaSkill4), (.view, .arena, .arenaReset),
            (.menu, .arena, .pause), (.leftStickPress, .world, .sprint), (.rightStickPress, .world, .cameraRecentre),
            (.dpadUp, .world, .zoomIn), (.dpadDown, .world, .zoomOut), (.dpadLeft, .menu, .menuLeft),
            (.dpadRight, .menu, .menuRight),
        ]
        XCTAssertEqual(Set(positions.map(\.0)), Set(GamepadButton.allCases))
        for (button, context, action) in positions {
            let rig = rig(in: context)
            let pad = NSObject()
            rig.pads.hold(pad, [button: 1])
            XCTAssertEqual(step(rig).pressed, [action], "\(button)")
            rig.pads.hold(pad)
            XCTAssertEqual(step(rig).released, [action], "\(button)")
        }
    }

    /// GameController calls a trigger pressed as soon as it leaves zero; the game wants a deliberate pull.
    @MainActor
    func testTriggersPressAtHalfTravelAndLetGoBelowThirtyFivePercent() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        func pull(_ travel: Float) -> InputFrame {
            rig.pads.hold(pad, [.leftTrigger: travel])
            return step(rig)
        }
        XCTAssertEqual(pull(0.2).pressed, [], "a finger resting on it")
        XCTAssertEqual(pull(0.49).pressed, [])
        var input = pull(0.5)
        XCTAssertEqual(input.pressed, [.arenaSkill3])
        XCTAssertEqual(input.down, [.arenaSkill3])

        // Jitter around the press point and easing off to the release point keep it held, with no new press.
        for travel: Float in [0.48, 0.52, 0.47, 0.36, 0.35] {
            input = pull(travel)
            XCTAssertEqual(input.pressed, [], "\(travel)")
            XCTAssertEqual(input.released, [], "\(travel)")
            XCTAssertEqual(input.down, [.arenaSkill3], "\(travel)")
        }
        input = pull(0.34)
        XCTAssertEqual(input.released, [.arenaSkill3])
        XCTAssertEqual(input.down, [])

        // Below the press point it stays up, however it jitters; a second pull is a second press.
        for travel: Float in [0.36, 0.49, 0.4] {
            XCTAssertEqual(pull(travel).pressed, [], "\(travel)")
        }
        XCTAssertEqual(pull(0.5).pressed, [.arenaSkill3])

        // Each trigger keeps its own state.
        rig.pads.hold(pad, [.leftTrigger: 0.4, .rightTrigger: 0.8])
        input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaSkill4])
        XCTAssertEqual(input.down, [.arenaSkill3, .arenaSkill4])
    }

    /// Two buttons of one action: one let go and the other pressed within one reading never lets the action go.
    @MainActor
    func testAButtonTakingAnActionOverFromAnotherKeepsItDown() {
        let rig = rig()
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).pressed, [.sprint])
        rig.pads.hold(pad, [.leftStickPress: 1])
        let input = step(rig)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.released, [])
        XCTAssertEqual(input.down, [.sprint])
        rig.pads.hold(pad)
        XCTAssertEqual(step(rig).released, [.sprint])
    }

    // MARK: - Sticks

    @MainActor
    func testSticksAreReadEveryFrameThroughTheirDeadZones() {
        let rig = rig()
        let pad = NSObject()
        rig.pads.hold(pad, left: SIMD2(0.1, 0.1), right: SIMD2(0.08, -0.08))
        var input = step(rig)
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(input.lookRate, .zero)
        XCTAssertEqual(input.device, .keyboardMouse, "drift is not the player")

        // Halfway between each inner dead zone and its rim.
        rig.pads.hold(pad, left: SIMD2(0, 0.56), right: SIMD2(0.535, 0))
        input = step(rig)
        XCTAssertEqual(input.move.x, 0, accuracy: 1e-5)
        XCTAssertEqual(input.move.y, 0.5, accuracy: 1e-5)
        XCTAssertTrue(input.moveIsAnalog)
        XCTAssertEqual(input.lookRate.x, yawRate * powf(0.5, 1.7), accuracy: 1e-5)
        XCTAssertEqual(input.device, .gamepad)

        // A stick is a level: the same reading counts again in the next frame.
        input = step(rig)
        XCTAssertEqual(input.move.y, 0.5, accuracy: 1e-5)
        XCTAssertEqual(input.lookRate.x, yawRate * powf(0.5, 1.7), accuracy: 1e-5)

        rig.pads.hold(pad)
        input = step(rig)
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(input.lookRate, .zero)
        XCTAssertEqual(input.device, .gamepad, "a stick let go of leaves the device as it was")
    }

    // MARK: - Controllers coming and going

    @MainActor
    func testDisconnectingTheControllerInUseLetsGoOfEverythingInTheSameFrame() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1, .rightTrigger: 0.9, .west: 1], left: SIMD2(-1, 0), right: SIMD2(1, 0))
        var input = step(rig)
        XCTAssertEqual(input.down, [.arenaDodge, .arenaSkill4, .arenaAttack])
        XCTAssertNotEqual(input.move, .zero)
        XCTAssertNotEqual(input.lookRate, .zero)

        rig.pads.disconnect(pad)
        XCTAssertNil(rig.hub.controllerLoss, "dealt with by the next reading, inside a frame")
        input = step(rig)
        XCTAssertEqual(input.released, [.arenaDodge, .arenaSkill4, .arenaAttack])
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(input.lookRate, .zero)
        XCTAssertEqual(input.lookRadians, .zero)
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(input.device, .keyboardMouse)

        rig.hub.acknowledgeControllerLoss()
        input = step(rig)
        XCTAssertEqual(input.released, [])
        XCTAssertEqual(input.down, [])
        XCTAssertNil(rig.hub.controllerLoss, "reported once")
    }

    @MainActor
    func testOnlyTheControllerThePlayerWasUsingIsALoss() {
        let rig = rig()
        let pad = NSObject(), other = NSObject()
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).down, [.sprint])
        rig.pads.disconnect(other)
        var input = step(rig)
        XCTAssertEqual(input.down, [.sprint], "another controller going away changes nothing")
        XCTAssertNil(rig.hub.controllerLoss)

        // The player has moved on to the keyboard: the controller going away is let go of, not a loss.
        rig.hub.keyDown(Key.w)
        rig.pads.disconnect(pad)
        input = step(rig)
        XCTAssertEqual(input.released, [.sprint])
        XCTAssertEqual(input.down, [.moveForward])
        XCTAssertNil(rig.hub.controllerLoss)
    }

    /// A controller taken up after a loss is the player's for as long as they use it, and a loss of its own.
    @MainActor
    func testAControllerTakenUpAfterALossIsThePlayers() {
        let rig = rig(in: .arena)
        let lost = NSObject(), next = NSObject()
        rig.pads.hold(lost, [.east: 1])
        XCTAssertEqual(step(rig).down, [.arenaDodge])
        rig.pads.disconnect(lost)
        _ = step(rig)
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
        rig.hub.acknowledgeControllerLoss()

        rig.pads.hold(next, [.south: 1])
        var input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaJump])
        for _ in 0..<3 {
            input = step(rig)
            XCTAssertEqual(input.pressed, [])
            XCTAssertEqual(input.released, [])
            XCTAssertEqual(input.down, [.arenaJump])
            XCTAssertNil(rig.hub.controllerLoss)
        }
        rig.pads.disconnect(next)
        input = step(rig)
        XCTAssertEqual(input.released, [.arenaJump])
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
    }

    /// The framework may hand back the very same controller when it reconnects.
    @MainActor
    func testAControllerThatComesBackAfterALossIsReadAgain() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).down, [.arenaDodge])
        rig.pads.disconnect(pad)
        _ = step(rig)
        rig.hub.acknowledgeControllerLoss()
        _ = step(rig)

        rig.pads.hold(pad, [.south: 1])
        var input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaJump])
        XCTAssertEqual(input.device, .gamepad)
        input = step(rig)
        XCTAssertEqual(input.down, [.arenaJump])
        XCTAssertNil(rig.hub.controllerLoss)
    }

    /// No reading may fall between a controller going and coming back as itself, as while the window is hidden and no
    /// frame runs. It went while in use, and its arrival makes it a controller taken up again: what it holds counts
    /// from its first reading back, though the departure was still being announced when it came.
    @MainActor
    func testAControllerThatComesBackAsItselfBeforeTheNextReadingIsReadAgain() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).down, [.arenaDodge])

        rig.pads.disconnect(pad)
        rig.pads.reconnect(pad, [.south: 1])
        var input = step(rig)
        XCTAssertEqual(input.released, [.arenaDodge])
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss(), "it went while it was in use")
        XCTAssertEqual(input.pressed, [.arenaJump], "what it holds back counts from its first reading")
        XCTAssertEqual(input.device, .gamepad)
        input = step(rig)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [.arenaJump])
        rig.hub.acknowledgeControllerLoss()

        // Announced back when it never went, or another controller arriving, changes nothing: the controller in use
        // is still let go of when it goes.
        rig.pads.reconnect(pad, [.south: 1])
        rig.pads.announceArrival(of: NSObject())
        input = step(rig)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.released, [])
        XCTAssertEqual(input.down, [.arenaJump])
        rig.pads.announceArrival(of: pad)
        rig.pads.detach(pad)
        input = step(rig)
        XCTAssertEqual(input.released, [.arenaJump])
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
    }

    /// Announced gone and still offered, a controller counts for nothing until it is announced back. Another
    /// controller's arrival is not its own.
    @MainActor
    func testAControllerAnnouncedGoneCountsAgainOnceItIsAnnouncedBack() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).down, [.arenaDodge])
        rig.pads.announceDeparture(of: pad)
        XCTAssertEqual(step(rig).released, [.arenaDodge])
        rig.hub.acknowledgeControllerLoss()
        rig.pads.announceArrival(of: NSObject())
        XCTAssertEqual(step(rig).down, [], "its last reading still counts for nothing")

        rig.pads.reconnect(pad, [.east: 1])
        let input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaDodge])
        XCTAssertEqual(input.device, .gamepad)
        XCTAssertNil(rig.hub.controllerLoss, "it was answered already")
    }

    /// The framework may let a controller go before it announces it: once it is detached, it has gone.
    @MainActor
    func testAControllerDetachedBeforeItsDepartureIsAnnouncedIsALossAtOnce() {
        let rig = rig(in: .arena)
        let pad = NSObject(), other = NSObject()
        rig.pads.hold(pad, [.east: 1], left: SIMD2(1, 0))
        XCTAssertEqual(step(rig).down, [.arenaDodge])

        rig.pads.detach(pad)
        var input = step(rig)
        XCTAssertEqual(input.released, [.arenaDodge])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(input.device, .keyboardMouse)
        rig.hub.acknowledgeControllerLoss()

        // The announcement that follows is the same loss, also once another controller is in use.
        rig.pads.hold(other, [.south: 1])
        XCTAssertEqual(step(rig).pressed, [.arenaJump])
        rig.pads.announceDeparture(of: pad)
        input = step(rig)
        XCTAssertNil(rig.hub.controllerLoss)
        XCTAssertEqual(input.down, [.arenaJump])
    }

    /// The framework may name an idle controller current before it announces the one in use gone.
    @MainActor
    func testAnIdleControllerNamedCurrentAsTheOneInUseGoesIsNoCoverForTheLoss() {
        let rig = rig(in: .arena)
        let used = NSObject(), idle = NSObject()
        rig.pads.hold(used, [.east: 1])
        XCTAssertEqual(step(rig).down, [.arenaDodge])

        rig.pads.detach(used)
        rig.pads.hold(idle)
        let input = step(rig)
        XCTAssertEqual(input.released, [.arenaDodge])
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(input.device, .keyboardMouse)
    }

    /// A controller that goes while the player is away was still the one in use: the play session answers it when they
    /// are back.
    @MainActor
    func testAControllerLostWhileThePlayerIsAwayIsALossToAnswer() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).down, [.arenaDodge])

        rig.hub.synchronise(with: HostFocus.interruptions[0].focus)
        rig.pads.disconnect(pad)
        var input = step(rig)
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.released, [], "everything was let go of when the player left")
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
        rig.hub.synchronise(with: .playing)
        input = step(rig)
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss(), "it stands until the play session answers it")
    }

    /// The framework may stop offering a controller that is still attached, and announce it gone later.
    @MainActor
    func testAControllerThatStopsBeingOfferedFirstIsStillALossWhenAnnounced() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1], left: SIMD2(1, 0))
        XCTAssertEqual(step(rig).down, [.arenaDodge])

        rig.pads.reading = nil
        var input = step(rig)
        XCTAssertEqual(input.released, [.arenaDodge], "let go of as soon as it cannot be read")
        XCTAssertEqual(input.move, .zero)
        XCTAssertNil(rig.hub.controllerLoss, "not known to be gone yet")
        XCTAssertEqual(rig.hub.activeDevice, .gamepad)

        rig.pads.announceDeparture(of: pad)
        input = step(rig)
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(input.device, .keyboardMouse)
        XCTAssertEqual(input.released, [])
    }

    /// The framework may announce a controller gone while it still offers it for a moment.
    @MainActor
    func testAControllerAnnouncedGoneCountsForNothingThatItStillReads() {
        let rig = rig(in: .arena)
        let pad = NSObject(), other = NSObject()
        rig.pads.hold(pad, [.east: 1], left: SIMD2(1, 0))
        XCTAssertEqual(step(rig).down, [.arenaDodge])

        rig.pads.announceDeparture(of: pad)
        var input = step(rig)
        XCTAssertEqual(input.released, [.arenaDodge])
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(rig.hub.controllerLoss, ControllerLoss())
        for _ in 0..<2 {
            input = step(rig)
            XCTAssertEqual(input.pressed, [], "its last reading is not pressed again")
            XCTAssertEqual(input.down, [])
            XCTAssertEqual(input.move, .zero)
            XCTAssertEqual(input.device, .keyboardMouse)
        }

        // Another controller counts from its first reading.
        rig.pads.hold(other, [.south: 1])
        input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaJump])
        XCTAssertEqual(input.device, .gamepad)
    }

    @MainActor
    func testTakingUpAnotherControllerLetsGoOfTheFirst() {
        let rig = rig()
        let first = NSObject(), second = NSObject()
        rig.pads.hold(first, [.south: 1, .east: 1])
        XCTAssertEqual(step(rig).pressed, [.interact, .sprint])

        rig.pads.hold(second, [.east: 1, .rightStickPress: 1])
        var input = step(rig)
        XCTAssertEqual(input.released, [.interact, .sprint], "nothing of the first is held any more")
        XCTAssertEqual(input.pressed, [.sprint, .cameraRecentre], "what the second holds counts from its first reading")
        XCTAssertEqual(input.down, [.sprint, .cameraRecentre])
        XCTAssertNil(rig.hub.controllerLoss, "putting one controller down for another is no loss")

        rig.pads.disconnect(first)
        input = step(rig)
        XCTAssertEqual(input.down, [.sprint, .cameraRecentre])
        XCTAssertNil(rig.hub.controllerLoss)

        // No controller in use at all: whatever was held is let go of.
        rig.pads.reading = nil
        input = step(rig)
        XCTAssertEqual(input.released, [.sprint, .cameraRecentre])
        XCTAssertEqual(input.down, [])
        XCTAssertNil(rig.hub.controllerLoss)
    }

    // MARK: - The window and the context

    @MainActor
    func testTheControllerIsNotTheGamesWhileTheWindowLacksThePlayer() {
        let rig = rig()
        let pad = NSObject()
        rig.pads.hold(pad, [.south: 1], left: SIMD2(0, 1))
        XCTAssertEqual(step(rig).down, [.interact])

        rig.hub.synchronise(with: HostFocus.interruptions[1].focus)
        rig.pads.hold(pad, [.south: 1, .east: 1], left: SIMD2(0, 1))
        var input = step(rig)
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.move, .zero)

        rig.hub.synchronise(with: .playing)
        input = step(rig)
        XCTAssertEqual(input.down, [], "held through the interruption, buttons have to be pressed again")
        XCTAssertEqual(input.move, .zero, "and the stick has to come back to rest first")
        rig.pads.hold(pad, left: SIMD2(0, 0.1))
        XCTAssertEqual(step(rig).released, [])
        rig.pads.hold(pad, [.east: 1], left: SIMD2(0, 1))
        input = step(rig)
        XCTAssertEqual(input.pressed, [.sprint])
        XCTAssertEqual(input.move.y, 1, accuracy: 1e-5)
    }

    /// Once the hub has let go of everything, what the controller holds at its next reading is nobody's until let go of
    /// and pressed again, however long it went unread in between, as while the window was hidden and no frame ran.
    @MainActor
    func testAfterEverythingIsLetGoOfWhatTheControllerHoldsCountsOnlyOncePressedAgain() {
        let rig = rig(in: .arena)
        let pad = NSObject()
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).pressed, [.arenaDodge])
        rig.hub.releaseAll()
        rig.pads.hold(pad, [.east: 1, .south: 1])
        var input = step(rig)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [])
        rig.pads.hold(pad, [.east: 1, .south: 1, .west: 1])
        input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaAttack], "pressed after that reading, it counts")
        XCTAssertEqual(input.down, [.arenaAttack])
        rig.pads.hold(pad, [.west: 1])
        XCTAssertEqual(step(rig).down, [.arenaAttack])
        rig.pads.hold(pad, [.west: 1, .south: 1])
        input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaJump], "let go of and pressed again, it counts")
    }

    /// A button held down is not used again every frame, so the mouse can take the player back meanwhile.
    @MainActor
    func testHoldingAButtonIsNotUsingTheControllerAgainEachFrame() {
        let rig = rig()
        let pad = NSObject()
        XCTAssertTrue(rig.hub.pointerMoved(by: SIMD2(300, 0)), "the jump of taking the pointer")
        rig.pads.hold(pad, [.east: 1])
        XCTAssertEqual(step(rig).device, .gamepad)
        for _ in 0..<2 {
            rig.hub.pointerMoved(by: SIMD2(13, 0))
            _ = step(rig)
        }
        XCTAssertEqual(rig.hub.activeDevice, .keyboardMouse, "26 points over two frames while East stays down")
    }

    @MainActor
    func testAPressMadeInAMenuIsTheMenus() {
        let rig = rig(in: .menu)
        let pad = NSObject()
        rig.pads.hold(pad, [.south: 1])
        XCTAssertEqual(step(rig).pressed, [.menuConfirm])
        rig.pads.hold(pad, [.south: 1, .east: 1])
        XCTAssertEqual(step(rig).pressed, [.menuCancel])

        rig.hub.setContext(.world)
        var input = step(rig)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [], "held over from the menu, nothing interacts or sprints on the road")
        rig.pads.hold(pad)
        XCTAssertEqual(step(rig).released, [])
        rig.pads.hold(pad, [.south: 1])
        input = step(rig)
        XCTAssertEqual(input.pressed, [.interact])
    }

    // MARK: - The GameController framework

    /// The extended profile places A south, B east, X west and Y north; every element lands on its position.
    @MainActor
    func testTheExtendedProfileIsReadByPosition() throws {
        let buttons: [(GamepadButton, (GCExtendedGamepad) -> GCControllerButtonInput?)] = [
            (.south, { $0.buttonA }), (.east, { $0.buttonB }), (.west, { $0.buttonX }), (.north, { $0.buttonY }),
            (.leftShoulder, { $0.leftShoulder }), (.rightShoulder, { $0.rightShoulder }),
            (.leftTrigger, { $0.leftTrigger }), (.rightTrigger, { $0.rightTrigger }),
            (.leftStickPress, { $0.leftThumbstickButton }), (.rightStickPress, { $0.rightThumbstickButton }),
            (.menu, { $0.buttonMenu }), (.view, { $0.buttonOptions }),
        ]
        let directions: [(GamepadButton, SIMD2<Float>)] = [
            (.dpadUp, SIMD2(0, 1)), (.dpadDown, SIMD2(0, -1)), (.dpadLeft, SIMD2(-1, 0)), (.dpadRight, SIMD2(1, 0)),
        ]
        XCTAssertEqual(Set(buttons.map(\.0) + directions.map(\.0)), Set(GamepadButton.allCases))

        func assertOnly(_ button: GamepadButton, in state: GamepadState, line: UInt = #line) {
            for other in GamepadButton.allCases {
                XCTAssertEqual(state.travel(of: other), other == button ? 1 : 0, "\(button) read as \(other)", line: line)
            }
        }
        for (button, element) in buttons {
            let pad = try XCTUnwrap(GCController.withExtendedGamepad().extendedGamepad)
            try XCTUnwrap(element(pad), "\(button)").setValue(1)
            assertOnly(button, in: GamepadState(pad))
        }
        for (button, direction) in directions {
            let pad = try XCTUnwrap(GCController.withExtendedGamepad().extendedGamepad)
            pad.dpad.setValueForXAxis(direction.x, yAxis: direction.y)
            assertOnly(button, in: GamepadState(pad))
        }
    }

    @MainActor
    func testTriggersAndSticksAreReadAsTheyAreAndHomeIsLeftToTheSystem() throws {
        let pad = try XCTUnwrap(GCController.withExtendedGamepad().extendedGamepad)
        pad.leftTrigger.setValue(0.01)
        pad.rightTrigger.setValue(0.62)
        pad.leftThumbstick.setValueForXAxis(0.5, yAxis: -0.25)
        pad.rightThumbstick.setValueForXAxis(-0.75, yAxis: 0.125)
        try XCTUnwrap(pad.buttonHome).setValue(1)
        let state = GamepadState(pad)
        XCTAssertEqual(state.travel(of: .leftTrigger), 0.01, accuracy: 1e-6)
        XCTAssertEqual(state.travel(of: .rightTrigger), 0.62, accuracy: 1e-6)
        XCTAssertEqual(state.leftStick, SIMD2(0.5, -0.25))
        XCTAssertEqual(state.rightStick, SIMD2(-0.75, 0.125))
        for button in GamepadButton.allCases where button != .leftTrigger && button != .rightTrigger {
            XCTAssertEqual(state.travel(of: button), 0, "\(button): the Home button is the system's")
        }

        // Read once per frame by the source, the barely touched trigger is no press.
        let rig = rig(in: .arena)
        let controller = NSObject()
        rig.pads.reading = GamepadReading(controller: ObjectIdentifier(controller), state: state)
        let input = step(rig)
        XCTAssertEqual(input.pressed, [.arenaSkill4])
        XCTAssertEqual(input.down, [.arenaSkill4])
    }

    /// A disconnection is announced by the framework's notification, with the controller that went away.
    @MainActor
    func testTheSystemAnnouncesEachControllerThatDisconnects() {
        let pads = GameControllerPads()
        var heard: [ObjectIdentifier] = []
        pads.watchDisconnections { heard.append($0) }
        let controller = GCController.withExtendedGamepad()
        NotificationCenter.default.post(name: .GCControllerDidDisconnect, object: controller)
        XCTAssertEqual(heard, [ObjectIdentifier(controller)])
        NotificationCenter.default.post(name: .GCControllerDidConnect, object: controller)
        XCTAssertEqual(heard, [ObjectIdentifier(controller)], "a connection is no disconnection")
    }

    /// A connection is announced by the framework's notification too, with the controller that came, and only to
    /// what watches connections.
    @MainActor
    func testTheSystemAnnouncesEachControllerThatConnects() {
        let pads = GameControllerPads()
        var arrived: [ObjectIdentifier] = []
        var gone: [ObjectIdentifier] = []
        pads.watchConnections { arrived.append($0) }
        pads.watchDisconnections { gone.append($0) }
        let controller = GCController.withExtendedGamepad()
        NotificationCenter.default.post(name: .GCControllerDidConnect, object: controller)
        XCTAssertEqual(arrived, [ObjectIdentifier(controller)])
        XCTAssertEqual(gone, [], "a connection is no disconnection")
        NotificationCenter.default.post(name: .GCControllerDidDisconnect, object: controller)
        XCTAssertEqual(arrived, [ObjectIdentifier(controller)], "a disconnection is no connection")
        XCTAssertEqual(gone, [ObjectIdentifier(controller)])
    }

    /// The framework may post from any thread; with `MainActor.assumeIsolated` in the way, anything but the main
    /// thread would stop the process here.
    @MainActor
    func testADisconnectionPostedOffTheMainThreadIsHeardOnTheMainActor() async {
        let pads = GameControllerPads()
        let heard = expectation(description: "the disconnection is heard")
        pads.watchDisconnections { _ in heard.fulfill() }
        DispatchQueue.global().async {
            NotificationCenter.default.post(name: .GCControllerDidDisconnect, object: GCController.withExtendedGamepad())
        }
        await fulfillment(of: [heard], timeout: 10)
    }

    @MainActor
    func testOnlyAnAttachedControllerWithTheExtendedProfileIsRead() throws {
        let extended = GCController.withExtendedGamepad(), micro = GCController.withMicroGamepad()
        var current: GCController?
        var attached: [GCController] = []
        let pads = GameControllerPads(current: { current }, attached: { attached })
        XCTAssertNil(pads.read(), "no controller used yet")

        current = extended
        XCTAssertNil(pads.read(), "named current, but no longer attached")
        XCTAssertFalse(pads.isAttached(ObjectIdentifier(extended)))

        attached = [micro, extended]
        try XCTUnwrap(extended.extendedGamepad).buttonA.setValue(1)
        let reading = try XCTUnwrap(pads.read())
        XCTAssertEqual(reading.controller, ObjectIdentifier(extended))
        XCTAssertEqual(reading.state.travel(of: .south), 1)
        XCTAssertTrue(pads.isAttached(ObjectIdentifier(extended)))
        XCTAssertFalse(pads.isAttached(ObjectIdentifier(NSObject())))

        current = micro
        XCTAssertNil(pads.read(), "a controller without the extended profile is not read")
    }

    /// While the source may still compare against the identity of the controller read last, no other controller
    /// can take it on: the system keeps that controller alive.
    @MainActor
    func testTheControllerReadLastIsKeptAliveForItsIdentity() {
        weak var watched: GCController?
        var current: GCController?
        let pads = GameControllerPads(current: { current }, attached: { current.map { [$0] } ?? [] })
        autoreleasepool {
            let controller = GCController.withExtendedGamepad()
            watched = controller
            current = controller
            XCTAssertNotNil(pads.read())
            current = nil
        }
        XCTAssertNotNil(watched)
    }
}
