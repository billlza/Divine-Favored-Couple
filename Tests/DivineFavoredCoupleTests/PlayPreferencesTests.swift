import GameKernel
import XCTest

final class PlayPreferencesTests: XCTestCase {
    private func document(_ body: String) -> Data {
        Data(#"{"format":"dfc.input","version":1\#(body.isEmpty ? "" : ",")\#(body)}"#.utf8)
    }

    private func assertRejects(
        _ json: String, _ expected: PreferencesError, file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertThrowsError(try PlayPreferences.decode(Data(json.utf8)), json, file: file, line: line) { error in
            XCTAssertEqual(error as? PreferencesError, expected, json, file: file, line: line)
        }
    }

    private func assertRejectsBody(
        _ body: String, _ expected: PreferencesError, file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertThrowsError(try PlayPreferences.decode(document(body)), body, file: file, line: line) { error in
            XCTAssertEqual(error as? PreferencesError, expected, body, file: file, line: line)
        }
    }

    func testDefaultsAreTheShippedTuning() throws {
        let look = LookSettings.defaults
        XCTAssertEqual(look.mouseSensitivity, 1)
        XCTAssertEqual(look.stickSensitivity, 1)
        XCTAssertFalse(look.invertMouseY)
        XCTAssertFalse(look.invertStickY)
        XCTAssertFalse(look.invertStickX)
        XCTAssertEqual(look.stickDeadZone, 0.12)
        XCTAssertEqual(look.moveDeadZone, 0.15)
        XCTAssertEqual(look.firstPersonFOV, 50)
        XCTAssertTrue(look.headBob)
        XCTAssertEqual(try LookSettings(), look, "the defaults satisfy the validated initialiser")

        let access = AccessibilitySettings.defaults
        XCTAssertEqual(access.sprintMode, .hold)
        XCTAssertEqual(access.interactHold, .hold)
        XCTAssertEqual(access.reduceCameraMotion, .system)
        XCTAssertEqual(access.cameraShake, 1)
        XCTAssertEqual(access.subtitleScale, .medium)
        XCTAssertTrue(access.subtitleBackdrop)
        XCTAssertTrue(access.dialogueAutoAdvance)
        XCTAssertTrue(access.autoRecentre)
        XCTAssertEqual(try AccessibilitySettings(), access)

        let preferences = PlayPreferences.defaults
        XCTAssertEqual(preferences.look, look)
        XCTAssertEqual(preferences.accessibility, access)
        XCTAssertEqual(preferences.bindings, .defaults)
    }

    func testSettingsRejectValuesOutsideTheirRange() {
        func rejects(_ path: String, file: StaticString = #filePath, line: UInt = #line, _ body: () throws -> Void) {
            XCTAssertThrowsError(try body(), path, file: file, line: line) { error in
                XCTAssertEqual(error as? PreferencesError, .outOfRange(path), file: file, line: line)
            }
        }
        for value: Float in [0.2499, 4.001, -1, .nan, .infinity] {
            rejects("look.mouseSensitivity") { _ = try LookSettings(mouseSensitivity: value) }
            rejects("look.stickSensitivity") { _ = try LookSettings(stickSensitivity: value) }
        }
        for value: Float in [0.049, 0.401, 0.95, .nan, -.infinity] {
            rejects("look.stickDeadZone") { _ = try LookSettings(stickDeadZone: value) }
            rejects("look.moveDeadZone") { _ = try LookSettings(moveDeadZone: value) }
        }
        for value: Float in [43.9, 60.1, 0, .nan] {
            rejects("look.firstPersonFOV") { _ = try LookSettings(firstPersonFOV: value) }
        }
        for value: Float in [-0.001, 1.001, .nan, .infinity] {
            rejects("accessibility.cameraShake") { _ = try AccessibilitySettings(cameraShake: value) }
        }
        XCTAssertNoThrow(try LookSettings(mouseSensitivity: 0.25, stickSensitivity: 4, stickDeadZone: 0.05,
                                          moveDeadZone: 0.40, firstPersonFOV: 44))
        XCTAssertNoThrow(try LookSettings(mouseSensitivity: 4, stickSensitivity: 0.25, stickDeadZone: 0.40,
                                          moveDeadZone: 0.05, firstPersonFOV: 60))
        XCTAssertNoThrow(try AccessibilitySettings(cameraShake: 0))
    }

    func testAbsentFieldsMeanDefaults() throws {
        XCTAssertEqual(try PlayPreferences.decode(document("")), .defaults)
        XCTAssertEqual(try PlayPreferences.decode(document(
            #""keyboardMouse":{"buttons":{}},"gamepad":{"buttons":{}},"look":{},"accessibility":{}"#)), .defaults)
        XCTAssertEqual(try PlayPreferences.decode(document(#""keyboardMouse":{},"gamepad":{}"#)), .defaults)
        // Restating a default is not an override.
        XCTAssertEqual(try PlayPreferences.decode(document(
            #""keyboardMouse":{"buttons":{"interact":["KeyF","KeyE"]}},"look":{"mouseSensitivity":1.0}"#)), .defaults)
    }

    func testEveryFieldIsRead() throws {
        let preferences = try PlayPreferences.decode(document(#"""
        "keyboardMouse": {"buttons": {"interact": ["KeyG"], "openAtlas": [], "cameraRecentre": ["KeyQ", "KeyF", "MouseMiddle"]}},
        "gamepad": {"buttons": {"sprint": ["PadNorth", "PadLeftStick"]}},
        "look": {"mouseSensitivity": 2.5, "stickSensitivity": 0.5, "invertMouseY": true, "invertStickY": true,
                 "invertStickX": true, "stickDeadZone": 0.2, "moveDeadZone": 0.25, "firstPersonFOV": 58, "headBob": false},
        "accessibility": {"sprintMode": "toggle", "interactHold": "toggle", "reduceCameraMotion": "on",
                          "cameraShake": 0.25, "subtitleScale": "large", "subtitleBackdrop": false,
                          "dialogueAutoAdvance": false, "autoRecentre": false}
        """#))
        XCTAssertEqual(preferences.look, try LookSettings(
            mouseSensitivity: 2.5, stickSensitivity: 0.5, invertMouseY: true, invertStickY: true, invertStickX: true,
            stickDeadZone: 0.2, moveDeadZone: 0.25, firstPersonFOV: 58, headBob: false))
        XCTAssertEqual(preferences.accessibility, try AccessibilitySettings(
            sprintMode: .toggle, interactHold: .toggle, reduceCameraMotion: .on, cameraShake: 0.25,
            subtitleScale: .large, subtitleBackdrop: false, dialogueAutoAdvance: false, autoRecentre: false))
        let bindings = preferences.bindings
        XCTAssertEqual(bindings.sources(for: .interact, device: .keyboardMouse), [.key(.keyG)])
        XCTAssertEqual(bindings.sources(for: .openAtlas, device: .keyboardMouse), [])
        XCTAssertEqual(bindings.sources(for: .cameraRecentre, device: .keyboardMouse),
                       [.key(.keyQ), .key(.keyF), .mouse(.middle)])
        XCTAssertEqual(bindings.sources(for: .sprint, device: .gamepad), [.pad(.north), .pad(.leftStickPress)])
        XCTAssertEqual(bindings.sources(for: .sprint, device: .keyboardMouse), [.key(.shiftLeft), .key(.shiftRight)])
        XCTAssertEqual(bindings.sources(for: .interact, device: .gamepad), [.pad(.south)])

        let off = try PlayPreferences.decode(document(#""accessibility":{"reduceCameraMotion":"off","subtitleScale":"small"}"#))
        XCTAssertEqual(off.accessibility.reduceCameraMotion, .off)
        XCTAssertEqual(off.accessibility.subtitleScale, .small)
    }

    func testSizeFormatAndVersionAreCheckedFirst() {
        let padding = String(repeating: " ", count: PlayPreferences.maximumBytes)
        assertRejects(#"{"format":"dfc.input","version":1}"# + padding,
                      .tooLarge(bytes: PlayPreferences.maximumBytes + 34))
        XCTAssertEqual(PlayPreferences.maximumBytes, 65_536)
        let exact = #"{"format":"dfc.input","version":1}"# + String(repeating: " ", count: PlayPreferences.maximumBytes - 34)
        XCTAssertEqual(exact.utf8.count, PlayPreferences.maximumBytes)
        XCTAssertEqual(try PlayPreferences.decode(Data(exact.utf8)), .defaults)

        for text in ["", "{", "not json", "[]", "3", "null", #"{"format":"dfc.input" "version":1}"#] {
            assertRejects(text, .notJSON)
        }
        // Foundation reports a number it cannot represent as invalid JSON, without saying where it was.
        assertRejects(#"{"format":"dfc.input","version":1.5}"#, .notJSON)
        assertRejects(#"{"format":"dfc.input","version":1e999}"#, .notJSON)
        assertRejects(#"{"format":"dfc.save","version":1}"#, .unsupportedFormat("dfc.save"))
        assertRejects(#"{"format":"dfc.input","version":2}"#, .unsupportedVersion(2))
        assertRejects(#"{"format":"dfc.input","version":0}"#, .unsupportedVersion(0))
        // A newer file is reported as such even though it carries fields this build does not know.
        assertRejects(#"{"format":"dfc.input","version":2,"haptics":{}}"#, .unsupportedVersion(2))
        assertRejects(#"{"version":1}"#, .invalidValue("format"))
        assertRejects(#"{"format":"dfc.input"}"#, .invalidValue("version"))
        assertRejects(#"{"format":7,"version":1}"#, .invalidValue("format"))
        assertRejects(#"{"format":"dfc.input","version":"1"}"#, .invalidValue("version"))
        assertRejects(#"{"format":"dfc.input","version":null}"#, .invalidValue("version"))
    }

    func testUnknownKeysAreRejectedEverywhere() {
        assertRejectsBody(#""haptics":{}"#, .unknownKey("haptics"))
        assertRejectsBody(#""look":{"mouseSpeed":2}"#, .unknownKey("look.mouseSpeed"))
        assertRejectsBody(#""accessibility":{"colourFilter":"none"}"#, .unknownKey("accessibility.colourFilter"))
        assertRejectsBody(#""keyboardMouse":{"axes":{}}"#, .unknownKey("keyboardMouse.axes"))
        assertRejectsBody(#""gamepad":{"buttons":{},"rumble":true}"#, .unknownKey("gamepad.rumble"))
        // A misspelt field is not silently replaced by its default.
        assertRejectsBody(#""look":{"mouseSensitivty":2}"#, .unknownKey("look.mouseSensitivty"))
        // A file with several mistakes always reports the same one: the first in key order.
        assertRejectsBody(#""zeta":1,"eta":2,"alpha":3,"theta":4,"beta":5,"omega":6,"delta":7,"gamma":8"#, .unknownKey("alpha"))
        assertRejectsBody(#""look":{"zeta":1,"eta":2,"alpha":3,"theta":4,"beta":5,"omega":6,"delta":7,"gamma":8}"#,
                          .unknownKey("look.alpha"))
    }

    func testUnknownNamesAndMisplacedSourcesAreRejected() {
        assertRejectsBody(#""keyboardMouse":{"buttons":{"fly":["KeyF"]}}"#, .unknownAction("fly"))
        assertRejectsBody(#""gamepad":{"buttons":{"Interact":["PadSouth"]}}"#, .unknownAction("Interact"))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"interact":["KeyÅ"]}}"#, .unknownSource("KeyÅ"))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"interact":["KeyG","f"]}}"#, .unknownSource("f"))
        assertRejectsBody(#""gamepad":{"buttons":{"interact":["PadCross"]}}"#, .unknownSource("PadCross"))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"interact":["PadSouth"]}}"#,
                          .binding(.wrongDevice(.pad(.south), .keyboardMouse)))
        assertRejectsBody(#""gamepad":{"buttons":{"interact":["KeyF"]}}"#,
                          .binding(.wrongDevice(.key(.keyF), .gamepad)))
        // Several unknown names are reported in key order, whatever order the file lists them in.
        assertRejectsBody(
            #""keyboardMouse":{"buttons":{"zeta":[],"eta":[],"alpha":[],"theta":[],"beta":[],"omega":[],"delta":[],"gamma":[]}}"#,
            .unknownAction("alpha"))
        assertRejectsBody(
            #""gamepad":{"buttons":{"west":[],"north":[],"east":[],"south":[],"up":[],"down":[],"left":[],"right":[]}}"#,
            .unknownAction("down"))
    }

    func testBindingRulesApplyToTheFile() {
        assertRejectsBody(#""keyboardMouse":{"buttons":{"interact":["KeyQ"]}}"#,
                          .binding(.conflict(.key(.keyQ), heldBy: .interact)))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"openAtlas":["Escape"]}}"#,
                          .binding(.reserved(.key(.escape))))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"openAtlas":["MetaLeft"]}}"#,
                          .binding(.reserved(.key(.metaLeft))))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"openAtlas":["ControlLeft"]}}"#,
                          .binding(.reserved(.key(.controlLeft))))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"sprint":["ShiftLeft","ControlRight"]}}"#,
                          .binding(.reserved(.key(.controlRight))))
        assertRejectsBody(#""gamepad":{"buttons":{"openAtlas":["PadMenu"]}}"#,
                          .binding(.reserved(.pad(.menu))))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"pause":["KeyP"]}}"#, .binding(.fixed(.pause)))
        assertRejectsBody(#""gamepad":{"buttons":{"interact":[]}}"#, .binding(.required(.interact, .gamepad)))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"interact":["KeyG","KeyH","KeyB","KeyN","KeyP"]}}"#,
                          .binding(.slotOutOfRange(.interact, 4)))
        // Nothing is taken from a file with one bad entry, however sound the rest is.
        assertRejectsBody(#""look":{"mouseSensitivity":2},"keyboardMouse":{"buttons":{"interact":["KeyQ"]}}"#,
                          .binding(.conflict(.key(.keyQ), heldBy: .interact)))
    }

    func testValuesOfTheWrongTypeOrRangeAreRejected() {
        assertRejectsBody(#""look":{"mouseSensitivity":"fast"}"#, .invalidValue("look.mouseSensitivity"))
        assertRejectsBody(#""look":{"mouseSensitivity":true}"#, .invalidValue("look.mouseSensitivity"))
        assertRejectsBody(#""look":{"mouseSensitivity":null}"#, .invalidValue("look.mouseSensitivity"))
        assertRejectsBody(#""look":{"mouseSensitivity":1e999}"#, .notJSON)
        // Too large for a Float, though still a number: the setting's own range refuses it.
        assertRejectsBody(#""look":{"mouseSensitivity":1e39}"#, .outOfRange("look.mouseSensitivity"))
        assertRejectsBody(#""accessibility":{"cameraShake":-1e300}"#, .outOfRange("accessibility.cameraShake"))
        assertRejectsBody(#""look":{"invertMouseY":1}"#, .invalidValue("look.invertMouseY"))
        assertRejectsBody(#""look":{"headBob":"yes"}"#, .invalidValue("look.headBob"))
        assertRejectsBody(#""look":[]"#, .invalidValue("look"))
        assertRejectsBody(#""accessibility":{"sprintMode":"auto"}"#, .invalidValue("accessibility.sprintMode"))
        assertRejectsBody(#""accessibility":{"subtitleScale":2}"#, .invalidValue("accessibility.subtitleScale"))
        assertRejectsBody(#""accessibility":{"reduceCameraMotion":true}"#, .invalidValue("accessibility.reduceCameraMotion"))
        assertRejectsBody(#""keyboardMouse":{"buttons":[]}"#, .invalidValue("keyboardMouse.buttons"))
        assertRejectsBody(#""keyboardMouse":{"buttons":{"interact":"KeyF"}}"#, .invalidValue("keyboardMouse.buttons.interact"))
        assertRejectsBody(#""gamepad":{"buttons":{"interact":[7]}}"#, .invalidValue("gamepad.buttons.interact.0"))

        let ranges: [(String, [String])] = [
            ("look.mouseSensitivity", ["0.2", "4.5", "-1"]), ("look.stickSensitivity", ["0.2", "4.5"]),
            ("look.stickDeadZone", ["0.01", "0.5"]), ("look.moveDeadZone", ["0", "0.41"]),
            ("look.firstPersonFOV", ["43", "61"]), ("accessibility.cameraShake", ["-0.1", "1.1"]),
        ]
        for (path, values) in ranges {
            let parts = path.split(separator: ".")
            for value in values {
                assertRejectsBody(#""\#(parts[0])":{"\#(parts[1])":\#(value)}"#, .outOfRange(path))
            }
        }
    }

    func testEncodingStoresOnlyOverridesInAStableOrder() throws {
        let plain = try PlayPreferences.defaults.encode()
        let root = try XCTUnwrap(JSONSerialization.jsonObject(with: plain) as? [String: Any])
        XCTAssertEqual(Set(root.keys), ["format", "version", "keyboardMouse", "gamepad", "look", "accessibility"])
        XCTAssertEqual(root["format"] as? String, "dfc.input")
        XCTAssertEqual(root["version"] as? Int, 1)
        XCTAssertEqual((root["look"] as? [String: Any])?.count, 0)
        XCTAssertEqual((root["accessibility"] as? [String: Any])?.count, 0)
        for section in ["keyboardMouse", "gamepad"] {
            let buttons = (root[section] as? [String: Any])?["buttons"] as? [String: Any]
            XCTAssertEqual(buttons?.count, 0, section)
        }

        var first = PlayPreferences.defaults
        first.bindings = try first.bindings.rebinding(.interact, slot: 0, to: .key(.keyQ), onConflict: .swap)
        first.bindings = try first.bindings.rebinding(.sprint, slot: 0, to: .pad(.north), onConflict: .reject)
        first.look = try LookSettings(mouseSensitivity: 2.5, invertMouseY: true)
        first.accessibility = try AccessibilitySettings(sprintMode: .toggle, cameraShake: 0.5)
        var second = PlayPreferences.defaults
        second.accessibility = try AccessibilitySettings(sprintMode: .toggle, cameraShake: 0.5)
        second.look = try LookSettings(mouseSensitivity: 2.5, invertMouseY: true)
        second.bindings = try second.bindings.rebinding(.sprint, slot: 0, to: .pad(.north), onConflict: .reject)
        second.bindings = try second.bindings.rebinding(.interact, slot: 0, to: .key(.keyQ), onConflict: .swap)
        XCTAssertEqual(first, second)
        let data = try first.encode()
        XCTAssertEqual(data, try second.encode())
        XCTAssertEqual(data, try first.encode())
        XCTAssertLessThanOrEqual(data.count, PlayPreferences.maximumBytes)

        let written = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let look = try XCTUnwrap(written["look"] as? [String: Any])
        XCTAssertEqual(Set(look.keys), ["mouseSensitivity", "invertMouseY"])
        XCTAssertEqual(look["mouseSensitivity"] as? Double, 2.5)
        XCTAssertEqual(look["invertMouseY"] as? Bool, true)
        let access = try XCTUnwrap(written["accessibility"] as? [String: Any])
        XCTAssertEqual(Set(access.keys), ["sprintMode", "cameraShake"])
        XCTAssertEqual(access["sprintMode"] as? String, "toggle")
        let keyboard = try XCTUnwrap((written["keyboardMouse"] as? [String: Any])?["buttons"] as? [String: [String]])
        XCTAssertEqual(keyboard, ["interact": ["KeyQ", "KeyE"], "cameraRecentre": ["KeyF", "MouseMiddle"]])
        let gamepad = try XCTUnwrap((written["gamepad"] as? [String: Any])?["buttons"] as? [String: [String]])
        XCTAssertEqual(gamepad, ["sprint": ["PadNorth", "PadLeftStick"]])

        // Keys are written in sorted order at every level.
        let text = String(decoding: data, as: UTF8.self)
        let order = ["\"accessibility\"", "\"cameraShake\"", "\"sprintMode\"", "\"format\"", "\"gamepad\"",
                     "\"keyboardMouse\"", "\"cameraRecentre\"", "\"interact\"", "\"look\"", "\"invertMouseY\"",
                     "\"mouseSensitivity\"", "\"version\""]
        let offsets = try order.map { key in
            try XCTUnwrap(text.range(of: key), key).lowerBound.utf16Offset(in: text)
        }
        XCTAssertEqual(offsets, offsets.sorted(), text)

        XCTAssertEqual(try PlayPreferences.decode(data), first)
        XCTAssertEqual(try PlayPreferences.decode(plain), .defaults)
    }

    func testRandomValidPreferencesSurviveARoundTrip() throws {
        var generator = SplitMix(state: 0x5EED_1234_ABCD_0042)
        let keys = KeyCode.allCases.map(ButtonSource.key) + MouseButton.allCases.map(ButtonSource.mouse)
        let pads = GamepadButton.allCases.map(ButtonSource.pad)
        var changed = 0
        for _ in 0..<60 {
            var preferences = PlayPreferences.defaults
            for _ in 0..<12 {
                let action = InputAction.allCases[generator.below(InputAction.allCases.count)]
                let pool = generator.below(2) == 0 ? keys : pads
                let source = pool[generator.below(pool.count)]
                let slot = generator.below(4)
                do {
                    preferences.bindings = try preferences.bindings.rebinding(
                        action, slot: slot, to: source, onConflict: generator.below(2) == 0 ? .swap : .reject)
                } catch {
                    continue  // a refused rebinding leaves the table as it was
                }
            }
            preferences.look = try LookSettings(
                mouseSensitivity: generator.between(0.25, 4), stickSensitivity: generator.between(0.25, 4),
                invertMouseY: generator.below(2) == 0, invertStickY: generator.below(2) == 0,
                invertStickX: generator.below(2) == 0, stickDeadZone: generator.between(0.05, 0.40),
                moveDeadZone: generator.between(0.05, 0.40), firstPersonFOV: generator.between(44, 60),
                headBob: generator.below(2) == 0)
            preferences.accessibility = try AccessibilitySettings(
                sprintMode: generator.below(2) == 0 ? .hold : .toggle,
                interactHold: generator.below(2) == 0 ? .hold : .toggle,
                reduceCameraMotion: AccessibilitySettings.MotionPreference.allCases[generator.below(3)],
                cameraShake: generator.between(0, 1),
                subtitleScale: AccessibilitySettings.SubtitleScale.allCases[generator.below(3)],
                subtitleBackdrop: generator.below(2) == 0, dialogueAutoAdvance: generator.below(2) == 0,
                autoRecentre: generator.below(2) == 0)
            if preferences.bindings != .defaults { changed += 1 }
            let data = try preferences.encode()
            XCTAssertEqual(try PlayPreferences.decode(data), preferences)
            XCTAssertEqual(try PlayPreferences.decode(data).encode(), data)
        }
        XCTAssertGreaterThan(changed, 40, "the generator must actually exercise rebinding")
    }
}

private struct SplitMix {
    var state: UInt64

    mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }

    mutating func below(_ bound: Int) -> Int { Int(next() % UInt64(bound)) }

    mutating func between(_ low: Float, _ high: Float) -> Float {
        let unit = Float(next() >> 40) / Float(1 << 24)
        return min(high, max(low, low + (high - low) * unit))
    }
}
