import Foundation
import simd

/// A button going down or up, stamped with the context that had focus at that moment.
public struct RawButtonEvent: Equatable, Sendable {
    public let source: ButtonSource
    public let isDown: Bool
    public let context: InputContext

    public init(source: ButtonSource, isDown: Bool, context: InputContext) {
        self.source = source
        self.isDown = isDown
        self.context = context
    }
}

/// What the devices reported since the previous frame. Axes use +x right and +y up or forward.
public struct RawInput: Equatable, Sendable {
    public static let eventCapacity = 64

    /// Button events in arrival order. Sources must not forward keyboard auto-repeat.
    public private(set) var events: [RawButtonEvent] = []
    /// Events that did not fit; a frame that lost events cannot be trusted about buttons.
    public private(set) var overflow = 0
    /// Pointer travel in points while the pointer is captured.
    public var pointerDelta = SIMD2<Float>.zero
    /// Scroll in wheel notches; positive zooms in.
    public var scroll: Float = 0
    public var leftStick = SIMD2<Float>.zero
    public var rightStick = SIMD2<Float>.zero
    public var activeDevice: InputDeviceClass

    public init(activeDevice: InputDeviceClass = .keyboardMouse) {
        self.activeDevice = activeDevice
    }

    public mutating func append(_ event: RawButtonEvent) {
        if events.count < Self.eventCapacity {
            events.append(event)
        } else {
            overflow += 1
        }
    }
}

/// One rendered frame of input in the game's own terms.
public struct InputFrame: Equatable, Sendable {
    public var context: InputContext
    /// +x right, +y forward, at most unit length.
    public var move = SIMD2<Float>.zero
    /// Whether `move` comes from a stick rather than from keys.
    public var moveIsAnalog = false
    /// The look angle for this frame: x turns right, y looks up.
    public var lookRadians = SIMD2<Float>.zero
    /// The look stick's angular velocity in radians per second; a pointer contributes none.
    public var lookRate = SIMD2<Float>.zero
    /// Zoom in notches; positive moves closer.
    public var zoom: Float = 0
    /// Actions held at the end of the frame.
    public var down = ActionSet()
    /// Actions that went down during the frame, including menu auto-repeat.
    public var pressed = ActionSet()
    public var released = ActionSet()
    public var device: InputDeviceClass

    public init(context: InputContext, device: InputDeviceClass = .keyboardMouse) {
        self.context = context
        self.device = device
    }
}

/// Resolves raw device input against the bindings and the current context.
///
/// A press belongs to the context it was made in. When the context changes, everything still held
/// is orphaned: it produces nothing in any context until it has been released and pressed again.
public struct InputInterpreter: Sendable {
    private enum Hold: Sendable {
        /// Pressed for this action in the current context.
        case action(InputAction)
        /// Physically down, but without meaning until it is pressed again.
        case inert
    }

    /// The left stick as a menu button for one direction.
    private enum Lean: Sendable {
        case idle, engaged
        /// Deflected before the menu could have asked for it; ignored until it comes back.
        case blocked
    }

    private struct RepeatClock: Sendable {
        var held: Float = 0
        var due: Float = InputInterpreter.repeatDelay
    }

    private static let directions: [(action: InputAction, axis: SIMD2<Float>)] = [
        (.menuUp, SIMD2(0, 1)), (.menuDown, SIMD2(0, -1)), (.menuLeft, SIMD2(-1, 0)), (.menuRight, SIMD2(1, 0)),
    ]
    private static let leanEngage: Float = 0.5
    private static let leanRelease: Float = 0.35
    private static let repeatDelay: Float = 0.40
    private static let repeatInterval: Float = 0.10
    private static let zoomNotchesPerSecond: Float = 6
    /// A frame never counts for more than this, so one stalled frame cannot swing the camera or flood a menu.
    private static let longestFrame: Float = 1

    private let bindings: InputBindings
    private var look: LookResponse
    private var context: InputContext?
    private var holds: [ButtonSource: Hold] = [:]
    private var leans = [Lean](repeating: .idle, count: InputInterpreter.directions.count)
    private var clocks = [RepeatClock](repeating: RepeatClock(), count: InputInterpreter.directions.count)

    public init(bindings: InputBindings, look: LookSettings) {
        self.bindings = bindings
        self.look = LookResponse(settings: look)
    }

