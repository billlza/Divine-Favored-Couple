import Foundation

/// 单个进程内的 JSON 存档读取、原子写入与显式备份恢复。
public actor SaveManager: SavePersistence {
    public enum Operation: String, Sendable {
        case read
        case encode
        case createDirectory
        case writeBackup
        case writePrimary
        case preserveDamagedPrimary
        case restorePrimary
    }

    public enum SaveError: Error, LocalizedError {
        /// 主档和指定的备份都确认不存在；其他读取失败不能用来判断首次启动。
        case notFound(url: URL)
        case backupRequiresRecovery(primaryURL: URL, backupURL: URL)
        case unsupportedVersion(url: URL, found: Int, supported: ClosedRange<Int>)
        case invalidWriteVersion(url: URL, found: Int, expected: Int)
        case invalidData(url: URL, underlying: any Error)
        case io(operation: Operation, url: URL, underlying: any Error)
        case recoveryNotNeeded(url: URL)
        case invalidRecoverySource(primaryURL: URL, backupURL: URL)

        public var errorDescription: String? {
            switch self {
            case .notFound(let url):
                return "存档与备份均不存在：\(url.path)"
            case .backupRequiresRecovery(let primaryURL, let backupURL):
                return "主存档不存在，需要明确恢复备份：\(primaryURL.path)，备份：\(backupURL.path)"
            case .unsupportedVersion(let url, let found, let supported):
                return "不支持存档版本 \(found)（支持 \(supported.lowerBound)...\(supported.upperBound)）：\(url.path)"
            case .invalidWriteVersion(let url, let found, let expected):
                return "写入要求存档版本 \(expected)，实际为 \(found)：\(url.path)"
            case .invalidData(let url, let underlying):
                return "存档内容无法解码：\(url.path)：\(underlying.localizedDescription)"
            case .io(let operation, let url, let underlying):
                return "存档操作 \(operation.rawValue) 失败：\(url.path)：\(underlying.localizedDescription)"
            case .recoveryNotNeeded(let url):
                return "主存档有效，无需从备份恢复：\(url.path)"
            case .invalidRecoverySource(let primaryURL, let backupURL):
                return "恢复来源不能与主存档相同：\(primaryURL.path)，来源：\(backupURL.path)"
            }
        }
    }

    public struct RecoveryResult: Sendable {
        public let state: SaveState
        public let preservedPrimaryURL: URL?
        public let backupURL: URL
        public let primaryFailure: SaveError
    }

    private struct VersionHeader: Decodable {
        let schemaVersion: Int
    }

    private let encoder: JSONEncoder
    private let decoder = JSONDecoder()

    public init() {
        encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
    }

    public nonisolated static func backupURL(for url: URL) -> URL {
        url.appendingPathExtension("bak")
    }

    /// Foundation 的原子写入同时支持首次创建和替换；备份只接收已验证的旧主档。
    /// 此方法不在文件事务中挂起，调用方应为同一存档共享一个 SaveService。
    public func save(state: SaveState, to url: URL) async throws {
        guard state.schemaVersion == SaveState.currentVersion else {
            throw SaveError.invalidWriteVersion(
                url: url, found: state.schemaVersion, expected: SaveState.currentVersion
            )
        }

        let data: Data
        do {
            data = try encoder.encode(state)
        } catch {
            throw SaveError.io(operation: .encode, url: url, underlying: error)
        }

        // Validate the same contract used by readers before replacing any existing bytes.
        _ = try decode(data, from: url)
        let previousData = try readIfPresent(from: url)
        let backupURL = Self.backupURL(for: url)
        if let previousData {
            _ = try decode(previousData, from: url)
        } else if try readIfPresent(from: backupURL) != nil {
            throw SaveError.backupRequiresRecovery(primaryURL: url, backupURL: backupURL)
        }

        try createParentDirectory(for: url)
        if let previousData {
            try writeAtomically(previousData, to: backupURL, operation: .writeBackup)
        }
        try writeAtomically(data, to: url, operation: .writePrimary)
    }

    /// 严格读取主档。保留原 schemaVersion，由上层执行已定义的迁移。
    public func load(from url: URL) async throws -> SaveState {
        guard let data = try readIfPresent(from: url) else {
            let backupURL = Self.backupURL(for: url)
            if try readIfPresent(from: backupURL) != nil {
                throw SaveError.backupRequiresRecovery(primaryURL: url, backupURL: backupURL)
            }
            throw SaveError.notFound(url: url)
        }
        return try decode(data, from: url)
    }

    /// 仅恢复缺失或损坏的主档。有效主档、未来版本和 I/O 错误都不允许回退。
    /// 先验证备份，再保留损坏原件，最后原子提交备份原始字节；备份本身不轮换。
    public func recover(from url: URL, backupURL: URL) async throws -> RecoveryResult {
        guard url.standardizedFileURL != backupURL.standardizedFileURL else {
            throw SaveError.invalidRecoverySource(primaryURL: url, backupURL: backupURL)
        }

        let primaryData = try readIfPresent(from: url)
        let primaryFailure: SaveError
        if let primaryData {
            do {
                _ = try decode(primaryData, from: url)
                throw SaveError.recoveryNotNeeded(url: url)
            } catch let error as SaveError {
                guard case .invalidData = error else { throw error }
                primaryFailure = error
            }
        } else {
            primaryFailure = .backupRequiresRecovery(primaryURL: url, backupURL: backupURL)
        }

        guard let backupData = try readIfPresent(from: backupURL) else {
            if primaryData == nil {
                throw SaveError.notFound(url: url)
            }
            let missingFile = CocoaError(.fileReadNoSuchFile, userInfo: [NSFilePathErrorKey: backupURL.path])
            throw SaveError.io(operation: .read, url: backupURL, underlying: missingFile)
        }
        let recovered = try decode(backupData, from: backupURL)

        try createParentDirectory(for: url)
        var preservedPrimaryURL: URL?
        if let primaryData {
            let preservedURL = url.appendingPathExtension("damaged-\(UUID().uuidString)")
            try writeAtomically(primaryData, to: preservedURL, operation: .preserveDamagedPrimary)
            preservedPrimaryURL = preservedURL
        }
        try writeAtomically(backupData, to: url, operation: .restorePrimary)
        return RecoveryResult(
            state: recovered,
            preservedPrimaryURL: preservedPrimaryURL,
            backupURL: backupURL,
            primaryFailure: primaryFailure
        )
    }

    private func decode(_ data: Data, from url: URL) throws -> SaveState {
        let header: VersionHeader
        do {
            header = try decoder.decode(VersionHeader.self, from: data)
        } catch {
            throw SaveError.invalidData(url: url, underlying: error)
        }
        let supported = 1...SaveState.currentVersion
        guard supported.contains(header.schemaVersion) else {
            throw SaveError.unsupportedVersion(url: url, found: header.schemaVersion, supported: supported)
        }
        do {
            return try decoder.decode(SaveState.self, from: data)
        } catch {
            throw SaveError.invalidData(url: url, underlying: error)
        }
    }

    private func readIfPresent(from url: URL) throws -> Data? {
        do {
            return try Data(contentsOf: url)
        } catch {
            let nsError = error as NSError
            if nsError.domain == NSCocoaErrorDomain,
               nsError.code == CocoaError.fileReadNoSuchFile.rawValue || nsError.code == CocoaError.fileNoSuchFile.rawValue {
                return nil
            }
            throw SaveError.io(operation: .read, url: url, underlying: error)
        }
    }

    private func createParentDirectory(for url: URL) throws {
        let parent = url.deletingLastPathComponent()
        do {
            try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: true)
        } catch {
            throw SaveError.io(operation: .createDirectory, url: parent, underlying: error)
        }
    }

    private func writeAtomically(_ data: Data, to url: URL, operation: Operation) throws {
        do {
            try data.write(to: url, options: .atomic)
        } catch {
            throw SaveError.io(operation: operation, url: url, underlying: error)
        }
    }
}
