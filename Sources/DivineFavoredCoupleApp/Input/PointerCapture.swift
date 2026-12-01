import AppKit
import CoreGraphics

/// What the window and the application currently allow. Every field starts at the answer that frees the pointer.
struct HostFocus: Equatable, Sendable {
    var applicationActive = false
    var windowKey = false
    var windowMain = false
    var windowVisible = false
    var windowMiniaturised = false
    var sheetAttached = false
    /// Command and Control belong to the system and to the rest of the interface.
    var commandOrControlHeld = false
    var fullScreenTransition = false

    /// Whether the window has the player's attention: the application in front, the window its key and main
    /// window, on screen, and nothing over it. A change to or from full screen keeps the player here, and play goes
    /// on through it.
    var attended: Bool {
        applicationActive && windowKey && windowMain && windowVisible && !windowMiniaturised && !sheetAttached
    }

    /// Whether what the keyboard, the mouse and the controller report is the game's input: while the player is here
    /// and the window is not changing to or from full screen. A system chord takes only the keyboard and the mouse,
    /// which `allowsCapture` accounts for.
    var acceptsInput: Bool {
        attended && !fullScreenTransition
    }

    /// Whether what the keyboard and the mouse report through the window's own events acts in the game. Their source
    /// vets each event as it comes: it must be the window's, the window must be key, no sheet may be up and no text may
    /// be being edited. The standing held here can be a frame behind that, so it does not decide them. What the source
    /// cannot see is a change to or from full screen, during which nothing it reports acts.
    var windowEventsAct: Bool {
        !fullScreenTransition
    }

    /// The pointer may be held only while every condition is met; any single one frees it.
    var allowsCapture: Bool {
        acceptsInput && !commandOrControlHeld
    }
}

extension HostFocus {
    /// The standing of `window` at this moment. Full-screen transitions are only announced by notifications,
    /// so whoever observes them says whether one is running.
    @MainActor
    init(window: NSWindow, application: NSApplication, modifiers: NSEvent.ModifierFlags, fullScreenTransition: Bool) {
        applicationActive = application.isActive
        windowKey = window.isKeyWindow
        windowMain = window.isMainWindow
        windowVisible = window.isVisible && window.occlusionState.contains(.visible)
        windowMiniaturised = window.isMiniaturized
        sheetAttached = window.attachedSheet != nil
        commandOrControlHeld = !modifiers.isDisjoint(with: [.command, .control])
        self.fullScreenTransition = fullScreenTransition
    }
}

/// A system call that refused to take or return the pointer.
struct PointerFailure: Error, Equatable, Sendable {
    enum Step: String, CaseIterable, Sendable {
        case anchor, park, detach, hide, attach, show

        /// Whether the step belongs to giving the pointer back rather than to taking it.
        var returnsPointer: Bool { self == .attach || self == .show }
    }

    let step: Step
    /// The Quartz error code, or zero when there was no window to hold the pointer in.
    let code: Int32
}

/// What taking and returning the pointer does to the system.
@MainActor
protocol PointerSystem: AnyObject {
    /// Hides the pointer and stops it following the mouse. A refusal must leave the pointer free.
    func capture() throws(PointerFailure)
    /// Lets the pointer follow the mouse again and shows it.
    func release() throws(PointerFailure)
}

/// Keeps the system pointer in step with what the game wants at this moment.
///
/// It is level-triggered: `reconcile` is called every frame and after every event that can change the
/// answer, and acts only when the answer differs from what the system was last told.
@MainActor
final class PointerCapture {
    private let system: any PointerSystem
    private(set) var isCaptured = false
    /// The system's last refusal. It stands for as long as it explains the current state.
    private(set) var failure: PointerFailure?
    private var refused = false
    private var awaitingFirstTravel = false

    init(system: any PointerSystem) {
        self.system = system
    }

    func reconcile(wanted: Bool) {
        if wanted {
            if isCaptured {
                // Held and wanted: a release that was refused earlier explains nothing any more.
                failure = nil
                return
            }
            guard !refused else { return }
            do {
                try system.capture()
                isCaptured = true
                awaitingFirstTravel = true
            } catch {
                // The pointer stays free. Asking again every frame would get the same answer,
                // so the next attempt waits until the pointer has stopped being wanted once.
                refused = true
                failure = error
            }
        } else {
            refused = false
            guard isCaptured else {
                failure = nil
                return
            }
            do {
                try system.release()
                isCaptured = false
                failure = nil
            } catch {
                // The system still holds the pointer, so the next call tries again.
                failure = error
            }
        }
    }

    /// Whether a movement report is the player's hand. Nothing is while the pointer is free, and the first
    /// report after a capture is the jump made by taking the pointer.
    func admitsTravel() -> Bool {
        guard isCaptured else { return false }
        guard !awaitingFirstTravel else {
            awaitingFirstTravel = false
            return false
        }
        return true
    }
}

/// The Quartz calls that hold the pointer inside one window.
@MainActor
final class WindowPointerSystem: PointerSystem {
    weak var window: NSWindow?

    func capture() throws(PointerFailure) {
        guard let anchor else { throw PointerFailure(step: .anchor, code: 0) }
        // Parked inside the window, so that a click made while the pointer is hidden cannot land anywhere else.
        try Self.check(CGWarpMouseCursorPosition(anchor), .park)
        try Self.check(CGAssociateMouseAndMouseCursorPosition(0), .detach)
        do {
            try Self.check(CGDisplayHideCursor(CGMainDisplayID()), .hide)
        } catch {
            try Self.check(CGAssociateMouseAndMouseCursorPosition(1), .attach)
            throw error
        }
    }

    func release() throws(PointerFailure) {
        try Self.check(CGAssociateMouseAndMouseCursorPosition(1), .attach)
        try Self.check(CGDisplayShowCursor(CGMainDisplayID()), .show)
    }

    /// The middle of the content area in Quartz display coordinates, whose origin is the top left of the main display.
    private var anchor: CGPoint? {
        guard let window, let content = window.contentView, let main = NSScreen.screens.first else { return nil }
        let middle = content.convert(CGPoint(x: content.bounds.midX, y: content.bounds.midY), to: nil)
        let onScreen = window.convertPoint(toScreen: middle)
        return CGPoint(x: onScreen.x, y: main.frame.maxY - onScreen.y)
    }

    private static func check(_ result: CGError, _ step: PointerFailure.Step) throws(PointerFailure) {
        guard result == .success else { throw PointerFailure(step: step, code: result.rawValue) }
    }
}
