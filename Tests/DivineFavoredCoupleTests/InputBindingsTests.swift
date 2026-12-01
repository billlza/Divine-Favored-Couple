import GameKernel
import XCTest

final class InputBindingsTests: XCTestCase {
    private func key(_ code: KeyCode) -> ButtonSource { .key(code) }
    private func pad(_ button: GamepadButton) -> ButtonSource { .pad(button) }

    private func assertThrows(
        _ expected: BindingError, file: StaticString = #filePath, line: UInt = #line,
        _ body: () throws -> InputBindings
    ) {
        XCTAssertThrowsError(try body(), file: file, line: line) { error in
            XCTAssertEqual(error as? BindingError, expected, file: file, line: line)
        }
    }

    func testDefaultsMatchThePlannedTable() {
        let keyboard: [InputAction: [ButtonSource]] = [
            .moveForward: [key(.keyW), key(.arrowUp)], .moveBack: [key(.keyS), key(.arrowDown)],
            .moveLeft: [key(.keyA), key(.arrowLeft)], .moveRight: [key(.keyD), key(.arrowRight)],
            .zoomIn: [], .zoomOut: [],
            .interact: [key(.keyF), key(.keyE)], .sprint: [key(.shiftLeft), key(.shiftRight)],
            .walkToggle: [key(.altLeft)], .cameraRecentre: [key(.keyQ), .mouse(.middle)],
            .pause: [key(.escape)], .openAtlas: [key(.keyM)], .openSettings: [key(.comma)],
            .dialogueAdvance: [key(.enter), key(.space), key(.keyF), .mouse(.left)],
            .dialogueSkip: [key(.tab)], .dialogueBacklog: [key(.keyL)],
            .menuUp: [key(.arrowUp), key(.keyW)], .menuDown: [key(.arrowDown), key(.keyS)],
            .menuLeft: [key(.arrowLeft), key(.keyA)], .menuRight: [key(.arrowRight), key(.keyD)],
            .menuConfirm: [key(.enter), key(.space)], .menuCancel: [key(.escape)],
            .menuPreviousTab: [key(.keyQ)], .menuNextTab: [key(.keyE)],
            .arenaAttack: [key(.keyJ)], .arenaJump: [key(.keyK)], .arenaDodge: [key(.shiftLeft)],
            .arenaUltimate: [key(.space)], .arenaSkill1: [key(.keyU)], .arenaSkill2: [key(.keyI)],
            .arenaSkill3: [key(.keyO)], .arenaSkill4: [key(.keyL)], .arenaReset: [key(.keyR)],
        ]
        let gamepad: [InputAction: [ButtonSource]] = [
            .moveForward: [], .moveBack: [], .moveLeft: [], .moveRight: [],
            .zoomIn: [pad(.dpadUp)], .zoomOut: [pad(.dpadDown)],
            .interact: [pad(.south)], .sprint: [pad(.east), pad(.leftStickPress)],
            .walkToggle: [], .cameraRecentre: [pad(.rightStickPress)],
            .pause: [pad(.menu)], .openAtlas: [pad(.view)], .openSettings: [],
            .dialogueAdvance: [pad(.south)], .dialogueSkip: [pad(.east)], .dialogueBacklog: [pad(.view)],
            .menuUp: [pad(.dpadUp)], .menuDown: [pad(.dpadDown)],
            .menuLeft: [pad(.dpadLeft)], .menuRight: [pad(.dpadRight)],
            .menuConfirm: [pad(.south)], .menuCancel: [pad(.east)],
            .menuPreviousTab: [pad(.leftShoulder)], .menuNextTab: [pad(.rightShoulder)],
            .arenaAttack: [pad(.west)], .arenaJump: [pad(.south)], .arenaDodge: [pad(.east)],
            .arenaUltimate: [pad(.north)], .arenaSkill1: [pad(.leftShoulder)], .arenaSkill2: [pad(.rightShoulder)],
            .arenaSkill3: [pad(.leftTrigger)], .arenaSkill4: [pad(.rightTrigger)], .arenaReset: [pad(.view)],
        ]
        XCTAssertEqual(Set(keyboard.keys), Set(InputAction.allCases))
        XCTAssertEqual(Set(gamepad.keys), Set(InputAction.allCases))
        let bindings = InputBindings.defaults
        for action in InputAction.allCases {
            XCTAssertEqual(bindings.sources(for: action, device: .keyboardMouse), keyboard[action], "\(action)")
            XCTAssertEqual(bindings.sources(for: action, device: .gamepad), gamepad[action], "\(action)")
        }
    }

