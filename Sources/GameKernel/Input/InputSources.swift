import Foundation

/// A physical key, named by its W3C UI Events `code` so a binding survives a change of keyboard layout.
public enum KeyCode: String, CaseIterable, Sendable {
    case keyA = "KeyA", keyB = "KeyB", keyC = "KeyC", keyD = "KeyD", keyE = "KeyE", keyF = "KeyF", keyG = "KeyG"
    case keyH = "KeyH", keyI = "KeyI", keyJ = "KeyJ", keyK = "KeyK", keyL = "KeyL", keyM = "KeyM", keyN = "KeyN"
    case keyO = "KeyO", keyP = "KeyP", keyQ = "KeyQ", keyR = "KeyR", keyS = "KeyS", keyT = "KeyT", keyU = "KeyU"
    case keyV = "KeyV", keyW = "KeyW", keyX = "KeyX", keyY = "KeyY", keyZ = "KeyZ"
    case digit0 = "Digit0", digit1 = "Digit1", digit2 = "Digit2", digit3 = "Digit3", digit4 = "Digit4"
    case digit5 = "Digit5", digit6 = "Digit6", digit7 = "Digit7", digit8 = "Digit8", digit9 = "Digit9"
    case arrowUp = "ArrowUp", arrowDown = "ArrowDown", arrowLeft = "ArrowLeft", arrowRight = "ArrowRight"
    case space = "Space", enter = "Enter", tab = "Tab", escape = "Escape", backspace = "Backspace"
    case delete = "Delete", home = "Home", end = "End", pageUp = "PageUp", pageDown = "PageDown"
    case shiftLeft = "ShiftLeft", shiftRight = "ShiftRight", controlLeft = "ControlLeft", controlRight = "ControlRight"
    case altLeft = "AltLeft", altRight = "AltRight", metaLeft = "MetaLeft", metaRight = "MetaRight"
    case backquote = "Backquote", minus = "Minus", equal = "Equal", bracketLeft = "BracketLeft"
    case bracketRight = "BracketRight", backslash = "Backslash", semicolon = "Semicolon", quote = "Quote"
    case comma = "Comma", period = "Period", slash = "Slash", intlBackslash = "IntlBackslash"
    case f1 = "F1", f2 = "F2", f3 = "F3", f4 = "F4", f5 = "F5", f6 = "F6"
    case f7 = "F7", f8 = "F8", f9 = "F9", f10 = "F10", f11 = "F11", f12 = "F12"
    case numpad0 = "Numpad0", numpad1 = "Numpad1", numpad2 = "Numpad2", numpad3 = "Numpad3", numpad4 = "Numpad4"
    case numpad5 = "Numpad5", numpad6 = "Numpad6", numpad7 = "Numpad7", numpad8 = "Numpad8", numpad9 = "Numpad9"
    case numpadDecimal = "NumpadDecimal", numpadAdd = "NumpadAdd", numpadSubtract = "NumpadSubtract"
    case numpadMultiply = "NumpadMultiply", numpadDivide = "NumpadDivide", numpadEnter = "NumpadEnter"
    case numpadEqual = "NumpadEqual"
}

public enum MouseButton: String, CaseIterable, Sendable {
    case left = "MouseLeft", right = "MouseRight", middle = "MouseMiddle", other4 = "Mouse4", other5 = "Mouse5"
}

/// Buttons by position, so one binding fits every controller family.
public enum GamepadButton: String, CaseIterable, Sendable {
    case south = "PadSouth", east = "PadEast", west = "PadWest", north = "PadNorth"
    case leftShoulder = "PadLeftShoulder", rightShoulder = "PadRightShoulder"
    case leftTrigger = "PadLeftTrigger", rightTrigger = "PadRightTrigger"
    case leftStickPress = "PadLeftStick", rightStickPress = "PadRightStick"
    case dpadUp = "PadDpadUp", dpadDown = "PadDpadDown", dpadLeft = "PadDpadLeft", dpadRight = "PadDpadRight"
    case menu = "PadMenu", view = "PadView"
}

public enum InputDeviceClass: String, CaseIterable, Sendable { case keyboardMouse, gamepad }

/// Anything that can be pressed and released.
public enum ButtonSource: Hashable, Sendable {
    case key(KeyCode), mouse(MouseButton), pad(GamepadButton)

    /// The name used in the preferences file; unique across all three kinds.
    public var name: String {
        switch self {
        case .key(let code): code.rawValue
        case .mouse(let button): button.rawValue
        case .pad(let button): button.rawValue
        }
    }

    public init?(name: String) {
        if let code = KeyCode(rawValue: name) {
            self = .key(code)
        } else if let button = MouseButton(rawValue: name) {
            self = .mouse(button)
        } else if let button = GamepadButton(rawValue: name) {
            self = .pad(button)
        } else {
            return nil
        }
    }

    public var deviceClass: InputDeviceClass {
        switch self {
        case .key, .mouse: .keyboardMouse
        case .pad: .gamepad
        }
    }
}
