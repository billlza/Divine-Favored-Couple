import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

/// The hub's rules for a controller: what it reports, when it counts, and which device the player is using.
final class InputHubGamepadTests: XCTestCase {
    private let frame: Float = 1 / 60

    // MARK: - Buttons

    @MainActor
    func testPadButtonsGoDownHoldAndComeUpLikeKeys() {
        let hub = makeHub()
        XCTAssertEqual(hub.activeDevice, .keyboardMouse)
        hub.padDown(.south)
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [.interact])
        XCTAssertEqual(input.down, [.interact])
        XCTAssertEqual(input.device, .gamepad)

        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [], "held, not pressed again")
        XCTAssertEqual(input.down, [.interact])

        hub.padUp(.south)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.interact])
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.device, .gamepad, "letting go is still the pad")
        XCTAssertEqual(hub.advance(by: frame).released, [])
    }

    @MainActor
    func testAPadPressBelongsToTheContextThatHadFocusWhenItArrived() {
        let hub = makeHub(in: .menu)
        hub.padDown(.south)
        XCTAssertEqual(hub.advance(by: frame).pressed, [.menuConfirm], "stamped as the menu's")

        // Held over from the menu, East does not sprint on the road; pressed there, it does.
        hub.padDown(.east)
        hub.setContext(.world)
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [])
        hub.padUp(.east)
        hub.padUp(.south)
        XCTAssertEqual(hub.advance(by: frame).released, [])
        hub.padDown(.east)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [.sprint])
        XCTAssertEqual(input.down, [.sprint])
    }

    // MARK: - The window

    @MainActor
    func testAControllerMeansNothingWhileTheWindowLacksThePlayer() {
        for interruption in HostFocus.interruptions where !interruption.focus.commandOrControlHeld {
            let hub = makeHub(focus: interruption.focus)
            hub.padDown(.south)
            hub.padSticks(left: SIMD2(0, 1), right: SIMD2(1, 0))
            var input = hub.advance(by: frame)
            XCTAssertEqual(input.pressed, [], interruption.name)
            XCTAssertEqual(input.down, [], interruption.name)
            XCTAssertEqual(input.move, .zero, interruption.name)
            XCTAssertEqual(input.lookRate, .zero, interruption.name)
            XCTAssertEqual(input.device, .keyboardMouse, interruption.name)
            XCTAssertEqual(hub.activeDevice, .keyboardMouse, "\(interruption.name): nobody's input changes no device")

            // The press was never the game's, so the window coming back does not bring it.
            hub.synchronise(with: .playing)
            input = hub.advance(by: frame)
            XCTAssertEqual(input.down, [], interruption.name)
            hub.padUp(.south)
            XCTAssertEqual(hub.advance(by: frame).released, [], interruption.name)
        }
    }

    @MainActor
    func testEveryWayOfLosingTheWindowDropsWhatThePadHolds() {
        for interruption in HostFocus.interruptions where !interruption.focus.commandOrControlHeld {
            let hub = makeHub()
            hub.padDown(.east)
            hub.padDown(.rightStickPress)
            XCTAssertEqual(hub.advance(by: frame).down, [.sprint, .cameraRecentre], interruption.name)
            hub.padDown(.south)
            hub.padSticks(left: SIMD2(0, 1), right: .zero)

            hub.synchronise(with: interruption.focus)
            var input = hub.advance(by: frame)
            XCTAssertEqual(input.down, [], interruption.name)
            XCTAssertEqual(input.pressed, [], "\(interruption.name): a press waiting for its frame is dropped too")
            XCTAssertEqual(input.move, .zero, interruption.name)

            // Still physically down when the window comes back, they are not held again by that: a button has to be
            // pressed again and a stick has to come back to rest first.
            hub.synchronise(with: .playing)
            hub.padSticks(left: SIMD2(0, 1), right: .zero)
            input = hub.advance(by: frame)
            XCTAssertEqual(input.down, [], interruption.name)
            XCTAssertEqual(input.move, .zero, interruption.name)
            hub.padUp(.east)
            hub.padSticks(left: .zero, right: .zero)
            XCTAssertEqual(hub.advance(by: frame).released, [], interruption.name)
            hub.padDown(.east)
            hub.padSticks(left: SIMD2(0, 1), right: .zero)
            input = hub.advance(by: frame)
            XCTAssertEqual(input.pressed, [.sprint], interruption.name)
            XCTAssertEqual(input.move.y, 1, accuracy: 1e-5, interruption.name)
        }
    }

    /// A reading the framework did not refresh while the game was away must never walk the player, so each stick
    /// held through the player's absence counts again only once it has been seen inside its dead zone.
    @MainActor
    func testAStickHeldThroughTheAbsenceCountsOnceItHasBeenAtRest() {
        let hub = makeHub()
        hub.padSticks(left: SIMD2(0, 1), right: SIMD2(1, 0))
        XCTAssertEqual(hub.advance(by: frame).move.y, 1, accuracy: 1e-5)
        hub.synchronise(with: HostFocus.interruptions[0].focus)
        _ = hub.advance(by: frame)
        hub.synchronise(with: .playing)
        hub.keyDown(Key.w)
        hub.keyUp(Key.w)
        XCTAssertEqual(hub.activeDevice, .keyboardMouse)

        hub.padSticks(left: SIMD2(0, 1), right: SIMD2(1, 0))
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(input.lookRate, .zero)
        XCTAssertEqual(hub.activeDevice, .keyboardMouse, "a stick that does not count is nobody's input")

        // Each stick on its own: the left one comes back, the right one stays out.
        hub.padSticks(left: SIMD2(0.1, 0), right: SIMD2(1, 0))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(input.lookRate, .zero)
        hub.padSticks(left: SIMD2(0, 1), right: SIMD2(1, 0))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.move.y, 1, accuracy: 1e-5)
        XCTAssertEqual(input.lookRate, .zero)
        XCTAssertEqual(hub.activeDevice, .gamepad)
        hub.padSticks(left: SIMD2(0, 1), right: SIMD2(0.1, 0))
        _ = hub.advance(by: frame)
        hub.padSticks(left: SIMD2(0, 1), right: SIMD2(1, 0))
        XCTAssertGreaterThan(hub.advance(by: frame).lookRate.x, 0)
    }

    /// In a menu, a stick still leaning when the player comes back does not lean again until it has come back.
    @MainActor
    func testAStickLeaningInAMenuThroughTheAbsenceDoesNotPressAgain() {
        let hub = makeHub(in: .menu)
        _ = hub.advance(by: frame)
        hub.padSticks(left: SIMD2(0, 0.9), right: .zero)
        XCTAssertEqual(hub.advance(by: frame).pressed, [.menuUp])

        hub.synchronise(with: HostFocus.interruptions[0].focus)
        for _ in 0..<3 { _ = hub.advance(by: frame) }
        hub.synchronise(with: .playing)
        hub.padSticks(left: SIMD2(0, 0.9), right: .zero)
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [])

        hub.padSticks(left: .zero, right: .zero)
        _ = hub.advance(by: frame)
        hub.padSticks(left: SIMD2(0, 0.9), right: .zero)
        XCTAssertEqual(hub.advance(by: frame).pressed, [.menuUp])
    }

    /// Command and Control keep key-ups from the game; a controller is read in full whatever they do.
    @MainActor
    func testCommandAndControlBelongToTheKeyboardAlone() {
        let system = RecordingPointerSystem()
        let hub = makeHub(system: system)
        hub.keyDown(Key.w)
        hub.padDown(.east)
        XCTAssertEqual(hub.advance(by: frame).down, [.moveForward, .sprint])

        // Presses that are still waiting for their frame when Command goes down.
        hub.keyDown(Key.d)
        hub.padDown(.south)
        hub.padSticks(left: SIMD2(1, 0), right: .zero)
        hub.systemModifiers(held: true)
        XCTAssertEqual(system.calls, [.capture, .release])
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [.sprint, .interact], "key-ups go missing under Command, a pad's release never does")
        XCTAssertEqual(input.pressed, [.interact], "the pad's press survives, the key's does not")
        XCTAssertEqual(input.move.x, 1, accuracy: 1e-5, "and so does the stick")
        XCTAssertEqual(input.device, .gamepad)

        // While Command is held the controller works as it always does.
        hub.padDown(.leftStickPress)
        hub.padUp(.east)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.released, [], "the stick's press still sprints")
        XCTAssertEqual(input.down, [.sprint, .interact])
        hub.padUp(.leftStickPress)
        XCTAssertEqual(hub.advance(by: frame).released, [.sprint])

        hub.systemModifiers(held: false)
        XCTAssertEqual(system.calls, [.capture, .release, .capture])
        XCTAssertEqual(hub.advance(by: frame).down, [.interact], "the keyboard coming back takes nothing from the pad")
    }

    /// A frame that has already lost events cannot be trusted about the controller either, Command or not.
    @MainActor
    func testAFrameThatLostEventsStaysUntrustedWhenCommandGoesDown() {
        let hub = makeHub()
        XCTAssertTrue(hub.pointerMoved(by: SIMD2(300, 300)), "the jump of taking the pointer")
        hub.padDown(.east)
        for _ in 0..<31 {
            hub.padDown(.south)
            hub.padUp(.south)
        }
        hub.padDown(.south)
        XCTAssertEqual(RawInput.eventCapacity, 64, "the frame is full")
        hub.pointerMoved(by: SIMD2(40, 0))
        hub.scrolled(by: 2)
        hub.padUp(.east)
        hub.systemModifiers(held: true)
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [], "a lost release must not leave East sprinting")
        XCTAssertEqual(input.lookRadians, .zero, "the mouse's travel goes with the keyboard's presses")
        XCTAssertEqual(input.zoom, 0, "and so does the wheel")
        XCTAssertEqual(hub.advance(by: frame).down, [])
    }

    // MARK: - The device in use

    @MainActor
    func testThePlayersLatestDeliberateInputChoosesTheDevice() {
        let hub = makeHub()
        XCTAssertEqual(hub.advance(by: frame).device, .keyboardMouse)

        hub.padDown(.south)
        XCTAssertEqual(hub.activeDevice, .gamepad, "a pad press")
        XCTAssertEqual(hub.advance(by: frame).device, .gamepad)

        hub.keyDown(Key.w)
        XCTAssertEqual(hub.activeDevice, .keyboardMouse, "a key press")
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.device, .keyboardMouse)
        XCTAssertEqual(input.down, [.interact, .moveForward], "both devices keep what they hold")

        hub.padSticks(left: SIMD2(0, 0.2), right: .zero)
        XCTAssertEqual(hub.activeDevice, .gamepad, "the left stick out of its dead zone")
        hub.keyUp(Key.w)
        hub.padUp(.south)
        XCTAssertEqual(hub.activeDevice, .gamepad, "letting go of something is not using it")
        _ = hub.advance(by: frame)

        hub.modifierChanged(Key.shift, .pressed)
        XCTAssertEqual(hub.activeDevice, .keyboardMouse, "a modifier key")
        hub.padSticks(left: .zero, right: SIMD2(0, -0.13))
        XCTAssertEqual(hub.activeDevice, .gamepad, "the right stick out of its own, smaller dead zone")
        _ = hub.advance(by: frame)

        hub.mouseDown(.middle)
        XCTAssertEqual(hub.activeDevice, .keyboardMouse, "a click")
        hub.mouseUp(.middle)
        _ = hub.advance(by: frame)

        // A shortcut belongs to the system and changes nothing here.
        hub.padDown(.east)
        hub.systemModifiers(held: true)
        XCTAssertFalse(hub.keyDown(Key.s))
        XCTAssertEqual(hub.activeDevice, .gamepad)
        XCTAssertEqual(hub.advance(by: frame).device, .gamepad)
    }

    @MainActor
    func testStickDriftInsideTheDeadZonesNeverTakesTheDeviceFromTheKeyboard() throws {
        let hub = makeHub()
        let drift: [(left: SIMD2<Float>, right: SIMD2<Float>)] = [
            (SIMD2(0.14, 0), SIMD2(0, 0.11)), (SIMD2(0.1, -0.1), SIMD2(-0.08, 0.08)),
            (SIMD2(-0.105, 0.105), SIMD2(0.084, -0.084)), (SIMD2(0, -0.149), SIMD2(-0.119, 0)),
        ]
        for _ in 0..<3 {
            for (left, right) in drift {
                hub.padSticks(left: left, right: right)
                XCTAssertEqual(hub.activeDevice, .keyboardMouse, "\(left) \(right)")
                let input = hub.advance(by: frame)
                XCTAssertEqual(input.device, .keyboardMouse)
                XCTAssertEqual(input.move, .zero)
                XCTAssertEqual(input.lookRate, .zero)
            }
        }

        // Components that are not numbers carry nothing, here as when the sticks move the player.
        hub.padSticks(left: SIMD2(.nan, 0.1), right: SIMD2(.infinity, -.infinity))
        XCTAssertEqual(hub.activeDevice, .keyboardMouse)
        _ = hub.advance(by: frame)

        // The player's own, wider dead zones are the ones that count.
        var preferences = PlayPreferences.defaults
        preferences.look = try LookSettings(stickDeadZone: 0.3, moveDeadZone: 0.35)
        hub.apply(preferences)
        hub.padSticks(left: SIMD2(0.34, 0), right: SIMD2(0, 0.29))
        XCTAssertEqual(hub.activeDevice, .keyboardMouse)
        _ = hub.advance(by: frame)
        hub.padSticks(left: SIMD2(.nan, 0.36), right: .zero)
        XCTAssertEqual(hub.activeDevice, .gamepad, "the finite part of a reading still counts")
    }

    @MainActor
    func testOnlyDeliberatePointerTravelTakesThePlayerBackToTheMouse() {
        let hub = makeHub()
        XCTAssertTrue(hub.pointerMoved(by: SIMD2(300, 300)), "the jump of taking the pointer")
        hub.padDown(.south)
        XCTAssertEqual(hub.activeDevice, .gamepad)

        hub.pointerMoved(by: SIMD2(10, 0))
        hub.pointerMoved(by: SIMD2(-9, 4))
        XCTAssertEqual(hub.activeDevice, .gamepad, "a nudged mouse is not a hand on it")
        _ = hub.advance(by: frame)
        hub.pointerMoved(by: SIMD2(12, 0))
        _ = hub.advance(by: frame)
        hub.pointerMoved(by: SIMD2(10, -4))
        hub.pointerMoved(by: SIMD2(.nan, 40))
        hub.pointerMoved(by: SIMD2(.infinity, 0))
        XCTAssertEqual(hub.activeDevice, .gamepad, "23 points since the pad was last used; values that are no numbers add nothing")
        hub.pointerMoved(by: SIMD2(1.5, 0))
        XCTAssertEqual(hub.activeDevice, .keyboardMouse, "slow travel adds up across frames")

        // Every use of the pad starts the count again.
        hub.padDown(.east)
        hub.pointerMoved(by: SIMD2(20, 0))
        hub.padSticks(left: SIMD2(0, 1), right: .zero)
        hub.pointerMoved(by: SIMD2(20, 0))
        XCTAssertEqual(hub.activeDevice, .gamepad)
        _ = hub.advance(by: frame)

        // Giving the pointer up and taking it back makes another jump, which is no travel either.
        hub.synchronise(with: HostFocus.interruptions[0].focus)
        hub.synchronise(with: .playing)
        hub.padDown(.south)
        XCTAssertTrue(hub.pointerMoved(by: SIMD2(-250, 90)))
        XCTAssertEqual(hub.activeDevice, .gamepad)
        hub.pointerMoved(by: SIMD2(0, -30))
        XCTAssertEqual(hub.activeDevice, .keyboardMouse)

        // Over a page the pointer is free; moving it, or clicking, is using the mouse all the same.
        let page = makeHub(in: .menu)
        page.padDown(.south)
        XCTAssertFalse(page.pointerMoved(by: SIMD2(0, 30)))
        XCTAssertEqual(page.activeDevice, .keyboardMouse)
        page.padDown(.east)
        XCTAssertFalse(page.mouseDown(.left))
        XCTAssertEqual(page.activeDevice, .keyboardMouse)
        // Control-click is the Mac's secondary click: still a hand on the mouse.
        page.padDown(.east)
        page.systemModifiers(held: true)
        XCTAssertFalse(page.mouseDown(.left))
        XCTAssertEqual(page.activeDevice, .keyboardMouse)
    }

    @MainActor
    func testTwentyFourPointsAreEnoughToTakeThePlayerBackToTheMouse() {
        let hub = makeHub()
        XCTAssertTrue(hub.pointerMoved(by: SIMD2(300, 300)), "the jump of taking the pointer")
        hub.padDown(.south)
        hub.pointerMoved(by: SIMD2(23, 0))
        XCTAssertEqual(hub.activeDevice, .gamepad)
        hub.pointerMoved(by: SIMD2(1, 0))
        XCTAssertEqual(hub.activeDevice, .keyboardMouse)
    }

    // MARK: - Losing the controller

    @MainActor
    func testLosingTheControllerInUseStandsUntilTheHostAnswers() {
        let hub = makeHub()
        hub.padDown(.east)
        XCTAssertEqual(hub.advance(by: frame).down, [.sprint])
        XCTAssertNil(hub.controllerLoss)

        hub.padUp(.east)
        hub.padDisconnected()
        XCTAssertEqual(hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(hub.activeDevice, .keyboardMouse, "prompts go back to the device that is left")
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.sprint])
        XCTAssertEqual(input.device, .keyboardMouse)
        _ = hub.advance(by: frame)
        XCTAssertEqual(hub.controllerLoss, ControllerLoss(), "it stands until the host has answered it")
        hub.acknowledgeControllerLoss()
        XCTAssertNil(hub.controllerLoss)

        // A controller the player had put down for the keyboard is nothing to answer.
        hub.padDown(.south)
        hub.keyDown(Key.w)
        hub.padUp(.south)
        hub.padDisconnected()
        XCTAssertNil(hub.controllerLoss)
        XCTAssertEqual(hub.activeDevice, .keyboardMouse)
        XCTAssertEqual(hub.advance(by: frame).down, [.moveForward])
    }
}
