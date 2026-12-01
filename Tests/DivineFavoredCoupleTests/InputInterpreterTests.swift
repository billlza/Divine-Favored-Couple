import GameKernel
import simd
import XCTest

final class InputInterpreterTests: XCTestCase {
    private let frameTime: Float = 1.0 / 60
    private let yawRate: Float = 150 * .pi / 180
    private let pitchRate: Float = 92 * .pi / 180

    private func key(_ code: KeyCode) -> ButtonSource { .key(code) }

    private func press(_ source: ButtonSource, in context: InputContext) -> RawButtonEvent {
        RawButtonEvent(source: source, isDown: true, context: context)
    }

    private func release(_ source: ButtonSource, in context: InputContext) -> RawButtonEvent {
        RawButtonEvent(source: source, isDown: false, context: context)
    }

    private func input(
        _ events: [RawButtonEvent] = [], pointer: SIMD2<Float> = .zero, scroll: Float = 0,
        left: SIMD2<Float> = .zero, right: SIMD2<Float> = .zero, device: InputDeviceClass = .keyboardMouse
    ) -> RawInput {
        var raw = RawInput(activeDevice: device)
        for event in events { raw.append(event) }
        raw.pointerDelta = pointer
        raw.scroll = scroll
        raw.leftStick = left
        raw.rightStick = right
        return raw
    }

    private func makeInterpreter(look: LookSettings = .defaults, bindings: InputBindings = .defaults) -> InputInterpreter {
        InputInterpreter(bindings: bindings, look: look)
    }

    private func assertVector(
        _ value: SIMD2<Float>, _ expected: SIMD2<Float>, accuracy: Float = 1e-5,
        _ message: String = "", file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertEqual(value.x, expected.x, accuracy: accuracy, "x \(message)", file: file, line: line)
        XCTAssertEqual(value.y, expected.y, accuracy: accuracy, "y \(message)", file: file, line: line)
    }

    // MARK: - Buttons

