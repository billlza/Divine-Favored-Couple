import GameKernel
import XCTest

final class InputBufferTests: XCTestCase {
    private func frame(
        _ context: InputContext = .world, pressed: ActionSet = [], released: ActionSet = [], down: ActionSet = [],
        move: SIMD2<Float> = .zero, analog: Bool = false
    ) -> InputFrame {
        var frame = InputFrame(context: context)
        frame.pressed = pressed
        frame.released = released
        frame.down = down
        frame.move = move
        frame.moveIsAnalog = analog
        return frame
    }

    func testANeutralFrameCarriesNothing() {
        let neutral = InputFrame(context: .room, device: .gamepad)
        XCTAssertEqual(neutral.context, .room)
        XCTAssertEqual(neutral.device, .gamepad)
        XCTAssertEqual(InputFrame(context: .world).device, .keyboardMouse)
        XCTAssertEqual(neutral.move, .zero)
        XCTAssertFalse(neutral.moveIsAnalog)
        XCTAssertEqual(neutral.lookRadians, .zero)
        XCTAssertEqual(neutral.lookRate, .zero)
        XCTAssertEqual(neutral.zoom, 0)
        XCTAssertTrue(neutral.down.isEmpty && neutral.pressed.isEmpty && neutral.released.isEmpty)

        var buffer = InputBuffer(ticksPerSecond: 120)
        XCTAssertEqual(buffer.nextTick(), TickInput())
        XCTAssertFalse(buffer.consume(.interact))
    }

    func testEveryEdgeReachesExactlyOneTick() {
        var buffer = InputBuffer(ticksPerSecond: 120)
        buffer.ingest(frame(pressed: [.interact, .sprint], released: [.walkToggle], down: [.interact, .sprint],
                            move: SIMD2(0.25, -0.5), analog: true))
        let first = buffer.nextTick()
        XCTAssertEqual(first.pressed, [.interact, .sprint])
        XCTAssertEqual(first.released, [.walkToggle])
        XCTAssertEqual(first.down, [.interact, .sprint])
        XCTAssertEqual(first.move, SIMD2(0.25, -0.5))
        XCTAssertTrue(first.moveIsAnalog)
        for _ in 0..<5 {
            let later = buffer.nextTick()
            XCTAssertEqual(later.pressed, [], "an edge must not repeat in the frame's remaining ticks")
            XCTAssertEqual(later.released, [])
            XCTAssertEqual(later.down, [.interact, .sprint], "held state is level, not edge")
            XCTAssertEqual(later.move, SIMD2(0.25, -0.5))
            XCTAssertTrue(later.moveIsAnalog)
        }
        buffer.ingest(frame(released: [.interact], down: [.sprint]))
        let next = buffer.nextTick()
        XCTAssertEqual(next.pressed, [])
        XCTAssertEqual(next.released, [.interact])
        XCTAssertEqual(next.down, [.sprint])
        XCTAssertEqual(next.move, .zero)
        XCTAssertFalse(next.moveIsAnalog)
        XCTAssertEqual(buffer.nextTick().released, [])
    }

    func testEdgesWaitThroughFramesThatRunNoTick() {
        var buffer = InputBuffer(ticksPerSecond: 120)
        // At a high refresh rate several rendered frames can pass before the next fixed step.
        buffer.ingest(frame(pressed: [.interact], down: [.interact]))
        buffer.ingest(frame(pressed: [.cameraRecentre], down: [.interact, .cameraRecentre]))
        buffer.ingest(frame(released: [.cameraRecentre], down: [.interact], move: SIMD2(0, 1)))
        buffer.ingest(frame(down: [.interact], move: SIMD2(0, 1)))
        let tick = buffer.nextTick()
        XCTAssertEqual(tick.pressed, [.interact, .cameraRecentre])
        XCTAssertEqual(tick.released, [.cameraRecentre])
        XCTAssertEqual(tick.down, [.interact], "held state comes from the latest frame")
        XCTAssertEqual(tick.move, SIMD2(0, 1))
        XCTAssertEqual(buffer.nextTick().pressed, [])

        // A tap that begins and ends between two ticks is still seen once.
        buffer.ingest(frame(pressed: [.sprint], down: [.sprint]))
        buffer.ingest(frame(released: [.sprint]))
        let tap = buffer.nextTick()
        XCTAssertEqual(tap.pressed, [.sprint])
        XCTAssertEqual(tap.released, [.sprint])
        XCTAssertEqual(tap.down, [])
    }