    func testDefaultsPassTheirOwnValidationAndNeedNoOverrides() throws {
        XCTAssertEqual(try InputBindings(overrides: BindingOverrides()), .defaults)
        XCTAssertEqual(InputBindings.defaults.overrides, BindingOverrides())
        XCTAssertTrue(InputBindings.defaults.overrides.isEmpty)
        // An override that restates the default, even an empty one, changes nothing.
        let restated = try InputBindings(overrides: BindingOverrides(
            keyboardMouse: [.interact: [key(.keyF), key(.keyE)], .zoomIn: []], gamepad: [.walkToggle: []]))
        XCTAssertEqual(restated, .defaults)
        XCTAssertTrue(restated.overrides.isEmpty)
    }

    func testLookupDependsOnTheContext() {
        let bindings = InputBindings.defaults
        XCTAssertEqual(bindings.action(for: key(.shiftLeft), in: .world), .sprint)
        XCTAssertEqual(bindings.action(for: key(.shiftLeft), in: .arena), .arenaDodge)
        XCTAssertNil(bindings.action(for: key(.shiftLeft), in: .menu))
        XCTAssertEqual(bindings.action(for: key(.shiftRight), in: .world), .sprint)
        XCTAssertNil(bindings.action(for: key(.shiftRight), in: .arena))

        XCTAssertEqual(bindings.action(for: key(.keyF), in: .world), .interact)
        XCTAssertEqual(bindings.action(for: key(.keyF), in: .room), .interact)
        XCTAssertEqual(bindings.action(for: key(.keyF), in: .dialogue), .dialogueAdvance)
        XCTAssertNil(bindings.action(for: key(.keyF), in: .menu))
        XCTAssertNil(bindings.action(for: key(.keyF), in: .cinematic))

        XCTAssertEqual(bindings.action(for: key(.escape), in: .menu), .menuCancel)
        for context in InputContext.allCases where context != .menu {
            XCTAssertEqual(bindings.action(for: key(.escape), in: context), .pause, "\(context)")
            XCTAssertEqual(bindings.action(for: pad(.menu), in: context), .pause, "\(context)")
        }
        XCTAssertNil(bindings.action(for: pad(.menu), in: .menu))

        XCTAssertEqual(bindings.action(for: key(.space), in: .dialogue), .dialogueAdvance)
        XCTAssertEqual(bindings.action(for: key(.space), in: .menu), .menuConfirm)
        XCTAssertEqual(bindings.action(for: key(.space), in: .arena), .arenaUltimate)
        XCTAssertEqual(bindings.action(for: .mouse(.left), in: .dialogue), .dialogueAdvance)
        XCTAssertNil(bindings.action(for: .mouse(.left), in: .world))
        XCTAssertEqual(bindings.action(for: key(.keyW), in: .menu), .menuUp)
        XCTAssertEqual(bindings.action(for: key(.keyW), in: .room), .moveForward)

        XCTAssertEqual(bindings.action(for: pad(.south), in: .world), .interact)
        XCTAssertEqual(bindings.action(for: pad(.south), in: .arena), .arenaJump)
        XCTAssertEqual(bindings.action(for: pad(.south), in: .dialogue), .dialogueAdvance)
        XCTAssertEqual(bindings.action(for: pad(.south), in: .menu), .menuConfirm)
        XCTAssertEqual(bindings.action(for: pad(.dpadUp), in: .world), .zoomIn)
        XCTAssertEqual(bindings.action(for: pad(.dpadUp), in: .menu), .menuUp)
    }

