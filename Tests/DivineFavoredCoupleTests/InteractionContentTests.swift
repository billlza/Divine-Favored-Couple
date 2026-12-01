import Foundation
@testable import GameKernel
import XCTest

final class InteractionContentTests: XCTestCase {
    private typealias Doc = ContentDocument
    private typealias Problem = InteractionContentError.Problem

    private let interactablesFile = "interactables_test.json"
    private let dialogueFile = "dialogue_test.json"

    private func read(interactables: Data, dialogue: Data) throws -> InteractionContent {
        try InteractionContent(namespace: nil, interactablesFile: interactablesFile, interactables: interactables,
                               dialogueFile: dialogueFile, dialogue: dialogue)
    }

    private func assertRejected(
        interactables: Data, dialogue: Data, in file: String, _ expected: Problem,
        _ message: String = "", line: UInt = #line
    ) {
        XCTAssertThrowsError(try read(interactables: interactables, dialogue: dialogue), message, line: line) { error in
            XCTAssertEqual(error as? InteractionContentError, InteractionContentError(file: file, problem: expected),
                           message, line: line)
        }
    }

    /// One valid interactable with one change.
    private func interactables(_ change: (inout [String: Any]) -> Void) throws -> Data {
        var item = Doc.interactable("talk", holdSeconds: 0.6)
        change(&item)
        return try Doc.data(Doc.interactables([item]))
    }

    /// One valid voiced line with one change.
    private func dialogue(_ change: (inout [String: Any]) -> Void) throws -> Data {
        var line = Doc.line("scene.line", voice: Doc.voice())
        change(&line)
        return try Doc.data(Doc.dialogue([Doc.script("scene", lines: [line])]))
    }

    private func validInteractables() throws -> Data { try interactables { _ in } }
    private func validDialogue() throws -> Data { try dialogue { _ in } }

    // MARK: - Reading

    func testAValidFileReadsAsWritten() throws {
        let content = try read(interactables: try Doc.data(Doc.interactables([
            Doc.interactable("well", at: SIMD3(1.5, -0.25, -7), radius: 2.5, viewHalfAngleDegrees: 60, priority: 0.75,
                             verb: "打水", holdSeconds: 0.6, onceOnly: true, context: "room"),
            Doc.interactable("talk"),
        ])), dialogue: try Doc.data(Doc.dialogue([Doc.script("scene", lines: [
            Doc.line("scene.a", speaker: "李清然", text: "第一句", voice: Doc.voice("voice_a", seconds: 2.5)),
            Doc.line("scene.b", speaker: "陈怀安", text: "第二句"),
        ])])))
        XCTAssertEqual(content.interactables.map(\.id.rawValue), ["well", "talk"])
        let well = content.interactables[0]
        XCTAssertEqual(well.position, SIMD3(1.5, -0.25, -7))
        XCTAssertEqual(well.radius, 2.5)
        XCTAssertEqual(well.viewHalfAngle, .pi / 3, accuracy: 1e-6)
        XCTAssertEqual(well.priority, 0.75)
        XCTAssertEqual(well.verb, "打水")
        XCTAssertEqual(well.confirmation, .hold(seconds: 0.6))
        XCTAssertTrue(well.onceOnly)
        XCTAssertEqual(well.context, .room)
        XCTAssertEqual(content.interactables[1].confirmation, .press, "no hold means a press")
        XCTAssertFalse(content.interactables[1].onceOnly)

        let script = well.dialogue
        XCTAssertEqual(script.id.rawValue, "scene")
        XCTAssertEqual(script.lines.map(\.id.rawValue), ["scene.a", "scene.b"])
        XCTAssertEqual(script.lines.map(\.speaker), ["李清然", "陈怀安"])
        XCTAssertEqual(script.lines.map(\.text), ["第一句", "第二句"])
        XCTAssertEqual(script.lines[0].voice?.id, "voice_a")
        XCTAssertEqual(script.lines[0].voice?.duration, 2.5)
        XCTAssertNil(script.lines[1].voice)
        XCTAssertEqual(content.interactables[1].dialogue, script)
    }

