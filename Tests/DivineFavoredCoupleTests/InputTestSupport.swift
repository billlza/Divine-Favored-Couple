import AppKit
import Carbon.HIToolbox
import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

/// A pointer system that records what it was asked and refuses on request.
@MainActor
final class RecordingPointerSystem: PointerSystem {
    enum Call: Equatable { case capture, release }

    var captureRefusal: PointerFailure?
    var releaseRefusal: PointerFailure?
    private(set) var calls: [Call] = []

    func capture() throws(PointerFailure) {
        calls.append(.capture)
        if let captureRefusal { throw captureRefusal }
    }

    func release() throws(PointerFailure) {
        calls.append(.release)
        if let releaseRefusal { throw releaseRefusal }
    }
}

extension HostFocus {
    /// A frontmost, visible game window with nothing in its way.
    static let playing = HostFocus(applicationActive: true, windowKey: true, windowMain: true, windowVisible: true)

    /// Every single way of losing the pointer, by name.
    static let interruptions: [(name: String, focus: HostFocus)] = {
        func changed(_ name: String, _ change: (inout HostFocus) -> Void) -> (name: String, focus: HostFocus) {
            var focus = HostFocus.playing
            change(&focus)
            return (name, focus)
        }
        return [
            changed("the application is in the background") { $0.applicationActive = false },
            changed("another window has the keyboard") { $0.windowKey = false },
            changed("another window is the main one") { $0.windowMain = false },
            changed("the window is hidden") { $0.windowVisible = false },
            changed("the window is in the Dock") { $0.windowMiniaturised = true },
            changed("a sheet is up") { $0.sheetAttached = true },
            changed("Command or Control is held") { $0.commandOrControlHeld = true },
            changed("the window is changing to or from full screen") { $0.fullScreenTransition = true },
        ]
    }()
}

/// A window that is never shown and answers for its standing as a test says.
final class StandInWindow: NSWindow {
    var hasKeyboard = false, isFront = false, isShown = false, inDock = false
    var occlusion: NSWindow.OcclusionState = []
    var covering: NSWindow?

    override var isKeyWindow: Bool { hasKeyboard }
    override var isMainWindow: Bool { isFront }
    override var isVisible: Bool { isShown }
    override var isMiniaturized: Bool { inDock }
    override var occlusionState: NSWindow.OcclusionState { occlusion }
    override var attachedSheet: NSWindow? { covering }

    static func offScreen() -> StandInWindow {
        StandInWindow(contentRect: NSRect(x: 0, y: 0, width: 320, height: 200), styleMask: [.titled],
                      backing: .buffered, defer: false)
    }
}

/// The positions of the keys the tests press, under the names the system gives them.
enum Key {
    static let a = UInt16(kVK_ANSI_A), s = UInt16(kVK_ANSI_S), d = UInt16(kVK_ANSI_D), f = UInt16(kVK_ANSI_F)
    static let g = UInt16(kVK_ANSI_G), h = UInt16(kVK_ANSI_H), q = UInt16(kVK_ANSI_Q), w = UInt16(kVK_ANSI_W)
    static let e = UInt16(kVK_ANSI_E), r = UInt16(kVK_ANSI_R), o = UInt16(kVK_ANSI_O), u = UInt16(kVK_ANSI_U)
    static let i = UInt16(kVK_ANSI_I), l = UInt16(kVK_ANSI_L), j = UInt16(kVK_ANSI_J), k = UInt16(kVK_ANSI_K)
    static let m = UInt16(kVK_ANSI_M), comma = UInt16(kVK_ANSI_Comma)
    static let one = UInt16(kVK_ANSI_1), two = UInt16(kVK_ANSI_2), three = UInt16(kVK_ANSI_3), four = UInt16(kVK_ANSI_4)
    static let enter = UInt16(kVK_Return), tab = UInt16(kVK_Tab), space = UInt16(kVK_Space), escape = UInt16(kVK_Escape)
    static let command = UInt16(kVK_Command), commandRight = UInt16(kVK_RightCommand)
    static let shift = UInt16(kVK_Shift), shiftRight = UInt16(kVK_RightShift), capsLock = UInt16(kVK_CapsLock)
    static let option = UInt16(kVK_Option), optionRight = UInt16(kVK_RightOption)
    static let control = UInt16(kVK_Control), controlRight = UInt16(kVK_RightControl)
    static let left = UInt16(kVK_LeftArrow), right = UInt16(kVK_RightArrow)
    static let down = UInt16(kVK_DownArrow), up = UInt16(kVK_UpArrow)

    /// Every position a keyboard can report: the system's key codes are seven bits wide.
    static let positions = UInt16.min...UInt16(Int8.max)
}

@MainActor
func makeHub(in context: InputContext = .world, focus: HostFocus = .playing,
             system: RecordingPointerSystem = RecordingPointerSystem(),
             preferences: PlayPreferences = .defaults) -> InputHub {
    let hub = InputHub(pointer: PointerCapture(system: system), preferences: preferences, context: context)
    hub.synchronise(with: focus)
    return hub
}

/// Keeps every footstep it is handed, in order, instead of sounding it.
@MainActor
final class RecordingFootsteps: WalkSoundSink {
    private(set) var effects: [ChapterPerformance.Sound] = []

    func sound(_ effect: ChapterPerformance.Sound) { effects.append(effect) }

    struct Heard: Equatable {
        let footstep: Footstep
        let ground: Ground
    }

    private(set) var heard: [Heard] = []

    func sound(_ footstep: Footstep, on ground: Ground) {
        heard.append(Heard(footstep: footstep, ground: ground))
    }
}

/// A session whose pointer calls and footsteps are recorded and whose controllers are made up by the test, showing
/// `facts`: by default a playable game with nothing in front of the scene. Its host counts as attended from the first
/// frame that is run with an attended standing.
@MainActor
func makeSession(system: RecordingPointerSystem = RecordingPointerSystem(),
                 facts: PlayFacts = PlayFacts(canPlay: true),
                 gamepads: SyntheticGamepads = SyntheticGamepads(),
                 footsteps: RecordingFootsteps = RecordingFootsteps()) -> PlaySession {
    let session = PlaySession(pointer: system, gamepads: gamepads, sounds: footsteps)
    session.facts = facts
    return session
}

/// A game that has finished loading from an empty folder, which is removed when the test ends.
@MainActor
func makePlayableGame(for test: XCTestCase) async -> GameStateManager {
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    test.addTeardownBlock { try FileManager.default.removeItem(at: folder) }
    let game = GameStateManager(saveURL: folder.appendingPathComponent("save.json"), automaticallyLoad: false)
    await game.loadGame()
    return game
}
