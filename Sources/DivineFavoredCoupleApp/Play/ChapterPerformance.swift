import GameKernel
import simd

/// Age belongs to the visit. Story events play once on entry and reset
/// after departure. Everyday traffic repeats for the whole visit.
struct ChapterPerformance: Sendable {
    enum Action: Int, Sendable { case impact = 1, restoration, convergence, shatter, assay, sequence }

    struct Phase: Sendable, Equatable {
        let action: Action
        let originAndAge: SIMD4<Float>
        var impactLight: SIMD4<Float> = .zero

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
        var cycles = false
        var contacts: [Contact] = []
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
        case .hunterHouse: Cue(action: .sequence, range: 10.6...15.99, duration: 6.5, origin: [0.227, 2.097, -17.083])
        case .lingxi:
            Cue(action: .sequence, range: -33.71...34.91, duration: 12.5, origin: [0.12, 8.746, 11.1],
                intermission: Intermission(seconds: 6.0, resumeAt: -14.9, firstStill: 4.16))
        case .longteng: Cue(action: .sequence, range: 15.31...25.69, duration: 6, origin: [0.17, 5.551, -27.92])
        case .clearPool: Cue(action: .sequence, range: 13.13...20.91, duration: 6.75, origin: [0, 2.383, -24.21])
        case .spiritMine: Cue(action: .sequence, range: 16.69...25.93, duration: 7, origin: [0.031, 4.951, -28.172])
        case .soulRoom: Cue(action: .sequence, range: 6.71...17.94, duration: 6.25, origin: [2.317, 4.542, -14.63])
        case .gateMirror: Cue(action: .sequence, range: 6.627...16.613, duration: 6.25, origin: [-1.741, 10.104, -16.171])
        case .executionDais: Cue(action: .sequence, range: 8.11...17.89, duration: 8.25, origin: [0, 16.65, -67.19])
        case .arenaFinal:
            Cue(action: .sequence, range: -9.31...19.83, duration: 19.75, origin: [-0.836, 2.561, -24.794],
                intermission: Intermission(seconds: 1.0, resumeAt: -1.75, firstStill: 0.93))
        case .nightCamp:
            Cue(action: .sequence, range: -10.33...26.91, duration: 15.5, origin: [-0.134, 8.14, -1.73],
                intermission: Intermission(seconds: 4.75, resumeAt: 2.03, firstStill: 2.73))
        case .lotusSea:
            Cue(action: .sequence, range: -27.143...19.0, duration: 10.5, origin: [0, 11.93, -49.267],
                intermission: Intermission(seconds: 2.375, resumeAt: -4.73, firstStill: 2.25))
        case .ascensionDesk:
            Cue(action: .sequence, range: -4.468...19.0, duration: 8.75, origin: [0.147, 7.064, -20.657],
                intermission: Intermission(seconds: 2.0, resumeAt: 6.837, firstStill: 1.69),
                contacts: [Self.bell])
        case .centuryAvenue: Cue(action: .sequence, range: -49...34, duration: 10, origin: [-6.31, 45.66, -191.11], cycles: true)
        case .mountainPatrol: Cue(action: .sequence, range: -27.3...0.31, duration: 15.5, origin: [0, 8.371, 9.477])
        case .qingyunDuel: Cue(action: .sequence, range: -4.17...10.4, duration: 7.25, origin: [-0.411, 10.77, -14.379])
        case .tianquan:
            Cue(action: .sequence, range: -4.83...24, duration: 19.75, origin: [0, 4.231, -11.51],
                intermission: Intermission(seconds: 12.875, resumeAt: 11.741, firstStill: 2.39))
        case .ascendantLodge: Cue(action: .sequence, range: 6.637...18.79, duration: 9.25, origin: [-0.284, 7.612, -21.61])
        case .deadSite:
            Cue(action: .sequence, range: -14.641...25, duration: 17.25, origin: [0.137, 2.106, -27.276],
                intermission: Intermission(seconds: 7.625, resumeAt: 9.73, firstStill: 4.16))
        case .linchuan:
            Cue(action: .sequence, range: -5.991...19, duration: 17.5, origin: [-4.969, 8.241, -5.019],
                intermission: Intermission(seconds: 9.25, resumeAt: 8.59, firstStill: 4.96),
                contacts: [Self.claw])
        case .bloodKiln: Cue(action: .sequence, range: -8.261...15, duration: 12.75, origin: [4.087, 2.61, -3.677])
        case .sectSendoff: Cue(action: .sequence, range: 9.083...23, duration: 12.25, origin: [0, 6.61, -25.361])
        case .sectStandoff: Cue(action: .sequence, range: -2.41...24, duration: 17.5, origin: [-3.871, 6.977, -15.356])
        case .ruins: Cue(action: .sequence, range: 36.17...50, duration: 12.5, origin: [-4.531, -2.251, -45.431])
        case .rosyCliff: Cue(action: .sequence, range: 8.187...22, duration: 13.25, origin: [0.239, 12.21, -25.947])
        case .yaochiCell: Cue(action: .sequence, range: 9.741...20, duration: 13.75, origin: [-0.161, 2.556, -22.137],
            contacts: [Contact(233, .summons), Contact(249, .summons)])
        case .soulVisit:
            Cue(action: .sequence, range: -8.765...25.61, duration: 17.25,
                origin: [3.847, 1.731, -11.124],
                intermission: Intermission(seconds: 8, resumeAt: 7.171, firstStill: 5.25))
        case .pepperMemory:
            Cue(action: .sequence, range: -18.41 ... -1.025, duration: 11.5,
                origin: [3.551, 7.57, 8.437])
        case .rovingHealers:
            Cue(action: .sequence, range: -30.083...34.1, duration: 18.5,
                origin: [3.617, 8.515, -19.712],
                intermission: Intermission(seconds: 7.25, resumeAt: 8.071, firstStill: 3.75))
        case .hiddenErrand:
            Cue(action: .sequence, range: -0.341...27.3, duration: 13.5,
                origin: [4.177, 7.294, -12.956])
        case .strangeIngredient:
            Cue(action: .sequence, range: -6.231...19.4, duration: 13.75,
                origin: [-0.673, 2.412, -22.843])
        case .jiangeAssembly:
            Cue(action: .sequence, range: 2.62...23.15, duration: 12.5,
                origin: [3.19, 8.636, -20.151])
        case .lostDisciple:
            Cue(action: .sequence, range: -0.65...27.62, duration: 13,
                origin: [3.946, 10.65, -14.413])
        case .skyTrace:
            Cue(action: .sequence, range: -0.21...30, duration: 14.5,
                origin: [3.621, 12.713, -15.923])
        case .phoenixLitter:
            Cue(action: .sequence, range: -0.127...25.71, duration: 17,
                origin: [4.917, 17.817, -16.83])
        case .yaochiFurnace: Cue(action: .sequence, range: 8.616...19, duration: 11.75, origin: [-0.317, 2.371, -22.753])
        case .swordTomb:
            Cue(action: .sequence, range: -32.271...25, duration: 20, origin: [-0.33, 4.091, -1.33],
                intermission: Intermission(seconds: 7.375, resumeAt: 7.61, firstStill: 5.625))
        case .council:
            Cue(action: .sequence, range: -9.71...25.4, duration: 18.75,
                origin: ChapterCharacter.councilMark + [0, 1, 0],
                intermission: Intermission(seconds: 8.25, resumeAt: 10.81, firstStill: 7.625))
        case .danRuins: Cue(action: .sequence, range: 15.481...29, duration: 14.75, origin: [-3.33, 10.149, -23.51])
        case .lingxiStorm: Cue(action: .sequence, range: -8.91...23.99, duration: 15.5, origin: [1.873, 12.291, -11.157])
        case .yaochiGarden: Cue(action: .sequence, range: -30.94 ... -8.71, duration: 15.75, origin: [4.077, 10.392, 17.233])
        case .yaochiElixir:
            Cue(action: .sequence, range: -13.17...26.94, duration: 19.75, origin: [4.26, 14.43, -6.319],
                intermission: Intermission(seconds: 7.5, resumeAt: 7.43, firstStill: 4.0))
        case .daluo: Cue(action: .assay, range: 34.3...36, duration: 3.8, origin: [0, 8.02, -37.061])
        default: nil
        }
    }

    private let cue: Cue?
    private let route: CangyunWalkRoute.ID
    // Keep fractions of a frame through the full take. At 120 Hz a
    // Float sum reaches both contacts one step after the hands meet.
    private var elapsedSeconds: Double?
    var age: Float? { elapsedSeconds.map(Float.init) }
    private var resumed = false

    init(route: CangyunWalkRoute.ID) {
        self.route = route
        cue = Self.cue(for: route)
    }

    /// The ring and the watcher share the same elapsed seconds, but keep
    /// their own animation tracks, origins and reduce-motion states.
    var viewedRoom: Self? {
        guard route == .gateMirror else { return nil }
        var inside = Self(route: .soulRoom)
        if let age, let ring = inside.cue { inside.elapsedSeconds = Double(min(ring.duration, age)) }
        return inside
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

    private static let bell = Contact(9, .deskBell)
    private static let claw = Contact(117, .talonStrike)

    /// Reading freezes a performance. A prompt about a reveal must wait
    /// for it, including on a restore next to the desk.
    func allows(_ note: JourneyGuide.Note) -> Bool {
        switch note.id.rawValue {
        case "ascendant_lodge.pouch": (age ?? -1) >= 5.39
        case "dead_site.mist": (age ?? -1) >= 9.17
        case "linchuan.claw": (age ?? -1) >= Self.claw.time
        case "linchuan.bronze": (age ?? -1) >= 11.871
        case "sect_standoff.return": (age ?? -1) >= 8.65
        case "yaochi_cell.look": (age ?? -1) >= 3.47
        case "yaochi_furnace.dust": (age ?? -1) >= 3.63
        case "sword_tomb.promise": (age ?? -1) >= 4.37
        case "sword_tomb.startle": (age ?? -1) >= 14.23
        case "soul_visit.walk": (age ?? -1) >= 4.25
        case "soul_visit.parting": (age ?? -1) >= 14.375
        case "pepper_memory.taste": (age ?? -1) >= 4.75
        case "roving_healers.journey": (age ?? -1) >= 2.75
        case "roving_healers.fee": (age ?? -1) >= 15.75
        case "roving_healers.venom": (age ?? -1) >= 10.25
        case "hidden_errand.question": (age ?? -1) >= 7.25
        case "hidden_errand.flavours": (age ?? -1) >= 10.75
        case "strange_ingredient.parcel": (age ?? -1) >= 5.75
        case "strange_ingredient.doubt": (age ?? -1) >= 9.5
        case "jiange_assembly.welcome": (age ?? -1) >= 5.25
        case "jiange_assembly.lesson": (age ?? -1) >= 9.625
        case "lost_disciple.choice": (age ?? -1) >= 6.25
        case "lost_disciple.silence": (age ?? -1) >= 10.25
        case "sky_trace.restraint": (age ?? -1) >= 6.25
        case "sky_trace.echo": (age ?? -1) >= 10.5
        case "phoenix_litter.curtain": (age ?? -1) >= 13.5
        case "phoenix_litter.report": (age ?? -1) >= 5.125
        case "lingxi_storm.flute": (age ?? -1) >= 2.125
        case "lingxi_storm.breach": (age ?? -1) >= 8.625
        case "council.bottle": (age ?? -1) >= 6.125
        case "council.awakening": (age ?? -1) >= 12.25
        case "yaochi_garden.visit": (age ?? -1) >= 6.5
        case "yaochi_elixir.procession": (age ?? -1) >= 3.75
        case "yaochi_elixir.scent": (age ?? -1) >= 16.213
        case "tianquan.gate": (age ?? -1) >= 1.31
        case "tianquan.iron": (age ?? -1) >= 15.75
        case "qingyun_duel.blade": (age ?? -1) >= 2.125
        case "qingyun_duel.hat": (age ?? -1) >= 3.25
        case "ascension_desk.bell": (age ?? -1) >= Self.bell.time
        case "ascension_desk.portrait": (age ?? -1) >= 5.4
        default: true
        }
    }

    enum Sound: Equatable, Sendable { case deskBell, talonStrike, summons }

    struct Contact: Sendable, Equatable {
        let time: Float
        let effect: Sound

        init(_ frame: Int, _ effect: Sound) {
            self.time = Float(frame) / 24
            self.effect = effect
        }
    }

    /// Crossings use the simulation clock. Pausing or restoring a visit
    /// beyond the impact cannot retrigger a transient.
    func sounds(since previous: Self) -> [Sound] {
        guard previous.route == route, let cue, !cue.contacts.isEmpty,
              let before = previous.age, let now = age, before < now else { return [] }
        return cue.contacts.compactMap { before < $0.time && $0.time <= now ? $0.effect : nil }
    }

    mutating func advance(distance: Float, seconds: Float) {
        guard let cue, distance.isFinite, seconds.isFinite, seconds > 0 else { return }
        if distance < cue.range.lowerBound - 7 || distance > cue.range.upperBound + 7 {
            elapsedSeconds = nil
            resumed = false
            return
        }
        guard age != nil || cue.range.contains(distance) else { return }
        if let cut = cue.intermission, distance >= cut.resumeAt { resumed = true }
        if let elapsedSeconds {
            let end = Double(resumed ? cue.duration : cue.intermission?.seconds ?? cue.duration)
            let elapsed = elapsedSeconds + Double(seconds)
            self.elapsedSeconds = cue.cycles ? elapsed.truncatingRemainder(dividingBy: end) : min(end, elapsed)
        } else {
            // A save placed in the second part starts there. Walking back a
            // few steps never reverses a fight or awards anything again.
            if resumed, let cut = cue.intermission { elapsedSeconds = Double(cut.seconds) }
            else { elapsedSeconds = 0 }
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
        var phase = Phase(action: cue.action, originAndAge: SIMD4(cue.origin, elapsed))
        if route == .council && !reduceMotion {
            let pulse = ChapterCharacter.Awakening(at: elapsed).pressure
            if pulse > 0 { phase.impactLight = SIMD4(cue.origin - [0, 0.55, 0], 2.7 * pulse) }
        }
        if route == .linchuan && !reduceMotion {
            let t = elapsed - Self.claw.time
            if (0..<0.27).contains(t) {
                let pressure = exp(-14.3 * t) * (1 - t / 0.27)
                phase.impactLight = SIMD4(cue.origin + SIMD3(-0.058, -0.342, -0.157) * t, 6.7 * pressure)
            }
        }
        return phase
    }
}