    /// Saves keep these names, so the rule is part of the save format: it may never become stricter.
    func testContentNamesFollowOneRule() {
        for valid in ["a", "pingxi.gate.talk", "scene_2-b", String(repeating: "x", count: 64)] {
            XCTAssertNotNil(ContentID(valid), valid)
        }
        for invalid in ["", "Gate", "a..b", ".a", "a.", "a b", "门", "a/b", String(repeating: "x", count: 65)] {
            XCTAssertNil(ContentID(invalid), invalid)
        }
    }

    // MARK: - The interactables file

    func testMalformedInteractablesNameTheFileAndTheField() throws {
        let cases: [(String, Data, Problem)] = [
            ("format", try Doc.data(["format": "dfc.dialogue", "version": 1, "interactables": []]),
             .unsupportedFormat("dfc.dialogue")),
            ("version", try Doc.data(["format": "dfc.interactables", "version": 2, "interactables": []]), .unsupportedVersion(2)),
            // The format and version are judged before anything else in the file.
            ("version with new keys", try Doc.data(["format": "dfc.interactables", "version": 2, "interactables": [], "lighting": "dusk"]),
             .unsupportedVersion(2)),
            ("the other file", try validDialogue(), .unsupportedFormat("dfc.dialogue")),
            ("no format", try Doc.data(["version": 1, "interactables": []]), .invalidValue("format")),
            ("top-level key", try Doc.data(Doc.interactables([Doc.interactable("talk")]).merging(["notes": "x"]) { $1 }),
             .unknownKey("notes")),
            ("empty list", try Doc.data(Doc.interactables([])), .invalidValue("interactables")),
            ("entry key", try interactables { $0["colour"] = "red" }, .unknownKey("interactables.0.colour")),
            ("position key", try interactables { $0["position"] = ["x": 0, "y": 0, "z": -2, "w": 1] },
             .unknownKey("interactables.0.position.w")),
            ("missing", try interactables { $0.removeValue(forKey: "radius") }, .invalidValue("interactables.0.radius")),
            ("missing axis", try interactables { $0["position"] = ["x": 0, "z": -2] }, .invalidValue("interactables.0.position.y")),
            ("null", try interactables { $0["verb"] = NSNull() }, .invalidValue("interactables.0.verb")),
            ("null hold", try interactables { $0["holdSeconds"] = NSNull() }, .invalidValue("interactables.0.holdSeconds")),
            ("type", try interactables { $0["radius"] = "3" }, .invalidValue("interactables.0.radius")),
            ("flag type", try interactables { $0["onceOnly"] = "yes" }, .invalidValue("interactables.0.onceOnly")),
            ("id", try interactables { $0["id"] = "Gate" }, .invalidValue("interactables.0.id")),
            ("empty id", try interactables { $0["id"] = "" }, .invalidValue("interactables.0.id")),
            ("dialogue name", try interactables { $0["dialogue"] = "a scene" }, .invalidValue("interactables.0.dialogue")),
            ("blank verb", try interactables { $0["verb"] = " \n" }, .invalidValue("interactables.0.verb")),
            ("invisible verb", try interactables { $0["verb"] = "\u{200B}" }, .invalidValue("interactables.0.verb")),
            ("long verb", try interactables { $0["verb"] = String(repeating: "谈", count: 33) }, .invalidValue("interactables.0.verb")),
            ("unknown context", try interactables { $0["context"] = "kitchen" }, .invalidValue("interactables.0.context")),
            ("no interact in dialogue", try interactables { $0["context"] = "dialogue" }, .invalidValue("interactables.0.context")),
            ("no interact in menus", try interactables { $0["context"] = "menu" }, .invalidValue("interactables.0.context")),
            ("no interact in cutscenes", try interactables { $0["context"] = "cinematic" }, .invalidValue("interactables.0.context")),
            ("no interact in the arena", try interactables { $0["context"] = "arena" }, .invalidValue("interactables.0.context")),
            ("unknown dialogue", try interactables { $0["dialogue"] = "elsewhere" }, .unknownDialogue("interactables.0.dialogue")),
        ]
        for (name, data, problem) in cases {
            assertRejected(interactables: data, dialogue: try validDialogue(), in: interactablesFile, problem, name)
        }
    }

