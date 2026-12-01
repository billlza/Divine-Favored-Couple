import Foundation
import XCTest
@testable import GameKernel
@testable import DivineFavoredCoupleApp

@MainActor
final class NarrativePersistenceTests: XCTestCase {
    func testSupperChoicesSurviveRelaunchAndReachDistinctKeepsakeReadings() async throws {
        var readings = Set<String>()
        for impression in [NarrativeProgress.FirstImpression.voice, .gesture] {
            let url = try saveURL()
            let game = GameStateManager(saveURL: url, automaticallyLoad: false)
            await game.loadGame()
            for _ in 0..<2 { await game.selectStoryChoiceOption(try XCTUnwrap(game.activeStoryChoice?.options.first)) }
            let supper = try XCTUnwrap(game.activeStoryChoice)
            XCTAssertEqual(supper.checkpoint, .offerMeal)
            let option = try XCTUnwrap(supper.options.first { $0.firstImpression == impression })
            await game.selectStoryChoiceOption(option)
            let restored = GameStateManager(saveURL: url, automaticallyLoad: false)
            await restored.loadGame()
            XCTAssertEqual(restored.activeStoryChoice?.checkpoint, .warnOfWolves)
            XCTAssertEqual(restored.saveState.narrative.firstImpression, impression)
            for _ in 0..<2 { await restored.selectStoryChoiceOption(try XCTUnwrap(restored.activeStoryChoice?.options.first)) }
            let disk = try await SaveManager().load(from: url)
            XCTAssertTrue(disk.narrative.isComplete)
            readings.insert(OpeningChapter.keepsakeMemory(disk.narrative.firstImpression))
        }
        XCTAssertEqual(readings.count, 2)
    }

