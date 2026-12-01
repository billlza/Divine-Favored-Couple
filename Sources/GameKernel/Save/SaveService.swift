import Foundation

/// SaveService 所需的存储边界；默认实现为 SaveManager。
public protocol SavePersistence: Sendable {
    func save(state: SaveState, to url: URL) async throws
    func load(from url: URL) async throws -> SaveState
    func recover(from url: URL, backupURL: URL) async throws -> SaveManager.RecoveryResult
}

/// 一个实例管理一个存档目标。所有写入口共用单个 writer，并保留最新未提交快照。
public actor SaveService {
    public enum ActionType: Sendable {
        case critical
        case normal
    }

    public enum ServiceError: Error, LocalizedError {
        case destinationMismatch(expected: URL, actual: URL)
        case recoveryWhileSaving
        case waitingCapacityExceeded(limit: Int)

        public var errorDescription: String? {
            switch self {
            case .destinationMismatch(let expected, let actual):
                return "存档服务已绑定 \(expected.path)，不能写入 \(actual.path)"
            case .recoveryWhileSaving:
                return "存在待保存状态或正在恢复，不能交错执行恢复与保存"
            case .waitingCapacityExceeded(let limit):
                return "等待保存的请求已达到上限 \(limit)，请在当前写入结束后重试"
            }
        }
    }

    public struct SaveFailure: Error, LocalizedError {
        public let revision: UInt64
        public let url: URL
        public let underlying: any Error

        public var errorDescription: String? {
            "保存请求 \(revision) 失败：\(url.path)：\(underlying.localizedDescription)"
        }
    }

    public struct Status: Sendable {
        public let pendingRevision: UInt64?
        public let pendingURL: URL?
        public let isSaving: Bool
        public let lastSavedRevision: UInt64?
        public let lastSaveTime: Date?
        public let lastFailure: SaveFailure?
    }

    private struct PendingSave {
        let revision: UInt64
        let state: SaveState
        let url: URL
        var isReady: Bool
    }

    private struct Waiter {
        let revision: UInt64
        let continuation: CheckedContinuation<Void, any Error>
    }

    public static let debounceInterval: TimeInterval = 1.0
    public static let maximumWaitingRequests = 64

    private let storage: any SavePersistence
    private let debounce: Duration
    private var destination: URL?
    private var nextRevision: UInt64 = 0
    private var pendingSave: PendingSave?
    private var debounceTask: Task<Void, Never>?
    private var writerTask: Task<Void, Never>?
    private var waiters: [Waiter] = []
    private var lastSavedRevision: UInt64?
    private var lastSaveTime: Date?
    private var lastFailure: SaveFailure?
    private var isRecovering = false

    public init(storage: any SavePersistence = SaveManager(), debounce: Duration = .seconds(1)) {
        precondition(debounce >= .zero, "debounce must not be negative")
        self.storage = storage
        self.debounce = debounce
    }

    deinit {
        debounceTask?.cancel()
    }

    public func buildSave(
        player: PlayerState,
        world: WorldState,
        shop: ShopState,
        rngState: UInt64 = 1,
        contentVersion: String = "1.0.0",
        saveId: String? = nil
    ) -> SaveState {
        SaveState(
            schemaVersion: SaveState.currentVersion,
            luckModelVersion: 1,
            contentVersion: contentVersion,
            saveId: saveId ?? UUID().uuidString,
            lastSaveTimestamp: Int64(Date().timeIntervalSince1970),
            rngState: rngState,
            player: player,
            world: world,
            shop: shop
        )
    }

    /// 等待此请求或更新的快照提交。取消调用方不会撤回已经接受的持久化请求。
    public func save(state: SaveState, to url: URL) async throws {
        try requireWaitingCapacity()
        let revision = try enqueue(state: state, to: url, isReady: true)
        cancelDebounce()
        try await waitForPersistence(of: revision)
    }

    public func load(from url: URL) async throws -> SaveState {
        try await storage.load(from: url)
    }

    public func autoSave(state: SaveState, to url: URL, actionType: ActionType) async throws {
        switch actionType {
        case .critical:
            try await save(state: state, to: url)
        case .normal:
            let revision = try enqueue(state: state, to: url, isReady: false)
            cancelDebounce()
            let delay = debounce
            debounceTask = Task { [weak self] in
                do {
                    try await Task.sleep(for: delay)
                } catch is CancellationError {
                    return
                } catch {
                    await self?.recordSchedulingFailure(error, revision: revision)
                    return
                }
                await self?.releasePending(revision: revision)
            }
        }
    }

    /// 等待调用时最新的待保存快照；期间到达的新请求不会被旧完成事件清除。
    public func flush(to url: URL) async throws {
        try validateDestination(url)
        guard var pending = pendingSave else { return }
        try requireWaitingCapacity()
        cancelDebounce()
        pending.isReady = true
        pendingSave = pending
        try await waitForPersistence(of: pending.revision)
    }

    public func status() -> Status {
        Status(
            pendingRevision: pendingSave?.revision,
            pendingURL: pendingSave?.url,
            isSaving: writerTask != nil,
            lastSavedRevision: lastSavedRevision,
            lastSaveTime: lastSaveTime,
            lastFailure: lastFailure
        )
    }

    public func recover(from url: URL, backupURL: URL? = nil) async throws -> SaveManager.RecoveryResult {
        try validateDestination(url)
        guard pendingSave == nil, writerTask == nil, !isRecovering else {
            throw ServiceError.recoveryWhileSaving
        }
        isRecovering = true
        defer { isRecovering = false }
        return try await storage.recover(from: url, backupURL: backupURL ?? SaveManager.backupURL(for: url))
    }

    /// 此入口现在只执行显式恢复；失败不会创建新游戏，也不会覆盖有效或未来版本主档。
    public func loadWithRecovery(from url: URL, backupUrl: URL) async throws -> SaveState {
        try await recover(from: url, backupURL: backupUrl).state
    }

    private func enqueue(state: SaveState, to url: URL, isReady: Bool) throws -> UInt64 {
        guard !isRecovering else { throw ServiceError.recoveryWhileSaving }
        try validateDestination(url)
        destination = url.standardizedFileURL
        nextRevision += 1
        // 新的普通快照可以合并内容，但不能延后已经等待提交的关键请求。
        let mustWriteNow = isReady || pendingSave?.isReady == true
        pendingSave = PendingSave(revision: nextRevision, state: state, url: url, isReady: mustWriteNow)
        return nextRevision
    }

    private func validateDestination(_ url: URL) throws {
        if let destination, destination != url.standardizedFileURL {
            throw ServiceError.destinationMismatch(expected: destination, actual: url)
        }
    }

    private func cancelDebounce() {
        debounceTask?.cancel()
        debounceTask = nil
    }

    /// 在修改 pending 或取消其计时器之前拒绝超额请求；已接受的请求不受影响。
    private func requireWaitingCapacity() throws {
        guard waiters.count < Self.maximumWaitingRequests else {
            throw ServiceError.waitingCapacityExceeded(limit: Self.maximumWaitingRequests)
        }
    }

    private func releasePending(revision: UInt64) {
        guard debounceTask != nil, var pending = pendingSave, pending.revision == revision else { return }
        debounceTask = nil
        pending.isReady = true
        pendingSave = pending
        startWriterIfNeeded()
    }

    private func recordSchedulingFailure(_ error: any Error, revision: UInt64) {
        guard debounceTask != nil, let pending = pendingSave, pending.revision == revision else { return }
        debounceTask = nil
        let failure = SaveFailure(revision: revision, url: pending.url, underlying: error)
        lastFailure = failure
        finishWaiters(through: revision, result: .failure(failure))
    }

    private func waitForPersistence(of revision: UInt64) async throws {
        try await withCheckedThrowingContinuation { continuation in
            waiters.append(Waiter(revision: revision, continuation: continuation))
            startWriterIfNeeded()
        }
    }

    private func startWriterIfNeeded() {
        guard writerTask == nil, pendingSave?.isReady == true else { return }
        writerTask = Task { [weak self] in
            await self?.drainReadySaves()
        }
    }

    private func drainReadySaves() async {
        while var pending = pendingSave, pending.isReady {
            pending.isReady = false
            pendingSave = pending
            do {
                try await storage.save(state: pending.state, to: pending.url)
                lastSavedRevision = pending.revision
                lastSaveTime = Date()
                lastFailure = nil
                if pendingSave?.revision == pending.revision {
                    cancelDebounce()
                    pendingSave = nil
                }
                finishWaiters(through: pending.revision, result: .success(()))
            } catch {
                let failure = SaveFailure(revision: pending.revision, url: pending.url, underlying: error)
                lastFailure = failure
                if pendingSave?.revision == pending.revision {
                    cancelDebounce()
                    pendingSave?.isReady = false
                }
                finishWaiters(through: pending.revision, result: .failure(failure))
            }
        }
        writerTask = nil
    }

    private func finishWaiters(through revision: UInt64, result: Result<Void, any Error>) {
        let completed = waiters.filter { $0.revision <= revision }
        waiters.removeAll { $0.revision <= revision }
        for waiter in completed {
            waiter.continuation.resume(with: result)
        }
    }
}
