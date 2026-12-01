import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

final class PlayPreferencesStoreTests: XCTestCase {
    private var folder: URL!
    private var store: PlayPreferencesStore!

    override func setUpWithError() throws {
        folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        store = PlayPreferencesStore.beside(folder.appendingPathComponent("save.json"))
    }

    override func tearDownWithError() throws {
        if FileManager.default.fileExists(atPath: folder.path) { try FileManager.default.removeItem(at: folder) }
    }

    private func changed() throws -> PlayPreferences {
        var preferences = PlayPreferences.defaults
        preferences.bindings = try preferences.bindings.rebinding(.interact, slot: 0, to: .key(.keyG), onConflict: .reject)
        preferences.look = try LookSettings(
            mouseSensitivity: 1.5, stickSensitivity: 1, invertMouseY: true, invertStickY: false, invertStickX: false,
            stickDeadZone: 0.12, moveDeadZone: 0.15, firstPersonFOV: 50, headBob: true)
        return preferences
    }

    private func place(_ bytes: Data) throws {
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        try bytes.write(to: store.url)
    }

    private func assertFails(_ expected: PlayPreferencesStore.Failure, file: StaticString = #filePath, line: UInt = #line,
                             _ body: () throws -> Void) {
        XCTAssertThrowsError(try body(), file: file, line: line) { error in
            XCTAssertEqual(error as? PlayPreferencesStore.Failure, expected, file: file, line: line)
        }
    }

    func testThePreferencesLiveBesideTheSave() {
        XCTAssertEqual(store.url, folder.appendingPathComponent("input.json"))
        let shipped = PlayPreferencesStore.beside(
            URL.applicationSupportDirectory.appendingPathComponent("DivineFavoredCouple", isDirectory: true)
                .appendingPathComponent("save.json"))
        XCTAssertEqual(shipped.url.lastPathComponent, "input.json")
        XCTAssertEqual(shipped.url.deletingLastPathComponent().lastPathComponent, "DivineFavoredCouple")
    }

