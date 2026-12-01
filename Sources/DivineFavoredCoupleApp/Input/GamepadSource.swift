import Combine
import Foundation
import GameController
import GameKernel
import simd

/// One reading of a controller: how far each button is pressed, 0...1, and both sticks, +x right and +y up.
struct GamepadState: Equatable, Sendable {
    var leftStick: SIMD2<Float>
    var rightStick: SIMD2<Float>
    /// A button that is not listed is at rest.
    private var travel: [GamepadButton: Float]

    init(travel: [GamepadButton: Float] = [:], leftStick: SIMD2<Float> = .zero, rightStick: SIMD2<Float> = .zero) {
        self.travel = travel
        self.leftStick = leftStick
        self.rightStick = rightStick
    }

    func travel(of button: GamepadButton) -> Float {
        travel[button] ?? 0
    }
}

extension GamepadState {
    /// The extended profile read by position: A is south, B east, X west and Y north on every controller
    /// family, whatever its labels say. Home belongs to the system and is not read.
    init(_ pad: GCExtendedGamepad) {
        var travel: [GamepadButton: Float] = [:]
        for button in GamepadButton.allCases {
            // A controller without stick presses or a View button has nothing there to press.
            travel[button] = Self.element(for: button, of: pad)?.value ?? 0
        }
        self.init(travel: travel,
                  leftStick: SIMD2(pad.leftThumbstick.xAxis.value, pad.leftThumbstick.yAxis.value),
                  rightStick: SIMD2(pad.rightThumbstick.xAxis.value, pad.rightThumbstick.yAxis.value))
    }

    private static func element(for button: GamepadButton, of pad: GCExtendedGamepad) -> GCControllerButtonInput? {
        switch button {
        case .south: pad.buttonA
        case .east: pad.buttonB
        case .west: pad.buttonX
        case .north: pad.buttonY
        case .leftShoulder: pad.leftShoulder
        case .rightShoulder: pad.rightShoulder
        case .leftTrigger: pad.leftTrigger
        case .rightTrigger: pad.rightTrigger
        case .leftStickPress: pad.leftThumbstickButton
        case .rightStickPress: pad.rightThumbstickButton
        case .dpadUp: pad.dpad.up
        case .dpadDown: pad.dpad.down
        case .dpadLeft: pad.dpad.left
        case .dpadRight: pad.dpad.right
        case .menu: pad.buttonMenu
        case .view: pad.buttonOptions
        }
    }
}

/// The controller in use at one moment, named by its identity.
struct GamepadReading: Equatable, Sendable {
    let controller: ObjectIdentifier
    let state: GamepadState
}

/// Where controllers come from: the GameController framework, or a test.
@MainActor
protocol GamepadSystem: AnyObject {
    /// The controller the player is using, if any can be read now. No other controller takes on its identity
    /// from the reading that names it until a later reading names another.
    func read() -> GamepadReading?
    /// Whether a controller is still attached. One that is no longer offered was put down or has gone.
    func isAttached(_ controller: ObjectIdentifier) -> Bool
    /// `handler` hears of every controller that goes away, as it goes.
    func watchDisconnections(_ handler: @escaping @MainActor (ObjectIdentifier) -> Void)
    /// `handler` hears of every controller that comes, as it comes, one that went and came back as itself included.
    func watchConnections(_ handler: @escaping @MainActor (ObjectIdentifier) -> Void)
}

/// Reads the controller in use once per frame and reports it to the hub as button edges and stick levels.
///
/// A frame reads every element of one controller at one moment, so its buttons and sticks always agree and
/// nothing a controller does arrives between frames to be ordered against the keyboard. The cost is that a
/// press and release that both fall between two readings are not seen. That matters most for a button the
/// system watches for a gesture, such as Options for a screenshot: the framework forwards a short press of it
/// late (see `GCControllerElement.SystemGestureState`).
@MainActor
final class GamepadSource {
    /// A button counts as pressed from half its travel and as let go below 35 percent of it. GameController
    /// calls a trigger pressed as soon as it leaves rest, so a finger resting on one would fire a skill; half a
    /// pull is deliberate, and the gap below it keeps a trigger held near that point from chattering. Digital
    /// buttons only read 0 or 1.
    private static let pressedFrom: Float = 0.5
    private static let releasedBelow: Float = 0.35

    private let hub: InputHub
    private let system: any GamepadSystem
    /// The controller read last. It stays the one in use, offered or not, until another is read or it has gone.
    private var controller: ObjectIdentifier?
    /// What `controller` holds, as reported to the hub.
    private var held: Set<GamepadButton> = []
    /// `controller` has been announced gone, and whatever it still reads until it stops being offered or is announced
    /// back is not the player's.
    private var departed = false
    /// The announcement waits for the next reading, so that it lands inside a frame like the rest of the controller.
    private var lossDue = false
    /// The hub's `releaseAllCount` as of the latest reading reported. A source starts with its hub, before anything
    /// was let go of.
    private var releasesSeen = 0

    init(hub: InputHub, system: any GamepadSystem) {
        self.hub = hub
        self.system = system
        system.watchDisconnections { [weak self] gone in self?.disconnected(gone) }
        system.watchConnections { [weak self] arrived in self?.connected(arrived) }
    }

