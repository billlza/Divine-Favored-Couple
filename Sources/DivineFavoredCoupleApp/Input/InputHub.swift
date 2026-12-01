import GameKernel
import simd

/// What a change of the modifiers says about the key it names.
enum ModifierChange: Sendable {
    case pressed
    /// The key came up while the other key of its pair stays down.
    case released
    /// Neither key of the pair is down any more.
    case pairReleased
}

/// The controller the player was using went away. It stands until the play session has answered it and called
/// `InputHub.acknowledgeControllerLoss()`: when the player uses a controller again, or goes back to play from the pause
/// that asked for the controller back.
struct ControllerLoss: Equatable, Sendable {}

/// Gathers what the devices report between two frames and resolves it into one `InputFrame` per frame.
///
/// A button is stamped with the context that has focus when it goes down, so a press made in a menu can
/// never act in the world. Every keyboard and mouse call answers whether the game kept the event; one it did
/// not keep belongs to the rest of the interface. A controller has no events to keep: `GamepadSource` reads it
/// whole once per frame and reports it here.
@MainActor
final class InputHub {
    /// The modifier keys that can be buttons. Command and Control never are; `systemModifiers` hears of them.
    private static let modifierPairs: [[KeyCode]] = [[.shiftLeft, .shiftRight], [.altLeft, .altRight]]
    /// Pointer travel that takes the player back from the controller to the mouse, counted net since the
    /// controller was last used: a mouse nudged or a desk bumped comes to a few points, a hand moving the
    /// mouse comes to this much at once. It turns the view about five degrees at the default sensitivity.
    private static let deliberateTravel: Float = 24

    let pointer: PointerCapture
    private(set) var context: InputContext
    private(set) var preferences: PlayPreferences
    /// Which menu actions the game takes from the keyboard itself. Pages that still listen to keys on
    /// their own need theirs passed on; once every page reads its input here, the game takes them all.
    var takesInMenus: (InputAction) -> Bool = { _ in true }
    /// The device the player used last, for prompts and for every frame. A press on it, or a deliberate
    /// movement of it, makes a device the active one; letting go of something does not.
    private(set) var activeDevice = InputDeviceClass.keyboardMouse
    /// The controller in use went away and the play session has not answered it yet.
    private(set) var controllerLoss: ControllerLoss?
    /// How many times `releaseAll()` has forgotten everything held. A controller's buttons still down when it is next
    /// read after one have to be pressed again, as keys do; `GamepadSource` sees to that.
    private(set) var releaseAllCount = 0

    private var interpreter: InputInterpreter
    private var pending = RawInput()
    private var focus = HostFocus()
    /// Buttons whose press the game kept: their auto-repeat and their release stay with the game as well.
    private var kept: Set<ButtonSource> = []
    private var travelSincePad = SIMD2<Float>.zero
    /// Sticks held through a release of everything count again only once they have been seen inside their dead
    /// zones, as a button held through it counts again only once pressed again. A reading the framework did not
    /// refresh while the game was away therefore never walks the player, nor leans into a menu again.
    private var leftStickWaits = false
    private var rightStickWaits = false

    init(pointer: PointerCapture, preferences: PlayPreferences = .defaults, context: InputContext = .menu) {
        self.pointer = pointer
        self.preferences = preferences
        self.context = context
        interpreter = InputInterpreter(bindings: preferences.bindings, look: preferences.look)
    }

    // MARK: - Frame

    /// Resolves everything reported since the previous call. Call it once per frame, also when nothing happened.
    func advance(by frameDelta: Float) -> InputFrame {
        pending.activeDevice = activeDevice
        let frame = interpreter.interpret(pending, context: context, frameDelta: frameDelta)
        pending = RawInput()
        return frame
    }

    func setContext(_ next: InputContext) {
        guard next != context else { return }
        context = next
        reconcilePointer()
    }

    /// Settings are immutable inside the interpreter, so a change builds a new one. Whatever was held
    /// under the old bindings has to be pressed again.
    func apply(_ preferences: PlayPreferences) {
        self.preferences = preferences
        interpreter = InputInterpreter(bindings: preferences.bindings, look: preferences.look)
        releaseAll()
    }

