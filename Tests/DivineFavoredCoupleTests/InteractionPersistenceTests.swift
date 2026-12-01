import Foundation
import XCTest
@testable import DivineFavoredCoupleApp
@testable import GameKernel

@MainActor
final class InteractionPersistenceTests: XCTestCase {
    private func name(_ raw: String) throws -> ContentID { try XCTUnwrap(ContentID(raw), raw) }

    /// Six names in each list, recorded out of order.
    private let used = ["pingxi.well", "pingxi.note", "pingxi.cart", "pingxi.lamp", "pingxi.bell", "pingxi.drum"]
    private let lines = ["pingxi.gate.sleeves", "pingxi.gate.question", "pingxi.gate.answer", "pingxi.inn.b", "pingxi.inn.a",
                         "pingxi.ferry.c"]
    private let scenes = ["pingxi.inn", "pingxi.gate", "pingxi.ferry", "pingxi.well", "pingxi.cart", "pingxi.bell"]

    private func record() throws -> InteractionRecord {
        var record = InteractionRecord()
        for raw in used { record.recordUse(of: try name(raw)) }
        for raw in lines { record.recordSeen(line: try name(raw)) }
        for raw in scenes { record.recordSeen(scene: try name(raw)) }
        return record
    }

    /// A checkpoint a version 6 save can hold, so that migrating has something besides the record to keep.
    private func checkpoint() throws -> CangyunWalkCheckpoint {
        CangyunWalkCheckpoint(route: .pingxi, point: try CangyunWalkRoute.load(.pingxi).spawn, facing: 0.5)
    }

    private func saveURL() throws -> URL {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(
            "interaction-persistence-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        addTeardownBlock { try FileManager.default.removeItem(at: directory) }
        return directory.appendingPathComponent("save.json")
    }

    private func json(_ data: Data) throws -> [String: Any] {
        try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
    }

    /// The bytes a version 6 build wrote: everything of today's save except the interaction record.
    private func versionSixBytes(of state: SaveState) throws -> Data {
        var document = try json(JSONEncoder().encode(state))
        document["schemaVersion"] = 6
        XCTAssertNotNil(document.removeValue(forKey: "interactions"))
        return try JSONSerialization.data(withJSONObject: document, options: [.sortedKeys])
    }

    func testTheRecordRoundTripsThroughAVersion7Save() async throws {
        let url = try saveURL()
        var state = SaveState(saveId: "record", lastSaveTimestamp: 7)
        state.interactions = try record()
        try await SaveManager().save(state: state, to: url)

        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, state)
        let disk = try json(Data(contentsOf: url))
        XCTAssertEqual(disk["schemaVersion"] as? Int, 7)
        let interactions = try XCTUnwrap(disk["interactions"] as? [String: [String]])
        XCTAssertEqual(interactions, ["usedInteractions": used.sorted(), "seenLines": lines.sorted(), "seenScenes": scenes.sorted()],
                       "sorted, so equal records write equal bytes")
        XCTAssertNotEqual(used, used.sorted(), "the names went in out of order")
    }

    func testAVersion6SaveReadsWithAnEmptyRecordAndItsBytesBecomeTheBackup() async throws {
        let url = try saveURL()
        var original = SaveState(saveId: "from-six", shop: ShopState(coupons: 42))
        try original.narrative.advance(with: .openPhone)
        original.walkCheckpoint = try checkpoint()
        let six = try versionSixBytes(of: original)
        try six.write(to: url)

        let service = SaveService()
        var loaded = try await service.load(from: url)
        XCTAssertEqual(loaded.schemaVersion, 6, "the version is the reader's to migrate")
        XCTAssertEqual(loaded.interactions, InteractionRecord())
        XCTAssertEqual(loaded.shop.coupons, 42)
        XCTAssertEqual(loaded.narrative, original.narrative)
        XCTAssertEqual(loaded.walkCheckpoint, try checkpoint())
        XCTAssertEqual(try Data(contentsOf: url), six, "reading changes nothing")

        do {
            try await SaveManager().save(state: loaded, to: url)
            XCTFail("a version 6 state cannot be written")
        } catch SaveManager.SaveError.invalidWriteVersion(_, let found, let expected) {
            XCTAssertEqual(found, 6)
            XCTAssertEqual(expected, 7)
        }
        XCTAssertEqual(try Data(contentsOf: url), six)

        loaded.schemaVersion = SaveState.currentVersion
        try await service.save(state: loaded, to: url)
        XCTAssertEqual(try Data(contentsOf: SaveManager.backupURL(for: url)), six, "the version 6 bytes, unchanged")
        let rewritten = try await SaveManager().load(from: url)
        XCTAssertEqual(rewritten, loaded)
        XCTAssertEqual(rewritten.walkCheckpoint, try checkpoint())
        let disk = try json(Data(contentsOf: url))
        XCTAssertEqual(disk["schemaVersion"] as? Int, 7)
        XCTAssertNotNil(disk["interactions"])
    }

