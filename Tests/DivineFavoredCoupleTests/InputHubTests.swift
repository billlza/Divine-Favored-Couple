import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class InputHubTests: XCTestCase {
    private let frame: Float = 1 / 60

    // MARK: - Frames

    @MainActor
    func testEachFrameCarriesWhatWasReportedSinceTheOneBefore() {
        let hub = makeHub()
        hub.keyDown(Key.w)
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.context, .world)
        XCTAssertEqual(input.device, .keyboardMouse)
        XCTAssertEqual(input.pressed, [.moveForward])
        XCTAssertEqual(input.down, [.moveForward])
        XCTAssertEqual(input.move, SIMD2(0, 1))

        // A frame in which nothing happened still reports what is held, and repeats no edge.
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [.moveForward])
        XCTAssertEqual(input.move, SIMD2(0, 1))

        hub.keyUp(Key.w)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.moveForward])
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(hub.advance(by: frame).released, [])
    }

    @MainActor
    func testAliasesOfOneActionCountAsOneButtonAndDiagonalsHaveUnitLength() {
        let hub = makeHub()
        hub.keyDown(Key.w)
        hub.keyDown(Key.up)
        hub.keyUp(Key.w)
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.move, SIMD2(0, 1))
        XCTAssertEqual(input.pressed, [.moveForward])
        XCTAssertEqual(input.released, [], "the arrow still holds the action")

        hub.keyDown(Key.d)
        input = hub.advance(by: frame)
        XCTAssertEqual(simd_length(input.move), 1, accuracy: 1e-4)
        XCTAssertEqual(input.move.x, input.move.y, accuracy: 1e-6)
        XCTAssertGreaterThan(input.move.x, 0)

        // A key that is reported down twice is one press and needs one release.
        hub.keyDown(Key.d)
        XCTAssertEqual(hub.advance(by: frame).pressed, [])
        hub.keyUp(Key.d)
        hub.keyUp(Key.up)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.moveForward, .moveRight])
        XCTAssertEqual(input.move, .zero)
    }

    // MARK: - Ownership of a press

    @MainActor
    func testAPressBelongsToTheContextThatHadFocusWhenItArrived() {
        let hub = makeHub(in: .menu)
        hub.keyDown(Key.up)
        hub.keyDown(Key.enter)
        // The page closes before the frame is taken: the presses were made for the menu and stay there.
        hub.setContext(.world)
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.context, .world)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(hub.advance(by: frame).move, .zero, "a key held over from the menu never starts to walk")

        hub.keyUp(Key.up)
        hub.keyDown(Key.up)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [.moveForward])
        XCTAssertEqual(input.move, SIMD2(0, 1))

        // The other way round: walking keys held when a page opens do not move its selection.
        hub.setContext(.menu)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.context, .menu)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [])
        hub.keyDown(Key.w)
        hub.setContext(.menu)
        XCTAssertEqual(hub.advance(by: frame).pressed, [.menuUp])
    }

    @MainActor
    func testMenuEdgesReachTheMenuFrameAndNothingElse() {
        let hub = makeHub(in: .menu)
        hub.keyDown(Key.up)
        hub.keyDown(Key.escape)
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [.menuUp, .menuCancel])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(input.lookRadians, .zero)

        hub.setContext(.world)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [], "Escape held from the menu does not pause, the arrow does not walk")
        hub.keyUp(Key.escape)
        hub.keyUp(Key.up)
        XCTAssertEqual(hub.advance(by: frame).released, [])
    }

    // MARK: - Losing the keyboard

    @MainActor
    func testEveryWayOfLosingTheWindowDropsWhatIsHeld() {
        for interruption in HostFocus.interruptions {
            let system = RecordingPointerSystem()
            let hub = makeHub(system: system)
            XCTAssertEqual(system.calls, [.capture], interruption.name)
            hub.keyDown(Key.w)
            hub.modifierChanged(Key.shift, .pressed)
            hub.mouseDown(.middle)
            XCTAssertEqual(hub.advance(by: frame).down, [.moveForward, .sprint, .cameraRecentre], interruption.name)
            hub.keyDown(Key.d)

            hub.synchronise(with: interruption.focus)
            XCTAssertEqual(system.calls, [.capture, .release], interruption.name)
            var input = hub.advance(by: frame)
            XCTAssertEqual(input.down, [], interruption.name)
            XCTAssertEqual(input.pressed, [], "\(interruption.name): a press waiting for its frame is dropped too")
            XCTAssertEqual(input.move, .zero, interruption.name)

            // The keys are still physically down when the window comes back; they do not come back with it.
            hub.synchronise(with: .playing)
            XCTAssertEqual(system.calls, [.capture, .release, .capture], interruption.name)
            input = hub.advance(by: frame)
            XCTAssertEqual(input.down, [], interruption.name)
            XCTAssertEqual(input.move, .zero, interruption.name)
            XCTAssertFalse(hub.keyUp(Key.w), "\(interruption.name): the release belongs to nobody any more")
            hub.keyDown(Key.w)
            XCTAssertEqual(hub.advance(by: frame).move, SIMD2(0, 1), interruption.name)
        }
    }

    @MainActor
    func testReleaseAllForgetsHoldsAndWhatWasWaitingForItsFrame() {
        let hub = makeHub()
        hub.keyDown(Key.a)
        XCTAssertEqual(hub.advance(by: frame).move, SIMD2(-1, 0))
        hub.keyDown(Key.w)
        hub.pointerMoved(by: SIMD2(5, 5))
        hub.pointerMoved(by: SIMD2(40, 30))
        hub.scrolled(by: 3)
        hub.releaseAll()
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(input.lookRadians, .zero)
        XCTAssertEqual(input.zoom, 0)
        XCTAssertFalse(hub.keyUp(Key.a))
    }

    @MainActor
    func testCommandAndControlFreeThePointerAndTurnKeysIntoShortcuts() {
        let system = RecordingPointerSystem()
        let hub = makeHub(system: system)
        hub.keyDown(Key.w)
        XCTAssertEqual(hub.advance(by: frame).move, SIMD2(0, 1))

        hub.systemModifiers(held: true)
        XCTAssertEqual(system.calls, [.capture, .release])
        XCTAssertEqual(hub.advance(by: frame).down, [], "key-ups go missing under Command")
        XCTAssertFalse(hub.keyDown(Key.s), "Command-S is a shortcut, not a step back")
        XCTAssertFalse(hub.keepsRepeat(of: Key.s))
        XCTAssertFalse(hub.mouseDown(.left))
        hub.modifierChanged(Key.shift, .pressed)
        XCTAssertEqual(hub.advance(by: frame).down, [])
        hub.systemModifiers(held: true)
        XCTAssertEqual(system.calls, [.capture, .release], "the same answer twice changes nothing")

        hub.systemModifiers(held: false)
        XCTAssertEqual(system.calls, [.capture, .release, .capture])
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [], "what went down under Command stays unheard")
        XCTAssertEqual(input.move, .zero)
        XCTAssertTrue(hub.keyDown(Key.s))
        XCTAssertEqual(hub.advance(by: frame).move, SIMD2(0, -1))
    }

    /// While the window changes to or from full screen the player is still at it, but nothing the keyboard reports is
    /// input: a key is kept from the interface, or left to a page, exactly as it would be, and acts on nothing, not even
    /// on which device is in use. A key still down when the change is over has to be pressed again.
    @MainActor
    func testWhileTheWindowChangesScreensAKeyGoesWhereItWouldButActsOnNothing() {
        var changing = HostFocus.playing
        changing.fullScreenTransition = true
        let system = RecordingPointerSystem()
        let hub = makeHub(system: system)
        hub.padDown(.south)
        hub.padUp(.south)
        XCTAssertEqual(hub.advance(by: frame).device, .gamepad)

        hub.synchronise(with: changing)
        XCTAssertEqual(system.calls, [.capture, .release])
        XCTAssertTrue(hub.keyDown(Key.w), "kept from the interface, as every key is while the game plays")
        hub.modifierChanged(Key.shift, .pressed)
        XCTAssertTrue(hub.keepsRepeat(of: Key.w))
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [])
        XCTAssertEqual(input.move, .zero)
        XCTAssertEqual(hub.activeDevice, .gamepad, "a key that is no input changes no device")

        hub.synchronise(with: .playing)
        XCTAssertEqual(system.calls, [.capture, .release, .capture])
        input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [], "still down when the change is over, nothing is held")
        XCTAssertTrue(hub.keyUp(Key.w), "its release stays with the game, as its press did")
        hub.modifierChanged(Key.shift, .pairReleased)
        XCTAssertEqual(hub.advance(by: frame).released, [])
        hub.keyDown(Key.w)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.move, SIMD2(0, 1))
        XCTAssertEqual(input.device, .keyboardMouse)

        // In a page the game keeps what it takes and leaves the rest to the page, and neither acts.
        let page = makeHub(in: .menu, focus: changing)
        page.takesInMenus = { $0 == .menuCancel }
        XCTAssertTrue(page.keyDown(Key.escape))
        XCTAssertFalse(page.keyDown(Key.up))
        XCTAssertEqual(page.advance(by: frame).pressed, [])

        // The window's event source vets each key as it comes, so a key counts even before the hub has read a
        // standing, as after the application comes back and before the next frame.
        let early = makeHub(focus: HostFocus())
        XCTAssertTrue(early.keyDown(Key.w))
        XCTAssertEqual(early.advance(by: frame).move, SIMD2(0, 1))
    }

    /// Nor does the mouse act on anything during a change of screens: a click or travel over the window does not take
    /// the player back from the controller. Should the system keep the pointer held through the change, what it
    /// reports is still kept from the interface, and turns nothing until the change is over.
    @MainActor
    func testWhileTheWindowChangesScreensTheMouseActsOnNothing() {
        var changing = HostFocus.playing
        changing.fullScreenTransition = true
        let page = makeHub(in: .menu)
        page.padDown(.south)
        XCTAssertEqual(page.advance(by: frame).device, .gamepad)
        page.synchronise(with: changing)
        XCTAssertFalse(page.mouseDown(.left), "a click over the window is the interface's, as it would be")
        XCTAssertFalse(page.mouseUp(.left))
        XCTAssertFalse(page.pointerMoved(by: SIMD2(400, 0)))
        XCTAssertEqual(page.advance(by: frame).device, .gamepad, "a mouse in hand during the change changes no device")
        page.synchronise(with: .playing)
        XCTAssertFalse(page.mouseDown(.left))
        XCTAssertEqual(page.advance(by: frame).device, .keyboardMouse, "once it is over, a click takes the player back")
        page.padDown(.south)
        XCTAssertEqual(page.advance(by: frame).device, .gamepad)
        XCTAssertFalse(page.pointerMoved(by: SIMD2(400, 0)))
        XCTAssertEqual(page.advance(by: frame).device, .keyboardMouse, "and so does travel")

        let refusing = RecordingPointerSystem()
        refusing.releaseRefusal = PointerFailure(step: .attach, code: 1000)
        let held = makeHub(system: refusing)
        XCTAssertTrue(held.pointerMoved(by: SIMD2(300, 300)), "the jump made by taking the pointer")
        held.synchronise(with: changing)
        XCTAssertTrue(held.pointer.isCaptured, "the system kept it")
        XCTAssertTrue(held.pointerMoved(by: SIMD2(40, 0)))
        XCTAssertTrue(held.scrolled(by: 2))
        XCTAssertTrue(held.mouseDown(.middle))
        var input = held.advance(by: frame)
        XCTAssertEqual(input.lookRadians, .zero)
        XCTAssertEqual(input.zoom, 0)
        XCTAssertEqual(input.pressed, [])
        XCTAssertTrue(held.mouseUp(.middle))
        held.synchronise(with: .playing)
        XCTAssertTrue(held.pointerMoved(by: SIMD2(40, 0)))
        XCTAssertTrue(held.scrolled(by: 2))
        input = held.advance(by: frame)
        XCTAssertEqual(input.lookRadians.x, 40 * 0.0035, accuracy: 1e-6)
        XCTAssertEqual(input.zoom, 2)
    }

    /// The first report after the pointer is taken is the jump made by taking it, and it is passed over whenever it
    /// comes, during a change of screens as well: once the change is over, the player's first travel turns the view.
    @MainActor
    func testTheJumpMadeByTakingThePointerIsPassedOverDuringAChangeOfScreensToo() {
        var changing = HostFocus.playing
        changing.fullScreenTransition = true
        let refusing = RecordingPointerSystem()
        refusing.releaseRefusal = PointerFailure(step: .attach, code: 1000)
        let held = makeHub(system: refusing)
        held.synchronise(with: changing)
        XCTAssertTrue(held.pointer.isCaptured, "the system kept it")
        XCTAssertTrue(held.pointerMoved(by: SIMD2(300, 300)), "the jump made by taking the pointer")
        XCTAssertEqual(held.advance(by: frame).lookRadians, .zero)
        held.synchronise(with: .playing)
        XCTAssertTrue(held.pointerMoved(by: SIMD2(40, 0)))
        XCTAssertEqual(held.advance(by: frame).lookRadians.x, 40 * 0.0035, accuracy: 1e-6)
    }

    // MARK: - Who keeps an event

    @MainActor
    func testWhileTheGamePlaysItKeepsEveryKeyItCanName() {
        let hub = makeHub()
        XCTAssertTrue(hub.keyDown(Key.w))
        XCTAssertTrue(hub.keyDown(Key.j), "unbound here, and still not for the buttons behind the scene")
        XCTAssertTrue(hub.keyDown(Key.space))
        XCTAssertFalse(hub.keyDown(Key.capsLock), "a key without a name passes through")
        XCTAssertTrue(hub.keepsRepeat(of: Key.w))
        XCTAssertTrue(hub.keepsRepeat(of: Key.tab), "a repeat whose press was never seen is still the game's")
        XCTAssertFalse(hub.keepsRepeat(of: Key.capsLock))
        XCTAssertTrue(hub.keyUp(Key.w))
        XCTAssertFalse(hub.keyUp(Key.w), "a release is kept once")
        XCTAssertFalse(hub.keyUp(Key.capsLock))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.moveForward])
    }

    @MainActor
    func testInAMenuTheGameKeepsOnlyWhatItTakesItself() {
        let hub = makeHub(in: .menu)
        hub.takesInMenus = { $0 == .menuCancel }
        XCTAssertTrue(hub.keyDown(Key.escape))
        XCTAssertFalse(hub.keyDown(Key.up), "the page moves its own selection")
        XCTAssertFalse(hub.keyDown(Key.enter))
        XCTAssertFalse(hub.keyDown(Key.one), "unbound keys are the page's as well")
        XCTAssertTrue(hub.keepsRepeat(of: Key.escape))
        XCTAssertFalse(hub.keepsRepeat(of: Key.up), "the page repeats on a held arrow")
        // What the page handles is still reported, so the frame is complete once pages read it instead.
        XCTAssertEqual(hub.advance(by: frame).pressed, [.menuUp, .menuConfirm, .menuCancel])
        XCTAssertTrue(hub.keyUp(Key.escape))
        XCTAssertFalse(hub.keyUp(Key.up))
        XCTAssertFalse(hub.keyUp(Key.enter))

        hub.takesInMenus = { _ in false }
        XCTAssertFalse(hub.keyDown(Key.escape))
        XCTAssertFalse(hub.keyUp(Key.escape))

        let whole = makeHub(in: .menu)
        XCTAssertTrue(whole.keyDown(Key.up), "by default every bound menu key is the game's")
        XCTAssertFalse(whole.keyDown(Key.one))
    }

    @MainActor
    func testAKeyKeptInOneContextStaysKeptUntilItIsReleased() {
        let hub = makeHub()
        hub.takesInMenus = { _ in false }
        XCTAssertTrue(hub.keyDown(Key.w))
        hub.setContext(.menu)
        XCTAssertTrue(hub.keepsRepeat(of: Key.w), "the page must not start repeating on a walking key")
        XCTAssertTrue(hub.keyUp(Key.w))
        XCTAssertFalse(hub.keepsRepeat(of: Key.w))
    }

    // MARK: - Modifier keys

    @MainActor
    func testAChangeOfModifiersBecomesAPressOrAReleaseOfThatKey() {
        let hub = makeHub()
        hub.modifierChanged(Key.shift, .pressed)
        XCTAssertEqual(hub.advance(by: frame).pressed, [.sprint])
        hub.modifierChanged(Key.shiftRight, .pressed)
        hub.modifierChanged(Key.shift, .released)
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [.sprint], "the right key still holds it")
        XCTAssertEqual(input.released, [])
        hub.modifierChanged(Key.shiftRight, .released)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.sprint])
        XCTAssertEqual(input.down, [])

        // When neither is down any more, both are up, whichever key the report names.
        hub.modifierChanged(Key.shift, .pressed)
        XCTAssertEqual(hub.advance(by: frame).down, [.sprint])
        hub.modifierChanged(Key.shiftRight, .pairReleased)
        XCTAssertEqual(hub.advance(by: frame).released, [.sprint])
        hub.modifierChanged(Key.shiftRight, .pressed)
        XCTAssertEqual(hub.advance(by: frame).pressed, [.sprint])
        hub.modifierChanged(Key.shift, .pairReleased)
        XCTAssertEqual(hub.advance(by: frame).released, [.sprint])

        // A key coming up that was never heard going down is nothing, and it does not go down by coming up.
        hub.modifierChanged(Key.shift, .released)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [])

        hub.modifierChanged(Key.option, .pressed)
        XCTAssertEqual(hub.advance(by: frame).pressed, [.walkToggle])
        hub.modifierChanged(Key.option, .pressed)
        XCTAssertEqual(hub.advance(by: frame).pressed, [], "reported down twice, it is still one press")
        hub.modifierChanged(Key.capsLock, .pressed)
        hub.modifierChanged(Key.w, .pressed)
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [], "only modifier keys change modifiers")
        XCTAssertEqual(input.down, [.walkToggle])
        hub.modifierChanged(Key.w, .pairReleased)
        XCTAssertEqual(hub.advance(by: frame).down, [.walkToggle])
    }

    @MainActor
    func testShiftSprintsOnTheRoadAndDodgesInTheArena() {
        let road = makeHub(in: .world)
        road.modifierChanged(Key.shift, .pressed)
        XCTAssertEqual(road.advance(by: frame).pressed, [.sprint])
        let other = makeHub(in: .world)
        other.modifierChanged(Key.shiftRight, .pressed)
        XCTAssertEqual(other.advance(by: frame).pressed, [.sprint])

        let arena = makeHub(in: .arena)
        arena.modifierChanged(Key.shiftRight, .pressed)
        XCTAssertEqual(arena.advance(by: frame).pressed, [], "the right Shift does not dodge")
        arena.modifierChanged(Key.shift, .pressed)
        XCTAssertEqual(arena.advance(by: frame).pressed, [.arenaDodge])
    }

    // MARK: - Mouse

    @MainActor
    func testTheMouseIsTheGamesOnlyWhileItHoldsThePointer() {
        let hub = makeHub(in: .menu)
        XCTAssertFalse(hub.pointer.isCaptured)
        XCTAssertFalse(hub.mouseDown(.left))
        XCTAssertFalse(hub.mouseUp(.left))
        XCTAssertFalse(hub.pointerMoved(by: SIMD2(30, 0)))
        XCTAssertFalse(hub.scrolled(by: 2))

        hub.setContext(.world)
        XCTAssertTrue(hub.pointer.isCaptured, "a change of context takes effect before the next frame")
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.lookRadians, .zero, "nothing from the menu is carried over")
        XCTAssertEqual(input.zoom, 0)

        XCTAssertTrue(hub.mouseDown(.middle))
        XCTAssertTrue(hub.mouseDown(.left), "a hidden pointer must not click what lies beneath it")
        XCTAssertTrue(hub.scrolled(by: 2))
        XCTAssertTrue(hub.scrolled(by: -0.5))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [.cameraRecentre])
        XCTAssertEqual(input.zoom, 1.5)
        XCTAssertTrue(hub.mouseUp(.middle))
        XCTAssertTrue(hub.mouseUp(.left))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.cameraRecentre])
        XCTAssertEqual(input.zoom, 0, "the wheel is counted once")

        hub.setContext(.menu)
        XCTAssertFalse(hub.pointer.isCaptured)
        XCTAssertFalse(hub.mouseDown(.middle))
    }

    @MainActor
    func testPointerTravelTurnsTheViewExceptForTheJumpOfTakingIt() {
        let hub = makeHub()
        XCTAssertTrue(hub.pointerMoved(by: SIMD2(300, 300)), "kept, although it is only the pointer being parked")
        XCTAssertEqual(hub.advance(by: frame).lookRadians, .zero)

        hub.pointerMoved(by: SIMD2(10, 0))
        hub.pointerMoved(by: SIMD2(10, 4))
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.lookRadians.x, 20 * 0.0035, accuracy: 1e-6)
        XCTAssertEqual(input.lookRadians.y, 4 * 0.0028, accuracy: 1e-6)
        XCTAssertEqual(hub.advance(by: frame).lookRadians, .zero, "travel is counted once")

        // Giving the pointer up and taking it again parks it again.
        hub.synchronise(with: HostFocus.interruptions[0].focus)
        XCTAssertFalse(hub.pointerMoved(by: SIMD2(10, 0)))
        hub.synchronise(with: .playing)
        hub.pointerMoved(by: SIMD2(-250, 90))
        hub.pointerMoved(by: SIMD2(-10, 0))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.lookRadians.x, -10 * 0.0035, accuracy: 1e-6)
        XCTAssertEqual(input.lookRadians.y, 0)
    }

    @MainActor
    func testARefusedPointerLeavesTheKeyboardWorkingAndTheMouseAlone() {
        let system = RecordingPointerSystem()
        system.captureRefusal = PointerFailure(step: .hide, code: 1000)
        let hub = makeHub(system: system)
        XCTAssertFalse(hub.pointer.isCaptured)
        XCTAssertEqual(hub.pointer.failure, PointerFailure(step: .hide, code: 1000))
        XCTAssertFalse(hub.mouseDown(.middle))
        XCTAssertFalse(hub.pointerMoved(by: SIMD2(9, 9)))
        XCTAssertFalse(hub.scrolled(by: 1))
        XCTAssertTrue(hub.keyDown(Key.w))
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.move, SIMD2(0, 1))
        XCTAssertEqual(input.lookRadians, .zero)
        for _ in 0..<4 { hub.synchronise(with: .playing) }
        XCTAssertEqual(system.calls, [.capture], "a refusal is not asked again every frame")
    }

    // MARK: - Values that carry no information

    @MainActor
    func testValuesThatAreNotNumbersNeverReachAFrame() {
        let hub = makeHub()
        hub.pointerMoved(by: .zero)
        hub.pointerMoved(by: SIMD2(.nan, .infinity))
        hub.scrolled(by: .nan)
        hub.keyDown(Key.w)
        hub.keyDown(Key.d)
        var input = hub.advance(by: .nan)
        XCTAssertEqual(input.lookRadians, .zero)
        XCTAssertEqual(input.zoom, 0)
        XCTAssertEqual(simd_length(input.move), 1, accuracy: 1e-4)

        hub.pointerMoved(by: SIMD2(-.infinity, 6))
        hub.scrolled(by: .infinity)
        input = hub.advance(by: -.infinity)
        XCTAssertEqual(input.lookRadians.x, 0)
        XCTAssertEqual(input.lookRadians.y, 6 * 0.0028, accuracy: 1e-6)
        XCTAssertEqual(input.zoom, 0)
        XCTAssertTrue(input.move.x.isFinite && input.move.y.isFinite)
        XCTAssertEqual(hub.advance(by: .infinity).down, [.moveForward, .moveRight])
    }

    // MARK: - Settings

    @MainActor
    func testNewSettingsTakeEffectAtOnceAndDropWhatWasHeld() throws {
        let hub = makeHub()
        hub.keyDown(Key.w)
        XCTAssertEqual(hub.advance(by: frame).down, [.moveForward])
        hub.keyDown(Key.g)
        XCTAssertEqual(hub.advance(by: frame).pressed, [], "G means nothing on the road by default")
        hub.keyUp(Key.g)
        hub.pointerMoved(by: .zero)
        // A press still waiting for its frame was made under the old bindings as well.
        hub.keyDown(Key.d)

        var preferences = PlayPreferences.defaults
        preferences.bindings = try preferences.bindings.rebinding(.interact, slot: 0, to: .key(.keyG), onConflict: .reject)
        preferences.look = try LookSettings(
            mouseSensitivity: 2, stickSensitivity: 1, invertMouseY: true, invertStickY: false, invertStickX: false,
            stickDeadZone: 0.12, moveDeadZone: 0.15, firstPersonFOV: 50, headBob: true)
        hub.apply(preferences)
        XCTAssertEqual(hub.preferences, preferences)
        let first = hub.advance(by: frame)
        XCTAssertEqual(first.down, [], "held under the old bindings")
        XCTAssertEqual(first.pressed, [])

        hub.keyDown(Key.f)
        XCTAssertEqual(hub.advance(by: frame).pressed, [], "F gave its slot to G")
        hub.keyDown(Key.g)
        hub.pointerMoved(by: SIMD2(10, 10))
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [.interact])
        XCTAssertEqual(input.down, [.interact])
        XCTAssertEqual(input.lookRadians.x, 10 * 0.0035 * 2, accuracy: 1e-6)
        XCTAssertEqual(input.lookRadians.y, -10 * 0.0028 * 2, accuracy: 1e-6)
    }
}