    /// The road and the rented room never expose combat: the legacy combat keys resolve to nothing
    /// there and no physical key reaches an arena action outside the arena.
    func testCombatKeysDoNothingOutsideTheArena() {
        let bindings = InputBindings.defaults
        let legacyCombat: [KeyCode] = [.keyJ, .keyK, .keyU, .keyI, .keyO, .keyL, .digit1, .digit2,
                                       .digit3, .digit4, .space, .keyH, .keyR]
        for code in legacyCombat {
            XCTAssertNil(bindings.action(for: key(code), in: .world), "\(code)")
            XCTAssertNil(bindings.action(for: key(code), in: .room), "\(code)")
        }
        let inTheArena: [(KeyCode, InputAction)] = [
            (.keyJ, .arenaAttack), (.keyK, .arenaJump), (.shiftLeft, .arenaDodge), (.space, .arenaUltimate),
            (.keyU, .arenaSkill1), (.keyI, .arenaSkill2), (.keyO, .arenaSkill3), (.keyL, .arenaSkill4),
            (.keyR, .arenaReset),
        ]
        for (code, action) in inTheArena {
            XCTAssertEqual(bindings.action(for: key(code), in: .arena), action, "\(code)")
        }
        let arenaOnly = InputAction.allCases.filter { $0.rawValue.hasPrefix("arena") }
        XCTAssertEqual(arenaOnly.count, 9)
        let sources = KeyCode.allCases.map(ButtonSource.key) + MouseButton.allCases.map(ButtonSource.mouse)
            + GamepadButton.allCases.map(ButtonSource.pad)
        for context in InputContext.allCases where context != .arena {
            for source in sources {
                if let action = bindings.action(for: source, in: context) {
                    XCTAssertFalse(arenaOnly.contains(action), "\(source.name) reaches \(action) in \(context)")
                }
            }
        }
    }

    func testOnlyActionsThatShareAContextConflict() throws {
        let bindings = InputBindings.defaults
        assertThrows(.conflict(key(.keyQ), heldBy: .cameraRecentre)) {
            try bindings.rebinding(.interact, slot: 0, to: key(.keyQ), onConflict: .reject)
        }
        assertThrows(.conflict(key(.keyW), heldBy: .menuUp)) {
            try bindings.rebinding(.menuConfirm, slot: 1, to: key(.keyW), onConflict: .reject)
        }
        assertThrows(.conflict(pad(.east), heldBy: .sprint)) {
            try bindings.rebinding(.interact, slot: 1, to: pad(.east), onConflict: .reject)
        }

        // KeyF already means interact on the road and advance in dialogue; the arena shares no context with either.
        let arena = try bindings.rebinding(.arenaAttack, slot: 0, to: key(.keyF), onConflict: .reject)
        XCTAssertEqual(arena.sources(for: .arenaAttack, device: .keyboardMouse), [key(.keyF)])
        XCTAssertEqual(arena.action(for: key(.keyF), in: .arena), .arenaAttack)
        XCTAssertEqual(arena.action(for: key(.keyF), in: .world), .interact)
        XCTAssertEqual(arena.action(for: key(.keyF), in: .dialogue), .dialogueAdvance)
        XCTAssertNil(arena.action(for: key(.keyJ), in: .arena))

        // An action that spans contexts conflicts with a holder in any one of them.
        assertThrows(.conflict(key(.keyJ), heldBy: .arenaAttack)) {
            try bindings.rebinding(.moveForward, slot: 1, to: key(.keyJ), onConflict: .reject)
        }
    }

