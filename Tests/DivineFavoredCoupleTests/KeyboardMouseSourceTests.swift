import AppKit
import GameKernel
import IOKit.hidsystem
import XCTest
@testable import DivineFavoredCoupleApp

/// Events are built here and handed over directly; none is ever posted to the system.
final class KeyboardMouseSourceTests: XCTestCase {
    private let frame: Float = 1 / 60

    private func key(_ type: NSEvent.EventType, _ code: UInt16, flags: NSEvent.ModifierFlags = [],
                     repeating: Bool = false, window: Int = 0) throws -> NSEvent {
        let text = type == .flagsChanged ? "" : "x"
        return try XCTUnwrap(NSEvent.keyEvent(
            with: type, location: .zero, modifierFlags: flags, timestamp: 0, windowNumber: window, context: nil,
            characters: text, charactersIgnoringModifiers: text, isARepeat: repeating, keyCode: code))
    }

    /// What a keyboard reports while these modifier keys are down: the flag each pair shares, and the
    /// system's own mark for every single key.
    private func held(_ keys: UInt16...) throws -> NSEvent.ModifierFlags {
        let marks: [UInt16: (NSEvent.ModifierFlags, Int32)] = [
            Key.shift: (.shift, NX_DEVICELSHIFTKEYMASK), Key.shiftRight: (.shift, NX_DEVICERSHIFTKEYMASK),
            Key.control: (.control, NX_DEVICELCTLKEYMASK), Key.controlRight: (.control, NX_DEVICERCTLKEYMASK),
            Key.option: (.option, NX_DEVICELALTKEYMASK), Key.optionRight: (.option, NX_DEVICERALTKEYMASK),
            Key.command: (.command, NX_DEVICELCMDKEYMASK), Key.commandRight: (.command, NX_DEVICERCMDKEYMASK),
        ]
        var flags = NSEvent.ModifierFlags()
        for key in keys {
            let (pair, mark) = try XCTUnwrap(marks[key])
            flags.formUnion(pair)
            flags.formUnion(NSEvent.ModifierFlags(rawValue: UInt(mark)))
        }
        return flags
    }

