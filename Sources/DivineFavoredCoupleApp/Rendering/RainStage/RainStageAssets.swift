import OSLog
import SceneKit

/// One serial importer per stage view. Scene graphs leave the actor once
/// and belong to the main thread from that point on.
private actor RainSetImporter {
    func read(_ stage: RainStageSet) throws -> sending RainSet {
        try Task.checkCancellation()
        let set = try autoreleasepool {
            SCNTransaction.begin()
            defer { SCNTransaction.commit() }
            SCNTransaction.disableActions = true
            let room = try RainSet(stage)
            room.scene.isPaused = true
            return room
        }
        SCNTransaction.flush()
        try Task.checkCancellation()
        return set
    }
}

/// Join an existing import of the same asset, including a read started
/// ahead of time. A failed job retains the original error for the next
/// request. Never retry the import synchronously on the UI thread.
@MainActor final class RainStageAssets {
    private let reader = RainSetImporter()
    private weak var renderer: SCNView?
    private var jobs: [RainStageSet: Task<Void, Error>] = [:]
    private(set) var sets: [RainStageSet: RainSet] = [:]

    init(_ renderer: SCNView) { self.renderer = renderer }

    func require(_ stage: RainStageSet) throws -> RainSet {
        guard let set = sets[stage] else { throw StageAssetError.preparation(stage) }
        return set
    }

    func prepare(_ stages: [RainStageSet]) async throws {
        for stage in stages {
            try Task.checkCancellation()
            guard renderer != nil else { throw CancellationError() }
            if sets[stage] == nil { try await begin(stage).value }
        }
        try Task.checkCancellation()
    }

    func preload(_ stage: RainStageSet) {
        guard renderer != nil, jobs[stage] == nil else { return }
        _ = begin(stage)
    }

    /// At most one job per authored set, bounded by RainStageSet.allCases.
    private func begin(_ stage: RainStageSet) -> Task<Void, Error> {
        if let job = jobs[stage] { return job }
        let job = Task { @MainActor [weak self, reader] in
            do {
                let set = try await reader.read(stage)
                try Task.checkCancellation()
                guard let renderer = self?.renderer else { throw CancellationError() }
                let prepared = await withCheckedContinuation { result in
                    var objects: [Any] = [set.scene]
                    if let screen = set.desk?.screen { objects.append(contentsOf: screen.staticPages) }
                    renderer.prepare(objects) { success in result.resume(returning: success) }
                }
                try Task.checkCancellation()
                guard prepared else { throw StageAssetError.preparation(stage) }
                guard let self, self.renderer === renderer else { throw CancellationError() }
                sets[stage] = set
            } catch {
                if !Task.isCancelled {
                    Logger(subsystem: "com.divinefavoredcouple.app", category: "RainStage")
                        .error("Could not prepare \(stage.rawValue, privacy: .public): \(error.localizedDescription)")
                }
                throw error
            }
        }
        jobs[stage] = job
        return job
    }

    func close() {
        renderer = nil
        for job in jobs.values { job.cancel() }
        jobs.removeAll()
        sets.removeAll()
    }
}
