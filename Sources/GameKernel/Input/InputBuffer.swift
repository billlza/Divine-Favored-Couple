import Foundation
import simd

/// The input one fixed simulation step works with.
public struct TickInput: Equatable, Sendable {
    public var move: SIMD2<Float>
    public var moveIsAnalog: Bool
    public var down: ActionSet
    public var pressed: ActionSet
    public var released: ActionSet

    public init(
        move: SIMD2<Float> = .zero, moveIsAnalog: Bool = false, down: ActionSet = [],
        pressed: ActionSet = [], released: ActionSet = []
    ) {
        self.move = move
        self.moveIsAnalog = moveIsAnalog
        self.down = down
        self.pressed = pressed
        self.released = released
    }
}

/// Carries input from rendered frames to fixed simulation steps.
///
/// A frame may run no step or several. Held state is repeated for every step, while each press or
/// release reaches exactly one step: the next one to run in the same context.
public struct InputBuffer: Sendable {
    /// How long a press stays available to `consume`, so a button pressed slightly early still counts.
    private static let preInputSeconds = 0.15

    private let preInputTicks: Int
    private var context: InputContext?
    private var held = TickInput()
    private var pressed = ActionSet()
    private var released = ActionSet()
    private var tick = 0
    private var pressTicks: [InputAction: Int] = [:]

    /// - Parameter ticksPerSecond: The rate of the fixed simulation step; must be positive.
    public init(ticksPerSecond: Int) {
        precondition(ticksPerSecond > 0, "The simulation steps a positive number of times per second")
        preInputTicks = Int((Self.preInputSeconds * Double(ticksPerSecond)).rounded())
    }

    /// Takes the frame's input. Edges and buffered presses of another context are dropped: they were meant for it.
    public mutating func ingest(_ frame: InputFrame) {
        if frame.context != context {
            clear()
            context = frame.context
        }
        held.move = frame.move
        held.moveIsAnalog = frame.moveIsAnalog
        held.down = frame.down
        pressed.formUnion(frame.pressed)
        released.formUnion(frame.released)
    }

    /// The input for the next simulation step.
    public mutating func nextTick() -> TickInput {
        tick += 1
        var input = held
        input.pressed = pressed
        input.released = released
        // Most steps carry no press and need no list of them.
        if !pressed.isEmpty {
            for action in pressed.actions { pressTicks[action] = tick }
        }
        pressed = []
        released = []
        return input
    }

    /// Uses up a recent press of `action`, if a step has seen one within the pre-input window.
    public mutating func consume(_ action: InputAction) -> Bool {
        guard let pressedAt = pressTicks.removeValue(forKey: action) else { return false }
        return tick - pressedAt <= preInputTicks
    }

    public mutating func clear() {
        held = TickInput()
        pressed = []
        released = []
        pressTicks.removeAll()
    }
}