    /// Takes the host's standing, every frame and whenever it changes.
    func synchronise(with focus: HostFocus) {
        let lostInput = self.focus.acceptsInput && !focus.acceptsInput
        let lostKeyboard = self.focus.allowsCapture && !focus.allowsCapture
        self.focus = focus
        if lostInput {
            // While another window or the system has the player, or the window changes to or from full screen, no
            // release of any device reaches the game.
            releaseAll()
        } else if lostKeyboard {
            releaseKeyboardAndMouse()
        }
        reconcilePointer()
    }

    /// Command and Control as the latest event reports them, ahead of the next frame's reading of the host.
    func systemModifiers(held: Bool) {
        guard held != focus.commandOrControlHeld else { return }
        var next = focus
        next.commandOrControlHeld = held
        synchronise(with: next)
    }

    /// Forgets everything held. A key that is still down has to be pressed again, and a stick that is still
    /// pushed has to come back to rest first.
    func releaseAll() {
        interpreter.releaseAll()
        pending = RawInput()
        kept.removeAll()
        leftStickWaits = true
        rightStickWaits = true
        releaseAllCount += 1
    }

    /// The play session has answered `controllerLoss`.
    func acknowledgeControllerLoss() {
        controllerLoss = nil
    }

    // MARK: - Controller

    /// A controller button went down. While the window takes no input it is nobody's.
    func padDown(_ button: GamepadButton) {
        guard focus.acceptsInput else { return }
        use(.gamepad)
        pending.append(RawButtonEvent(source: .pad(button), isDown: true, context: context))
    }

    func padUp(_ button: GamepadButton) {
        guard focus.acceptsInput else { return }
        pending.append(RawButtonEvent(source: .pad(button), isDown: false, context: context))
    }

    /// Both sticks as the controller reads now, +x right and +y up; they count for the next frame only.
    /// A stick that counts and is out of its dead zone, measured as the interpreter measures it, is the
    /// controller in use.
    func padSticks(left: SIMD2<Float>, right: SIMD2<Float>) {
        guard focus.acceptsInput else { return }
        let leftOut = preferences.look.leftStickOutsideDeadZone(left)
        let rightOut = preferences.look.rightStickOutsideDeadZone(right)
        if !leftOut { leftStickWaits = false }
        if !rightOut { rightStickWaits = false }
        if !leftStickWaits { pending.leftStick = left }
        if !rightStickWaits { pending.rightStick = right }
        if (leftOut && !leftStickWaits) || (rightOut && !rightStickWaits) { use(.gamepad) }
    }

    /// The controller that was being read has gone, after its source let go of everything it held.
    /// It is a loss only if the player was still using it.
    func padDisconnected() {
        guard activeDevice == .gamepad else { return }
        use(.keyboardMouse)
        controllerLoss = ControllerLoss()
    }

    // MARK: - Keyboard

    /// A key went down for the first time; auto-repeat is reported to `keepsRepeat(of:)` instead.
    @discardableResult
    func keyDown(_ code: UInt16) -> Bool {
        guard let key = MacKeyCodeMap.key(for: code) else { return false }
        return press(.key(key))
    }

    @discardableResult
    func keyUp(_ code: UInt16) -> Bool {
        guard let key = MacKeyCodeMap.key(for: code) else { return false }
        return lift(.key(key))
    }

    /// Auto-repeat is never input. It stays with the game when the first press did, or while the game has
    /// the whole keyboard, and is otherwise left to the page that is repeating on it.
    func keepsRepeat(of code: UInt16) -> Bool {
        guard let key = MacKeyCodeMap.key(for: code) else { return false }
        return kept.contains(.key(key)) || (context.capturesPointer && !focus.commandOrControlHeld)
    }

