import GameKernel
import simd

/// One spatial cue per set. Age belongs to the visit, never to the save or to wall time.
/// Approaching from either side plays it once. Leave the area to arm a second showing.
struct ChapterPerformance: Sendable {
    enum Action: Int, Sendable { case impact = 1, restoration, convergence, shatter, assay }

    struct Phase: Sendable, Equatable {
        let action: Action
        let originAndAge: SIMD4<Float>

        /// From their separate moorings to the two sides of the bronze gate.
        func mountainOffset(east: Bool) -> SIMD4<Float> {
            guard action == .convergence else { return .zero }
            let t = max(0, min(1, (originAndAge.w - (east ? 0.36 : 0)) / 5.9))
            let drift = 1 - t * t * (3 - 2 * t)
            return SIMD4(east ? 17.2 : -15.1, east ? 4.8 : 6.1, 16.4, 0) * drift
        }
    }

    struct Cue: Sendable, Equatable {
        let action: Action
        let range: ClosedRange<Float>
        let duration: Float
        let origin: SIMD3<Float>
    }

    static func cue(for id: CangyunWalkRoute.ID) -> Cue? {
        switch id {
        case .qingyun: Cue(action: .impact, range: 11.5...16.5, duration: 4.2, origin: [0, 9.56, -13.9])
        case .northGate: Cue(action: .restoration, range: 4.5...29, duration: 7.5, origin: [0, 13.117, -21.92])
        case .zhongzhou: Cue(action: .convergence, range: -20...16, duration: 6.4, origin: [-6.1, 9.28, -18])
        case .seaPalace: Cue(action: .shatter, range: 1.7...28, duration: 5.2, origin: [0, 5.64, -8])
        case .daluo: Cue(action: .assay, range: 34.3...36, duration: 3.8, origin: [0, 8.02, -37.061])
        default: nil
        }
    }

    private let cue: Cue?
    private(set) var age: Float?

    init(route: CangyunWalkRoute.ID) { cue = Self.cue(for: route) }

    mutating func advance(distance: Float, seconds: Float) {
        guard let cue, distance.isFinite, seconds.isFinite, seconds > 0 else { return }
        if distance < cue.range.lowerBound - 7 || distance > cue.range.upperBound + 7 {
            age = nil
        } else if let age {
            self.age = min(cue.duration, age + seconds)
        } else if cue.range.contains(distance) {
            age = 0
        }
    }

    /// A negative age denotes the resting mesh, both before activation and for reduced motion.
    func phase(reduceMotion: Bool) -> Phase? {
        guard let cue else { return nil }
        let elapsed: Float
        if reduceMotion {
            switch cue.action {
            case .impact: elapsed = -1
            case .shatter: elapsed = 1.12
            case .convergence, .restoration, .assay: elapsed = cue.duration
            }
        } else {
            elapsed = age ?? -1
        }
        return Phase(action: cue.action, originAndAge: SIMD4(cue.origin, elapsed))
    }
}
