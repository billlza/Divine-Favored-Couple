import GameKernel
import XCTest

final class InputActionTests: XCTestCase {
    func testContextTablesListExactlyThePlannedActions() {
        let movement: Set<InputAction> = [.moveForward, .moveBack, .moveLeft, .moveRight]
        let expected: [InputContext: Set<InputAction>] = [
            .world: movement.union([.zoomIn, .zoomOut, .sprint, .walkToggle, .interact, .cameraRecentre,
                                    .openAtlas, .openSettings, .pause]),
            .room: movement.union([.interact, .pause]),
            .dialogue: [.dialogueAdvance, .dialogueSkip, .dialogueBacklog, .pause],
            .cinematic: [.pause],
            .menu: [.menuUp, .menuDown, .menuLeft, .menuRight, .menuConfirm, .menuCancel,
                    .menuPreviousTab, .menuNextTab],
            .arena: movement.union([.arenaAttack, .arenaJump, .arenaDodge, .arenaUltimate, .arenaSkill1,
                                    .arenaSkill2, .arenaSkill3, .arenaSkill4, .arenaReset, .pause]),
        ]
        XCTAssertEqual(Set(expected.keys), Set(InputContext.allCases))
        for context in InputContext.allCases {
            for action in InputAction.allCases {
                XCTAssertEqual(context.actions.contains(action), expected[context]?.contains(action),
                               "\(context) \(action)")
            }
        }
        for action in InputAction.allCases {
            XCTAssertTrue(InputContext.allCases.contains { $0.actions.contains(action) },
                          "\(action) cannot be reached from any context")
        }
    }

    func testAxesAndPointerCaptureFollowTheContext() {
        XCTAssertEqual(InputContext.world.axes, [.move, .look, .zoom])
        XCTAssertEqual(InputContext.room.axes, [.move, .look])
        XCTAssertEqual(InputContext.arena.axes, [.move, .look])
        XCTAssertEqual(InputContext.dialogue.axes, [])
        XCTAssertEqual(InputContext.cinematic.axes, [])
        XCTAssertEqual(InputContext.menu.axes, [])
        for context in InputContext.allCases {
            XCTAssertEqual(context.capturesPointer, context != .menu, "\(context)")
        }
    }

    func testActionSetStoresEveryActionSeparately() {
        XCTAssertEqual(InputAction.allCases.count, 33)
        var everything = ActionSet()
        for action in InputAction.allCases {
            var single = ActionSet()
            XCTAssertTrue(single.isEmpty)
            single.insert(action)
            XCTAssertFalse(single.isEmpty)
            for other in InputAction.allCases {
                XCTAssertEqual(single.contains(other), other == action, "\(action) aliases \(other)")
            }
            XCTAssertEqual(single, [action])
            XCTAssertFalse(everything.contains(action))
            everything.insert(action)
        }
        for action in InputAction.allCases { XCTAssertTrue(everything.contains(action)) }

        var merged: ActionSet = [.interact, .sprint]
        merged.formUnion([.sprint, .pause])
        XCTAssertEqual(merged, [.pause, .interact, .sprint])
        XCTAssertNotEqual(merged, [.interact, .sprint])
        XCTAssertEqual(merged.actions, [.interact, .sprint, .pause], "declaration order")
        XCTAssertEqual("\(merged)", "[interact, sprint, pause]")
        XCTAssertEqual("\(ActionSet())", "[]")
    }

    func testSourceNamesAreUniqueStableAndRoundTrip() {
        let sources = KeyCode.allCases.map(ButtonSource.key)
            + MouseButton.allCases.map(ButtonSource.mouse)
            + GamepadButton.allCases.map(ButtonSource.pad)
        XCTAssertEqual(Set(sources.map(\.name)).count, sources.count)
        for source in sources {
            XCTAssertEqual(ButtonSource(name: source.name), source)
            XCTAssertTrue(source.name.unicodeScalars.allSatisfy { $0.isASCII && $0.properties.isAlphabetic || ("0"..."9").contains($0) },
                          source.name)
        }
        for name in ["", "keyf", "KeyÅ", "Pad", "MouseLeft ", "F13"] {
            XCTAssertNil(ButtonSource(name: name), name)
        }

        let w3c: [(KeyCode, String)] = [
            (.keyA, "KeyA"), (.keyF, "KeyF"), (.keyZ, "KeyZ"), (.digit0, "Digit0"), (.digit9, "Digit9"),
            (.arrowUp, "ArrowUp"), (.arrowLeft, "ArrowLeft"), (.space, "Space"), (.enter, "Enter"),
            (.tab, "Tab"), (.escape, "Escape"), (.backspace, "Backspace"), (.shiftLeft, "ShiftLeft"),
            (.shiftRight, "ShiftRight"), (.controlLeft, "ControlLeft"), (.altLeft, "AltLeft"),
            (.altRight, "AltRight"), (.metaLeft, "MetaLeft"), (.metaRight, "MetaRight"), (.comma, "Comma"),
            (.period, "Period"), (.slash, "Slash"), (.backquote, "Backquote"), (.minus, "Minus"),
            (.bracketLeft, "BracketLeft"), (.intlBackslash, "IntlBackslash"), (.f1, "F1"), (.f12, "F12"),
            (.numpad0, "Numpad0"), (.numpadEnter, "NumpadEnter"), (.delete, "Delete"), (.pageDown, "PageDown"),
        ]
        for (key, name) in w3c { XCTAssertEqual(ButtonSource.key(key).name, name) }
        XCTAssertEqual(KeyCode.allCases.count, 99)
        XCTAssertEqual(ButtonSource.mouse(.left).name, "MouseLeft")
        XCTAssertEqual(ButtonSource.mouse(.middle).name, "MouseMiddle")
        XCTAssertEqual(ButtonSource.mouse(.other4).name, "Mouse4")
        XCTAssertEqual(ButtonSource.pad(.south).name, "PadSouth")
        XCTAssertEqual(ButtonSource.pad(.leftStickPress).name, "PadLeftStick")
        XCTAssertEqual(ButtonSource.pad(.dpadUp).name, "PadDpadUp")
        XCTAssertEqual(ButtonSource.pad(.menu).name, "PadMenu")
        XCTAssertEqual(MouseButton.allCases.count, 5)
        XCTAssertEqual(GamepadButton.allCases.count, 16)

        for source in sources {
            let expected: InputDeviceClass = if case .pad = source { .gamepad } else { .keyboardMouse }
            XCTAssertEqual(source.deviceClass, expected, source.name)
        }
    }
}