    /// Reads the controller once. Call it once per frame, after the host's standing and before the frame is resolved.
    ///
    /// The framework may stop offering a controller, detach it and announce it gone in any order, so a controller
    /// in use has gone as soon as either is known: it was announced, or it is no longer offered and no longer attached.
    func poll() {
        let reading = system.read()
        if lossDue {
            lossDue = false
            letGo()
            hub.padDisconnected()
        }
        if departed {
            if reading?.controller == controller { return }
            // Gone for good: whatever is read from now on is a controller taken up, this one reconnected included.
            departed = false
            controller = nil
        }
        if let previous = controller, reading?.controller != previous {
            // No longer offered: put down for another controller, or gone before its departure was announced.
            letGo()
            if !system.isAttached(previous) {
                hub.padDisconnected()
                controller = nil
            }
        }
        guard let reading else { return }
        controller = reading.controller
        report(reading.state)
    }

    private func disconnected(_ gone: ObjectIdentifier) {
        guard gone == controller, !departed else { return }
        departed = true
        lossDue = true
    }

    /// Frames stop while the window is hidden, so a controller can go and come back as itself with no reading between.
    /// Back, it counts again from its next reading, with everything it held before let go of; its departure is still
    /// a loss when it was in use.
    private func connected(_ arrived: ObjectIdentifier) {
        if arrived == controller { departed = false }
    }

    private func report(_ state: GamepadState) {
        var next = held
        for button in GamepadButton.allCases {
            let travel = state.travel(of: button)
            if held.contains(button) {
                if travel < Self.releasedBelow { next.remove(button) }
            } else if travel >= Self.pressedFrom {
                next.insert(button)
            }
        }
        if releasesSeen != hub.releaseAllCount {
            // The hub has forgotten everything held since the latest reading, which can be long ago when no frame ran,
            // as while the window was hidden: what is held now has to be let go of and pressed again.
            releasesSeen = hub.releaseAllCount
        } else {
            // Presses go first: a button taking an action over from another in one reading keeps the action down.
            for button in GamepadButton.allCases where next.contains(button) && !held.contains(button) { hub.padDown(button) }
            for button in GamepadButton.allCases where held.contains(button) && !next.contains(button) { hub.padUp(button) }
        }
        held = next
        hub.padSticks(left: state.leftStick, right: state.rightStick)
    }

    private func letGo() {
        for button in GamepadButton.allCases where held.contains(button) { hub.padUp(button) }
        held.removeAll()
    }
}

/// Controllers as the GameController framework offers them.
///
/// The controller in use is `GCController.current`, the one the player touched last, so picking up another
/// controller hands the game over to it at once. It is read only through the extended profile, the one every
/// family with two sticks, a diamond of four buttons, two shoulders and two triggers offers, which is what the
/// bindings name. The framework forwards nothing to an application in the background (`shouldMonitorBackgroundEvents`
/// stays off), and the hub ignores the controller while the window takes no input.
@MainActor
final class GameControllerPads: GamepadSystem {
    private let current: () -> GCController?
    private let attached: () -> [GCController]
    private var observers: [AnyCancellable] = []
    /// The controller read last is kept alive, so that its identity cannot pass to another controller while
    /// the source still compares against it.
    private var lastRead: GCController?

    /// `current` and `attached` are the framework's own answers unless a test stands in for them.
    init(current: @escaping () -> GCController? = { GCController.current },
         attached: @escaping () -> [GCController] = { GCController.controllers() }) {
        self.current = current
        self.attached = attached
    }

    func read() -> GamepadReading? {
        // The framework may go on naming a controller current after it has been detached.
        guard let controller = current(), attached().contains(where: { $0 === controller }),
              let profile = controller.extendedGamepad else { return nil }
        lastRead = controller
        return GamepadReading(controller: ObjectIdentifier(controller), state: GamepadState(profile))
    }

    func isAttached(_ controller: ObjectIdentifier) -> Bool {
        attached().contains { ObjectIdentifier($0) == controller }
    }

    func watchDisconnections(_ handler: @escaping @MainActor (ObjectIdentifier) -> Void) {
        watch(.GCControllerDidDisconnect, handler)
    }

    /// A controller counts once the player touches it, which makes it current. The announcement matters for one that
    /// went and came back as itself before anything read it gone.
    func watchConnections(_ handler: @escaping @MainActor (ObjectIdentifier) -> Void) {
        watch(.GCControllerDidConnect, handler)
    }

    /// Hands `handler` the controller that each announcement of `name` names, on the main actor.
    private func watch(_ name: Notification.Name, _ handler: @escaping @MainActor (ObjectIdentifier) -> Void) {
        let token = NotificationCenter.default.addObserver(forName: name, object: nil, queue: .main) { note in
            guard let controller = note.object as? GCController else {
                // The framework names the controller in every connection and disconnection it announces. Without one
                // there is nothing to compare: a controller in use that has gone is still found gone once it is
                // detached, but one that came back as itself before any reading counts for nothing until it goes
                // again or another controller is read.
                assertionFailure("A controller announcement that names no controller: \(note)")
                return
            }
            let identity = ObjectIdentifier(controller)
            MainActor.assumeIsolated { handler(identity) }
        }
        observers.append(AnyCancellable { NotificationCenter.default.removeObserver(token) })
    }
}