    func testPressHoldAndReleaseProduceOneEdgeEach() {
        var interpreter = makeInterpreter()
        let first = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(first.context, .world)
        XCTAssertEqual(first.pressed, [.moveForward])
        XCTAssertEqual(first.down, [.moveForward])
        XCTAssertEqual(first.released, [])
        XCTAssertEqual(first.move, SIMD2(0, 1))
        XCTAssertFalse(first.moveIsAnalog)

        let held = interpreter.interpret(input(), context: .world, frameDelta: frameTime)
        XCTAssertEqual(held.pressed, [])
        XCTAssertEqual(held.down, [.moveForward])
        XCTAssertEqual(held.released, [])
        XCTAssertEqual(held.move, SIMD2(0, 1))

        let last = interpreter.interpret(input([release(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(last.pressed, [])
        XCTAssertEqual(last.down, [])
        XCTAssertEqual(last.released, [.moveForward])
        XCTAssertEqual(last.move, .zero)

        let idle = interpreter.interpret(input(), context: .world, frameDelta: frameTime)
        XCTAssertEqual(idle.released, [])
        XCTAssertEqual(idle.down, [])
    }

    func testATapInsideOneFrameSetsBothEdgesButNotDown() {
        var interpreter = makeInterpreter()
        let tap = interpreter.interpret(
            input([press(key(.keyF), in: .world), release(key(.keyF), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(tap.pressed, [.interact])
        XCTAssertEqual(tap.released, [.interact])
        XCTAssertEqual(tap.down, [])

        let again = interpreter.interpret(
            input([press(key(.keyF), in: .world), release(key(.keyF), in: .world), press(key(.keyF), in: .world)]),
            context: .world, frameDelta: frameTime)
        XCTAssertEqual(again.pressed, [.interact])
        XCTAssertEqual(again.released, [.interact])
        XCTAssertEqual(again.down, [.interact])
    }

    /// Legacy guarantee: W down, Up down, W up still walks forward, and the action reports one press and one release.
    func testTwoSourcesOfOneActionActAsOneButton() {
        var interpreter = makeInterpreter()
        let first = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(first.pressed, [.moveForward])
        let second = interpreter.interpret(input([press(key(.arrowUp), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(second.pressed, [])
        XCTAssertEqual(second.down, [.moveForward])
        let third = interpreter.interpret(input([release(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(third.released, [])
        XCTAssertEqual(third.down, [.moveForward])
        XCTAssertEqual(third.move, SIMD2(0, 1))
        let fourth = interpreter.interpret(input([release(key(.arrowUp), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(fourth.released, [.moveForward])
        XCTAssertEqual(fourth.move, .zero)
    }

    func testRepeatedDownEventsForAHeldSourceAreIgnored() {
        var interpreter = makeInterpreter()
        let first = interpreter.interpret(
            input([press(key(.keyF), in: .world), press(key(.keyF), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(first.pressed, [.interact])
        let repeated = interpreter.interpret(input([press(key(.keyF), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(repeated.pressed, [])
        XCTAssertEqual(repeated.down, [.interact])
        let released = interpreter.interpret(input([release(key(.keyF), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(released.released, [.interact])
        XCTAssertEqual(released.down, [])
    }

    func testMouseAndGamepadButtonsResolveLikeKeys() {
        var interpreter = makeInterpreter()
        let click = interpreter.interpret(input([press(.mouse(.left), in: .dialogue)]), context: .dialogue, frameDelta: frameTime)
        XCTAssertEqual(click.pressed, [.dialogueAdvance])
        var pad = makeInterpreter()
        let south = pad.interpret(input([press(.pad(.south), in: .world)], device: .gamepad), context: .world, frameDelta: frameTime)
        XCTAssertEqual(south.pressed, [.interact])
        XCTAssertEqual(south.device, .gamepad)
        XCTAssertEqual(click.device, .keyboardMouse)
        // Keys that only mean something in the arena stay silent on the road.
        var road = makeInterpreter()
        let combat = road.interpret(
            input([press(key(.keyJ), in: .world), press(key(.space), in: .world), press(key(.digit1), in: .world)]),
            context: .world, frameDelta: frameTime)
        XCTAssertEqual(combat.pressed, [])
        XCTAssertEqual(combat.down, [])
    }

    func testCustomBindingsAreUsed() throws {
        let bindings = try InputBindings.defaults.rebinding(.interact, slot: 0, to: key(.keyG), onConflict: .reject)
        var interpreter = makeInterpreter(bindings: bindings)
        let frame = interpreter.interpret(
            input([press(key(.keyG), in: .room), press(key(.keyF), in: .room)]), context: .room, frameDelta: frameTime)
        XCTAssertEqual(frame.pressed, [.interact])
        let released = interpreter.interpret(input([release(key(.keyF), in: .room)]), context: .room, frameDelta: frameTime)
        XCTAssertEqual(released.released, [], "KeyF no longer drives interact")
        XCTAssertEqual(released.down, [.interact])
    }

    // MARK: - Ownership

    func testAHeldPressDoesNotCrossIntoAnotherContextOrComeBack() {
        var interpreter = makeInterpreter()
        _ = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)

        // W would mean "menu up" here; the press belongs to the road.
        let menu = interpreter.interpret(input(), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(menu.down, [])
        XCTAssertEqual(menu.pressed, [])
        XCTAssertEqual(menu.released, [])
        let later = interpreter.interpret(input(), context: .menu, frameDelta: 1)
        XCTAssertEqual(later.pressed, [], "an orphaned press must not auto-repeat")

        // Back on the road the key is still physically down, but it has to be pressed again.
        let back = interpreter.interpret(input(), context: .world, frameDelta: frameTime)
        XCTAssertEqual(back.down, [])
        XCTAssertEqual(back.pressed, [])
        XCTAssertEqual(back.move, .zero)
        let still = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(still.down, [], "a repeat of the stale press changes nothing")
        XCTAssertEqual(still.move, .zero)

        let up = interpreter.interpret(input([release(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(up.released, [])
        let fresh = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(fresh.pressed, [.moveForward])
        XCTAssertEqual(fresh.move, SIMD2(0, 1))
    }

    /// Legacy guarantee: after a suspension, Up pressed in a menu and D pressed back on the road yields a move of (1, 0).
    func testSuspensionLeavesNoHeldKeys() {
        var interpreter = makeInterpreter()
        _ = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        interpreter.releaseAll()
        let menu = interpreter.interpret(input([press(key(.arrowUp), in: .menu)]), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(menu.pressed, [.menuUp])
        XCTAssertEqual(menu.down, [.menuUp])
        let road = interpreter.interpret(input([press(key(.keyD), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(road.move, SIMD2(1, 0))
        XCTAssertEqual(road.down, [.moveRight])
        XCTAssertEqual(road.pressed, [.moveRight])
        XCTAssertEqual(road.released, [])
    }

    func testAnEventStampedWithAnotherContextIsOrphaned() {
        var interpreter = makeInterpreter()
        // The key went down while the road still had focus; the menu opened before the frame was sampled.
        let opened = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(opened.pressed, [])
        XCTAssertEqual(opened.down, [])
        let held = interpreter.interpret(input(), context: .menu, frameDelta: 1)
        XCTAssertEqual(held.pressed, [])
        XCTAssertEqual(held.down, [])
        // Another down for the key, such as an auto-repeat that slipped through, is still the same dead press.
        let repeated = interpreter.interpret(input([press(key(.keyW), in: .menu)]), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(repeated.pressed, [])
        XCTAssertEqual(repeated.down, [])
        let up = interpreter.interpret(input([release(key(.keyW), in: .menu)]), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(up.released, [])
        let fresh = interpreter.interpret(input([press(key(.keyW), in: .menu)]), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(fresh.pressed, [.menuUp])

        // A release always ends the hold it belongs to, whatever the stamp says.
        var other = makeInterpreter()
        _ = other.interpret(input([press(key(.keyF), in: .world)]), context: .world, frameDelta: frameTime)
        let ended = other.interpret(input([release(key(.keyF), in: .menu)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(ended.released, [.interact])
        XCTAssertEqual(ended.down, [])
    }

    func testReleaseAllForgetsEveryHold() {
        var interpreter = makeInterpreter()
        _ = interpreter.interpret(
            input([press(key(.keyW), in: .world), press(key(.shiftLeft), in: .world)]), context: .world, frameDelta: frameTime)
        interpreter.releaseAll()
        let after = interpreter.interpret(input(), context: .world, frameDelta: frameTime)
        XCTAssertEqual(after.down, [])
        XCTAssertEqual(after.released, [])
        XCTAssertEqual(after.move, .zero)
        // The key-up that arrives once the window is active again refers to a hold that no longer exists.
        let stale = interpreter.interpret(input([release(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(stale.released, [])
        let fresh = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(fresh.pressed, [.moveForward])
        XCTAssertEqual(fresh.down, [.moveForward])
    }

    func testOverflowDropsTheFrameAndEveryHold() {
        var full = RawInput()
        for _ in 0..<RawInput.eventCapacity { full.append(press(key(.keyD), in: .world)) }
        XCTAssertEqual(RawInput.eventCapacity, 64)
        XCTAssertEqual(full.events.count, 64)
        XCTAssertEqual(full.overflow, 0)
        full.append(press(key(.keyS), in: .world))
        full.append(release(key(.keyS), in: .world))
        XCTAssertEqual(full.events.count, 64)
        XCTAssertEqual(full.overflow, 2)

        var interpreter = makeInterpreter()
        _ = interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime)
        full.pointerDelta = SIMD2(100, 0)
        full.scroll = 1
        let flooded = interpreter.interpret(full, context: .world, frameDelta: frameTime)
        XCTAssertEqual(flooded.pressed, [])
        XCTAssertEqual(flooded.released, [])
        XCTAssertEqual(flooded.down, [])
        XCTAssertEqual(flooded.move, .zero)
        assertVector(flooded.lookRadians, SIMD2(0.35, 0), "axes are levels and deltas; they do not depend on the lost events")
        XCTAssertEqual(flooded.zoom, 1)
        let after = interpreter.interpret(input(), context: .world, frameDelta: frameTime)
        XCTAssertEqual(after.down, [])
        let stale = interpreter.interpret(
            input([release(key(.keyW), in: .world), release(key(.keyD), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(stale.released, [])
        let fresh = interpreter.interpret(input([press(key(.keyD), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(fresh.pressed, [.moveRight])
        XCTAssertEqual(fresh.move, SIMD2(1, 0))
    }

    // MARK: - Movement

    func testDigitalMovementIsNormalisedAndOppositesCancel() {
        var interpreter = makeInterpreter()
        let diagonal = interpreter.interpret(
            input([press(key(.keyW), in: .world), press(key(.keyD), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(simd_length(diagonal.move), 1, accuracy: 1e-4)
        XCTAssertEqual(diagonal.move.x, diagonal.move.y, accuracy: 1e-6)
        XCTAssertGreaterThan(diagonal.move.x, 0.7)
        XCTAssertFalse(diagonal.moveIsAnalog)

        let cancelled = interpreter.interpret(input([press(key(.keyA), in: .world)]), context: .world, frameDelta: frameTime)
        assertVector(cancelled.move, SIMD2(0, 1))
        let both = interpreter.interpret(input([press(key(.keyS), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(both.move, .zero)
        XCTAssertEqual(both.down, [.moveForward, .moveBack, .moveLeft, .moveRight])

        var single = makeInterpreter()
        XCTAssertEqual(single.interpret(input([press(key(.arrowLeft), in: .room)]), context: .room, frameDelta: frameTime).move,
                       SIMD2(-1, 0))
        XCTAssertEqual(single.interpret(input([release(key(.arrowLeft), in: .room), press(key(.arrowDown), in: .room)]),
                                        context: .room, frameDelta: frameTime).move, SIMD2(0, -1))
    }

    func testStickMovementUsesARadialDeadZone() throws {
        var interpreter = makeInterpreter()
        func move(_ stick: SIMD2<Float>) -> InputFrame {
            interpreter.interpret(input(left: stick, device: .gamepad), context: .world, frameDelta: frameTime)
        }
        XCTAssertEqual(move(SIMD2(0.1, 0.1)).move, .zero)
        XCTAssertFalse(move(SIMD2(0.1, 0.1)).moveIsAnalog)
        // Halfway between the inner 0.15 and the outer 0.97.
        let half = move(SIMD2(0, 0.56))
        assertVector(half.move, SIMD2(0, 0.5))
        XCTAssertTrue(half.moveIsAnalog)
        assertVector(move(SIMD2(-0.56, 0)).move, SIMD2(-0.5, 0))
        assertVector(move(SIMD2(0, 1)).move, SIMD2(0, 1))
        assertVector(move(SIMD2(0, 0.98)).move, SIMD2(0, 1))
        // A square gate reports more than a unit vector in the corners.
        let corner = move(SIMD2(1, -1)).move
        XCTAssertEqual(simd_length(corner), 1, accuracy: 1e-5)
        XCTAssertEqual(corner.x, -corner.y, accuracy: 1e-6)

        var wide = makeInterpreter(look: try LookSettings(moveDeadZone: 0.40))
        XCTAssertEqual(wide.interpret(input(left: SIMD2(0, 0.39)), context: .world, frameDelta: frameTime).move, .zero)
    }

    func testTheLargerOfKeysAndStickDrivesMovement() {
        var interpreter = makeInterpreter()
        let keysWin = interpreter.interpret(
            input([press(key(.keyW), in: .world)], left: SIMD2(-0.56, 0)), context: .world, frameDelta: frameTime)
        XCTAssertEqual(keysWin.move, SIMD2(0, 1))
        XCTAssertFalse(keysWin.moveIsAnalog)
        let tie = interpreter.interpret(input(left: SIMD2(-1, 0)), context: .world, frameDelta: frameTime)
        XCTAssertEqual(tie.move, SIMD2(0, 1), "equal magnitudes keep the keys")
        XCTAssertFalse(tie.moveIsAnalog)
        let stickWins = interpreter.interpret(
            input([release(key(.keyW), in: .world)], left: SIMD2(-1, 0)), context: .world, frameDelta: frameTime)
        assertVector(stickWins.move, SIMD2(-1, 0))
        XCTAssertTrue(stickWins.moveIsAnalog)
    }

    func testContextsWithoutAMoveAxisReportNone() {
        for context in [InputContext.dialogue, .cinematic, .menu] {
            var interpreter = makeInterpreter()
            let frame = interpreter.interpret(
                input([press(key(.keyW), in: context)], left: SIMD2(1, 0)), context: context, frameDelta: frameTime)
            XCTAssertEqual(frame.move, .zero, "\(context)")
            XCTAssertFalse(frame.moveIsAnalog, "\(context)")
        }
        var arena = makeInterpreter()
        XCTAssertEqual(arena.interpret(input(left: SIMD2(1, 0)), context: .arena, frameDelta: frameTime).move, SIMD2(1, 0))
    }

    // MARK: - Look

    func testMouseLookIsScaledDirectlyWithoutSmoothing() {
        var interpreter = makeInterpreter()
        let right = interpreter.interpret(input(pointer: SIMD2(100, 0)), context: .world, frameDelta: frameTime)
        assertVector(right.lookRadians, SIMD2(0.35, 0))
        XCTAssertEqual(right.lookRate, .zero, "a mouse has no rate")
        let up = interpreter.interpret(input(pointer: SIMD2(0, 100)), context: .world, frameDelta: frameTime)
        assertVector(up.lookRadians, SIMD2(0, 0.28))
        let still = interpreter.interpret(input(), context: .world, frameDelta: frameTime)
        XCTAssertEqual(still.lookRadians, .zero, "nothing carries over into the next frame")
        // Frame time does not scale a pointer delta.
        let slow = interpreter.interpret(input(pointer: SIMD2(-10, -20)), context: .room, frameDelta: 0.25)
        assertVector(slow.lookRadians, SIMD2(-0.035, -0.056))
    }

    func testMouseSensitivityAndInversion() throws {
        var fast = makeInterpreter(look: try LookSettings(mouseSensitivity: 2))
        assertVector(fast.interpret(input(pointer: SIMD2(100, 100)), context: .world, frameDelta: frameTime).lookRadians,
                     SIMD2(0.70, 0.56))
        var slow = makeInterpreter(look: try LookSettings(mouseSensitivity: 0.25))
        assertVector(slow.interpret(input(pointer: SIMD2(100, 100)), context: .world, frameDelta: frameTime).lookRadians,
                     SIMD2(0.0875, 0.07))
        var inverted = makeInterpreter(look: try LookSettings(invertMouseY: true))
        assertVector(inverted.interpret(input(pointer: SIMD2(100, 100)), context: .world, frameDelta: frameTime).lookRadians,
                     SIMD2(0.35, -0.28))
        // Stick options leave the mouse alone.
        var stick = makeInterpreter(look: try LookSettings(stickSensitivity: 4, invertStickY: true, invertStickX: true))
        assertVector(stick.interpret(input(pointer: SIMD2(100, 100)), context: .world, frameDelta: frameTime).lookRadians,
                     SIMD2(0.35, 0.28))
    }

    func testOneFrameOfMouseTravelIsCapped() {
        var interpreter = makeInterpreter()
        let spike = interpreter.interpret(input(pointer: SIMD2(3000, 4000)), context: .world, frameDelta: frameTime)
        assertVector(spike.lookRadians, SIMD2(240 * 0.0035, 320 * 0.0028))
        let within = interpreter.interpret(input(pointer: SIMD2(240, 320)), context: .world, frameDelta: frameTime)
        assertVector(within.lookRadians, SIMD2(240 * 0.0035, 320 * 0.0028))
        let below = interpreter.interpret(input(pointer: SIMD2(-399, 0)), context: .world, frameDelta: frameTime)
        assertVector(below.lookRadians, SIMD2(-399 * 0.0035, 0))
        let negative = interpreter.interpret(input(pointer: SIMD2(0, -1000)), context: .world, frameDelta: frameTime)
        assertVector(negative.lookRadians, SIMD2(0, -400 * 0.0028))
    }

    func testStickLookFollowsTheResponseCurve() {
        var interpreter = makeInterpreter()
        func look(_ stick: SIMD2<Float>, dt: Float? = nil) -> InputFrame {
            interpreter.interpret(input(right: stick, device: .gamepad), context: .world, frameDelta: dt ?? frameTime)
        }
        XCTAssertEqual(look(SIMD2(0.08, 0.08)).lookRate, .zero)
        XCTAssertEqual(look(SIMD2(0.08, 0.08)).lookRadians, .zero)

        let full = look(SIMD2(1, 0))
        assertVector(full.lookRate, SIMD2(yawRate, 0))
        assertVector(full.lookRadians, SIMD2(yawRate * frameTime, 0), accuracy: 1e-6)
        _ = look(.zero)
        assertVector(look(SIMD2(0, -1)).lookRate, SIMD2(0, -pitchRate))
        _ = look(.zero)

        // Halfway between the inner 0.12 and the outer 0.95, shaped by the 1.7 exponent.
        let response = powf(0.5, 1.7)
        assertVector(look(SIMD2(0.535, 0)).lookRate, SIMD2(yawRate * response, 0))
        assertVector(look(SIMD2(0, 0.535)).lookRate, SIMD2(0, pitchRate * response))
        let diagonal = SIMD2<Float>(0.535, 0.535) / Float(2).squareRoot()
        assertVector(look(diagonal).lookRate, SIMD2(yawRate, pitchRate) * response / Float(2).squareRoot())

        // The frame's angle is the rate over the frame time.
        let slowFrame = look(SIMD2(0.535, 0), dt: 0.1)
        assertVector(slowFrame.lookRadians, SIMD2(yawRate * response * 0.1, 0), accuracy: 1e-6)
    }

    func testStickSensitivityAndInversion() throws {
        var fast = makeInterpreter(look: try LookSettings(stickSensitivity: 2))
        assertVector(fast.interpret(input(right: SIMD2(1, 0)), context: .world, frameDelta: frameTime).lookRate,
                     SIMD2(2 * yawRate, 0))
        var inverted = makeInterpreter(look: try LookSettings(invertStickY: true))
        assertVector(inverted.interpret(input(right: SIMD2(0, 1)), context: .world, frameDelta: frameTime).lookRate,
                     SIMD2(0, -pitchRate))
        var mirrored = makeInterpreter(look: try LookSettings(invertStickX: true))
        assertVector(mirrored.interpret(input(right: SIMD2(1, 0)), context: .world, frameDelta: frameTime).lookRate,
                     SIMD2(-yawRate, 0))
        var mouseOnly = makeInterpreter(look: try LookSettings(mouseSensitivity: 4, invertMouseY: true))
        assertVector(mouseOnly.interpret(input(right: SIMD2(0, 1)), context: .world, frameDelta: frameTime).lookRate,
                     SIMD2(0, pitchRate))
        var wide = makeInterpreter(look: try LookSettings(stickDeadZone: 0.40))
        XCTAssertEqual(wide.interpret(input(right: SIMD2(0.39, 0)), context: .world, frameDelta: frameTime).lookRate, .zero)
        // Mouse and stick add up within a frame.
        var both = makeInterpreter()
        let combined = both.interpret(input(pointer: SIMD2(100, 0), right: SIMD2(1, 0)), context: .world, frameDelta: 0.1)
        assertVector(combined.lookRadians, SIMD2(0.35 + yawRate * 0.1, 0))
        assertVector(combined.lookRate, SIMD2(yawRate, 0))
    }

    func testFullDeflectionTurnsFasterAfterAQuarterSecond() {
        var interpreter = makeInterpreter()
        func rate(_ stick: SIMD2<Float>) -> Float {
            interpreter.interpret(input(right: stick), context: .world, frameDelta: 0.1).lookRate.x
        }
        // Time counts from the first frame that saw the stick at the rim.
        XCTAssertEqual(rate(SIMD2(1, 0)), yawRate, accuracy: 1e-5)
        XCTAssertEqual(rate(SIMD2(1, 0)), yawRate, accuracy: 1e-5)
        XCTAssertEqual(rate(SIMD2(1, 0)), yawRate, accuracy: 1e-5)
        XCTAssertEqual(rate(SIMD2(1, 0)), 1.5 * yawRate, accuracy: 1e-5)
        XCTAssertEqual(rate(SIMD2(1, 0)), 1.5 * yawRate, accuracy: 1e-5)
        // Easing off resets the wait.
        XCTAssertLessThan(rate(SIMD2(0.9, 0)), yawRate)
        XCTAssertEqual(rate(SIMD2(1, 0)), yawRate, accuracy: 1e-5)
        XCTAssertEqual(rate(SIMD2(0.96, 0)), yawRate, accuracy: 1e-5)
        XCTAssertEqual(rate(SIMD2(1, 0)), yawRate, accuracy: 1e-5)
        XCTAssertEqual(rate(SIMD2(0, -1)), 0, accuracy: 1e-5)
        // The direction may change while the stick stays at the rim.
        XCTAssertEqual(rate(SIMD2(-1, 0)), -1.5 * yawRate, accuracy: 1e-5)

        // Leaving a context that looks around starts the wait again.
        var paused = makeInterpreter()
        for _ in 0..<4 { _ = paused.interpret(input(right: SIMD2(1, 0)), context: .world, frameDelta: 0.1) }
        XCTAssertEqual(paused.interpret(input(right: SIMD2(1, 0)), context: .world, frameDelta: 0.1).lookRate.x,
                       1.5 * yawRate, accuracy: 1e-5)
        XCTAssertEqual(paused.interpret(input(right: SIMD2(1, 0)), context: .dialogue, frameDelta: 0.1).lookRate, .zero)
        XCTAssertEqual(paused.interpret(input(right: SIMD2(1, 0)), context: .world, frameDelta: 0.1).lookRate.x,
                       yawRate, accuracy: 1e-5)
    }

    func testContextsWithoutALookAxisReportNone() {
        for context in [InputContext.dialogue, .cinematic, .menu] {
            var interpreter = makeInterpreter()
            let frame = interpreter.interpret(
                input(pointer: SIMD2(100, 100), right: SIMD2(1, 1)), context: context, frameDelta: frameTime)
            XCTAssertEqual(frame.lookRadians, .zero, "\(context)")
            XCTAssertEqual(frame.lookRate, .zero, "\(context)")
        }
    }

    // MARK: - Zoom

    func testZoomCombinesScrollAndHeldButtons() {
        var interpreter = makeInterpreter()
        XCTAssertEqual(interpreter.interpret(input(scroll: 2), context: .world, frameDelta: frameTime).zoom, 2)
        XCTAssertEqual(interpreter.interpret(input(scroll: -1.5), context: .world, frameDelta: frameTime).zoom, -1.5)
        XCTAssertEqual(interpreter.interpret(input(), context: .world, frameDelta: frameTime).zoom, 0)

        // Six notches per second while the button is held.
        let pressed = interpreter.interpret(input([press(.pad(.dpadUp), in: .world)]), context: .world, frameDelta: 0.5)
        XCTAssertEqual(pressed.zoom, 3, accuracy: 1e-5)
        XCTAssertEqual(pressed.down, [.zoomIn])
        let withScroll = interpreter.interpret(input(scroll: 1), context: .world, frameDelta: 0.25)
        XCTAssertEqual(withScroll.zoom, 2.5, accuracy: 1e-5)
        let both = interpreter.interpret(input([press(.pad(.dpadDown), in: .world)]), context: .world, frameDelta: 0.5)
        XCTAssertEqual(both.zoom, 0, accuracy: 1e-5)
        let out = interpreter.interpret(input([release(.pad(.dpadUp), in: .world)]), context: .world, frameDelta: 0.5)
        XCTAssertEqual(out.zoom, -3, accuracy: 1e-5)

        for context in InputContext.allCases where context != .world {
            var other = makeInterpreter()
            XCTAssertEqual(other.interpret(input(scroll: 2), context: context, frameDelta: frameTime).zoom, 0, "\(context)")
        }
    }

    // MARK: - Hostile numbers

    func testNonFiniteInputIsTreatedAsZeroPerComponent() {
        var interpreter = makeInterpreter()
        let pointer = interpreter.interpret(input(pointer: SIMD2(.nan, 100)), context: .world, frameDelta: frameTime)
        assertVector(pointer.lookRadians, SIMD2(0, 0.28))
        let infinite = interpreter.interpret(input(pointer: SIMD2(.infinity, -.infinity)), context: .world, frameDelta: frameTime)
        XCTAssertEqual(infinite.lookRadians, .zero)

        let stick = interpreter.interpret(input(left: SIMD2(.nan, 1), right: SIMD2(1, .infinity)), context: .world, frameDelta: frameTime)
        assertVector(stick.move, SIMD2(0, 1))
        assertVector(stick.lookRate, SIMD2(yawRate, 0))
        let broken = interpreter.interpret(
            input(left: SIMD2(-.infinity, .nan), right: SIMD2(.nan, .nan)), context: .world, frameDelta: frameTime)
        XCTAssertEqual(broken.move, .zero)
        XCTAssertEqual(broken.lookRate, .zero)
        XCTAssertEqual(broken.lookRadians, .zero)

        XCTAssertEqual(interpreter.interpret(input(scroll: .nan), context: .world, frameDelta: frameTime).zoom, 0)
        XCTAssertEqual(interpreter.interpret(input(scroll: .infinity), context: .world, frameDelta: frameTime).zoom, 0)
    }

    func testNonFiniteOrNegativeFrameTimeCountsAsNoTime() {
        for frameDelta: Float in [.nan, .infinity, -.infinity, -0.5] {
            var interpreter = makeInterpreter()
            let frame = interpreter.interpret(
                input([press(.pad(.dpadUp), in: .world)], pointer: SIMD2(100, 0), right: SIMD2(1, 0)),
                context: .world, frameDelta: frameDelta)
            XCTAssertEqual(frame.zoom, 0, "\(frameDelta)")
            assertVector(frame.lookRadians, SIMD2(0.35, 0), "\(frameDelta)")
            assertVector(frame.lookRate, SIMD2(yawRate, 0), "\(frameDelta)")

            var menu = makeInterpreter()
            _ = menu.interpret(input([press(key(.arrowDown), in: .menu)]), context: .menu, frameDelta: frameTime)
            XCTAssertEqual(menu.interpret(input(), context: .menu, frameDelta: frameDelta).pressed, [], "\(frameDelta)")
            XCTAssertEqual(menu.interpret(input(), context: .menu, frameDelta: 0.39).pressed, [], "\(frameDelta)")
            XCTAssertEqual(menu.interpret(input(), context: .menu, frameDelta: 0.02).pressed, [.menuDown], "\(frameDelta)")
        }
    }

    func testAStalledFrameCountsAsOneSecondAtMost() {
        for frameDelta: Float in [1, 30, 1e30, .greatestFiniteMagnitude] {
            var interpreter = makeInterpreter()
            let frame = interpreter.interpret(
                input([press(.pad(.dpadUp), in: .world)], right: SIMD2(0.535, 0)), context: .world, frameDelta: frameDelta)
            XCTAssertEqual(frame.zoom, 6, accuracy: 1e-5, "\(frameDelta)")
            assertVector(frame.lookRadians, SIMD2(yawRate * powf(0.5, 1.7), 0), "\(frameDelta)")

            var menu = makeInterpreter()
            _ = menu.interpret(input([press(key(.arrowDown), in: .menu)]), context: .menu, frameDelta: frameTime)
            XCTAssertEqual(menu.interpret(input(), context: .menu, frameDelta: frameDelta).pressed, [.menuDown], "\(frameDelta)")
            // Held for one second, so the next repeat is due at 1.1 s.
            XCTAssertEqual(menu.interpret(input(), context: .menu, frameDelta: 0.09).pressed, [], "\(frameDelta)")
            XCTAssertEqual(menu.interpret(input(), context: .menu, frameDelta: 0.02).pressed, [.menuDown], "\(frameDelta)")
        }
    }

    // MARK: - Menus

    func testHeldMenuDirectionsRepeatAfterFourTenthsThenEveryTenth() {
        var interpreter = makeInterpreter()
        func advance(_ seconds: Float) -> ActionSet {
            interpreter.interpret(input(), context: .menu, frameDelta: seconds).pressed
        }
        let first = interpreter.interpret(input([press(key(.arrowDown), in: .menu)]), context: .menu, frameDelta: 0.3)
        XCTAssertEqual(first.pressed, [.menuDown], "the frame that delivers the press does not count towards the delay")
        XCTAssertEqual(advance(0.39), [])   // 0.39 s held
        XCTAssertEqual(advance(0.02), [.menuDown])   // 0.41
        XCTAssertEqual(advance(0.08), [])   // 0.49
        XCTAssertEqual(advance(0.02), [.menuDown])   // 0.51
        XCTAssertEqual(advance(0.08), [])   // 0.59
        XCTAssertEqual(advance(0.02), [.menuDown])   // 0.61
        // A long frame yields one repeat and no backlog; the next one comes a full interval later.
        XCTAssertEqual(advance(0.36), [.menuDown])   // 0.97
        XCTAssertEqual(advance(0.09), [])   // 1.06
        XCTAssertEqual(advance(0.02), [.menuDown])   // 1.08
        XCTAssertEqual(advance(0.08), [])   // 1.16
        XCTAssertEqual(advance(0.02), [.menuDown])   // 1.18: back to a steady tenth after 1.07
        let released = interpreter.interpret(input([release(key(.arrowDown), in: .menu)]), context: .menu, frameDelta: 0.5)
        XCTAssertEqual(released.released, [.menuDown])
        XCTAssertEqual(released.pressed, [])
        XCTAssertEqual(advance(1), [])

        // A new press starts a new delay.
        _ = interpreter.interpret(input([press(key(.keyS), in: .menu)]), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(advance(0.39), [])
        XCTAssertEqual(advance(0.02), [.menuDown])
    }

    func testOnlyDirectionsRepeatAndEachKeepsItsOwnClock() {
        var interpreter = makeInterpreter()
        _ = interpreter.interpret(
            input([press(key(.enter), in: .menu), press(key(.keyQ), in: .menu), press(key(.arrowRight), in: .menu)]),
            context: .menu, frameDelta: frameTime)
        let early = interpreter.interpret(input([press(key(.arrowUp), in: .menu)]), context: .menu, frameDelta: 0.2)
        XCTAssertEqual(early.pressed, [.menuUp])
        // Right has been held for 0.41 s, up for 0.21 s; confirm and the tab key never repeat.
        XCTAssertEqual(interpreter.interpret(input(), context: .menu, frameDelta: 0.21).pressed, [.menuRight])
        XCTAssertEqual(interpreter.interpret(input(), context: .menu, frameDelta: 0.08).pressed, [])
        XCTAssertEqual(interpreter.interpret(input(), context: .menu, frameDelta: 0.03).pressed, [.menuRight])
        XCTAssertEqual(interpreter.interpret(input(), context: .menu, frameDelta: 0.07).pressed, [])
        XCTAssertEqual(interpreter.interpret(input(), context: .menu, frameDelta: 0.03).pressed, [.menuRight, .menuUp])
        let down = interpreter.interpret(input(), context: .menu, frameDelta: frameTime).down
        XCTAssertEqual(down, [.menuConfirm, .menuPreviousTab, .menuRight, .menuUp])
    }

    func testTheLeftStickStepsThroughMenusWithHysteresis() {
        var interpreter = makeInterpreter()
        func stick(_ value: SIMD2<Float>, dt: Float = 1.0 / 60) -> InputFrame {
            interpreter.interpret(input(left: value, device: .gamepad), context: .menu, frameDelta: dt)
        }
        XCTAssertEqual(stick(.zero).pressed, [])
        XCTAssertEqual(stick(SIMD2(0, 0.45)).pressed, [])
        let engaged = stick(SIMD2(0, 0.6))
        XCTAssertEqual(engaged.pressed, [.menuUp])
        XCTAssertEqual(engaged.down, [.menuUp])
        XCTAssertEqual(engaged.move, .zero)
        let eased = stick(SIMD2(0, 0.4))
        XCTAssertEqual(eased.pressed, [])
        XCTAssertEqual(eased.down, [.menuUp], "still engaged above the release threshold")
        XCTAssertEqual(eased.released, [])
        let letGo = stick(SIMD2(0, 0.3))
        XCTAssertEqual(letGo.released, [.menuUp])
        XCTAssertEqual(letGo.down, [])
        XCTAssertEqual(stick(SIMD2(0, 0.45)).pressed, [], "below the engage threshold")
        XCTAssertEqual(stick(SIMD2(0, 0.55)).pressed, [.menuUp])
        _ = stick(.zero)

        XCTAssertEqual(stick(SIMD2(-0.8, 0)).pressed, [.menuLeft])
        XCTAssertEqual(stick(SIMD2(0.8, 0)).pressed, [.menuRight])
        XCTAssertEqual(stick(SIMD2(0.8, 0)).released, [])
        let flipped = stick(SIMD2(0, -0.9))
        XCTAssertEqual(flipped.pressed, [.menuDown])
        XCTAssertEqual(flipped.released, [.menuRight])

        // A stick held over repeats like a key.
        XCTAssertEqual(stick(SIMD2(0, -0.9), dt: 0.39).pressed, [])
        XCTAssertEqual(stick(SIMD2(0, -0.9), dt: 0.02).pressed, [.menuDown])
        XCTAssertEqual(stick(SIMD2(0, -0.9), dt: 0.08).pressed, [])
        XCTAssertEqual(stick(SIMD2(0, -0.9), dt: 0.02).pressed, [.menuDown])

        // Stick and d-pad pushing the same way are one button.
        let pad = interpreter.interpret(
            input([press(.pad(.dpadDown), in: .menu)], left: SIMD2(0, -0.9), device: .gamepad), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(pad.pressed, [])
        let centred = interpreter.interpret(input(left: .zero, device: .gamepad), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(centred.released, [], "the d-pad still holds the direction")
        XCTAssertEqual(centred.down, [.menuDown])
        // ... whichever of the two came first.
        XCTAssertEqual(stick(SIMD2(0, -0.9)).pressed, [], "the d-pad already holds the direction")
        let lifted = interpreter.interpret(
            input([release(.pad(.dpadDown), in: .menu)], left: SIMD2(0, -0.9), device: .gamepad), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(lifted.released, [], "the stick still holds the direction")
        XCTAssertEqual(lifted.down, [.menuDown])
        XCTAssertEqual(stick(.zero).released, [.menuDown])

        var broken = makeInterpreter()
        _ = broken.interpret(input(), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(broken.interpret(input(left: SIMD2(.nan, .infinity)), context: .menu, frameDelta: frameTime).pressed, [])
        XCTAssertEqual(broken.interpret(input(left: SIMD2(-.infinity, 0)), context: .menu, frameDelta: frameTime).pressed, [])
    }

    func testAStickAlreadyDeflectedWhenAMenuOpensMustReturnFirst() {
        var interpreter = makeInterpreter()
        _ = interpreter.interpret(input(device: .gamepad), context: .world, frameDelta: frameTime)
        let walking = interpreter.interpret(input(left: SIMD2(0, 1), device: .gamepad), context: .world, frameDelta: frameTime)
        assertVector(walking.move, SIMD2(0, 1))
        XCTAssertEqual(walking.pressed, [], "the stick never presses menu directions on the road")
        XCTAssertEqual(walking.down, [])

        let opened = interpreter.interpret(input(left: SIMD2(0, 1), device: .gamepad), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(opened.pressed, [])
        XCTAssertEqual(opened.down, [])
        XCTAssertEqual(interpreter.interpret(input(left: SIMD2(0, 1)), context: .menu, frameDelta: 1).pressed, [])
        XCTAssertEqual(interpreter.interpret(input(left: SIMD2(0, 0.4)), context: .menu, frameDelta: frameTime).pressed, [])
        XCTAssertEqual(interpreter.interpret(input(left: SIMD2(0, 0.9)), context: .menu, frameDelta: frameTime).pressed, [],
                       "it has not been back below the release threshold yet")
        XCTAssertEqual(interpreter.interpret(input(left: SIMD2(0, 0.2)), context: .menu, frameDelta: frameTime).pressed, [])
        XCTAssertEqual(interpreter.interpret(input(left: SIMD2(0, 0.9)), context: .menu, frameDelta: frameTime).pressed, [.menuUp])

        // The same holds after a suspension.
        interpreter.releaseAll()
        let resumed = interpreter.interpret(input(left: SIMD2(0, 0.9)), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(resumed.pressed, [])
        XCTAssertEqual(resumed.down, [])
        _ = interpreter.interpret(input(left: .zero), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(interpreter.interpret(input(left: SIMD2(0, 0.9)), context: .menu, frameDelta: frameTime).pressed, [.menuUp])

        // Leaving the menu with the stick held resumes analogue movement at once: an axis is a level, not a press.
        let closed = interpreter.interpret(input(left: SIMD2(0, 0.9)), context: .world, frameDelta: frameTime)
        XCTAssertGreaterThan(closed.move.y, 0.9)
        XCTAssertEqual(closed.released, [])
    }

    // MARK: - Keyboard and mouse apart from the pad

    func testReleasingKeyboardAndMouseLeavesWhatThePadHolds() {
        var interpreter = makeInterpreter()
        let held = interpreter.interpret(
            input([press(key(.keyW), in: .world), press(.mouse(.middle), in: .world), press(.pad(.east), in: .world)]),
            context: .world, frameDelta: frameTime)
        XCTAssertEqual(held.down, [.moveForward, .cameraRecentre, .sprint])

        interpreter.releaseKeyboardAndMouse()
        let after = interpreter.interpret(input(), context: .world, frameDelta: frameTime)
        XCTAssertEqual(after.down, [.sprint])
        XCTAssertEqual(after.released, [], "forgotten, not released")
        XCTAssertEqual(after.move, .zero)

        // The key's own release finds nothing to end; pressed again, it counts again.
        let lifted = interpreter.interpret(
            input([release(key(.keyW), in: .world), release(.mouse(.middle), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(lifted.released, [])
        XCTAssertEqual(lifted.down, [.sprint])
        XCTAssertEqual(interpreter.interpret(input([press(key(.keyW), in: .world)]), context: .world, frameDelta: frameTime).pressed,
                       [.moveForward])
        // The pad's release still ends its hold.
        let padUp = interpreter.interpret(input([release(.pad(.east), in: .world)]), context: .world, frameDelta: frameTime)
        XCTAssertEqual(padUp.released, [.sprint])
        XCTAssertEqual(padUp.down, [.moveForward])
    }

    func testReleasingKeyboardAndMouseLeavesAStickLeaningInAMenu() {
        var interpreter = makeInterpreter()
        _ = interpreter.interpret(input(device: .gamepad), context: .menu, frameDelta: frameTime)
        let leaning = interpreter.interpret(input(left: SIMD2(0, 0.9), device: .gamepad), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(leaning.pressed, [.menuUp])

        interpreter.releaseKeyboardAndMouse()
        let still = interpreter.interpret(input(left: SIMD2(0, 0.9), device: .gamepad), context: .menu, frameDelta: frameTime)
        XCTAssertEqual(still.down, [.menuUp])
        XCTAssertEqual(still.pressed, [])
        XCTAssertEqual(still.released, [])

        // Releasing everything, by contrast, waits for the stick to come back first.
        interpreter.releaseAll()
        XCTAssertEqual(interpreter.interpret(input(left: SIMD2(0, 0.9), device: .gamepad), context: .menu, frameDelta: frameTime).down,
                       [])
    }

    // MARK: - Dead zones as a test of the player's hand

    /// The question the hub asks to tell drift from a hand on a stick has the interpreter's own answer.
    func testTheDeadZoneTestAgreesWithWhatTheSticksMoveAndTurn() throws {
        for look in [LookSettings.defaults, try LookSettings(stickDeadZone: 0.31, moveDeadZone: 0.05)] {
            var values: [SIMD2<Float>] = [SIMD2(.nan, 0.3), SIMD2(0.2, .infinity), SIMD2(-.infinity, .nan), SIMD2(.nan, 0.01)]
            for step in -40...40 {
                let x = Float(step) / 40
                values += [SIMD2(x, 0), SIMD2(0, x), SIMD2(x, x) * 0.5, SIMD2(x * 0.3, -x * 0.2)]
            }
            for value in values {
                var mover = makeInterpreter(look: look)
                let moves = mover.interpret(input(left: value), context: .world, frameDelta: frameTime).move != .zero
                XCTAssertEqual(look.leftStickOutsideDeadZone(value), moves, "left \(value) \(look)")
                var turner = makeInterpreter(look: look)
                let turns = turner.interpret(input(right: value), context: .world, frameDelta: frameTime).lookRate != .zero
                XCTAssertEqual(look.rightStickOutsideDeadZone(value), turns, "right \(value) \(look)")
            }
        }
        // The default zones themselves, from either side.
        XCTAssertTrue(LookSettings.defaults.leftStickOutsideDeadZone(SIMD2(0, 0.16)))
        XCTAssertFalse(LookSettings.defaults.leftStickOutsideDeadZone(SIMD2(0.14, 0)))
        XCTAssertTrue(LookSettings.defaults.rightStickOutsideDeadZone(SIMD2(0.13, 0)))
        XCTAssertFalse(LookSettings.defaults.rightStickOutsideDeadZone(SIMD2(0, 0.11)))
    }
}