    func testAPressCanBeConsumedOnceWithinTheWindow() {
        var buffer = InputBuffer(ticksPerSecond: 120)
        buffer.ingest(frame(pressed: [.interact], down: [.interact]))
        XCTAssertFalse(buffer.consume(.interact), "the press has not reached a tick yet")
        _ = buffer.nextTick()
        XCTAssertFalse(buffer.consume(.sprint))
        XCTAssertTrue(buffer.consume(.interact))
        XCTAssertFalse(buffer.consume(.interact), "one press, one use")

        // 0.15 s at 120 Hz is 18 ticks.
        buffer.ingest(frame(pressed: [.interact]))
        _ = buffer.nextTick()
        for _ in 0..<18 { _ = buffer.nextTick() }
        XCTAssertTrue(buffer.consume(.interact))

        buffer.ingest(frame(pressed: [.interact]))
        _ = buffer.nextTick()
        for _ in 0..<19 { _ = buffer.nextTick() }
        XCTAssertFalse(buffer.consume(.interact), "too old")

        // The window follows the tick rate.
        var slow = InputBuffer(ticksPerSecond: 60)
        slow.ingest(frame(pressed: [.interact]))
        _ = slow.nextTick()
        for _ in 0..<9 { _ = slow.nextTick() }
        XCTAssertTrue(slow.consume(.interact))
        slow.ingest(frame(pressed: [.interact]))
        _ = slow.nextTick()
        for _ in 0..<10 { _ = slow.nextTick() }
        XCTAssertFalse(slow.consume(.interact))

        // Between whole ticks the window rounds to the nearest: 0.15 s at 144 Hz is 21.6 ticks.
        var odd = InputBuffer(ticksPerSecond: 144)
        odd.ingest(frame(pressed: [.interact]))
        _ = odd.nextTick()
        for _ in 0..<22 { _ = odd.nextTick() }
        XCTAssertTrue(odd.consume(.interact))
        odd.ingest(frame(pressed: [.interact]))
        _ = odd.nextTick()
        for _ in 0..<23 { _ = odd.nextTick() }
        XCTAssertFalse(odd.consume(.interact))
    }

    func testTheWindowStartsWhenThePressReachesATick() {
        var buffer = InputBuffer(ticksPerSecond: 120)
        buffer.ingest(frame(pressed: [.interact]))
        for _ in 0..<40 { buffer.ingest(frame()) }
        _ = buffer.nextTick()
        for _ in 0..<18 { _ = buffer.nextTick() }
        XCTAssertTrue(buffer.consume(.interact))

        // A second press refreshes the window; each action keeps its own.
        buffer.ingest(frame(pressed: [.interact, .cameraRecentre]))
        _ = buffer.nextTick()
        for _ in 0..<12 { _ = buffer.nextTick() }
        buffer.ingest(frame(pressed: [.interact]))
        _ = buffer.nextTick()
        for _ in 0..<12 { _ = buffer.nextTick() }
        XCTAssertTrue(buffer.consume(.interact))
        XCTAssertFalse(buffer.consume(.cameraRecentre))
    }

    func testAContextChangeDropsWhatBelongedToTheOldContext() {
        var buffer = InputBuffer(ticksPerSecond: 120)
        buffer.ingest(frame(.world, pressed: [.interact], down: [.interact]))
        _ = buffer.nextTick()
        buffer.ingest(frame(.world, pressed: [.cameraRecentre], released: [.interact]))
        // The dialogue opens before either the pending edges or the buffered press are used.
        buffer.ingest(frame(.dialogue, pressed: [.dialogueAdvance], down: [.dialogueAdvance]))
        let tick = buffer.nextTick()
        XCTAssertEqual(tick.pressed, [.dialogueAdvance])
        XCTAssertEqual(tick.released, [])
        XCTAssertEqual(tick.down, [.dialogueAdvance])
        XCTAssertFalse(buffer.consume(.interact))
        XCTAssertFalse(buffer.consume(.cameraRecentre))
        XCTAssertTrue(buffer.consume(.dialogueAdvance))

        // Staying in one context keeps the buffered press.
        buffer.ingest(frame(.dialogue, pressed: [.dialogueSkip]))
        _ = buffer.nextTick()
        buffer.ingest(frame(.dialogue))
        _ = buffer.nextTick()
        XCTAssertTrue(buffer.consume(.dialogueSkip))
    }

    func testClearEmptiesEverything() {
        var buffer = InputBuffer(ticksPerSecond: 120)
        buffer.ingest(frame(pressed: [.interact], down: [.interact, .sprint], move: SIMD2(1, 0)))
        _ = buffer.nextTick()
        buffer.ingest(frame(pressed: [.cameraRecentre], released: [.sprint], down: [.interact], move: SIMD2(1, 0)))
        buffer.clear()
        XCTAssertEqual(buffer.nextTick(), TickInput())
        XCTAssertFalse(buffer.consume(.interact))
        XCTAssertFalse(buffer.consume(.cameraRecentre))
        // The buffer keeps working afterwards.
        buffer.ingest(frame(pressed: [.interact], down: [.interact]))
        XCTAssertEqual(buffer.nextTick(), TickInput(down: [.interact], pressed: [.interact]))
        XCTAssertTrue(buffer.consume(.interact))
    }
}