    private func mouse(_ type: CGEventType, button: Int64 = 0, dx: Int64 = 0, dy: Int64 = 0) throws -> NSEvent {
        let event = try XCTUnwrap(CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: .zero,
                                          mouseButton: .left))
        event.setIntegerValueField(.mouseEventButtonNumber, value: button)
        event.setIntegerValueField(.mouseEventDeltaX, value: dx)
        event.setIntegerValueField(.mouseEventDeltaY, value: dy)
        return try XCTUnwrap(NSEvent(cgEvent: event))
    }

    private func wheel(_ units: CGScrollEventUnit, _ amount: Int32) throws -> NSEvent {
        let event = try XCTUnwrap(CGEvent(scrollWheelEvent2Source: nil, units: units, wheelCount: 1,
                                          wheel1: amount, wheel2: 0, wheel3: 0))
        return try XCTUnwrap(NSEvent(cgEvent: event))
    }

    @MainActor
    func testKeysGoDownOnceAndComeUpWhateverTheSystemRepeats() throws {
        let hub = makeHub()
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertTrue(source.receive(try key(.keyDown, Key.w)))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.moveForward])
        for _ in 0..<5 {
            XCTAssertTrue(source.receive(try key(.keyDown, Key.w, repeating: true)), "kept, and still not input")
        }
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [])
        XCTAssertEqual(input.down, [.moveForward])
        XCTAssertTrue(source.receive(try key(.keyUp, Key.w)))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.moveForward])

        // A repeat whose first press was never reported is not a press either.
        XCTAssertTrue(source.receive(try key(.keyDown, Key.d, repeating: true)))
        XCTAssertEqual(hub.advance(by: frame).down, [])
        XCTAssertFalse(source.receive(try key(.keyDown, Key.capsLock)))
    }

    @MainActor
    func testInAMenuRepeatsAndUnclaimedKeysTravelOn() throws {
        let hub = makeHub(in: .menu)
        hub.takesInMenus = { $0 == .menuCancel }
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertFalse(source.receive(try key(.keyDown, Key.down)))
        XCTAssertFalse(source.receive(try key(.keyDown, Key.down, repeating: true)))
        XCTAssertFalse(source.receive(try key(.keyUp, Key.down)))
        XCTAssertTrue(source.receive(try key(.keyDown, Key.escape)))
        XCTAssertTrue(source.receive(try key(.keyDown, Key.escape, repeating: true)))
        XCTAssertTrue(source.receive(try key(.keyUp, Key.escape)))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.menuDown, .menuCancel])
    }

    @MainActor
    func testModifierKeysArriveAsPressesAndAreNeverKept() throws {
        let hub = makeHub()
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: try held(Key.shift))))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.sprint])
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shiftRight, flags: try held(Key.shift, Key.shiftRight))))
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: try held(Key.shiftRight))))
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [.sprint], "the right key still holds it")
        XCTAssertEqual(input.released, [])
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shiftRight)))
        XCTAssertEqual(hub.advance(by: frame).released, [.sprint])

        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.option, flags: try held(Key.option))))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.walkToggle])
        // Caps Lock changes the flags without being a key the game names.
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.capsLock, flags: try held(Key.option).union(.capsLock))))
        XCTAssertEqual(hub.advance(by: frame).down, [.walkToggle])
    }

    /// Each of the four keys is told from the other key of its pair, going down and coming up.
    @MainActor
    func testEachModifierKeyIsHeardByItsOwnMark() throws {
        var preferences = PlayPreferences.defaults
        preferences.bindings = try preferences.bindings
            .rebinding(.arenaReset, slot: 1, to: .key(.shiftRight), onConflict: .reject)
            .rebinding(.zoomIn, slot: 0, to: .key(.altRight), onConflict: .reject)
        let pairs: [(InputContext, UInt16, InputAction, UInt16, InputAction)] = [
            (.arena, Key.shift, .arenaDodge, Key.shiftRight, .arenaReset),
            (.world, Key.option, .walkToggle, Key.optionRight, .zoomIn),
        ]
        for (context, left, leftAction, right, rightAction) in pairs {
            for (first, firstAction, second, secondAction) in [(left, leftAction, right, rightAction),
                                                               (right, rightAction, left, leftAction)] {
                let hub = makeHub(in: context, preferences: preferences)
                let source = KeyboardMouseSource(hub: hub)
                var both = ActionSet()
                both.insert(firstAction)
                both.insert(secondAction)
                XCTAssertFalse(source.receive(try key(.flagsChanged, first, flags: try held(first))))
                XCTAssertEqual(hub.advance(by: frame).pressed, [firstAction], "\(first) alone")
                XCTAssertFalse(source.receive(try key(.flagsChanged, second, flags: try held(first, second))))
                var input = hub.advance(by: frame)
                XCTAssertEqual(input.pressed, [secondAction], "\(second) joins \(first)")
                XCTAssertEqual(input.down, both)
                XCTAssertFalse(source.receive(try key(.flagsChanged, first, flags: try held(second))))
                input = hub.advance(by: frame)
                XCTAssertEqual(input.released, [firstAction], "\(first) comes up, \(second) stays")
                XCTAssertEqual(input.down, [secondAction])
                XCTAssertFalse(source.receive(try key(.flagsChanged, second)))
                input = hub.advance(by: frame)
                XCTAssertEqual(input.released, [secondAction])
                XCTAssertEqual(input.down, [])
            }
        }
    }

    /// Events made by other programs may name the pair without marking the key. Then one key of the
    /// pair is known to be down and nothing more, and both are up once the pair is.
    @MainActor
    func testAModifierEventWithoutMarksStillPressesAndReleases() throws {
        let hub = makeHub(in: .arena)
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: .shift)))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.arenaDodge])
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shiftRight, flags: .shift)))
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: .shift)))
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.down, [.arenaDodge])
        XCTAssertEqual(input.pressed, [])
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shiftRight)))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.released, [.arenaDodge])
        XCTAssertEqual(input.down, [])
    }

    /// Left Shift is held through a Command chord, the right one joins it, the left one is let go.
    /// Nothing in that is a press of the left key, so nobody dodges.
    @MainActor
    func testAModifierHeldThroughAnInterruptionIsNotPressedByItsOwnRelease() throws {
        let hub = makeHub(in: .arena)
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: try held(Key.shift))))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.arenaDodge])

        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.command, flags: try held(Key.shift, Key.command))))
        XCTAssertEqual(hub.advance(by: frame).down, [], "the chord drops what was held")
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.command, flags: try held(Key.shift))))

        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shiftRight, flags: try held(Key.shift, Key.shiftRight))))
        XCTAssertEqual(hub.advance(by: frame).pressed, [], "the right Shift means nothing here")
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: try held(Key.shiftRight))))
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [], "a key coming up is not a press")
        XCTAssertEqual(input.down, [])
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shiftRight)))

        // Pressed for real, it dodges again.
        XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: try held(Key.shift))))
        input = hub.advance(by: frame)
        XCTAssertEqual(input.pressed, [.arenaDodge])
        XCTAssertEqual(input.down, [.arenaDodge])
    }

    @MainActor
    func testCommandAndControlTurnEveryKeyIntoAShortcut() throws {
        for (code, flag) in [(Key.command, NSEvent.ModifierFlags.command), (Key.commandRight, .command),
                             (Key.control, .control), (Key.controlRight, .control)] {
            let system = RecordingPointerSystem()
            let hub = makeHub(system: system)
            let source = KeyboardMouseSource(hub: hub)
            XCTAssertTrue(source.receive(try key(.keyDown, Key.w)))
            XCTAssertEqual(hub.advance(by: frame).down, [.moveForward])

            XCTAssertFalse(source.receive(try key(.flagsChanged, code, flags: flag)))
            XCTAssertEqual(system.calls, [.capture, .release], "\(code)")
            XCTAssertEqual(hub.advance(by: frame).down, [], "\(code)")
            XCTAssertFalse(source.receive(try key(.keyDown, Key.s, flags: flag)), "\(code)")
            XCTAssertFalse(source.receive(try key(.keyDown, Key.s, flags: flag, repeating: true)), "\(code)")
            XCTAssertFalse(source.receive(try key(.flagsChanged, Key.shift, flags: [flag, .shift])))
            XCTAssertEqual(hub.advance(by: frame).down, [], "\(code)")

            XCTAssertFalse(source.receive(try key(.flagsChanged, code, flags: .shift)))
            XCTAssertEqual(system.calls, [.capture, .release, .capture], "\(code)")
            XCTAssertEqual(hub.advance(by: frame).down, [], "\(code)")
            XCTAssertTrue(source.receive(try key(.keyDown, Key.a, flags: .shift)))
            XCTAssertEqual(hub.advance(by: frame).move, SIMD2(-1, 0), "\(code)")
        }
    }

    /// A key event carries the modifiers itself, so the hub hears of Command even if the change was missed.
    @MainActor
    func testAKeyReportedWithCommandFreesThePointerByItself() throws {
        let system = RecordingPointerSystem()
        let hub = makeHub(system: system)
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertFalse(source.receive(try key(.keyDown, Key.q, flags: .command)))
        XCTAssertEqual(system.calls, [.capture, .release])
        XCTAssertEqual(hub.advance(by: frame).pressed, [])
        XCTAssertTrue(source.receive(try key(.keyDown, Key.q)))
        XCTAssertEqual(system.calls, [.capture, .release, .capture])
        XCTAssertEqual(hub.advance(by: frame).pressed, [.cameraRecentre])
    }

    @MainActor
    func testMouseButtonsAreNamedByTheirNumber() throws {
        let hub = makeHub()
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertTrue(source.receive(try mouse(.otherMouseDown, button: 2)))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.cameraRecentre])
        XCTAssertTrue(source.receive(try mouse(.otherMouseUp, button: 2)))
        XCTAssertEqual(hub.advance(by: frame).released, [.cameraRecentre])

        var preferences = PlayPreferences.defaults
        let buttons: [(CGEventType, CGEventType, Int64, MouseButton)] = [
            (.leftMouseDown, .leftMouseUp, 0, .left), (.rightMouseDown, .rightMouseUp, 1, .right),
            (.otherMouseDown, .otherMouseUp, 3, .other4), (.otherMouseDown, .otherMouseUp, 4, .other5),
        ]
        for (down, up, number, button) in buttons {
            preferences.bindings = try PlayPreferences.defaults.bindings
                .rebinding(.interact, slot: 2, to: .mouse(button), onConflict: .reject)
            hub.apply(preferences)
            XCTAssertTrue(source.receive(try mouse(down, button: number)), "\(button)")
            XCTAssertEqual(hub.advance(by: frame).pressed, [.interact], "\(button)")
            XCTAssertTrue(source.receive(try mouse(up, button: number)), "\(button)")
            XCTAssertEqual(hub.advance(by: frame).released, [.interact], "\(button)")
        }
        XCTAssertFalse(source.receive(try mouse(.otherMouseDown, button: 5)), "a sixth button has no name")
    }

    @MainActor
    func testMovingTheMouseRightAndTowardsThePlayerLooksRightAndDown() throws {
        let hub = makeHub()
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertTrue(source.receive(try mouse(.mouseMoved, dx: 100, dy: 100)), "the pointer being parked")
        XCTAssertEqual(hub.advance(by: frame).lookRadians, .zero)

        // AppKit reports travel down the screen as positive.
        XCTAssertTrue(source.receive(try mouse(.mouseMoved, dx: 12, dy: 5)))
        var input = hub.advance(by: frame)
        XCTAssertEqual(input.lookRadians.x, 12 * 0.0035, accuracy: 1e-6)
        XCTAssertEqual(input.lookRadians.y, -5 * 0.0028, accuracy: 1e-6)

        // Holding a button while moving is still looking.
        for (type, button) in [(CGEventType.leftMouseDragged, Int64(0)), (.rightMouseDragged, 1), (.otherMouseDragged, 2)] {
            XCTAssertTrue(source.receive(try mouse(type, button: button, dx: -3, dy: -7)))
        }
        input = hub.advance(by: frame)
        XCTAssertEqual(input.lookRadians.x, -9 * 0.0035, accuracy: 1e-6)
        XCTAssertEqual(input.lookRadians.y, 21 * 0.0028, accuracy: 1e-6)
    }

    @MainActor
    func testTheWheelCountsNotchesAndSmoothScrollingCountsSixteenPointsAsOne() throws {
        let hub = makeHub()
        let source = KeyboardMouseSource(hub: hub)
        let notch = try wheel(.line, 3)
        XCTAssertFalse(notch.hasPreciseScrollingDeltas)
        XCTAssertTrue(source.receive(notch))
        XCTAssertEqual(hub.advance(by: frame).zoom, Float(notch.scrollingDeltaY))
        XCTAssertGreaterThan(notch.scrollingDeltaY, 0)

        let smooth = try wheel(.pixel, -48)
        XCTAssertTrue(smooth.hasPreciseScrollingDeltas)
        XCTAssertEqual(smooth.scrollingDeltaY, -48)
        XCTAssertTrue(source.receive(smooth))
        XCTAssertEqual(hub.advance(by: frame).zoom, -3)
    }

    /// The listener only speaks for one window, and only while that window is the one being typed into.
    @MainActor
    func testOnlyEventsOfItsOwnWindowAreHeardAndTheRestTravelOn() throws {
        let window = StandInWindow.offScreen(), elsewhere = StandInWindow.offScreen()
        window.hasKeyboard = true
        let hub = makeHub()
        let source = KeyboardMouseSource(hub: hub)
        let press = try key(.keyDown, Key.w, window: window.windowNumber)
        XCTAssertTrue(press.window === window)
        XCTAssertTrue(source.filter(press) === press, "not listening to any window yet")

        XCTAssertFalse(window.acceptsMouseMovedEvents)
        source.attach(to: window)
        XCTAssertTrue(window.acceptsMouseMovedEvents, "a window is only told about mouse travel when it asks")
        XCTAssertEqual(hub.advance(by: frame).pressed, [])

        XCTAssertNil(source.filter(press), "kept by the game")
        XCTAssertEqual(hub.advance(by: frame).pressed, [.moveForward])
        let unnamed = try key(.keyDown, Key.capsLock, window: window.windowNumber)
        XCTAssertTrue(source.filter(unnamed) === unnamed, "heard, not kept")
        let click = try XCTUnwrap(NSEvent.mouseEvent(
            with: .leftMouseDown, location: .zero, modifierFlags: [], timestamp: 0, windowNumber: window.windowNumber,
            context: nil, eventNumber: 0, clickCount: 1, pressure: 1))
        XCTAssertNil(source.filter(click), "the hidden pointer clicks nothing")

        // None of these is the game's to hear.
        let right = try key(.keyDown, Key.d, window: window.windowNumber)
        let strangers = [try key(.keyDown, Key.d, window: elsewhere.windowNumber), try key(.keyDown, Key.d)]
        for stranger in strangers {
            XCTAssertTrue(source.filter(stranger) === stranger, "an event for another window, or for none")
        }
        window.hasKeyboard = false
        XCTAssertTrue(source.filter(right) === right, "the window is not the one being typed into")
        window.hasKeyboard = true
        window.covering = elsewhere
        XCTAssertTrue(source.filter(right) === right, "a sheet is in front")
        window.covering = nil
        let field = NSTextView(frame: NSRect(x: 0, y: 0, width: 60, height: 20))
        window.contentView?.addSubview(field)
        XCTAssertTrue(window.makeFirstResponder(field))
        XCTAssertTrue(source.filter(right) === right, "text is being edited")
        XCTAssertTrue(window.makeFirstResponder(nil))
        XCTAssertEqual(hub.advance(by: frame).pressed, [], "and none of them was heard")

        XCTAssertNil(source.filter(right))
        XCTAssertEqual(hub.advance(by: frame).pressed, [.moveRight])

        source.detach()
        XCTAssertFalse(window.acceptsMouseMovedEvents, "the window is left as it was found")
        let later = try key(.keyDown, Key.a, window: window.windowNumber)
        XCTAssertTrue(source.filter(later) === later)
        XCTAssertEqual(hub.advance(by: frame).pressed, [])
    }

    @MainActor
    func testWithAFreePointerTheMouseIsLeftToTheInterface() throws {
        let hub = makeHub(in: .menu)
        let source = KeyboardMouseSource(hub: hub)
        XCTAssertFalse(source.receive(try mouse(.leftMouseDown)))
        XCTAssertFalse(source.receive(try mouse(.leftMouseUp)))
        XCTAssertFalse(source.receive(try mouse(.mouseMoved, dx: 4, dy: 4)))
        XCTAssertFalse(source.receive(try wheel(.line, 2)))
        hub.setContext(.world)
        let input = hub.advance(by: frame)
        XCTAssertEqual(input.lookRadians, .zero)
        XCTAssertEqual(input.zoom, 0)
        XCTAssertEqual(input.pressed, [])
    }
}