    func testSwapExchangesTheSourcesOfBothActions() throws {
        let bindings = InputBindings.defaults
        let swapped = try bindings.rebinding(.interact, slot: 0, to: key(.keyQ), onConflict: .swap)
        XCTAssertEqual(swapped.sources(for: .interact, device: .keyboardMouse), [key(.keyQ), key(.keyE)])
        XCTAssertEqual(swapped.sources(for: .cameraRecentre, device: .keyboardMouse), [key(.keyF), .mouse(.middle)])
        XCTAssertEqual(swapped.action(for: key(.keyF), in: .world), .cameraRecentre)
        XCTAssertEqual(swapped.action(for: key(.keyQ), in: .world), .interact)
        XCTAssertEqual(swapped.action(for: key(.keyF), in: .dialogue), .dialogueAdvance)
        XCTAssertEqual(swapped.action(for: key(.keyQ), in: .menu), .menuPreviousTab)

        // Appending into an empty slot takes the source away from its previous holder.
        let appended = try bindings.rebinding(.walkToggle, slot: 1, to: key(.keyM), onConflict: .swap)
        XCTAssertEqual(appended.sources(for: .walkToggle, device: .keyboardMouse), [key(.altLeft), key(.keyM)])
        XCTAssertEqual(appended.sources(for: .openAtlas, device: .keyboardMouse), [])
        XCTAssertNil(appended.action(for: key(.keyM), in: .menu))

        // Two slots of one action trade places.
        let reordered = try bindings.rebinding(.interact, slot: 0, to: key(.keyE), onConflict: .swap)
        XCTAssertEqual(reordered.sources(for: .interact, device: .keyboardMouse), [key(.keyE), key(.keyF)])
        assertThrows(.conflict(key(.keyE), heldBy: .interact)) {
            try bindings.rebinding(.interact, slot: 0, to: key(.keyE), onConflict: .reject)
        }

        // A source held by several actions in separate contexts moves away from each of them.
        let arenaF = try bindings.rebinding(.arenaAttack, slot: 0, to: key(.keyF), onConflict: .reject)
        let moved = try arenaF.rebinding(.moveForward, slot: 0, to: key(.keyF), onConflict: .swap)
        XCTAssertEqual(moved.sources(for: .moveForward, device: .keyboardMouse), [key(.keyF), key(.arrowUp)])
        XCTAssertEqual(moved.sources(for: .interact, device: .keyboardMouse), [key(.keyW), key(.keyE)])
        XCTAssertEqual(moved.sources(for: .arenaAttack, device: .keyboardMouse), [key(.keyW)])
        XCTAssertEqual(moved.sources(for: .dialogueAdvance, device: .keyboardMouse),
                       [key(.enter), key(.space), key(.keyF), .mouse(.left)], "dialogue shares no context with movement")
    }

    func testSwapNeverLeavesABrokenTable() throws {
        let bindings = InputBindings.defaults
        // Sprint hands ShiftLeft to movement, where the arena already uses it for dodging.
        assertThrows(.conflict(key(.shiftLeft), heldBy: .arenaDodge)) {
            try bindings.rebinding(.sprint, slot: 0, to: key(.keyW), onConflict: .swap)
        }
        // Taking the last source of a required action is refused.
        let single = try bindings.clearing(.interact, device: .keyboardMouse, slot: 1)
        XCTAssertEqual(single.sources(for: .interact, device: .keyboardMouse), [key(.keyF)])
        assertThrows(.required(.interact, .keyboardMouse)) {
            try single.rebinding(.sprint, slot: 2, to: key(.keyF), onConflict: .swap)
        }
        assertThrows(.required(.interact, .gamepad)) {
            try bindings.rebinding(.cameraRecentre, slot: 1, to: self.pad(.south), onConflict: .swap)
        }
    }

    /// Holding Control hands the pointer back to the desktop, so a Control binding could never be held with the mouse.
    func testNeitherControlKeyCanBeBoundToAnything() throws {
        let bindings = InputBindings.defaults
        for control in [key(.controlLeft), key(.controlRight)] {
            for action in InputAction.allCases {
                XCTAssertFalse(bindings.sources(for: action, device: .keyboardMouse).contains(control), "\(action)")
                guard action != .pause else { continue }
                let used = bindings.sources(for: action, device: .keyboardMouse).count
                for slot in 0...min(used, InputBindings.slotLimit - 1) {
                    for resolution in [BindingResolution.swap, .reject] {
                        assertThrows(.reserved(control)) {
                            try bindings.rebinding(action, slot: slot, to: control, onConflict: resolution)
                        }
                    }
                }
                assertThrows(.reserved(control)) {
                    try InputBindings(overrides: BindingOverrides(keyboardMouse: [action: [control]]))
                }
            }
            for context in InputContext.allCases {
                XCTAssertNil(bindings.action(for: control, in: context), "\(context)")
            }
        }
        // The other modifiers stay ordinary keys.
        let moved = try bindings.rebinding(.interact, slot: 2, to: key(.altRight), onConflict: .reject)
        XCTAssertEqual(moved.action(for: key(.altRight), in: .world), .interact)
        XCTAssertEqual(bindings.action(for: key(.shiftRight), in: .world), .sprint)
    }