    public mutating func interpret(_ raw: RawInput, context: InputContext, frameDelta: Float) -> InputFrame {
        let dt = frameDelta.isFinite && frameDelta > 0 ? min(frameDelta, Self.longestFrame) : 0
        if context != self.context {
            holds = holds.mapValues { _ in .inert }
            suspendAxes()
            self.context = context
        }

        var frame = InputFrame(context: context, device: raw.activeDevice)
        if raw.overflow > 0 {
            // Events were lost, so nothing that is known about the buttons can be trusted.
            holds.removeAll()
        } else {
            for event in raw.events { apply(event, in: context, to: &frame) }
        }
        if context == .menu { lean(finiteComponents(raw.leftStick), to: &frame) }
        frame.down = heldActions()
        repeatDirections(after: dt, in: &frame)

        let axes = context.axes
        if axes.contains(.move) {
            var keys = SIMD2<Float>(
                (frame.down.contains(.moveRight) ? 1 : 0) - (frame.down.contains(.moveLeft) ? 1 : 0),
                (frame.down.contains(.moveForward) ? 1 : 0) - (frame.down.contains(.moveBack) ? 1 : 0))
            if keys.x != 0, keys.y != 0 { keys = simd_normalize(keys) }
            let stick = look.move(raw.leftStick)
            if simd_length_squared(stick) > simd_length_squared(keys) {
                frame.move = stick
                frame.moveIsAnalog = true
            } else {
                frame.move = keys
            }
        }
        if axes.contains(.look) {
            frame.lookRate = look.stick(raw.rightStick, dt: dt)
            frame.lookRadians = look.mouse(raw.pointerDelta) + frame.lookRate * dt
        }
        if axes.contains(.zoom) {
            let held: Float = (frame.down.contains(.zoomIn) ? 1 : 0) - (frame.down.contains(.zoomOut) ? 1 : 0)
            frame.zoom = (raw.scroll.isFinite ? raw.scroll : 0) + held * Self.zoomNotchesPerSecond * dt
        }
        return frame
    }

    /// Forgets every hold. Call it whenever key-up events may have been missed, such as when the window
    /// loses focus; a key that is still down has to be pressed again.
    public mutating func releaseAll() {
        holds.removeAll()
        suspendAxes()
    }

    /// Forgets what keys and mouse buttons hold and leaves every controller hold, and the sticks, as they are:
    /// for when only keyboard and mouse releases may go missing, as while the system keeps key-ups from the game
    /// under Command or Control. A key or mouse button that is still down has to be pressed again.
    public mutating func releaseKeyboardAndMouse() {
        holds = holds.filter { $0.key.deviceClass == .gamepad }
    }

    private mutating func suspendAxes() {
        leans = leans.map { _ in .blocked }
        look.rest()
    }

    private mutating func apply(_ event: RawButtonEvent, in context: InputContext, to frame: inout InputFrame) {
        if event.isDown {
            // A source that is already down is an auto-repeat or a stale press.
            guard holds[event.source] == nil else { return }
            guard event.context == context, let action = bindings.action(for: event.source, in: context) else {
                holds[event.source] = .inert
                return
            }
            let wasDown = isDown(action)
            holds[event.source] = .action(action)
            if !wasDown { frame.pressed.insert(action) }
        } else {
            // A release ends its hold whatever context it is stamped with.
            guard case .action(let action) = holds.removeValue(forKey: event.source) else { return }
            if !isDown(action) { frame.released.insert(action) }
        }
    }

    private mutating func lean(_ stick: SIMD2<Float>, to frame: inout InputFrame) {
        for (index, direction) in Self.directions.enumerated() {
            let amount = simd_dot(stick, direction.axis)
            switch leans[index] {
            case .blocked:
                if amount < Self.leanRelease { leans[index] = .idle }
            case .idle:
                guard amount >= Self.leanEngage else { continue }
                let wasDown = isDown(direction.action)
                leans[index] = .engaged
                if !wasDown { frame.pressed.insert(direction.action) }
            case .engaged:
                guard amount < Self.leanRelease else { continue }
                leans[index] = .idle
                if !isDown(direction.action) { frame.released.insert(direction.action) }
            }
        }
    }

    /// Held menu directions press again after a delay and then at a steady interval.
    /// Only a context that lists them can hold them, so this needs no check of its own.
    private mutating func repeatDirections(after dt: Float, in frame: inout InputFrame) {
        for (index, direction) in Self.directions.enumerated() {
            guard frame.down.contains(direction.action), !frame.pressed.contains(direction.action) else {
                clocks[index] = RepeatClock()
                continue
            }
            clocks[index].held += dt
            guard clocks[index].held >= clocks[index].due else { continue }
            frame.pressed.insert(direction.action)
            clocks[index].due += Self.repeatInterval
            // A long frame yields one repeat, not a backlog; the next one is a full interval away.
            if clocks[index].due <= clocks[index].held { clocks[index].due = clocks[index].held + Self.repeatInterval }
        }
    }

    /// Two sources of one action count as one button: edges are reported when the first goes down and the last comes up.
    private func isDown(_ action: InputAction) -> Bool {
        heldActions().contains(action)
    }

    private func heldActions() -> ActionSet {
        var held = ActionSet()
        for hold in holds.values {
            if case .action(let action) = hold { held.insert(action) }
        }
        for (index, direction) in Self.directions.enumerated() where leans[index] == .engaged {
            held.insert(direction.action)
        }
        return held
    }
}