    func testNothingSavedMeansTheDefaultsAndNoFile() throws {
        XCTAssertEqual(try store.load(), .defaults)
        XCTAssertFalse(FileManager.default.fileExists(atPath: folder.path), "reading creates nothing")
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        XCTAssertEqual(try store.load(), .defaults)
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: folder.path), [])
    }

    func testSavingWritesTheKernelsFormatInOnePieceAndLoadsBack() throws {
        let preferences = try changed()
        try store.save(preferences)
        XCTAssertEqual(try Data(contentsOf: store.url), try preferences.encode())
        XCTAssertEqual(try store.load(), preferences)
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: folder.path), ["input.json"],
                       "the write leaves no temporary file behind")

        try store.save(.defaults)
        XCTAssertEqual(try store.load(), .defaults)
        XCTAssertEqual(try Data(contentsOf: store.url), try PlayPreferences.defaults.encode())
    }

    func testAFileThatCannotBeUsedIsRefusedWholeAndLeftExactlyAsItIs() throws {
        let valid = try changed().encode()
        let damaged: [(Data, PlayPreferencesStore.Failure)] = [
            (Data("{ not json".utf8), .invalid(.notJSON)),
            (Data(), .invalid(.notJSON)),
            (Data(#"{"format":"dfc.input","version":2}"#.utf8), .invalid(.unsupportedVersion(2))),
            (valid.dropLast(), .invalid(.notJSON)),
            (Data(repeating: 0x20, count: PlayPreferences.maximumBytes + 1),
             .invalid(.tooLarge(bytes: PlayPreferences.maximumBytes + 1))),
            (Data(repeating: 0x20, count: 3 * PlayPreferences.maximumBytes),
             .invalid(.tooLarge(bytes: 3 * PlayPreferences.maximumBytes))),
        ]
        for (bytes, failure) in damaged {
            try place(bytes)
            assertFails(failure) { _ = try self.store.load() }
            assertFails(failure) { try self.store.save(.defaults) }
            XCTAssertEqual(try Data(contentsOf: store.url), bytes, "\(failure)")
            XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: folder.path), ["input.json"])
        }
    }

    func testOneBadEntryRefusesTheWholeFile() throws {
        let text = String(decoding: try changed().encode(), as: UTF8.self)
        XCTAssertTrue(text.contains("KeyG"))
        try place(Data(text.replacingOccurrences(of: "KeyG", with: "Escape").utf8))
        assertFails(.invalid(.binding(.reserved(.key(.escape))))) { _ = try self.store.load() }
    }

    func testAFolderWithTheFilesNameIsNeitherReadNorReplaced() throws {
        try FileManager.default.createDirectory(at: store.url, withIntermediateDirectories: true)
        assertFails(.notAFile) { _ = try self.store.load() }
        assertFails(.notAFile) { try self.store.save(.defaults) }
        var isFolder: ObjCBool = false
        XCTAssertTrue(FileManager.default.fileExists(atPath: store.url.path, isDirectory: &isFolder))
        XCTAssertTrue(isFolder.boolValue)
    }

    /// The question is asked of whatever has the name, so a link is not followed to a file somewhere else.
    func testALinkWithTheFilesNameIsNeitherFollowedNorReplaced() throws {
        let elsewhere = folder.appendingPathComponent("elsewhere.json")
        let bytes = try changed().encode()
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        try bytes.write(to: elsewhere)
        try FileManager.default.createSymbolicLink(at: store.url, withDestinationURL: elsewhere)
        assertFails(.notAFile) { _ = try self.store.load() }
        assertFails(.notAFile) { try self.store.save(.defaults) }
        XCTAssertEqual(try FileManager.default.destinationOfSymbolicLink(atPath: store.url.path), elsewhere.path)
        XCTAssertEqual(try Data(contentsOf: elsewhere), bytes)
    }

    func testAFileThatCannotBeOpenedIsReportedAsUnreadable() throws {
        try place(Data(try PlayPreferences.defaults.encode()))
        try FileManager.default.setAttributes([.posixPermissions: 0o000], ofItemAtPath: store.url.path)
        addTeardownBlock { [url = store.url] in
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        }
        XCTAssertThrowsError(try store.load()) { error in
            guard case .unreadable = error as? PlayPreferencesStore.Failure else { return XCTFail("\(error)") }
        }
        XCTAssertThrowsError(try store.save(.defaults)) { error in
            guard case .unreadable = error as? PlayPreferencesStore.Failure else { return XCTFail("\(error)") }
        }
    }

    /// Every answer is about the file as it is now, not as it was the last time it was looked at.
    func testEachLoadLooksAtTheFileAgain() throws {
        let preferences = try changed()
        try store.save(preferences)
        XCTAssertEqual(try store.load(), preferences)
        try FileManager.default.removeItem(at: store.url)
        XCTAssertEqual(try store.load(), .defaults)
        try FileManager.default.createDirectory(at: store.url, withIntermediateDirectories: true)
        assertFails(.notAFile) { _ = try self.store.load() }
        try FileManager.default.removeItem(at: store.url)
        try store.save(preferences)
        XCTAssertEqual(try store.load(), preferences)
    }

    func testAFileOfExactlyTheLargestSizeIsStillRead() throws {
        let preferences = try changed()
        var bytes = try preferences.encode()
        bytes.append(Data(repeating: 0x20, count: PlayPreferences.maximumBytes - bytes.count))
        XCTAssertEqual(bytes.count, PlayPreferences.maximumBytes)
        try place(bytes)
        XCTAssertEqual(try store.load(), preferences)
    }

    /// Its size is known without opening it, so a file that is too large is refused for that reason
    /// even where it could not be read at all.
    func testAnOversizedFileIsRefusedWithoutBeingOpened() throws {
        let bytes = PlayPreferences.maximumBytes + 1
        try place(Data(repeating: 0x20, count: bytes))
        try FileManager.default.setAttributes([.posixPermissions: 0o000], ofItemAtPath: store.url.path)
        addTeardownBlock { [url = store.url] in
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        }
        assertFails(.invalid(.tooLarge(bytes: bytes))) { _ = try self.store.load() }
        assertFails(.invalid(.tooLarge(bytes: bytes))) { try self.store.save(.defaults) }
    }

    func testResetSetsTheOldFileAsideUnderADatedName() throws {
        XCTAssertNil(try store.reset(), "nothing to set aside")
        let bytes = Data("{ not json".utf8)
        try place(bytes)
        // 2026-11-20 14:03:07 UTC
        let moment = Date(timeIntervalSince1970: 1_795_183_387)
        let kept = try XCTUnwrap(try store.reset(at: moment))
        XCTAssertEqual(kept.lastPathComponent, "input.json.damaged-20261120T140307Z")
        XCTAssertEqual(kept.deletingLastPathComponent().standardizedFileURL, folder.standardizedFileURL)
        XCTAssertEqual(try Data(contentsOf: kept), bytes)
        XCTAssertFalse(FileManager.default.fileExists(atPath: store.url.path))
        XCTAssertEqual(try store.load(), .defaults)

        let preferences = try changed()
        try store.save(preferences)
        XCTAssertEqual(try store.load(), preferences)
        XCTAssertEqual(try Data(contentsOf: kept), bytes, "the damaged file is still there to be looked at")

        // A second file set aside in the same second must not replace the first.
        try place(Data("again".utf8))
        XCTAssertThrowsError(try store.reset(at: moment)) { error in
            guard case .unwritable = error as? PlayPreferencesStore.Failure else {
                return XCTFail("\(error)")
            }
        }
        XCTAssertEqual(try Data(contentsOf: kept), bytes)
        XCTAssertEqual(try Data(contentsOf: store.url), Data("again".utf8))
    }

    func testSavingCreatesTheFolderOnTheFirstRun() throws {
        let deep = PlayPreferencesStore.beside(folder.appendingPathComponent("a/b/save.json"))
        try deep.save(.defaults)
        XCTAssertEqual(try deep.load(), .defaults)
        XCTAssertTrue(FileManager.default.fileExists(atPath: folder.appendingPathComponent("a/b/input.json").path))
    }
}