    func testReservedSourcesStayWhereTheDefaultsPlaceThem() throws {
        let bindings = InputBindings.defaults
        for reserved in [key(.escape), key(.metaLeft), key(.metaRight), key(.controlLeft), key(.controlRight)] {
            assertThrows(.reserved(reserved)) {
                try bindings.rebinding(.interact, slot: 0, to: reserved, onConflict: .swap)
            }
            assertThrows(.reserved(reserved)) {
                try bindings.rebinding(.arenaReset, slot: 1, to: reserved, onConflict: .reject)
            }
            assertThrows(.reserved(reserved)) {
                try InputBindings(overrides: BindingOverrides(keyboardMouse: [.openAtlas: [reserved]]))
            }
        }
        assertThrows(.reserved(pad(.menu))) {
            try bindings.rebinding(.interact, slot: 0, to: self.pad(.menu), onConflict: .swap)
        }
        assertThrows(.reserved(pad(.menu))) {
            try InputBindings(overrides: BindingOverrides(gamepad: [.openAtlas: [self.pad(.menu)]]))
        }

        // Escape remains the way out of a menu; further sources may be added beside it.
        assertThrows(.reserved(key(.escape))) {
            try bindings.rebinding(.menuCancel, slot: 0, to: self.key(.backspace), onConflict: .reject)
        }
        assertThrows(.reserved(key(.escape))) {
            try bindings.clearing(.menuCancel, device: .keyboardMouse, slot: 0)
        }
        // The slot is closed whatever is offered for it: a swap must not hand Escape on,
        // and a conflicting source is not the reason for the refusal.
        assertThrows(.reserved(key(.escape))) {
            try bindings.rebinding(.menuCancel, slot: 0, to: self.key(.keyW), onConflict: .swap)
        }
        assertThrows(.reserved(key(.escape))) {
            try bindings.rebinding(.menuCancel, slot: 0, to: self.key(.keyW), onConflict: .reject)
        }
        assertThrows(.reserved(key(.escape))) {
            try InputBindings(overrides: BindingOverrides(keyboardMouse: [.menuCancel: [self.key(.backspace)]]))
        }
        assertThrows(.reserved(key(.escape))) {
            try InputBindings(overrides: BindingOverrides(
                keyboardMouse: [.menuCancel: [self.key(.backspace), self.key(.escape)]]))
        }
        let extra = try bindings.rebinding(.menuCancel, slot: 1, to: key(.backspace), onConflict: .reject)
        XCTAssertEqual(extra.sources(for: .menuCancel, device: .keyboardMouse), [key(.escape), key(.backspace)])
        XCTAssertEqual(extra.action(for: key(.escape), in: .menu), .menuCancel)
        XCTAssertEqual(extra.action(for: key(.backspace), in: .menu), .menuCancel)
        XCTAssertEqual(extra.action(for: key(.escape), in: .world), .pause)
        XCTAssertEqual(try InputBindings(overrides: extra.overrides), extra)
    }

