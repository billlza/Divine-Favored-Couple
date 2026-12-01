import Foundation
import GameKernel

/// The player's bindings and look settings as one file beside the saves.
///
/// A file that cannot be used is never changed: `load` and `save` both refuse it, and it stays where
/// it is until `reset` sets it aside under a dated name.
struct PlayPreferencesStore: Sendable {
    enum Failure: Error, Equatable {
        /// Something other than a file has the file's name.
        case notAFile
        /// The file exists but could not be read.
        case unreadable(String)
        /// The file was read and does not hold valid preferences.
        case invalid(PreferencesError)
        case unwritable(String)
    }

    static let fileName = "input.json"

    let url: URL

    /// The preferences that belong to the save at `saveURL`.
    static func beside(_ saveURL: URL) -> PlayPreferencesStore {
        PlayPreferencesStore(url: saveURL.deletingLastPathComponent().appendingPathComponent(fileName))
    }

    /// The saved preferences, or the defaults when nothing has been saved. The file is taken whole or not at all.
    func load() throws(Failure) -> PlayPreferences {
        let data: Data
        do {
            // A URL remembers what it last learned about its file; the question here is about the file as it is now.
            var current = url
            current.removeAllCachedResourceValues()
            let facts: URLResourceValues
            do {
                facts = try current.resourceValues(forKeys: [.isRegularFileKey, .fileSizeKey])
            } catch let error as CocoaError where error.code == .fileReadNoSuchFile {
                return .defaults
            }
            guard facts.isRegularFile == true, let size = facts.fileSize else { throw Failure.notAFile }
            // Checked before reading, so an oversized file is never taken into memory.
            guard size <= PlayPreferences.maximumBytes else { throw Failure.invalid(.tooLarge(bytes: size)) }
            data = try Data(contentsOf: url)
        } catch let failure as Failure {
            throw failure
        } catch {
            throw .unreadable(error.localizedDescription)
        }
        do {
            return try PlayPreferences.decode(data)
        } catch {
            throw .invalid(error)
        }
    }

    /// Replaces the file in one step. A file that `load` refuses is left alone and its refusal is thrown.
    func save(_ preferences: PlayPreferences) throws(Failure) {
        _ = try load()
        do {
            try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            try preferences.encode().write(to: url, options: .atomic)
        } catch {
            throw .unwritable(error.localizedDescription)
        }
    }

    /// Starts again from the defaults. The current file, if there is one, is kept beside it under the
    /// returned name instead of being deleted.
    @discardableResult
    func reset(at moment: Date = Date()) throws(Failure) -> URL? {
        let formatter = ISO8601DateFormatter()
        formatter.formatOptions = [.withYear, .withMonth, .withDay, .withTime, .withTimeZone]
        let kept = url.appendingPathExtension("damaged-" + formatter.string(from: moment))
        do {
            try FileManager.default.moveItem(at: url, to: kept)
        } catch let error as CocoaError where error.code == .fileNoSuchFile {
            return nil
        } catch {
            throw .unwritable(error.localizedDescription)
        }
        return kept
    }
}
