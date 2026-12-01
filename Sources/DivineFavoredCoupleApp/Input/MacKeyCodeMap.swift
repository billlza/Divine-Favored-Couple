import GameKernel

/// The keys of a Mac keyboard by the position macOS reports for them.
/// Hardware key codes are written out in this file and nowhere else.
enum MacKeyCodeMap {
    /// The key at a hardware position, or `nil` where the game has no name for it (Caps Lock, Fn, the media keys).
    static func key(for code: UInt16) -> KeyCode? {
        keys[code]
    }

    /// Positions are those of the ANSI layout; a binding therefore follows the key, not the letter printed on it.
    private static let keys: [UInt16: KeyCode] = [
        0x00: .keyA, 0x01: .keyS, 0x02: .keyD, 0x03: .keyF, 0x04: .keyH, 0x05: .keyG, 0x06: .keyZ, 0x07: .keyX,
        0x08: .keyC, 0x09: .keyV, 0x0A: .intlBackslash, 0x0B: .keyB, 0x0C: .keyQ, 0x0D: .keyW, 0x0E: .keyE,
        0x0F: .keyR, 0x10: .keyY, 0x11: .keyT,
        0x12: .digit1, 0x13: .digit2, 0x14: .digit3, 0x15: .digit4, 0x16: .digit6, 0x17: .digit5, 0x18: .equal,
        0x19: .digit9, 0x1A: .digit7, 0x1B: .minus, 0x1C: .digit8, 0x1D: .digit0,
        0x1E: .bracketRight, 0x1F: .keyO, 0x20: .keyU, 0x21: .bracketLeft, 0x22: .keyI, 0x23: .keyP,
        0x24: .enter, 0x25: .keyL, 0x26: .keyJ, 0x27: .quote, 0x28: .keyK, 0x29: .semicolon, 0x2A: .backslash,
        0x2B: .comma, 0x2C: .slash, 0x2D: .keyN, 0x2E: .keyM, 0x2F: .period,
        0x30: .tab, 0x31: .space, 0x32: .backquote, 0x33: .backspace, 0x35: .escape,
        0x36: .metaRight, 0x37: .metaLeft, 0x38: .shiftLeft, 0x3A: .altLeft, 0x3B: .controlLeft,
        0x3C: .shiftRight, 0x3D: .altRight, 0x3E: .controlRight,
        0x41: .numpadDecimal, 0x43: .numpadMultiply, 0x45: .numpadAdd, 0x4B: .numpadDivide, 0x4C: .numpadEnter,
        0x4E: .numpadSubtract, 0x51: .numpadEqual,
        0x52: .numpad0, 0x53: .numpad1, 0x54: .numpad2, 0x55: .numpad3, 0x56: .numpad4, 0x57: .numpad5,
        0x58: .numpad6, 0x59: .numpad7, 0x5B: .numpad8, 0x5C: .numpad9,
        0x60: .f5, 0x61: .f6, 0x62: .f7, 0x63: .f3, 0x64: .f8, 0x65: .f9, 0x67: .f11, 0x6D: .f10, 0x6F: .f12,
        0x73: .home, 0x74: .pageUp, 0x75: .delete, 0x76: .f4, 0x77: .end, 0x78: .f2, 0x79: .pageDown, 0x7A: .f1,
        0x7B: .arrowLeft, 0x7C: .arrowRight, 0x7D: .arrowDown, 0x7E: .arrowUp,
    ]
}
