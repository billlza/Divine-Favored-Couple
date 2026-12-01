import Foundation
import GameKernel
import simd
@testable import DivineFavoredCoupleApp

/// Controllers made up by a test. Whatever `reading` holds is what the next poll finds offered.
@MainActor
final class SyntheticGamepads: GamepadSystem {
    var reading: GamepadReading?
    /// How many times the controllers have been read.
    private(set) var reads = 0
    private var attached: Set<ObjectIdentifier> = []
    private var departures: (@MainActor (ObjectIdentifier) -> Void)?
    private var arrivals: (@MainActor (ObjectIdentifier) -> Void)?

    func read() -> GamepadReading? {
        reads += 1
        return reading
    }

    func isAttached(_ controller: ObjectIdentifier) -> Bool { attached.contains(controller) }

    func watchDisconnections(_ handler: @escaping @MainActor (ObjectIdentifier) -> Void) {
        departures = handler
    }

    func watchConnections(_ handler: @escaping @MainActor (ObjectIdentifier) -> Void) {
        arrivals = handler
    }

    /// `controller` is attached and the one in use, in this state, until the test says otherwise.
    func hold(_ controller: AnyObject, _ travel: [GamepadButton: Float] = [:],
              left: SIMD2<Float> = .zero, right: SIMD2<Float> = .zero) {
        attached.insert(ObjectIdentifier(controller))
        reading = GamepadReading(controller: ObjectIdentifier(controller),
                                 state: GamepadState(travel: travel, leftStick: left, rightStick: right))
    }

    /// The controller is detached and no longer offered; its departure has not been announced yet.
    func detach(_ controller: AnyObject) {
        let identity = ObjectIdentifier(controller)
        attached.remove(identity)
        if reading?.controller == identity { reading = nil }
    }

    /// Only the announcement, for a framework that announces a departure before or after it lets the controller go.
    func announceDeparture(of controller: AnyObject) {
        departures?(ObjectIdentifier(controller))
    }

    /// The controller is detached and its departure announced at once.
    func disconnect(_ controller: AnyObject) {
        detach(controller)
        announceDeparture(of: controller)
    }

    /// Only the announcement that a controller came.
    func announceArrival(of controller: AnyObject) {
        arrivals?(ObjectIdentifier(controller))
    }

    /// The controller is attached again as itself and the one in use, in this state, and its arrival announced at once.
    func reconnect(_ controller: AnyObject, _ travel: [GamepadButton: Float] = [:],
                   left: SIMD2<Float> = .zero, right: SIMD2<Float> = .zero) {
        hold(controller, travel, left: left, right: right)
        announceArrival(of: controller)
    }
}