    /// One modifier key changed. It is reported like any other key and never kept from the interface.
    func modifierChanged(_ code: UInt16, _ change: ModifierChange) {
        guard let key = MacKeyCodeMap.key(for: code),
              let pair = Self.modifierPairs.first(where: { $0.contains(key) }) else { return }
        switch change {
        case .pressed: _ = press(.key(key))
        case .released: _ = lift(.key(key))
        case .pairReleased:
            // Neither key can be down, whichever one the event names.
            for member in pair { _ = lift(.key(member)) }
        }
    }

    // MARK: - Mouse

    /// Buttons, travel and the wheel are the game's only while it holds the pointer. A click or travel over a
    /// page still means the player has the mouse in hand. Whatever acts does so only while the window's events act.
    @discardableResult
    func mouseDown(_ button: MouseButton) -> Bool {
        guard pointer.isCaptured else {
            if focus.windowEventsAct { use(.keyboardMouse) }
            return false
        }
        return press(.mouse(button))
    }

    @discardableResult
    func mouseUp(_ button: MouseButton) -> Bool {
        lift(.mouse(button))
    }

    /// Pointer travel in points, +x right and +y up.
    @discardableResult
    func pointerMoved(by travel: SIMD2<Float>) -> Bool {
        guard pointer.isCaptured else {
            if focus.windowEventsAct { countTravel(travel) }
            return false
        }
        // The jump made by taking the pointer is passed over whether or not the travel acts.
        if pointer.admitsTravel(), focus.windowEventsAct {
            pending.pointerDelta += travel
            countTravel(travel)
        }
        return true
    }

    /// Wheel travel in notches; positive zooms in.
    @discardableResult
    func scrolled(by notches: Float) -> Bool {
        guard pointer.isCaptured else { return false }
        if focus.windowEventsAct { pending.scroll += notches }
        return true
    }

    // MARK: - Rules

    private func press(_ source: ButtonSource) -> Bool {
        // A chord with Command or Control is a shortcut, never a press of its last key, and it is the system's.
        guard !focus.commandOrControlHeld else { return false }
        // A press that acts on nothing, not even on the device in use, still goes wherever it would have gone, so that
        // its release follows it there.
        if focus.windowEventsAct {
            use(.keyboardMouse)
            pending.append(RawButtonEvent(source: source, isDown: true, context: context))
        }
        guard keeps(source) else { return false }
        kept.insert(source)
        return true
    }

    private func lift(_ source: ButtonSource) -> Bool {
        pending.append(RawButtonEvent(source: source, isDown: false, context: context))
        return kept.remove(source) != nil
    }

    private func keeps(_ source: ButtonSource) -> Bool {
        // While the game plays it owns every key it can name, bound or not.
        if context.capturesPointer { return true }
        guard let action = preferences.bindings.action(for: source, in: context) else { return false }
        return takesInMenus(action)
    }

    /// Command or Control went down: key-ups may go missing from now on, so the keyboard and the mouse let go
    /// of everything they hold or have still to report. A controller's releases always arrive, so it keeps both.
    private func releaseKeyboardAndMouse() {
        interpreter.releaseKeyboardAndMouse()
        kept.removeAll()
        pending.pointerDelta = .zero
        pending.scroll = 0
        // A frame that has already lost events forgets every hold, so its events no longer matter.
        guard pending.overflow == 0 else { return }
        var controller = RawInput()
        for event in pending.events where event.source.deviceClass == .gamepad { controller.append(event) }
        controller.leftStick = pending.leftStick
        controller.rightStick = pending.rightStick
        pending = controller
    }

    private func use(_ device: InputDeviceClass) {
        activeDevice = device
        travelSincePad = .zero
    }

    /// Travel over the game or over a page alike. A report that is not a pair of numbers says nothing.
    private func countTravel(_ travel: SIMD2<Float>) {
        guard activeDevice == .gamepad, travel.x.isFinite, travel.y.isFinite else { return }
        travelSincePad += travel
        if simd_length(travelSincePad) >= Self.deliberateTravel { use(.keyboardMouse) }
    }

    private func reconcilePointer() {
        pointer.reconcile(wanted: context.capturesPointer && focus.allowsCapture)
    }
}