    func testPauseCannotBeChanged() {
        let bindings = InputBindings.defaults
        assertThrows(.fixed(.pause)) { try bindings.rebinding(.pause, slot: 0, to: self.key(.keyP), onConflict: .swap) }
        assertThrows(.fixed(.pause)) { try bindings.rebinding(.pause, slot: 1, to: self.key(.keyP), onConflict: .reject) }
        assertThrows(.fixed(.pause)) { try bindings.rebinding(.pause, slot: 1, to: self.pad(.north), onConflict: .reject) }
        assertThrows(.fixed(.pause)) { try bindings.clearing(.pause, device: .keyboardMouse, slot: 0) }
        assertThrows(.fixed(.pause)) { try bindings.clearing(.pause, device: .gamepad, slot: 0) }
        assertThrows(.fixed(.pause)) { try bindings.clearing(.pause, device: .keyboardMouse, slot: 3) }
        assertThrows(.fixed(.pause)) {
            try InputBindings(overrides: BindingOverrides(keyboardMouse: [.pause: [self.key(.escape), self.key(.keyP)]]))
        }
        assertThrows(.fixed(.pause)) {
            try InputBindings(overrides: BindingOverrides(gamepad: [.pause: []]))
        }
    }

    func testRequiredActionsKeepASourceOnEachDevice() throws {
        let bindings = InputBindings.defaults
        let required: [InputAction] = [.menuConfirm, .menuCancel, .menuUp, .menuDown, .interact, .dialogueAdvance]
        for action in required {
            for device in InputDeviceClass.allCases {
                var current = bindings
                var failure: BindingError?
                // Remove sources from the last slot down; the final removal must be refused.
                while failure == nil {
                    let count = current.sources(for: action, device: device).count
                    XCTAssertGreaterThan(count, 0, "\(action) \(device) lost its last source")
                    guard count > 0 else { break }
                    do {
                        current = try current.clearing(action, device: device, slot: count - 1)
                    } catch {
                        failure = error
                    }
                }
                let last = current.sources(for: action, device: device)
                XCTAssertEqual(last.count, 1, "\(action) \(device)")
                let expected: BindingError = action == .menuCancel && device == .keyboardMouse
                    ? .reserved(key(.escape)) : .required(action, device)
                XCTAssertEqual(failure, expected, "\(action) \(device)")
                assertThrows(expected) {
                    try InputBindings(overrides: device == .keyboardMouse
                        ? BindingOverrides(keyboardMouse: [action: []])
                        : BindingOverrides(gamepad: [action: []]))
                }
            }
        }

        // Anything else may be left without a source.
        let unbound = try bindings.clearing(.openAtlas, device: .keyboardMouse, slot: 0)
        XCTAssertEqual(unbound.sources(for: .openAtlas, device: .keyboardMouse), [])
        XCTAssertNil(unbound.action(for: key(.keyM), in: .world))
        XCTAssertEqual(unbound.overrides, BindingOverrides(keyboardMouse: [.openAtlas: []]))
    }

    func testSlotsAreDenseAndLimitedToFour() throws {
        let bindings = InputBindings.defaults
        XCTAssertEqual(bindings.sources(for: .dialogueAdvance, device: .keyboardMouse).count, 4)
        assertThrows(.slotOutOfRange(.dialogueAdvance, 4)) {
            try bindings.rebinding(.dialogueAdvance, slot: 4, to: self.key(.keyG), onConflict: .reject)
        }
        // A slot that does not exist is the reason for the refusal even when the source is taken as well.
        assertThrows(.slotOutOfRange(.dialogueAdvance, 4)) {
            try bindings.rebinding(.dialogueAdvance, slot: 4, to: self.key(.tab), onConflict: .reject)
        }
        assertThrows(.slotOutOfRange(.interact, 3)) {
            try bindings.rebinding(.interact, slot: 3, to: self.key(.keyG), onConflict: .reject)
        }
        assertThrows(.slotOutOfRange(.interact, -1)) {
            try bindings.rebinding(.interact, slot: -1, to: self.key(.keyG), onConflict: .reject)
        }
        assertThrows(.slotOutOfRange(.interact, 2)) {
            try bindings.clearing(.interact, device: .keyboardMouse, slot: 2)
        }
        assertThrows(.slotOutOfRange(.interact, -1)) {
            try bindings.clearing(.interact, device: .keyboardMouse, slot: -1)
        }
        assertThrows(.slotOutOfRange(.openSettings, 0)) {
            try bindings.clearing(.openSettings, device: .gamepad, slot: 0)
        }
        assertThrows(.slotOutOfRange(.interact, 4)) {
            try InputBindings(overrides: BindingOverrides(keyboardMouse: [
                .interact: [self.key(.keyF), self.key(.keyE), self.key(.keyG), self.key(.keyH), self.key(.keyB)],
            ]))
        }

        let third = try bindings.rebinding(.interact, slot: 2, to: key(.keyG), onConflict: .reject)
        XCTAssertEqual(third.sources(for: .interact, device: .keyboardMouse), [key(.keyF), key(.keyE), key(.keyG)])
        let closed = try third.clearing(.interact, device: .keyboardMouse, slot: 0)
        XCTAssertEqual(closed.sources(for: .interact, device: .keyboardMouse), [key(.keyE), key(.keyG)])
        XCTAssertEqual(closed.action(for: key(.keyG), in: .room), .interact)
        XCTAssertNil(closed.action(for: key(.keyF), in: .world))

        let firstPad = try bindings.rebinding(.openSettings, slot: 0, to: pad(.north), onConflict: .reject)
        XCTAssertEqual(firstPad.sources(for: .openSettings, device: .gamepad), [pad(.north)])
        XCTAssertEqual(firstPad.sources(for: .openSettings, device: .keyboardMouse), [key(.comma)])

        XCTAssertEqual(try bindings.rebinding(.interact, slot: 0, to: key(.keyF), onConflict: .reject), bindings)
    }