    func testLegacySupperKeepsItsProgressAndRejectsAPrematureMemory() throws {
        var legacy = NarrativeProgress()
        for item in NarrativeProgress.Decision.allCases.prefix(3) { try legacy.advance(with: item) }
        let data = try JSONEncoder().encode(legacy)
        XCTAssertNil(try JSONDecoder().decode(NarrativeProgress.self, from: data).firstImpression)
        let early = Data(#"{"decisions":[],"firstImpression":"voice"}"#.utf8)
        XCTAssertThrowsError(try JSONDecoder().decode(NarrativeProgress.self, from: early))
        var new = NarrativeProgress()
        XCTAssertThrowsError(try new.advance(with: .openPhone, impression: .gesture))
        XCTAssertTrue(new.decisions.isEmpty)
    }
    func testLegacySaveStartsChapterWithoutResettingInventory() throws {
        let original = SaveState(player: PlayerState(reserve: 73), shop: ShopState(coupons: 19))
        let encoded = try JSONEncoder().encode(original)
        var json = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
        json["schemaVersion"] = 4
        json.removeValue(forKey: "narrative")
        let migrated = try JSONDecoder().decode(SaveState.self, from: JSONSerialization.data(withJSONObject: json))
        XCTAssertEqual(migrated.schemaVersion, 4)
        XCTAssertEqual(migrated.player.reserve, 73)
        XCTAssertEqual(migrated.shop.coupons, 19)
        XCTAssertEqual(migrated.narrative.nextDecision, .openPhone)
    }

    func testCurrentSaveRequiresNarrativeAndRejectsDuplicateCheckpoints() throws {
        var json = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(SaveState())) as? [String: Any])
        json.removeValue(forKey: "narrative")
        let missing = try JSONSerialization.data(withJSONObject: json)
        XCTAssertThrowsError(try JSONDecoder().decode(SaveState.self, from: missing))
        let duplicate = Data(#"{"decisions":["rainy_night.open_phone","rainy_night.open_phone"]}"#.utf8)
        XCTAssertThrowsError(try JSONDecoder().decode(NarrativeProgress.self, from: duplicate))
        let skipped = Data(#"{"decisions":["rainy_night.receive_amulet"]}"#.utf8)
        XCTAssertThrowsError(try JSONDecoder().decode(NarrativeProgress.self, from: skipped))
    }

    func testNewGameActuallyWritesBeforeBecomingPlayable() async throws {
        let url = try saveURL()
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        XCTAssertFalse(game.canPlay)
        await game.loadGame()
        XCTAssertTrue(game.canPlay, game.persistenceError?.localizedDescription ?? "")
        let saved = try await SaveManager().load(from: url)
        XCTAssertEqual(saved, game.saveState)
        XCTAssertEqual(game.activeStoryChoice?.checkpoint, .openPhone)
    }

    func testOpeningChoiceResumesAtNextCheckpointAndCannotBeAppliedTwice() async throws {
        let url = try saveURL()
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        let initial = try XCTUnwrap(game.activeStoryChoice?.options.first)
        await game.selectStoryChoiceOption(initial)
        XCTAssertEqual(game.saveState.narrative.decisions, [.openPhone])
        await game.selectStoryChoiceOption(initial)
        XCTAssertEqual(game.saveState.narrative.decisions, [.openPhone])
        let reopened = GameStateManager(saveURL: url, automaticallyLoad: false)
        await reopened.loadGame()
        XCTAssertTrue(reopened.canPlay)
        XCTAssertEqual(reopened.activeStoryChoice?.checkpoint, .repairShelter)
        XCTAssertEqual(reopened.saveState.saveId, game.saveState.saveId)
        XCTAssertEqual(reopened.saveState.player.merit, game.saveState.player.merit)
    }

    func testOptionMustBelongToPresentedChoiceBeforeChargingResources() async throws {
        let game = GameStateManager(saveURL: try saveURL(), automaticallyLoad: false)
        await game.loadGame()
        let before = game.saveState
        let unrelated = StoryChoice.Option(id: "unrelated", title: "", description: "", cost: BranchCost(g: 100))
        await game.selectStoryChoiceOption(unrelated)
        XCTAssertEqual(game.saveState, before)
    }

    func testInvalidTimestampCannotReachOfflineArithmeticOrReplaceSave() async throws {
        let url = try saveURL()
        var state = SaveState()
        state.lastSaveTimestamp = .min
        let bytes = try JSONEncoder().encode(state)
        try bytes.write(to: url)
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        XCTAssertFalse(game.canPlay)
        XCTAssertTrue(game.canRecoverBackup)
        XCTAssertEqual(try Data(contentsOf: url), bytes)
        let healthyURL = try saveURL()
        let manager = SaveManager()
        try await manager.save(state: SaveState(), to: healthyURL)
        let healthyBytes = try Data(contentsOf: healthyURL)
        do {
            try await manager.save(state: state, to: healthyURL)
            XCTFail("Invalid timestamp must not be written")
        } catch SaveManager.SaveError.invalidData {
            XCTAssertEqual(try Data(contentsOf: healthyURL), healthyBytes)
            XCTAssertFalse(FileManager.default.fileExists(atPath: SaveManager.backupURL(for: healthyURL).path))
        }
    }

    func testCorruptSaveBlocksActionsAndWritesUntilExplicitRecovery() async throws {
        let url = try saveURL()
        let original = SaveState(shop: ShopState(coupons: 42))
        let valid = try JSONEncoder().encode(original)
        let corrupted = Data("broken save".utf8)
        try corrupted.write(to: url)
        let backup = SaveManager.backupURL(for: url)
        try valid.write(to: backup)
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        XCTAssertFalse(game.canPlay)
        XCTAssertTrue(game.canRecoverBackup)
        let memoryBefore = game.saveState
        await game.claimDaily()
        game.equip(skill: .goldenBell, to: .slot1)
        let saved = await game.saveGame()
        XCTAssertFalse(saved)
        XCTAssertEqual(game.saveState, memoryBefore)
        XCTAssertEqual(try Data(contentsOf: url), corrupted)
        XCTAssertEqual(try Data(contentsOf: backup), valid)
        await game.recoverBackup()
        XCTAssertTrue(game.canPlay, game.persistenceError?.localizedDescription ?? "")
        XCTAssertEqual(game.saveState.saveId, original.saveId)
        XCTAssertEqual(game.saveState.shop.coupons, 42)
        let preserved = try FileManager.default.contentsOfDirectory(at: url.deletingLastPathComponent(), includingPropertiesForKeys: nil)
            .filter { $0.lastPathComponent.hasPrefix("save.json.damaged-") }
        XCTAssertEqual(preserved.count, 1)
        XCTAssertEqual(try Data(contentsOf: XCTUnwrap(preserved.first)), corrupted)
    }

    func testFutureVersionNeverFallsBackToOlderBackup() async throws {
        let url = try saveURL()
        let future = Data(#"{"schemaVersion":999}"#.utf8)
        let backup = try JSONEncoder().encode(SaveState())
        try future.write(to: url)
        try backup.write(to: SaveManager.backupURL(for: url))
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        XCTAssertFalse(game.canPlay)
        XCTAssertFalse(game.canRecoverBackup)
        await game.recoverBackup()
        await game.claimDaily()
        let saved = await game.saveGame()
        XCTAssertFalse(saved)
        XCTAssertEqual(try Data(contentsOf: url), future)
        XCTAssertEqual(try Data(contentsOf: SaveManager.backupURL(for: url)), backup)
    }

    func testFailedChapterWriteRetainsProgressForRetry() async throws {
        let url = try saveURL()
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        let backup = SaveManager.backupURL(for: url)
        try FileManager.default.createDirectory(at: backup, withIntermediateDirectories: false)
        let option = try XCTUnwrap(game.activeStoryChoice?.options.first)
        await game.selectStoryChoiceOption(option)
        XCTAssertFalse(game.canPlay)
        XCTAssertEqual(game.persistencePhase, .saveFailed)
        XCTAssertEqual(game.saveState.narrative.decisions, [.openPhone])
        let onDisk = try await SaveManager().load(from: url)
        XCTAssertTrue(onDisk.narrative.decisions.isEmpty)
        try FileManager.default.removeItem(at: backup)
        await game.retrySave()
        XCTAssertTrue(game.canPlay)
        let retried = try await SaveManager().load(from: url)
        XCTAssertEqual(retried.narrative.decisions, [.openPhone])
        XCTAssertEqual(game.activeStoryChoice?.checkpoint, .repairShelter)
    }

    func testRetryAndLoadCannotRaceAwayUnsavedChapterProgress() async throws {
        let url = try saveURL()
        let storage = SessionBarrierPersistence()
        let game = GameStateManager(saveURL: url, saveService: SaveService(storage: storage), automaticallyLoad: false)
        await game.loadGame()
        let backup = SaveManager.backupURL(for: url)
        try FileManager.default.createDirectory(at: backup, withIntermediateDirectories: false)
        await game.selectStoryChoiceOption(try XCTUnwrap(game.activeStoryChoice?.options.first))
        XCTAssertEqual(game.persistencePhase, .saveFailed)
        try FileManager.default.removeItem(at: backup)
        await storage.holdNext(.save)
        let retry = Task { await game.retrySave() }
        try await waitForGate(storage)
        await game.loadGame()
        XCTAssertEqual(game.persistencePhase, .loading)
        XCTAssertEqual(game.saveState.narrative.decisions, [.openPhone])
        let reads = await storage.loadCount
        XCTAssertEqual(reads, 1)
        await storage.release()
        await retry.value
        let disk = try await SaveManager().load(from: url)
        XCTAssertEqual(disk.narrative.decisions, [.openPhone])
        XCTAssertTrue(game.canPlay)
    }

    func testRecoveryOwnsSessionUntilReloadCompletes() async throws {
        let url = try saveURL()
        try Data("damaged".utf8).write(to: url)
        let state = SaveState(shop: ShopState(coupons: 83))
        try JSONEncoder().encode(state).write(to: SaveManager.backupURL(for: url))
        let storage = SessionBarrierPersistence()
        let game = GameStateManager(saveURL: url, saveService: SaveService(storage: storage), automaticallyLoad: false)
        await game.loadGame()
        await storage.holdNext(.recover)
        let recovery = Task { await game.recoverBackup() }
        try await waitForGate(storage)
        await game.loadGame()
        await game.recoverBackup()
        let reads = await storage.loadCount
        XCTAssertEqual(reads, 1)
        XCTAssertEqual(game.persistencePhase, .loading)
        await storage.release()
        await recovery.value
        XCTAssertTrue(game.canPlay)
        XCTAssertEqual(game.saveState.saveId, state.saveId)
        XCTAssertEqual(game.saveState.shop.coupons, 83)
    }

    func testNextChapterChoiceIsNotPresentedUntilCommitCompletes() async throws {
        let url = try saveURL()
        let storage = SessionBarrierPersistence()
        let game = GameStateManager(saveURL: url, saveService: SaveService(storage: storage), automaticallyLoad: false)
        await game.loadGame()
        let first = try XCTUnwrap(game.activeStoryChoice?.options.first)
        await storage.holdNext(.save)
        let selection = Task { await game.selectStoryChoiceOption(first) }
        try await waitForGate(storage)
        XCTAssertTrue(game.isCommittingStoryChoice)
        game.continueOpeningChapter()
        game.presentStoryChoice(OpeningChapter.choice(for: .repairShelter))
        await game.selectStoryChoiceOption(first)
        XCTAssertNil(game.activeStoryChoice)
        XCTAssertEqual(game.saveState.narrative.decisions, [.openPhone])
        await storage.release()
        await selection.value
        XCTAssertFalse(game.isCommittingStoryChoice)
        XCTAssertEqual(game.activeStoryChoice?.checkpoint, .repairShelter)
    }

    func testFinalCheckpointRemainsCommittingUntilItReachesDisk() async throws {
        let url = try saveURL()
        var state = SaveState()
        for decision in NarrativeProgress.Decision.allCases.dropLast() {
            try state.narrative.advance(with: decision)
        }
        try await SaveManager().save(state: state, to: url)
        let storage = SessionBarrierPersistence()
        let game = GameStateManager(saveURL: url, saveService: SaveService(storage: storage), automaticallyLoad: false)
        await game.loadGame()
        let last = try XCTUnwrap(game.activeStoryChoice?.options.first)
        await storage.holdNext(.save)
        let selection = Task { await game.selectStoryChoiceOption(last) }
        try await waitForGate(storage)
        XCTAssertTrue(game.saveState.narrative.isComplete)
        XCTAssertTrue(game.isCommittingStoryChoice)
        let beforeCommit = try await SaveManager().load(from: url)
        XCTAssertFalse(beforeCommit.narrative.isComplete)
        await storage.release()
        await selection.value
        XCTAssertFalse(game.isCommittingStoryChoice)
        let committed = try await SaveManager().load(from: url)
        XCTAssertTrue(committed.narrative.isComplete)
    }

    private func waitForGate(_ storage: SessionBarrierPersistence) async throws {
        let deadline = ContinuousClock.now + .seconds(5)
        while !(await storage.isWaiting) {
            guard ContinuousClock.now < deadline else { throw BarrierObservation.timedOut }
            await Task.yield()
        }
    }

    private enum BarrierObservation: Error { case timedOut }

    private func saveURL() throws -> URL {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        addTeardownBlock { try FileManager.default.removeItem(at: directory) }
        return directory.appendingPathComponent("save.json")
    }
}

/// Every successful operation reaches the real JSON store; the gate only exposes reentrancy.
private actor SessionBarrierPersistence: SavePersistence {
    enum Operation { case save, recover }
    private let manager = SaveManager()
    private var nextHeldOperation: Operation?
    private var continuation: CheckedContinuation<Void, Never>?
    private(set) var loadCount = 0
    var isWaiting: Bool { continuation != nil }

    func holdNext(_ operation: Operation) {
        precondition(continuation == nil && nextHeldOperation == nil)
        nextHeldOperation = operation
    }

    func release() {
        precondition(continuation != nil)
        continuation?.resume()
        continuation = nil
    }

    func save(state: SaveState, to url: URL) async throws {
        await gate(.save)
        try await manager.save(state: state, to: url)
    }

    func load(from url: URL) async throws -> SaveState {
        loadCount += 1
        return try await manager.load(from: url)
    }

    func recover(from url: URL, backupURL: URL) async throws -> SaveManager.RecoveryResult {
        await gate(.recover)
        return try await manager.recover(from: url, backupURL: backupURL)
    }

    private func gate(_ operation: Operation) async {
        guard nextHeldOperation == operation else { return }
        nextHeldOperation = nil
        await withCheckedContinuation { continuation = $0 }
    }
}
