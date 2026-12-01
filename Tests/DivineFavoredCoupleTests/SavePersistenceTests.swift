import Foundation
import XCTest
@testable import GameKernel

@MainActor
final class SavePersistenceTests: XCTestCase {
    func testFirstSaveCreatesParentDirectoryAndRoundTrips() async throws {
        let root = try temporaryDirectory()
        let url = root.appendingPathComponent("nested/save.json")
        let manager = SaveManager()
        let state = snapshot(1)

        try await manager.save(state: state, to: url)

        let loaded = try await manager.load(from: url)
        XCTAssertEqual(loaded, state)
        XCTAssertFalse(FileManager.default.fileExists(atPath: SaveManager.backupURL(for: url).path))
        let contents = try FileManager.default.contentsOfDirectory(atPath: url.deletingLastPathComponent().path)
        XCTAssertEqual(contents, ["save.json"])
    }

    func testRepeatedAtomicUpdatesKeepImmediatePreviousBackup() async throws {
        let url = try saveURL()
        let manager = SaveManager()
        try await manager.save(state: snapshot(1), to: url)
        try await manager.save(state: snapshot(2), to: url)
        let secondBytes = try Data(contentsOf: url)
        try await manager.save(state: snapshot(3), to: url)

        let loaded = try await manager.load(from: url)
        XCTAssertEqual(loaded, snapshot(3))
        XCTAssertEqual(try Data(contentsOf: SaveManager.backupURL(for: url)), secondBytes)
        let files = try FileManager.default.contentsOfDirectory(atPath: url.deletingLastPathComponent().path)
        XCTAssertEqual(Set(files), ["save.json", "save.json.bak"])
    }