    func testOverridesAreValidatedAsAWhole() throws {
        assertThrows(.wrongDevice(pad(.south), .keyboardMouse)) {
            try InputBindings(overrides: BindingOverrides(keyboardMouse: [.interact: [self.pad(.south)]]))
        }
        assertThrows(.wrongDevice(key(.keyF), .gamepad)) {
            try InputBindings(overrides: BindingOverrides(gamepad: [.interact: [self.key(.keyF)]]))
        }
        assertThrows(.conflict(key(.keyG), heldBy: .interact)) {
            try InputBindings(overrides: BindingOverrides(keyboardMouse: [.interact: [self.key(.keyG), self.key(.keyG)]]))
        }
        // One sound entry does not rescue a table that also contains a conflicting one.
        assertThrows(.conflict(key(.keyM), heldBy: .interact)) {
            try InputBindings(overrides: BindingOverrides(keyboardMouse: [
                .openSettings: [self.key(.keyP)],
                .interact: [self.key(.keyM)],
            ]))
        }
        // The same pair of overrides is fine once the atlas gives the key up.
        let moved = try InputBindings(overrides: BindingOverrides(keyboardMouse: [
            .interact: [key(.keyM)], .openAtlas: [key(.keyF)],
        ]))
        XCTAssertEqual(moved.action(for: key(.keyM), in: .world), .interact)
        XCTAssertEqual(moved.action(for: key(.keyF), in: .world), .openAtlas)
        XCTAssertEqual(moved.action(for: key(.keyF), in: .dialogue), .dialogueAdvance)
    }

    func testOverridesDescribeExactlyWhatChanged() throws {
        var bindings = InputBindings.defaults
        bindings = try bindings.rebinding(.interact, slot: 0, to: key(.keyQ), onConflict: .swap)
        bindings = try bindings.rebinding(.sprint, slot: 0, to: pad(.north), onConflict: .reject)
        let overrides = bindings.overrides
        XCTAssertEqual(overrides.keyboardMouse, [
            .interact: [key(.keyQ), key(.keyE)], .cameraRecentre: [key(.keyF), .mouse(.middle)],
        ])
        XCTAssertEqual(overrides.gamepad, [.sprint: [pad(.north), pad(.leftStickPress)]])
        XCTAssertFalse(overrides.isEmpty)
        XCTAssertEqual(try InputBindings(overrides: overrides), bindings)

        // Undoing the change removes the override again.
        let undone = try bindings.rebinding(.interact, slot: 0, to: key(.keyF), onConflict: .swap)
        XCTAssertEqual(undone.overrides.keyboardMouse, [:])
        XCTAssertEqual(undone.overrides.gamepad, overrides.gamepad)
    }
}