    func testNumbersMustBeFiniteAndInRange() throws {
        let cases: [(String, Any, String)] = [
            ("radius", 0, "radius"), ("radius", -1, "radius"), ("radius", 100.5, "radius"), ("radius", 0.0999, "radius"),
            ("viewHalfAngleDegrees", 0, "viewHalfAngleDegrees"), ("viewHalfAngleDegrees", 180.5, "viewHalfAngleDegrees"),
            ("viewHalfAngleDegrees", 0.999, "viewHalfAngleDegrees"),
            // Too small to use; as the Float the rules work in they would even be 0, and every score 0/0.
            ("radius", 1e-50, "radius"), ("viewHalfAngleDegrees", 1e-50, "viewHalfAngleDegrees"),
            ("priority", -0.01, "priority"), ("priority", 1.01, "priority"),
            ("holdSeconds", 0, "holdSeconds"), ("holdSeconds", 10.5, "holdSeconds"),
            ("position", ["x": 100_000.5, "y": 0, "z": 0], "position.x"),
            // Far beyond the world, and beyond what any Float can hold.
            ("position", ["x": 0, "y": 1e39, "z": 0], "position.y"),
            ("position", ["x": 0, "y": 0, "z": -1e300], "position.z"),
        ]
        for (key, value, field) in cases {
            let data = try interactables { $0[key] = value }
            assertRejected(interactables: data, dialogue: try validDialogue(), in: interactablesFile,
                           .outOfRange("interactables.0.\(field)"), "\(key) = \(value)")
        }
        // The edges themselves are allowed.
        for (key, value) in [("radius", 0.1), ("radius", 100.0), ("viewHalfAngleDegrees", 1), ("viewHalfAngleDegrees", 180),
                             ("priority", 0), ("priority", 1), ("holdSeconds", 10)] as [(String, Double)] {
            XCTAssertNoThrow(try read(interactables: try interactables { $0[key] = value }, dialogue: try validDialogue()),
                             "\(key) = \(value)")
        }
        // JSON cannot spell infinity or NaN; a number too large for a Double never reaches a field.
        let valid = try XCTUnwrap(String(data: try interactables { $0["radius"] = 2 }, encoding: .utf8))
        XCTAssertTrue(valid.contains(#""radius":2"#))
        for huge in ["1e400", "-1e400"] {
            let overflowing = Data(valid.replacingOccurrences(of: #""radius":2"#, with: #""radius":\#(huge)"#).utf8)
            assertRejected(interactables: overflowing, dialogue: try validDialogue(), in: interactablesFile, .notJSON, huge)
        }
    }

    func testInteractableIdsAreUnique() throws {
        let data = try Doc.data(Doc.interactables([
            Doc.interactable("well"), Doc.interactable("talk"), Doc.interactable("well"),
        ]))
        assertRejected(interactables: data, dialogue: try validDialogue(), in: interactablesFile,
                       .duplicateID("interactables.2.id"))
    }

    func testDataThatIsNotAJSONObjectIsRejected() throws {
        for text in ["{oops", "[]", "", "\"dfc.interactables\""] {
            assertRejected(interactables: Data(text.utf8), dialogue: try validDialogue(), in: interactablesFile, .notJSON, text)
            assertRejected(interactables: try validInteractables(), dialogue: Data(text.utf8), in: dialogueFile, .notJSON, text)
        }
    }

    // MARK: - The dialogue file

    func testMalformedDialogueNamesTheFileAndTheField() throws {
        let cases: [(String, Data, Problem)] = [
            ("format", try Doc.data(["format": "dfc.input", "version": 1, "scripts": []]), .unsupportedFormat("dfc.input")),
            ("version", try Doc.data(["format": "dfc.dialogue", "version": 0, "scripts": []]), .unsupportedVersion(0)),
            ("version with new keys", try Doc.data(["format": "dfc.dialogue", "version": 2, "scripts": [], "music": "rain"]),
             .unsupportedVersion(2)),
            ("the other file", try validInteractables(), .unsupportedFormat("dfc.interactables")),
            ("long voice name", try dialogue { $0["voice"] = ["id": String(repeating: "v", count: 65), "seconds": 1] },
             .invalidValue("scripts.0.lines.0.voice.id")),
            ("top-level key", try Doc.data(Doc.scene.merging(["author": "x"]) { $1 }), .unknownKey("author")),
            ("no scripts", try Doc.data(Doc.dialogue([])), .invalidValue("scripts")),
            ("no lines", try Doc.data(Doc.dialogue([Doc.script("scene", lines: [])])), .invalidValue("scripts.0.lines")),
            ("script key", try Doc.data(Doc.dialogue([Doc.script("scene", lines: [Doc.line("a")]).merging(["mood": 1]) { $1 }])),
             .unknownKey("scripts.0.mood")),
            ("line key", try dialogue { $0["mood"] = "calm" }, .unknownKey("scripts.0.lines.0.mood")),
            ("voice key", try dialogue { $0["voice"] = ["id": "voice_test", "seconds": 1, "volume": 1] },
             .unknownKey("scripts.0.lines.0.voice.volume")),
            ("missing text", try dialogue { $0.removeValue(forKey: "text") }, .invalidValue("scripts.0.lines.0.text")),
            ("null voice", try dialogue { $0["voice"] = NSNull() }, .invalidValue("scripts.0.lines.0.voice")),
            ("voice without length", try dialogue { $0["voice"] = ["id": "voice_test"] },
             .invalidValue("scripts.0.lines.0.voice.seconds")),
            ("blank speaker", try dialogue { $0["speaker"] = "" }, .invalidValue("scripts.0.lines.0.speaker")),
            ("long speaker", try dialogue { $0["speaker"] = String(repeating: "陈", count: 33) },
             .invalidValue("scripts.0.lines.0.speaker")),
            ("blank text", try dialogue { $0["text"] = "  " }, .invalidValue("scripts.0.lines.0.text")),
            ("control text", try dialogue { $0["text"] = "\u{0007}" }, .invalidValue("scripts.0.lines.0.text")),
            // One character on screen, but 33 code points to lay out.
            ("marks piled on one character", try dialogue { $0["speaker"] = "陈" + String(repeating: "\u{0301}", count: 32) },
             .invalidValue("scripts.0.lines.0.speaker")),
            ("long text", try dialogue { $0["text"] = String(repeating: "字", count: 501) }, .invalidValue("scripts.0.lines.0.text")),
            ("line id", try dialogue { $0["id"] = "Line" }, .invalidValue("scripts.0.lines.0.id")),
            ("voice path", try dialogue { $0["voice"] = ["id": "../voice_test", "seconds": 1] },
             .invalidValue("scripts.0.lines.0.voice.id")),
            ("voice extension", try dialogue { $0["voice"] = ["id": "voice_test.wav", "seconds": 1] },
             .invalidValue("scripts.0.lines.0.voice.id")),
            ("empty voice", try dialogue { $0["voice"] = ["id": "", "seconds": 1] }, .invalidValue("scripts.0.lines.0.voice.id")),
            ("silent voice", try dialogue { $0["voice"] = ["id": "voice_test", "seconds": 0] },
             .outOfRange("scripts.0.lines.0.voice.seconds")),
            ("endless voice", try dialogue { $0["voice"] = ["id": "voice_test", "seconds": 600.5] },
             .outOfRange("scripts.0.lines.0.voice.seconds")),
        ]
        for (name, data, problem) in cases {
            assertRejected(interactables: try validInteractables(), dialogue: data, in: dialogueFile, problem, name)
        }
        // The edges themselves are allowed; lengths count code points, and every Chinese character is one.
        let edges: [(String, (inout [String: Any]) -> Void)] = [
            ("longest recording", { $0["voice"] = ["id": "voice_test", "seconds": 600] }),
            ("longest voice name", { $0["voice"] = ["id": String(repeating: "v", count: 64), "seconds": 1] }),
            ("longest speaker", { $0["speaker"] = String(repeating: "陈", count: 32) }),
            ("longest text", { $0["text"] = String(repeating: "字", count: 500) }),
        ]
        for (name, change) in edges {
            XCTAssertNoThrow(try read(interactables: try validInteractables(), dialogue: try dialogue(change)), name)
        }
        XCTAssertNoThrow(try read(interactables: try interactables { $0["verb"] = String(repeating: "谈", count: 32) },
                                  dialogue: try validDialogue()), "longest verb")
    }

    func testWithANamespaceEveryNameStartsWithItAndADot() throws {
        func read(_ talk: String, scene: String = "pingxi.scene", line: String = "pingxi.scene.a") throws -> InteractionContent {
            try InteractionContent(
                namespace: "pingxi", interactablesFile: interactablesFile,
                interactables: try Doc.data(Doc.interactables([Doc.interactable(talk, dialogue: scene)])),
                dialogueFile: dialogueFile, dialogue: try Doc.data(Doc.dialogue([Doc.script(scene, lines: [Doc.line(line)])])))
        }
        XCTAssertEqual(try read("pingxi.talk").interactables.map(\.id.rawValue), ["pingxi.talk"])
        let cases: [(String, () throws -> InteractionContent, InteractionContentError)] = [
            ("interactable", { try read("talk") },
             InteractionContentError(file: interactablesFile, problem: .outsideNamespace("interactables.0.id"))),
            ("a name that only begins the same", { try read("pingxis.talk") },
             InteractionContentError(file: interactablesFile, problem: .outsideNamespace("interactables.0.id"))),
            ("the namespace alone", { try read("pingxi") },
             InteractionContentError(file: interactablesFile, problem: .outsideNamespace("interactables.0.id"))),
            ("script", { try read("pingxi.talk", scene: "scene") },
             InteractionContentError(file: dialogueFile, problem: .outsideNamespace("scripts.0.id"))),
            ("line", { try read("pingxi.talk", line: "scene.a") },
             InteractionContentError(file: dialogueFile, problem: .outsideNamespace("scripts.0.lines.0.id"))),
        ]
        for (name, load, expected) in cases {
            XCTAssertThrowsError(try load(), name) { error in
                XCTAssertEqual(error as? InteractionContentError, expected, name)
            }
        }
    }

    func testValuesKeepTheirRulesWhereverTheyAreMade() throws {
        func name(_ raw: String) throws -> ContentID { try XCTUnwrap(ContentID(raw), raw) }
        XCTAssertThrowsError(try DialogueScript(id: try name("empty"), lines: [])) { error in
            XCTAssertEqual(error as? Problem, .invalidValue("lines"), "a script without lines could not be played")
        }
        let line = try DialogueScript.Line(id: try name("twice.a"), speaker: "陈怀安", text: "……", voice: nil)
        XCTAssertThrowsError(try DialogueScript(id: try name("twice"), lines: [line, line])) { error in
            XCTAssertEqual(error as? Problem, .duplicateID("lines.1.id"))
        }
        XCTAssertThrowsError(try DialogueScript.Voice(id: "voice_test", seconds: .nan)) { error in
            XCTAssertEqual(error as? Problem, .outOfRange("seconds"))
        }
        let script = try DialogueScript(id: try name("scene"), lines: [line])
        func interactable(radius: Float = 2, degrees: Float = 90, position: SIMD3<Float> = .zero) throws -> Interactable {
            try Interactable(id: try name("talk"), position: position, radius: radius, viewHalfAngleDegrees: degrees,
                             priority: 0, verb: "交谈", holdSeconds: nil, onceOnly: false, context: .world, dialogue: script)
        }
        XCTAssertNoThrow(try interactable())
        for (problem, make) in [
            (Problem.outOfRange("radius"), { try interactable(radius: 0) }),
            (.outOfRange("radius"), { try interactable(radius: .nan) }),
            (.outOfRange("viewHalfAngleDegrees"), { try interactable(degrees: .infinity) }),
            (.outOfRange("position.z"), { try interactable(position: SIMD3(0, 0, .nan)) }),
        ] as [(Problem, () throws -> Interactable)] {
            XCTAssertThrowsError(try make()) { error in XCTAssertEqual(error as? Problem, problem) }
        }
    }

    func testScriptAndLineIdsAreUnique() throws {
        let twoScenes = try Doc.data(Doc.dialogue([
            Doc.script("scene", lines: [Doc.line("scene.a")]), Doc.script("scene", lines: [Doc.line("scene.b")]),
        ]))
        assertRejected(interactables: try validInteractables(), dialogue: twoScenes, in: dialogueFile,
                       .duplicateID("scripts.1.id"))

        // Lines are recorded as seen by name alone, so a name belongs to one line in the whole file.
        let sharedLine = try Doc.data(Doc.dialogue([
            Doc.script("scene", lines: [Doc.line("scene.a"), Doc.line("scene.b")]),
            Doc.script("other", lines: [Doc.line("other.a"), Doc.line("scene.b")]),
        ]))
        assertRejected(interactables: try validInteractables(), dialogue: sharedLine, in: dialogueFile,
                       .duplicateID("scripts.1.lines.1.id"))
    }

    func testEachFileIsBlamedForItsOwnProblems() throws {
        let brokenInteractables = try interactables { $0["radius"] = -1 }
        let brokenDialogue = try dialogue { $0["speaker"] = "" }
        assertRejected(interactables: brokenInteractables, dialogue: try validDialogue(), in: interactablesFile,
                       .outOfRange("interactables.0.radius"))
        assertRejected(interactables: try validInteractables(), dialogue: brokenDialogue, in: dialogueFile,
                       .invalidValue("scripts.0.lines.0.speaker"))
        // The dialogue is read first: interactables are checked against it.
        assertRejected(interactables: brokenInteractables, dialogue: brokenDialogue, in: dialogueFile,
                       .invalidValue("scripts.0.lines.0.speaker"))
    }

    func testLoadingAPlaceNeedsBothFilesAndHoldsEveryNameToThePlace() throws {
        /// A fresh folder for every case, since a bundle may remember what it found.
        func bundle(_ files: [String: Data], folders: [String] = []) throws -> Bundle {
            let folder = FileManager.default.temporaryDirectory.appendingPathComponent("content-\(UUID().uuidString)", isDirectory: true)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
            addTeardownBlock { try FileManager.default.removeItem(at: folder) }
            for (name, data) in files { try data.write(to: folder.appendingPathComponent(name)) }
            for name in folders {
                try FileManager.default.createDirectory(at: folder.appendingPathComponent(name), withIntermediateDirectories: false)
            }
            return try XCTUnwrap(Bundle(url: folder))
        }
        func failure(_ bundle: Bundle) -> InteractionContentError? {
            do {
                _ = try InteractionContent.load(.pingxi, from: bundle)
                return nil
            } catch {
                return error
            }
        }
        let interactables = try Doc.data(Doc.interactables([Doc.interactable("pingxi.talk", dialogue: "pingxi.scene")]))
        let dialogue = try Doc.data(Doc.dialogue([Doc.script("pingxi.scene", lines: [Doc.line("pingxi.scene.a")])]))

        let complete = try InteractionContent.load(.pingxi, from: try bundle([
            "interactables_pingxi.json": interactables, "dialogue_pingxi.json": dialogue,
        ]))
        XCTAssertEqual(complete.interactables.map(\.id.rawValue), ["pingxi.talk"])
        XCTAssertEqual(failure(try bundle(["dialogue_pingxi.json": dialogue])),
                       InteractionContentError(file: "interactables_pingxi.json", problem: .missing))
        XCTAssertEqual(failure(try bundle(["interactables_pingxi.json": interactables])),
                       InteractionContentError(file: "dialogue_pingxi.json", problem: .missing))
        // A folder where the file should be is there but cannot be read as one.
        let unreadable = failure(try bundle(["interactables_pingxi.json": interactables], folders: ["dialogue_pingxi.json"]))
        XCTAssertEqual(unreadable?.file, "dialogue_pingxi.json")
        guard case .unreadable = unreadable?.problem else { return XCTFail("\(String(describing: unreadable))") }

        let foreign = try Doc.data(Doc.interactables([Doc.interactable("talk", dialogue: "pingxi.scene")]))
        XCTAssertEqual(failure(try bundle(["interactables_pingxi.json": foreign, "dialogue_pingxi.json": dialogue])),
                       InteractionContentError(file: "interactables_pingxi.json", problem: .outsideNamespace("interactables.0.id")))
    }

    func testTheBundledContentLoads() throws {
        let content = try InteractionContent.load(.pingxi)
        XCTAssertFalse(content.interactables.isEmpty)
        XCTAssertEqual(try InteractionContent.load(.pingxi), content, "loading is deterministic")
    }
}
