import Foundation

/// A value snapshot lets SwiftUI pause the cue without making every rendered
/// frame an observable state change. All samples are in monotonic media time.
struct WarningClock: Equatable {
    enum Seal: Equatable { case approaching, waiting, cast }
    private(set) var seal = Seal.approaching
    private var start: TimeInterval?
    private var saved: TimeInterval = 0
    var isPlaying: Bool { start != nil }

    mutating func setPlaying(_ playing: Bool, at now: TimeInterval) {
        guard seal != .waiting, playing != isPlaying else { return }
        saved = elapsed(at: now)
        start = playing ? now : nil
    }

    /// A late timer must never allow the fifth wolf to disappear before
    /// the player has made their choice. Loading a new view keeps this time.
    func playhead(at now: TimeInterval) -> TimeInterval {
        let progress = elapsed(at: now)
        return seal == .cast ? progress : min(progress, Double(RetreatPath.pursuit))
    }

    mutating func waitForSeal() {
        guard isPlaying, seal == .approaching else { return }
        saved = Double(RetreatPath.pursuit)
        start = nil
        seal = .waiting
    }

    mutating func cast(at now: TimeInterval) -> Bool {
        guard seal == .waiting else { return false }
        start = now
        seal = .cast
        return true
    }

    func elapsed(at now: TimeInterval) -> TimeInterval {
        saved + (start.map { max(0, now - $0) } ?? 0)
    }
}
