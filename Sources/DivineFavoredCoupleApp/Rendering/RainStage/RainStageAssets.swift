import Observation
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

/// Belongs to one real import, including when a visible shot joins a read
/// started in advance. It does not own or keep the scene graph alive.
@MainActor @Observable final class RainStagePreparation {
    let stage: RainStageSet
    fileprivate(set) var preparingSurfaces = false

    init(_ stage: RainStageSet) { self.stage = stage }

    var message: String {
        preparingSurfaces ? "正在准备" + stage.location + "的光影" : "正在读取" + stage.location
    }
}

/// Join an existing import of the same asset, including a read started
/// ahead of time. A failed job retains the original error for the next
/// request. Never retry the import synchronously on the UI thread.
@MainActor final class RainStageAssets {
    private let reader = RainSetImporter()
    private weak var renderer: SCNView?
    private struct Job {
        let work: Task<Void, Error>
        let progress: RainStagePreparation
    }
    private var jobs: [RainStageSet: Job] = [:]
    private(set) var sets: [RainStageSet: RainSet] = [:]

    init(_ renderer: SCNView) { self.renderer = renderer }

    func require(_ stage: RainStageSet) throws -> RainSet {
        guard let set = sets[stage] else { throw StageAssetError.preparation(stage) }
        return set
    }

    func prepare(_ stages: [RainStageSet], pending: (RainStagePreparation) -> Void = { _ in }) async throws {
        for stage in stages {
            try Task.checkCancellation()
            guard renderer != nil else { throw CancellationError() }
            if sets[stage] == nil {
                let job = begin(stage)
                pending(job.progress)
                try await job.work.value
            }
        }
        try Task.checkCancellation()
    }

    func preload(_ stage: RainStageSet) {
        guard renderer != nil, jobs[stage] == nil else { return }
        _ = begin(stage)
    }

    /// At most one job per authored set, bounded by RainStageSet.allCases.
    private func begin(_ stage: RainStageSet) -> Job {
        if let job = jobs[stage] { return job }
        let progress = RainStagePreparation(stage)
        let work = Task { @MainActor [weak self, reader] in
            do {
                let set = try await reader.read(stage)
                try Task.checkCancellation()
                guard let renderer = self?.renderer else { throw CancellationError() }
                progress.preparingSurfaces = true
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
        let job = Job(work: work, progress: progress)
        jobs[stage] = job
        return job
    }

    func close() {
        renderer = nil
        for job in jobs.values { job.work.cancel() }
        jobs.removeAll()
        sets.removeAll()
    }
}
