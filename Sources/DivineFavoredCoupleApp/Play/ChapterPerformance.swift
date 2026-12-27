import GameKernel
import simd

/// One spatial cue per set. Age belongs to the visit, never to the save or to wall time.
/// Approaching from either side plays it once. Leave the area to arm a second showing.
struct ChapterPerformance: Sendable {
    enum Action: Int, Sendable { case impact = 1, restoration, convergence, shatter, assay, sequence }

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

    /// A second scene on the same route must wait for the visitor.
    /// Distance is in road metres, times are on the shared Blender timeline.
    struct Intermission: Sendable, Equatable {
        let seconds: Float
        let resumeAt: Float
        let firstStill: Float
    }

    struct Cue: Sendable, Equatable {
        let action: Action
        let range: ClosedRange<Float>
        let duration: Float
        let origin: SIMD3<Float>
        var intermission: Intermission? = nil
    }

    static func cue(for id: CangyunWalkRoute.ID) -> Cue? {
        switch id {
        case .qingyun: Cue(action: .impact, range: 11.5...16.5, duration: 4.2, origin: [0, 9.56, -13.9])
        case .northGate: Cue(action: .restoration, range: 4.5...29, duration: 7.5, origin: [0, 13.117, -21.92])
        case .zhongzhou: Cue(action: .convergence, range: -20...16, duration: 6.4, origin: [-6.1, 9.28, -18])
        case .seaPalace: Cue(action: .shatter, range: 1.7...28, duration: 5.2, origin: [0, 5.64, -8])
        case .zhenwu: Cue(action: .sequence, range: 10.4...17.1, duration: 4.5, origin: [0, 6.06, -18])
        case .vault: Cue(action: .sequence, range: 15.5...21.7, duration: 3.75, origin: [0, 2, -23])
        case .tigerSword: Cue(action: .sequence, range: 18.2...24.8, duration: 5.25, origin: [0, 3.31, -26.416])
        case .peachIsle: Cue(action: .sequence, range: 22.82...25.1, duration: 5, origin: [-0.3276, 5.157, -26.2486])
        case .cloudKiosk: Cue(action: .sequence, range: 16.3...19.3, duration: 4.75, origin: [0, 8.84, -20.49])
        case .swordMist: Cue(action: .sequence, range: 25.46...31.62, duration: 5.5, origin: [0, 5.257, -32.761])
        case .skyBarge: Cue(action: .sequence, range: -7...9, duration: 5.25, origin: [0, 4.57, -1.246])
        case .gale: Cue(action: .sequence, range: -7...28.9, duration: 9.5, origin: [0, 6.864, -6])
        case .tigerSpire: Cue(action: .sequence, range: 10.81...17.85, duration: 9, origin: [0, 8.176, -22])
        case .demonTower: Cue(action: .sequence, range: 8...15.8, duration: 7.25, origin: [0, 3.859, -17.736])
        case .thunderBasin: Cue(action: .sequence, range: 0.5...9.91, duration: 6.25, origin: [3.443, 3.309, -8.69])
        case .undercourt: Cue(action: .sequence, range: 15.731...19.996, duration: 5, origin: [0.662, 2.47, -21.789])
        case .thunderPrison: Cue(action: .sequence, range: -14.8...19, duration: 6.5, origin: [-4.709, 2.1, 8.466])
        case .farewell: Cue(action: .sequence, range: -30 ... -10, duration: 5.75, origin: [-2.967, 5.953, 23.797])
        case .kunlunPeak: Cue(action: .sequence, range: 13.17...27, duration: 8.25, origin: [2.836, 15.803, -26.613])
        case .heavenGate: Cue(action: .sequence, range: -2.74...29, duration: 12, origin: [-3.713, 11.81, -3.177])
        case .coliseum:
            Cue(action: .sequence, range: -1.71...27, duration: 16, origin: [5.711, 2.11, -21.79],
                intermission: Intermission(seconds: 8.5, resumeAt: 13.1, firstStill: 1.62))
        case .daluo: Cue(action: .assay, range: 34.3...36, duration: 3.8, origin: [0, 8.02, -37.061])
        default: nil
        }
    }

    private let cue: Cue?
    private let route: CangyunWalkRoute.ID
    private(set) var age: Float?
    private var resumed = false

    init(route: CangyunWalkRoute.ID) {
        self.route = route
        cue = Self.cue(for: route)
    }

    /// A glance towards the person sitting by the bed. Ease out as he
    /// passes behind her, before the signed eye angle could wrap at pi.
    /// Neither the orbit camera nor the direction of travel changes.
    func glance(from traveller: TravellerPose) -> SIMD2<Float> {
        guard route == .farewell, let cue else { return .zero }
        let eye = traveller.position + SIMD3<Float>(0, 1.56, 0)
        let offset = cue.origin - eye
        let horizontal = SIMD2(offset.x, offset.z)
        let distance = simd_length(horizontal)
        guard distance > 0.01, distance < 7.25,
              let gaze = GazeSolver.solve(eye: eye, facing: traveller.facing, target: cue.origin)
        else { return .zero }
        let forward = SIMD2(sin(traveller.facing), -cos(traveller.facing))
        let dot = simd_dot(forward, horizontal) / distance
        func ease(_ t: Float) -> Float {
            let u = min(1, max(0, t))
            return u*u*(3-2*u)
        }
        return gaze.total * ease((7.25-distance)/3) * ease((dot+0.72)/0.81)
    }

    mutating func advance(distance: Float, seconds: Float) {
        guard let cue, distance.isFinite, seconds.isFinite, seconds > 0 else { return }
        if distance < cue.range.lowerBound - 7 || distance > cue.range.upperBound + 7 {
            age = nil
            resumed = false
            return
        }
        guard age != nil || cue.range.contains(distance) else { return }
        if let cut = cue.intermission, distance >= cut.resumeAt { resumed = true }
        if let age {
            let end = resumed ? cue.duration : cue.intermission?.seconds ?? cue.duration
            self.age = min(end, age + seconds)
        } else {
            // A save placed in the second part starts there. Walking back a
            // few steps never reverses a fight or awards anything again.
            if resumed, let cut = cue.intermission { age = cut.seconds }
            else { age = 0 }
        }
    }

    /// A negative age denotes the rest state before a spatial cue.
    func phase(reduceMotion: Bool) -> Phase? {
        guard let cue else { return nil }
        let elapsed: Float
        if reduceMotion {
            switch cue.action {
            case .impact: elapsed = -1
            case .shatter: elapsed = 1.12
            case .sequence:
                elapsed = resumed ? cue.duration : cue.intermission?.firstStill ?? cue.duration
            case .convergence, .restoration, .assay: elapsed = cue.duration
            }
        } else {
            elapsed = age ?? -1
        }
        return Phase(action: cue.action, originAndAge: SIMD4(cue.origin, elapsed))
    }
}