    func testTheGameMigratesAVersion6SaveWhenItLoads() async throws {
        let url = try saveURL()
        var original = SaveState(saveId: "from-six", shop: ShopState(coupons: 42))
        original.walkCheckpoint = try checkpoint()
        let six = try versionSixBytes(of: original)
        try six.write(to: url)

        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        XCTAssertTrue(game.canPlay, game.persistenceError?.localizedDescription ?? "")
        XCTAssertEqual(game.saveState.interactions, InteractionRecord())
        XCTAssertEqual(game.saveState.walkCheckpoint, try checkpoint())
        XCTAssertEqual(try Data(contentsOf: SaveManager.backupURL(for: url)), six)
        let disk = try await SaveManager().load(from: url)
        XCTAssertEqual(disk.schemaVersion, SaveState.currentVersion)
        XCTAssertEqual(disk.saveId, "from-six")
        XCTAssertEqual(disk.shop.coupons, 42)
        XCTAssertEqual(disk.interactions, InteractionRecord())
        XCTAssertEqual(disk.walkCheckpoint, try checkpoint())
    }

    /// Where in the save a decoding failure points, as a dotted path in the form `StrictJSON` names its own.
    private func failurePath(_ error: any Error) -> String? {
        let path: [any CodingKey]
        switch error {
        case DecodingError.keyNotFound(let key, let context): path = context.codingPath + [key]
        case DecodingError.typeMismatch(_, let context), DecodingError.valueNotFound(_, let context),
             DecodingError.dataCorrupted(let context):
            path = context.codingPath
        case StrictJSON.Failure.unknownKey(let dotted): return dotted
        default: return nil
        }
        return StrictJSON.dotted(path)
    }

    func testAVersion7SaveMustCarryAWholeRecord() async throws {
        let whole = try json(JSONEncoder().encode(SaveState(saveId: "whole", lastSaveTimestamp: 1)))
        let control = try saveURL()
        try JSONSerialization.data(withJSONObject: whole).write(to: control)
        let loaded = try await SaveManager().load(from: control)
        XCTAssertEqual(loaded.saveId, "whole", "the undamaged document loads")

        let none: [String] = []
        let damaged: [(String, String, (inout [String: Any]) -> Void)] = [
            ("no record", "interactions", { $0.removeValue(forKey: "interactions") }),
            ("a list missing", "interactions.seenScenes", { $0["interactions"] = ["usedInteractions": none, "seenLines": none] }),
            ("a name twice", "interactions.usedInteractions", {
                $0["interactions"] = ["usedInteractions": ["a", "a"], "seenLines": none, "seenScenes": none]
            }),
            ("not a name", "interactions.seenLines.0", {
                $0["interactions"] = ["usedInteractions": none, "seenLines": ["Gate Talk"], "seenScenes": none]
            }),
            ("not a list", "interactions.usedInteractions", {
                $0["interactions"] = ["usedInteractions": "a", "seenLines": none, "seenScenes": none] as [String: Any]
            }),
            ("null", "interactions", { $0["interactions"] = NSNull() }),
            // A misspelt list would otherwise vanish on the next save.
            ("a list it does not define", "interactions.seenScene", {
                $0["interactions"] = ["usedInteractions": none, "seenLines": none, "seenScenes": none, "seenScene": ["pingxi.gate"]]
            }),
        ]
        for (problem, path, damage) in damaged {
            let url = try saveURL()
            var document = whole
            damage(&document)
            let bytes = try JSONSerialization.data(withJSONObject: document)
            try bytes.write(to: url)
            do {
                _ = try await SaveManager().load(from: url)
                XCTFail("\(problem) must not load")
            } catch SaveManager.SaveError.invalidData(let failedURL, let underlying) {
                XCTAssertEqual(failedURL, url, problem)
                XCTAssertEqual(failurePath(underlying), path, "\(problem): \(underlying)")
            }
            do {
                try await SaveManager().save(state: SaveState(), to: url)
                XCTFail("\(problem) must not be overwritten")
            } catch SaveManager.SaveError.invalidData(let failedURL, _) {
                XCTAssertEqual(failedURL, url, problem)
            }
            XCTAssertEqual(try Data(contentsOf: url), bytes, problem)
            XCTAssertFalse(FileManager.default.fileExists(atPath: SaveManager.backupURL(for: url).path), problem)
        }
    }

    func testAnUnknownListIsNamedInTheMessage() async throws {
        let url = try saveURL()
        var document = try json(JSONEncoder().encode(SaveState(saveId: "named", lastSaveTimestamp: 1)))
        let none: [String] = []
        document["interactions"] = ["usedInteractions": none, "seenLines": none, "seenScenes": none, "seenScene": ["pingxi.gate"]]
        try JSONSerialization.data(withJSONObject: document).write(to: url)
        do {
            _ = try await SaveManager().load(from: url)
            XCTFail("a record with a list it does not define must not load")
        } catch let error as SaveManager.SaveError {
            XCTAssertTrue(error.localizedDescription.contains("interactions.seenScene"), error.localizedDescription)
        }
    }

    func testAVersion8SaveIsStillRefusedBeforeItIsRead() async throws {
        let url = try saveURL()
        let future = Data(#"{"schemaVersion":8,"interactions":{"somethingNew":true}}"#.utf8)
        try future.write(to: url)
        do {
            _ = try await SaveManager().load(from: url)
            XCTFail("a newer save must not load")
        } catch SaveManager.SaveError.unsupportedVersion(_, let found, let supported) {
            XCTAssertEqual(found, 8)
            XCTAssertEqual(supported, 1...7)
        }
        XCTAssertEqual(try Data(contentsOf: url), future)
    }
}