    func testFreshStartRequiresBothPrimaryAndBackupToBeMissing() async throws {
        let url = try saveURL()
        let manager = SaveManager()
        do {
            _ = try await manager.load(from: url)
            XCTFail("Missing files must report a fresh slot")
        } catch SaveManager.SaveError.notFound(let missingURL) {
            XCTAssertEqual(missingURL, url)
        }

        let backupURL = SaveManager.backupURL(for: url)
        let bytes = try JSONEncoder().encode(snapshot(1))
        try bytes.write(to: backupURL)
        do {
            _ = try await manager.load(from: url)
            XCTFail("A remaining backup must require explicit recovery")
        } catch SaveManager.SaveError.backupRequiresRecovery(let primary, let backup) {
            XCTAssertEqual(primary, url)
            XCTAssertEqual(backup, backupURL)
        }
        do {
            try await manager.save(state: snapshot(2), to: url)
            XCTFail("Fresh save must not bypass a remaining backup")
        } catch SaveManager.SaveError.backupRequiresRecovery(let primary, let backup) {
            XCTAssertEqual(primary, url)
            XCTAssertEqual(backup, backupURL)
        }
        XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))
        XCTAssertEqual(try Data(contentsOf: backupURL), bytes)
    }

    func testCorruptPrimaryRequiresExplicitRecoveryAndPreservesOriginalBytes() async throws {
        let url = try saveURL()
        let backupURL = SaveManager.backupURL(for: url)
        let manager = SaveManager()
        let damaged = Data("{damaged".utf8)
        let backupBytes = try JSONEncoder().encode(snapshot(1))
        try damaged.write(to: url)
        try backupBytes.write(to: backupURL)

        do {
            _ = try await manager.load(from: url)
            XCTFail("Strict load must not return the backup")
        } catch SaveManager.SaveError.invalidData(let failedURL, let underlying) {
            XCTAssertEqual(failedURL, url)
            XCTAssertTrue(underlying is DecodingError)
        }
        do {
            try await manager.save(state: snapshot(2), to: url)
            XCTFail("Saving must not replace an unreadable primary")
        } catch SaveManager.SaveError.invalidData(let failedURL, _) {
            XCTAssertEqual(failedURL, url)
        }
        XCTAssertEqual(try Data(contentsOf: url), damaged)
        XCTAssertEqual(try Data(contentsOf: backupURL), backupBytes)

        let result = try await manager.recover(from: url, backupURL: backupURL)
        XCTAssertEqual(result.state, snapshot(1))
        XCTAssertEqual(result.backupURL, backupURL)
        let preservedURL = try XCTUnwrap(result.preservedPrimaryURL)
        XCTAssertEqual(try Data(contentsOf: preservedURL), damaged)
        XCTAssertEqual(try Data(contentsOf: url), backupBytes)
        XCTAssertEqual(try Data(contentsOf: backupURL), backupBytes)
        guard case .invalidData(let failedURL, _) = result.primaryFailure else {
            return XCTFail("Recovery must retain the original decode failure")
        }
        XCTAssertEqual(failedURL, url)
    }

    func testFuturePrimaryCannotLoadSaveOrRecoverEvenWithValidBackup() async throws {
        let url = try saveURL()
        let backupURL = SaveManager.backupURL(for: url)
        let manager = SaveManager()
        let futureVersion = SaveState.currentVersion + 1
        let future = Data("{\"schemaVersion\":\(futureVersion),\"newStructure\":true}".utf8)
        let backup = try JSONEncoder().encode(snapshot(1))
        try future.write(to: url)
        try backup.write(to: backupURL)

        for operation in 0..<3 {
            do {
                switch operation {
                case 0: _ = try await manager.load(from: url)
                case 1: try await manager.save(state: snapshot(2), to: url)
                default: _ = try await manager.recover(from: url, backupURL: backupURL)
                }
                XCTFail("Future data must be rejected before full-state decoding")
            } catch SaveManager.SaveError.unsupportedVersion(let failedURL, let found, let supported) {
                XCTAssertEqual(failedURL, url)
                XCTAssertEqual(found, futureVersion)
                XCTAssertEqual(supported, 1...SaveState.currentVersion)
            }
            XCTAssertEqual(try Data(contentsOf: url), future)
            XCTAssertEqual(try Data(contentsOf: backupURL), backup)
        }
    }

    func testFutureOrCorruptBackupCannotReplaceDamagedPrimary() async throws {
        for future in [false, true] {
            let url = try saveURL()
            let backupURL = SaveManager.backupURL(for: url)
            let damaged = Data("damaged primary".utf8)
            let backup = future
                ? Data("{\"schemaVersion\":\(SaveState.currentVersion + 1)}".utf8)
                : Data("damaged backup".utf8)
            try damaged.write(to: url)
            try backup.write(to: backupURL)

            do {
                _ = try await SaveManager().recover(from: url, backupURL: backupURL)
                XCTFail("An invalid backup must not be restored")
            } catch let error as SaveManager.SaveError {
                switch error {
                case .unsupportedVersion(let failedURL, _, _):
                    XCTAssertTrue(future)
                    XCTAssertEqual(failedURL, backupURL)
                case .invalidData(let failedURL, _):
                    XCTAssertFalse(future)
                    XCTAssertEqual(failedURL, backupURL)
                default:
                    XCTFail("Unexpected failure: \(error)")
                }
            }
            XCTAssertEqual(try Data(contentsOf: url), damaged)
            XCTAssertEqual(try Data(contentsOf: backupURL), backup)
            let files = try FileManager.default.contentsOfDirectory(atPath: url.deletingLastPathComponent().path)
            XCTAssertEqual(Set(files), ["save.json", "save.json.bak"])
        }
    }

    func testSupportedOldVersionIsReturnedWithoutImplicitMigration() async throws {
        let url = try saveURL()
        var old = snapshot(1)
        old.schemaVersion = SaveState.currentVersion - 1
        let bytes = try JSONEncoder().encode(old)
        try bytes.write(to: url)

        let loaded = try await SaveManager().load(from: url)

        XCTAssertEqual(loaded.schemaVersion, old.schemaVersion)
        XCTAssertEqual(loaded.player, old.player)
        XCTAssertEqual(try Data(contentsOf: url), bytes)
    }

    func testInvalidReadAndWriteVersionsDoNotCreateOrChangeFiles() async throws {
        for version in [0, -1, SaveState.currentVersion + 1] {
            let url = try saveURL()
            let manager = SaveManager()
            let bytes = Data("{\"schemaVersion\":\(version)}".utf8)
            try bytes.write(to: url)
            do {
                _ = try await manager.load(from: url)
                XCTFail("Unsupported versions must fail")
            } catch SaveManager.SaveError.unsupportedVersion(_, let found, _) {
                XCTAssertEqual(found, version)
            }
            XCTAssertEqual(try Data(contentsOf: url), bytes)
        }

        let url = try saveURL()
        var old = snapshot(1)
        old.schemaVersion = SaveState.currentVersion - 1
        do {
            try await SaveManager().save(state: old, to: url)
            XCTFail("Writes must use the current schema")
        } catch SaveManager.SaveError.invalidWriteVersion(let failedURL, let found, let expected) {
            XCTAssertEqual(failedURL, url)
            XCTAssertEqual(found, old.schemaVersion)
            XCTAssertEqual(expected, SaveState.currentVersion)
        }
        XCTAssertTrue(try FileManager.default.contentsOfDirectory(atPath: url.deletingLastPathComponent().path).isEmpty)
    }

    func testBackupWriteFailureRetainsPrimaryAndUnderlyingIOError() async throws {
        let url = try saveURL()
        let manager = SaveManager()
        try await manager.save(state: snapshot(1), to: url)
        let original = try Data(contentsOf: url)
        let backupURL = SaveManager.backupURL(for: url)
        try FileManager.default.createDirectory(at: backupURL, withIntermediateDirectories: false)

        do {
            try await manager.save(state: snapshot(2), to: url)
            XCTFail("A directory cannot be used as the backup file")
        } catch SaveManager.SaveError.io(let operation, let failedURL, let underlying) {
            XCTAssertEqual(operation, .writeBackup)
            XCTAssertEqual(failedURL, backupURL)
            XCTAssertEqual((underlying as NSError).domain, NSCocoaErrorDomain)
            XCTAssertNotEqual((underlying as NSError).code, 0)
        }
        XCTAssertEqual(try Data(contentsOf: url), original)
        let loaded = try await manager.load(from: url)
        XCTAssertEqual(loaded, snapshot(1))
    }

    func testReadIOErrorsAreNotClassifiedAsFreshStart() async throws {
        for failPrimary in [true, false] {
            let url = try saveURL()
            let unreadableURL = failPrimary ? url : SaveManager.backupURL(for: url)
            try FileManager.default.createDirectory(at: unreadableURL, withIntermediateDirectories: false)

            do {
                _ = try await SaveManager().load(from: url)
                XCTFail("A directory in place of a save must report an I/O failure")
            } catch SaveManager.SaveError.io(let operation, let failedURL, let underlying) {
                XCTAssertEqual(operation, .read)
                XCTAssertEqual(failedURL, unreadableURL)
                XCTAssertNotEqual((underlying as NSError).code, 0)
            }
        }
    }

    func testMissingPrimaryRecoversBackupWithoutChangingItsBytes() async throws {
        let url = try saveURL()
        let backupURL = SaveManager.backupURL(for: url)
        let bytes = try JSONEncoder().encode(snapshot(2))
        try bytes.write(to: backupURL)

        let result = try await SaveService().recover(from: url)

        XCTAssertEqual(result.state, snapshot(2))
        XCTAssertNil(result.preservedPrimaryURL)
        XCTAssertEqual(try Data(contentsOf: url), bytes)
        XCTAssertEqual(try Data(contentsOf: backupURL), bytes)
    }

    func testRecoveryDoesNotCreateNewGameOrRollBackHealthyPrimary() async throws {
        let url = try saveURL()
        let backupURL = SaveManager.backupURL(for: url)
        let service = SaveService()
        do {
            _ = try await service.loadWithRecovery(from: url, backupUrl: backupURL)
            XCTFail("Explicit recovery cannot create a new game")
        } catch SaveManager.SaveError.notFound(let failedURL) {
            XCTAssertEqual(failedURL, url)
        }
        XCTAssertTrue(try FileManager.default.contentsOfDirectory(atPath: url.deletingLastPathComponent().path).isEmpty)

        try await service.save(state: snapshot(1), to: url)
        try await service.save(state: snapshot(2), to: url)
        let primaryBytes = try Data(contentsOf: url)
        let backupBytes = try Data(contentsOf: backupURL)
        do {
            _ = try await service.recover(from: url)
            XCTFail("A valid main save must not be rolled back")
        } catch SaveManager.SaveError.recoveryNotNeeded(let failedURL) {
            XCTAssertEqual(failedURL, url)
        }
        do {
            _ = try await SaveManager().recover(from: url, backupURL: url)
            XCTFail("Recovery source must differ from destination")
        } catch SaveManager.SaveError.invalidRecoverySource(let primary, let backup) {
            XCTAssertEqual(primary, url)
            XCTAssertEqual(backup, url)
        }
        XCTAssertEqual(try Data(contentsOf: url), primaryBytes)
        XCTAssertEqual(try Data(contentsOf: backupURL), backupBytes)
    }

    func testAutomaticFailureIsObservableAndFlushRetriesPendingSnapshot() async throws {
        let url = try saveURL()
        let storage = ControlledSavePersistence(failFirst: true, holdFirst: false)
        let service = SaveService(storage: storage, debounce: .zero)
        try await service.autoSave(state: snapshot(1), to: url, actionType: .normal)
        try await eventually { await service.status().lastFailure != nil }

        let failed = await service.status()
        XCTAssertEqual(failed.pendingRevision, 1)
        XCTAssertEqual(failed.pendingURL, url)
        XCTAssertEqual(failed.lastFailure?.revision, 1)
        XCTAssertTrue(failed.lastFailure?.underlying is ControlledSavePersistence.InjectedFailure)
        XCTAssertNil(failed.lastSaveTime)
        XCTAssertNil(failed.lastSavedRevision)
        XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))

        try await service.flush(to: url)

        let completed = await service.status()
        XCTAssertNil(completed.pendingRevision)
        XCTAssertNil(completed.lastFailure)
        XCTAssertNotNil(completed.lastSaveTime)
        XCTAssertEqual(completed.lastSavedRevision, 1)
        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, snapshot(1))
    }

    func testCriticalFailureKeepsPendingUntilSuccessfulRetry() async throws {
        let url = try saveURL()
        let storage = ControlledSavePersistence(failFirst: true, holdFirst: false)
        let service = SaveService(storage: storage)
        do {
            try await service.autoSave(state: snapshot(1), to: url, actionType: .critical)
            XCTFail("Critical failure must reach its caller")
        } catch let failure as SaveService.SaveFailure {
            XCTAssertEqual(failure.revision, 1)
            XCTAssertEqual(failure.url, url)
            XCTAssertTrue(failure.underlying is ControlledSavePersistence.InjectedFailure)
        }
        let failed = await service.status()
        XCTAssertEqual(failed.pendingRevision, 1)
        XCTAssertNotNil(failed.lastFailure)

        try await service.flush(to: url)

        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, snapshot(1))
        let completed = await service.status()
        XCTAssertNil(completed.pendingRevision)
    }

    func testOldFlushCompletionDoesNotClearNewNormalRequest() async throws {
        let url = try saveURL()
        let storage = ControlledSavePersistence()
        let service = SaveService(storage: storage, debounce: .seconds(3_600))
        try await service.autoSave(state: snapshot(1), to: url, actionType: .normal)
        let firstFlush = Task { try await service.flush(to: url) }
        try await eventually { await storage.startedWriteCount() == 1 }
        try await service.autoSave(state: snapshot(2), to: url, actionType: .normal)

        await storage.releaseFirstWrite()
        try await firstFlush.value

        let intermediate = await service.status()
        XCTAssertEqual(intermediate.pendingRevision, 2)
        XCTAssertEqual(intermediate.lastSavedRevision, 1)
        let firstLoaded = try await SaveManager().load(from: url)
        XCTAssertEqual(firstLoaded, snapshot(1))

        try await service.flush(to: url)

        let finalLoaded = try await SaveManager().load(from: url)
        XCTAssertEqual(finalLoaded, snapshot(2))
        let completed = await service.status()
        XCTAssertNil(completed.pendingRevision)
        XCTAssertEqual(completed.lastSavedRevision, 2)
        let maximumWrites = await storage.maximumConcurrentWrites()
        XCTAssertEqual(maximumWrites, 1)
    }

    func testInFlightAutomaticWriteCannotOvertakeNewCriticalWrite() async throws {
        let url = try saveURL()
        let storage = ControlledSavePersistence()
        let service = SaveService(storage: storage, debounce: .zero)
        try await service.autoSave(state: snapshot(1), to: url, actionType: .normal)
        try await eventually { await storage.startedWriteCount() == 1 }
        let secondState = snapshot(2)
        let critical = Task {
            try await service.autoSave(state: secondState, to: url, actionType: .critical)
        }
        try await eventually { await service.status().pendingRevision == 2 }
        let startedWrites = await storage.startedWriteCount()
        XCTAssertEqual(startedWrites, 1)

        await storage.releaseFirstWrite()
        try await critical.value

        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, secondState)
        let writtenIDs = await storage.writtenSaveIDs()
        let maximumWrites = await storage.maximumConcurrentWrites()
        XCTAssertEqual(writtenIDs, ["snapshot-1", "snapshot-2"])
        XCTAssertEqual(maximumWrites, 1)
        let completed = await service.status()
        XCTAssertNil(completed.pendingRevision)
        XCTAssertEqual(completed.lastSavedRevision, 2)
    }

    func testNewNormalSnapshotDoesNotDelayAnAlreadyWaitingCriticalSave() async throws {
        let url = try saveURL()
        let storage = ControlledSavePersistence()
        let service = SaveService(storage: storage, debounce: .seconds(3_600))
        let firstState = snapshot(1)
        let first = Task { try await service.save(state: firstState, to: url) }
        try await eventually { await storage.startedWriteCount() == 1 }
        let secondState = snapshot(2)
        let critical = Task {
            try await service.autoSave(state: secondState, to: url, actionType: .critical)
        }
        try await eventually { await service.status().pendingRevision == 2 }
        try await service.autoSave(state: snapshot(3), to: url, actionType: .normal)

        await storage.releaseFirstWrite()
        try await first.value
        try await eventually { await service.status().lastSavedRevision == 3 }
        try await critical.value

        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, snapshot(3))
        let writtenIDs = await storage.writtenSaveIDs()
        XCTAssertEqual(writtenIDs, ["snapshot-1", "snapshot-3"])
    }

    func testFailedOldWriteRetainsNewRequestAndItsOriginalError() async throws {
        let url = try saveURL()
        let storage = ControlledSavePersistence(failFirst: true)
        let service = SaveService(storage: storage, debounce: .seconds(3_600))
        let firstState = snapshot(1)
        let firstSave = Task { try await service.save(state: firstState, to: url) }
        try await eventually { await storage.startedWriteCount() == 1 }
        try await service.autoSave(state: snapshot(2), to: url, actionType: .normal)

        await storage.releaseFirstWrite()
        do {
            try await firstSave.value
            XCTFail("Failure of the original request must reach its waiter")
        } catch let failure as SaveService.SaveFailure {
            XCTAssertEqual(failure.revision, 1)
            XCTAssertTrue(failure.underlying is ControlledSavePersistence.InjectedFailure)
        }

        let failed = await service.status()
        XCTAssertEqual(failed.pendingRevision, 2)
        XCTAssertEqual(failed.lastFailure?.revision, 1)
        try await service.flush(to: url)
        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, snapshot(2))
        let writtenIDs = await storage.writtenSaveIDs()
        XCTAssertEqual(writtenIDs, ["snapshot-2"])
    }

    func testDestinationMismatchDoesNotCancelOrRedirectPendingSave() async throws {
        let url = try saveURL()
        let otherURL = url.deletingLastPathComponent().appendingPathComponent("other.json")
        let service = SaveService(debounce: .seconds(3_600))
        try await service.autoSave(state: snapshot(1), to: url, actionType: .normal)

        do {
            try await service.save(state: snapshot(2), to: otherURL)
            XCTFail("Pending state must stay bound to its destination")
        } catch SaveService.ServiceError.destinationMismatch(let expected, let actual) {
            XCTAssertEqual(expected, url.standardizedFileURL)
            XCTAssertEqual(actual, otherURL)
        }
        do {
            try await service.flush(to: otherURL)
            XCTFail("Flush must not redirect the pending snapshot")
        } catch SaveService.ServiceError.destinationMismatch(let expected, let actual) {
            XCTAssertEqual(expected, url.standardizedFileURL)
            XCTAssertEqual(actual, otherURL)
        }

        let pending = await service.status()
        XCTAssertEqual(pending.pendingRevision, 1)
        XCTAssertEqual(pending.pendingURL, url)
        try await service.flush(to: url)
        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, snapshot(1))
        XCTAssertFalse(FileManager.default.fileExists(atPath: otherURL.path))
    }

    func testWaitingCapacityRejectsExtraSaveCriticalAndFlushWithoutChangingPending() async throws {
        let url = try saveURL()
        let storage = ControlledSavePersistence()
        let service = SaveService(storage: storage)
        var accepted: [Task<Void, any Error>] = []
        for revision in 1...SaveService.maximumWaitingRequests {
            let state = snapshot(revision)
            accepted.append(Task { try await service.save(state: state, to: url) })
            try await eventually { await service.status().pendingRevision == UInt64(revision) }
            if revision == 1 {
                try await eventually { await storage.startedWriteCount() == 1 }
            }
        }
        let acceptedTasks = accepted
        addTeardownBlock {
            await storage.releaseFirstWrite()
            for request in acceptedTasks {
                try await request.value
            }
        }

        let rejectedState = snapshot(999)
        try await assertWaitingCapacityRejected {
            try await service.save(state: rejectedState, to: url)
        }
        try await assertWaitingCapacityRejected {
            try await service.autoSave(state: rejectedState, to: url, actionType: .critical)
        }
        try await assertWaitingCapacityRejected {
            try await service.flush(to: url)
        }

        let stillPending = await service.status()
        XCTAssertEqual(stillPending.pendingRevision, UInt64(SaveService.maximumWaitingRequests))
        XCTAssertEqual(stillPending.pendingURL, url)
        XCTAssertNil(stillPending.lastFailure)
        let startedWrites = await storage.startedWriteCount()
        XCTAssertEqual(startedWrites, 1)

        await storage.releaseFirstWrite()
        for request in accepted {
            try await request.value
        }
        let completed = await service.status()
        XCTAssertNil(completed.pendingRevision)
        XCTAssertEqual(completed.lastSavedRevision, UInt64(SaveService.maximumWaitingRequests))
        let loaded = try await SaveManager().load(from: url)
        XCTAssertEqual(loaded, snapshot(SaveService.maximumWaitingRequests))

        try await service.save(state: snapshot(65), to: url)
        let next = await service.status()
        XCTAssertEqual(next.lastSavedRevision, UInt64(SaveService.maximumWaitingRequests + 1))
        let afterCapacityReleased = try await SaveManager().load(from: url)
        XCTAssertEqual(afterCapacityReleased, snapshot(65))
    }

    func testRecoveryCannotInterleaveWithPendingWrites() async throws {
        let url = try saveURL()
        let service = SaveService(debounce: .seconds(3_600))
        try await service.autoSave(state: snapshot(1), to: url, actionType: .normal)
        do {
            _ = try await service.recover(from: url)
            XCTFail("Recovery must not replace pending gameplay changes")
        } catch SaveService.ServiceError.recoveryWhileSaving {
            XCTAssertFalse(FileManager.default.fileExists(atPath: url.path))
        }
        let pending = await service.status()
        XCTAssertEqual(pending.pendingRevision, 1)
        try await service.flush(to: url)
    }

    private func assertWaitingCapacityRejected(
        _ operation: @escaping @MainActor () async throws -> Void
    ) async throws {
        var result: Result<Void, any Error>?
        let request = Task {
            do {
                try await operation()
                result = .success(())
            } catch {
                result = .failure(error)
            }
        }
        try await eventually { result != nil }
        await request.value
        guard case .failure(let error) = try XCTUnwrap(result),
              case SaveService.ServiceError.waitingCapacityExceeded(let limit) = error else {
            return XCTFail("Requests beyond the capacity must fail before changing pending state")
        }
        XCTAssertEqual(limit, SaveService.maximumWaitingRequests)
    }

    private func snapshot(_ revision: Int) -> SaveState {
        SaveState(
            saveId: "snapshot-\(revision)",
            lastSaveTimestamp: Int64(revision),
            rngState: UInt64(revision),
            player: PlayerState(merit: MeritState(gongde: Int64(revision * 100))),
            shop: ShopState(coupons: Int64(revision))
        )
    }

    private func temporaryDirectory() throws -> URL {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(
            "save-persistence-\(UUID().uuidString)", isDirectory: true
        )
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        addTeardownBlock {
            try FileManager.default.removeItem(at: root)
        }
        return root
    }

    private func saveURL() throws -> URL {
        try temporaryDirectory().appendingPathComponent("save.json")
    }

    /// 等待可观察的条件而非固定休眠；超时只用于将未启动的并发路径报告为失败。
    private func eventually(_ condition: () async -> Bool) async throws {
        let deadline = ContinuousClock.now + .seconds(5)
        while !(await condition()) {
            guard ContinuousClock.now < deadline else {
                throw ObservationError.timedOut
            }
            await Task.yield()
        }
    }

    private enum ObservationError: Error {
        case timedOut
    }
}

