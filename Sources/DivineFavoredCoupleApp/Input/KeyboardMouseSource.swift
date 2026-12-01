import AppKit
import GameKernel
import IOKit.hidsystem

/// The application's one listener for keyboard and mouse events. It reports what happens in a single
/// window to the hub and lets everything the game does not keep travel on to that window.
@MainActor
final class KeyboardMouseSource {
    private static let events: NSEvent.EventTypeMask = [
        .keyDown, .keyUp, .flagsChanged,
        .leftMouseDown, .leftMouseUp, .rightMouseDown, .rightMouseUp, .otherMouseDown, .otherMouseUp,
        .mouseMoved, .leftMouseDragged, .rightMouseDragged, .otherMouseDragged, .scrollWheel,
    ]
    /// Trackpads and smooth wheels scroll in points; one notch of a stepped wheel is worth this many.
    private static let pointsPerNotch: Float = 16

    private let hub: InputHub
    private weak var window: NSWindow?
    private var monitor: Any?
    private var windowTrackedMouseMoves = false

    init(hub: InputHub) {
        self.hub = hub
    }

    func attach(to window: NSWindow) {
        detach()
        self.window = window
        // Without this a window is only told about the mouse while a button is down.
        windowTrackedMouseMoves = window.acceptsMouseMovedEvents
        window.acceptsMouseMovedEvents = true
        monitor = NSEvent.addLocalMonitorForEvents(matching: Self.events) { [weak self] event in
            guard let self else { return event }
            return self.filter(event)
        }
    }

    func detach() {
        if let monitor { NSEvent.removeMonitor(monitor) }
        monitor = nil
        window?.acceptsMouseMovedEvents = windowTrackedMouseMoves
        window = nil
    }

    /// What becomes of an event on its way to its window: nothing, when the game kept it.
    func filter(_ event: NSEvent) -> NSEvent? {
        guard concerns(event) else { return event }
        return receive(event) ? nil : event
    }

    /// Reports one event to the hub. The answer is whether the game kept it.
    func receive(_ event: NSEvent) -> Bool {
        switch event.type {
        case .keyDown:
            hub.systemModifiers(held: Self.systemModifierHeld(in: event))
            return event.isARepeat ? hub.keepsRepeat(of: event.keyCode) : hub.keyDown(event.keyCode)
        case .keyUp:
            return hub.keyUp(event.keyCode)
        case .flagsChanged:
            hub.systemModifiers(held: Self.systemModifierHeld(in: event))
            if let modifier = MacKeyCodeMap.key(for: event.keyCode).flatMap(Self.modifier) {
                hub.modifierChanged(event.keyCode, modifier.change(in: event.modifierFlags))
            }
            // The rest of the interface reads modifiers too.
            return false
        case .leftMouseDown, .rightMouseDown, .otherMouseDown:
            return Self.button(event.buttonNumber).map(hub.mouseDown) ?? false
        case .leftMouseUp, .rightMouseUp, .otherMouseUp:
            return Self.button(event.buttonNumber).map(hub.mouseUp) ?? false
        case .mouseMoved, .leftMouseDragged, .rightMouseDragged, .otherMouseDragged:
            // AppKit counts travel towards the bottom of the screen as positive; the game counts upwards.
            return hub.pointerMoved(by: SIMD2(Float(event.deltaX), -Float(event.deltaY)))
        case .scrollWheel:
            let travel = Float(event.scrollingDeltaY)
            return hub.scrolled(by: event.hasPreciseScrollingDeltas ? travel / Self.pointsPerNotch : travel)
        default:
            return false
        }
    }

    /// Events for another window, for a sheet over this one, or for a text field being edited are not the game's.
    private func concerns(_ event: NSEvent) -> Bool {
        guard let window, event.window === window, window.isKeyWindow, window.attachedSheet == nil else {
            return false
        }
        return !(window.firstResponder is NSTextView)
    }

    private static func systemModifierHeld(in event: NSEvent) -> Bool {
        !event.modifierFlags.isDisjoint(with: [.command, .control])
    }

    /// How one modifier key shows in the flags of an event.
    private struct Modifier {
        /// Set while either key of the pair is down.
        let pair: NSEvent.ModifierFlags
        /// The system's marks for this key and for the other key of the pair.
        let own: Int32
        let twin: Int32

        func change(in flags: NSEvent.ModifierFlags) -> ModifierChange {
            guard flags.contains(pair) else { return .pairReleased }
            let ownDown = flags.rawValue & UInt(own) != 0, twinDown = flags.rawValue & UInt(twin) != 0
            // A keyboard marks each key that is down. An event that carries no marks, as one made by
            // another program may, only says that one key of the pair is down.
            return ownDown || !twinDown ? .pressed : .released
        }
    }

    /// Shift and Option can be buttons of the game. Command and Control are only ever reported as held.
    private static func modifier(for key: KeyCode) -> Modifier? {
        switch key {
        case .shiftLeft: Modifier(pair: .shift, own: NX_DEVICELSHIFTKEYMASK, twin: NX_DEVICERSHIFTKEYMASK)
        case .shiftRight: Modifier(pair: .shift, own: NX_DEVICERSHIFTKEYMASK, twin: NX_DEVICELSHIFTKEYMASK)
        case .altLeft: Modifier(pair: .option, own: NX_DEVICELALTKEYMASK, twin: NX_DEVICERALTKEYMASK)
        case .altRight: Modifier(pair: .option, own: NX_DEVICERALTKEYMASK, twin: NX_DEVICELALTKEYMASK)
        default: nil
        }
    }

    private static func button(_ number: Int) -> MouseButton? {
        switch number {
        case 0: .left
        case 1: .right
        case 2: .middle
        case 3: .other4
        case 4: .other5
        default: nil
        }
    }
}
