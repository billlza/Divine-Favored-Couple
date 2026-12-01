import Carbon.HIToolbox
import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

final class MacKeyCodeMapTests: XCTestCase {
    func testEveryKeyTheGameNamesSitsAtExactlyOnePosition() {
        var positions: [KeyCode: [UInt16]] = [:]
        for code in UInt16.min...UInt16.max {
            if let key = MacKeyCodeMap.key(for: code) { positions[key, default: []].append(code) }
        }
        XCTAssertEqual(Set(positions.keys), Set(KeyCode.allCases))
        XCTAssertEqual(positions.count, 99)
        for key in KeyCode.allCases {
            XCTAssertEqual(positions[key]?.count, 1, key.rawValue)
        }
    }

    /// Checked against the system's own table of virtual key codes rather than a second copy of the numbers.
    func testPositionsAgreeWithTheSystemKeyCodes() {
        let system: [(Int, KeyCode)] = [
            (kVK_ANSI_A, .keyA), (kVK_ANSI_B, .keyB), (kVK_ANSI_C, .keyC), (kVK_ANSI_D, .keyD), (kVK_ANSI_E, .keyE),
            (kVK_ANSI_F, .keyF), (kVK_ANSI_G, .keyG), (kVK_ANSI_H, .keyH), (kVK_ANSI_I, .keyI), (kVK_ANSI_J, .keyJ),
            (kVK_ANSI_K, .keyK), (kVK_ANSI_L, .keyL), (kVK_ANSI_M, .keyM), (kVK_ANSI_N, .keyN), (kVK_ANSI_O, .keyO),
            (kVK_ANSI_P, .keyP), (kVK_ANSI_Q, .keyQ), (kVK_ANSI_R, .keyR), (kVK_ANSI_S, .keyS), (kVK_ANSI_T, .keyT),
            (kVK_ANSI_U, .keyU), (kVK_ANSI_V, .keyV), (kVK_ANSI_W, .keyW), (kVK_ANSI_X, .keyX), (kVK_ANSI_Y, .keyY),
            (kVK_ANSI_Z, .keyZ),
            (kVK_ANSI_0, .digit0), (kVK_ANSI_1, .digit1), (kVK_ANSI_2, .digit2), (kVK_ANSI_3, .digit3),
            (kVK_ANSI_4, .digit4), (kVK_ANSI_5, .digit5), (kVK_ANSI_6, .digit6), (kVK_ANSI_7, .digit7),
            (kVK_ANSI_8, .digit8), (kVK_ANSI_9, .digit9),
            (kVK_UpArrow, .arrowUp), (kVK_DownArrow, .arrowDown), (kVK_LeftArrow, .arrowLeft),
            (kVK_RightArrow, .arrowRight),
            (kVK_Space, .space), (kVK_Return, .enter), (kVK_Tab, .tab), (kVK_Escape, .escape),
            (kVK_Delete, .backspace), (kVK_ForwardDelete, .delete), (kVK_Home, .home), (kVK_End, .end),
            (kVK_PageUp, .pageUp), (kVK_PageDown, .pageDown),
            (kVK_Shift, .shiftLeft), (kVK_RightShift, .shiftRight), (kVK_Control, .controlLeft),
            (kVK_RightControl, .controlRight), (kVK_Option, .altLeft), (kVK_RightOption, .altRight),
            (kVK_Command, .metaLeft), (kVK_RightCommand, .metaRight),
            (kVK_ANSI_Grave, .backquote), (kVK_ANSI_Minus, .minus), (kVK_ANSI_Equal, .equal),
            (kVK_ANSI_LeftBracket, .bracketLeft), (kVK_ANSI_RightBracket, .bracketRight),
            (kVK_ANSI_Backslash, .backslash), (kVK_ANSI_Semicolon, .semicolon), (kVK_ANSI_Quote, .quote),
            (kVK_ANSI_Comma, .comma), (kVK_ANSI_Period, .period), (kVK_ANSI_Slash, .slash),
            (kVK_ISO_Section, .intlBackslash),
            (kVK_F1, .f1), (kVK_F2, .f2), (kVK_F3, .f3), (kVK_F4, .f4), (kVK_F5, .f5), (kVK_F6, .f6),
            (kVK_F7, .f7), (kVK_F8, .f8), (kVK_F9, .f9), (kVK_F10, .f10), (kVK_F11, .f11), (kVK_F12, .f12),
            (kVK_ANSI_Keypad0, .numpad0), (kVK_ANSI_Keypad1, .numpad1), (kVK_ANSI_Keypad2, .numpad2),
            (kVK_ANSI_Keypad3, .numpad3), (kVK_ANSI_Keypad4, .numpad4), (kVK_ANSI_Keypad5, .numpad5),
            (kVK_ANSI_Keypad6, .numpad6), (kVK_ANSI_Keypad7, .numpad7), (kVK_ANSI_Keypad8, .numpad8),
            (kVK_ANSI_Keypad9, .numpad9),
            (kVK_ANSI_KeypadDecimal, .numpadDecimal), (kVK_ANSI_KeypadPlus, .numpadAdd),
            (kVK_ANSI_KeypadMinus, .numpadSubtract), (kVK_ANSI_KeypadMultiply, .numpadMultiply),
            (kVK_ANSI_KeypadDivide, .numpadDivide), (kVK_ANSI_KeypadEnter, .numpadEnter),
            (kVK_ANSI_KeypadEquals, .numpadEqual),
        ]
        XCTAssertEqual(Set(system.map(\.1)), Set(KeyCode.allCases))
        for (code, key) in system {
            XCTAssertEqual(MacKeyCodeMap.key(for: UInt16(code)), key, key.rawValue)
        }
    }

    func testPositionsWithoutANameStayUnmapped() {
        for code in [kVK_CapsLock, kVK_Function, kVK_VolumeUp, kVK_VolumeDown, kVK_Mute, kVK_Help,
                     kVK_ANSI_KeypadClear, kVK_F13, kVK_F19, kVK_JIS_Yen, kVK_JIS_Kana] {
            XCTAssertNil(MacKeyCodeMap.key(for: UInt16(code)), "\(code)")
        }
        XCTAssertNil(MacKeyCodeMap.key(for: Key.positions.upperBound))
        XCTAssertNil(MacKeyCodeMap.key(for: Key.positions.upperBound + 1))
        XCTAssertNil(MacKeyCodeMap.key(for: .max))
    }
}