/// 仅控制第一次调用的挂起与失败；成功写入始终委托给真实文件存储。
private actor ControlledSavePersistence: SavePersistence {
    enum InjectedFailure: Error {
        case writeRejected
    }

    private let manager = SaveManager()
    private let failFirst: Bool
    private let holdFirst: Bool
    private var firstWriteContinuation: CheckedContinuation<Void, Never>?
    private var firstWriteReleased = false
    private var starts = 0
    private var activeWrites = 0
    private var maximumWrites = 0
    private var writtenIDs: [String] = []

    init(failFirst: Bool = false, holdFirst: Bool = true) {
        self.failFirst = failFirst
        self.holdFirst = holdFirst
    }

    func save(state: SaveState, to url: URL) async throws {
        starts += 1
        let call = starts
        activeWrites += 1
        maximumWrites = max(maximumWrites, activeWrites)
        defer { activeWrites -= 1 }
        if call == 1 {
            if holdFirst && !firstWriteReleased {
                await withCheckedContinuation { continuation in
                    firstWriteContinuation = continuation
                }
            }
            if failFirst {
                throw InjectedFailure.writeRejected
            }
        }
        try await manager.save(state: state, to: url)
        writtenIDs.append(state.saveId)
    }

    func load(from url: URL) async throws -> SaveState {
        try await manager.load(from: url)
    }

    func recover(from url: URL, backupURL: URL) async throws -> SaveManager.RecoveryResult {
        try await manager.recover(from: url, backupURL: backupURL)
    }

    func releaseFirstWrite() {
        firstWriteReleased = true
        firstWriteContinuation?.resume()
        firstWriteContinuation = nil
    }

    func startedWriteCount() -> Int { starts }
    func maximumConcurrentWrites() -> Int { maximumWrites }
    func writtenSaveIDs() -> [String] { writtenIDs }
}
