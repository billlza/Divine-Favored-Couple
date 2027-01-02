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

    /// Each performance pauses until the visitor reaches the next landmark.
    /// Distance is in road metres, times are on the shared Blender timeline.
    struct Intermission: Sendable, Equatable {
        let seconds: Float
        let resumeAt: Float
        let still: Float
    }

    struct Interval: Sendable, Equatable {
        let distance: Float
        let frames: ClosedRange<Int>
    }

    struct Cue: Sendable, Equatable {
        let action: Action
        let range: ClosedRange<Float>
        let duration: Float
        let origin: SIMD3<Float>
        var intermissions: [Intermission] = []
        var cycles = false
        var contacts: [Contact] = []

        /// Boundaries are absolute on the authored timeline. A shared sample
        /// is both the last pose of a stop and the first pose on resuming.
        /// A cut between samples would give the replay a different start.
        func intervals(fps: Int, sampleCount: Int) throws -> [Interval] {
            guard fps > 0, sampleCount > 1, duration.isFinite, duration > 0,
                  range.lowerBound.isFinite, range.upperBound.isFinite,
                  abs(duration * Float(fps) - Float(sampleCount - 1)) <= 0.5,
                  !cycles || intermissions.isEmpty else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
            var result = [Interval]()
            var first = 0
            var station = range.lowerBound
            for pause in intermissions {
                guard let last = Int(exactly: pause.seconds * Float(fps)),
                      last > first, last < sampleCount - 1,
                      pause.resumeAt > station, range.contains(pause.resumeAt),
                      (Float(first) / Float(fps)...pause.seconds).contains(pause.still) else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
                result.append(Interval(distance: station, frames: first...last))
                first = last
                station = pause.resumeAt
            }
            result.append(Interval(distance: station, frames: first...(sampleCount - 1)))
            return result
        }
    }

    static func cue(for id: CangyunWalkRoute.ID) -> Cue? {
        switch id {
        case .qingyun: Cue(action: .impact, range: 11.5...16.5, duration: 4.2, origin: [0, 9.56, -13.9])
        case .northGate: Cue(action: .restoration, range: 4.5...29, duration: 7.5, origin: [0, 13.117, -21.92])
        case .zhongzhou: Cue(action: .convergence, range: -20...16, duration: 6.4, origin: [-6.1, 9.28, -18])
        case .seaPalace: Cue(action: .shatter, range: 1.7...28, duration: 5.2, origin: [0, 5.64, -8])
        case .soulLamp:
            Cue(action: .sequence, range: -11.17...42.73, duration: 20, origin: [4.317, 2.271, -16.71])
        case .invertedPool:
            Cue(action: .sequence, range: -9.17...48.31, duration: 20, origin: [4.93, 7.371, -12.37])
        case .partingBank:
            Cue(action: .sequence, range: -11.17...42.73, duration: 18.5, origin: [6.917, 1.731, -17.331])
        case .riverPass:
            Cue(action: .sequence, range: -15.71...69.31, duration: 20, origin: [4.317, 13.13, -13.41])
        case .returningFlame:
            Cue(action: .sequence, range: -13.31...47.37, duration: 20, origin: [74.317, 12.113, -13.41])
        case .mutedJade:
            Cue(action: .sequence, range: -9.391...47.37, duration: 20, origin: [5.617, 12.113, -10.417])
        case .zhenwuArray:
            Cue(action: .sequence, range: -19.713...69.31, duration: 36, origin: [6.417, 15.17, -8.31],
                intermissions: [.init(seconds: 18, resumeAt: 6.117, still: 8.71)])
        case .zhenwu: Cue(action: .sequence, range: 10.4...17.1, duration: 4.5, origin: [0, 6.06, -18])
        case .vault: Cue(action: .sequence, range: 15.5...21.7, duration: 3.75, origin: [0, 2, -23])
        case .tigerSword: Cue(action: .sequence, range: 18.2...24.8, duration: 5.25, origin: [0, 3.31, -26.416])
        case .peachIsle: Cue(action: .sequence, range: 22.82...25.1, duration: 5, origin: [-0.3276, 5.157, -26.2486])
        case .cloudKiosk: Cue(action: .sequence, range: 16.3...19.3, duration: 4.75, origin: [0, 8.84, -20.49])
        case .swordMist: Cue(action: .sequence, range: 25.46...31.62, duration: 5.5, origin: [0, 5.257, -32.761])
        case .needleLight:
            Cue(action: .sequence, range: -8.67...48.13, duration: 20, origin: [4.417, 2.617, -13.817])
        case .blackTide:
            Cue(action: .sequence, range: -8.31...48.73, duration: 20, origin: [1.73, 7.37, -13.313])
        case .roofWatch:
            Cue(action: .sequence, range: -11.73...42.73, duration: 20, origin: [1.117, 6.557, -10.231])
        case .blackSaber:
            Cue(action: .sequence, range: -7.37...47.73, duration: 20, origin: [8.17, 2.21, -11.13])
        case .scarredGate:
            Cue(action: .sequence, range: -67.31 ... -13.73, duration: 20, origin: [3.713, 6.811, 46.47])
        case .qingfengVisit:
            Cue(action: .sequence, range: -15.73...31.13, duration: 20, origin: [3.813, 6.37, -6.117])
        case .unfamiliarJade:
            Cue(action: .sequence, range: -11.73...33.713, duration: 20, origin: [4.417, 6.33, -10.137])
        case .nightDispatch:
            Cue(action: .sequence, range: -12.31...36.71, duration: 20, origin: [6.317, 31.317, 0.37])
        case .streetSupper:
            Cue(action: .sequence, range: -15.17...29.73, duration: 20, origin: [4.27, 1.337, -5.731])
        case .quietMirror:
            Cue(action: .sequence, range: -5.171...31.717, duration: 20, origin: [3.991, 10.713, -15.513])
        case .goldenFlame:
            Cue(action: .sequence, range: -21.713...35.731, duration: 30, origin: [4.837, 10.487, -6.113],
                intermissions: [.init(seconds: 13, resumeAt: 4.17, still: 10.73)])
        case .blackSmoke:
            Cue(action: .sequence, range: -11.113...34.713, duration: 20, origin: [4.37, 6.227, -10.13])
        case .chorus:
            Cue(action: .sequence, range: -12.713...31.17, duration: 20, origin: [4.61, 1.71, -6.11])
        case .elderWarning:
            Cue(action: .sequence, range: -8.67...48.13, duration: 20, origin: [4.41, 10.317, -13.91])
        case .closedWeek:
            Cue(action: .sequence, range: -16.713...14.1, duration: 20, origin: [3.411, 1.917, -8.713],
                contacts: [.init(270, .knuckles)])
        case .stitchedTurtle:
            Cue(action: .sequence, range: -9.831...37.317, duration: 20, origin: [4.413, 3.123, -14.431])
        case .unraisedHand:
            Cue(action: .sequence, range: -23.73...0.571, duration: 20, origin: [0, 1.737, -1.581])
        case .rainStag:
            Cue(action: .sequence, range: -91.317 ... -15, duration: 35, origin: [3.971, 6.31, 47.731],
                intermissions: [.init(seconds: 15, resumeAt: -56.913, still: 7.31)],
                contacts: RainStag.contacts)
        case .swordPraise:
            Cue(action: .sequence, range: -61.417 ... -15, duration: 20, origin: [4.037, 6.311, 42.413])
        case .greyOmen:
            Cue(action: .sequence, range: -24.731 ... 29, duration: 38, origin: DeckApproach.origin,
                intermissions: [.init(seconds: 18, resumeAt: 0.371, still: 5.93)],
                contacts: DeckApproach.footfalls)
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
                intermissions: [.init(seconds: 8.5, resumeAt: 13.1, still: 1.62)])
        case .hunterHouse: Cue(action: .sequence, range: 10.6...15.99, duration: 6.5, origin: [0.227, 2.097, -17.083])
        case .lingxi:
            Cue(action: .sequence, range: -33.71...34.91, duration: 12.5, origin: [0.12, 8.746, 11.1],
                intermissions: [.init(seconds: 6.0, resumeAt: -14.9, still: 4.16)])
        case .longteng: Cue(action: .sequence, range: 15.31...25.69, duration: 6, origin: [0.17, 5.551, -27.92])
        case .springWitness:
            Cue(action: .sequence, range: -6.717...43, duration: 18.75, origin: [4.217, 14.93, -13.017])
        case .twoSkies:
            Cue(action: .sequence, range: -8.137...41, duration: 19.25, origin: [-3.147, 23.51, -12.317])
        case .moonRescue:
            Cue(action: .sequence, range: -9.31...37, duration: 18.5, origin: [3.83, 17.731, -15.417])
        case .heldAnswer:
            Cue(action: .sequence, range: -8.67...48.13, duration: 20, origin: [3.71, 11.291, -13.417])
        case .baitPlan:
            Cue(action: .sequence, range: -6.731...45.13, duration: 20, origin: [4.171, 18.771, -14.417])
        case .bareScroll:
            Cue(action: .sequence, range: -12.7...35.73, duration: 19, origin: [4.837, 9.437, -12.173])
        case .clearPool: Cue(action: .sequence, range: 13.13...20.91, duration: 6.75, origin: [0, 2.383, -24.21])
        case .spiritMine: Cue(action: .sequence, range: 16.69...25.93, duration: 7, origin: [0.031, 4.951, -28.172])
        case .soulRoom: Cue(action: .sequence, range: 6.71...17.94, duration: 6.25, origin: [2.317, 4.542, -14.63])
        case .gateMirror: Cue(action: .sequence, range: 6.627...16.613, duration: 6.25, origin: [-1.741, 10.104, -16.171])
        case .executionDais: Cue(action: .sequence, range: 8.11...17.89, duration: 8.25, origin: [0, 16.65, -67.19])
        case .arenaFinal:
            Cue(action: .sequence, range: -9.31...19.83, duration: 19.75, origin: [-0.836, 2.561, -24.794],
                intermissions: [.init(seconds: 1.0, resumeAt: -1.75, still: 0.93)])
        case .nightCamp:
            Cue(action: .sequence, range: -10.33...26.91, duration: 15.5, origin: [-0.134, 8.14, -1.73],
                intermissions: [.init(seconds: 4.75, resumeAt: 2.03, still: 2.73)])
        case .lotusSea:
            Cue(action: .sequence, range: -27.143...19.0, duration: 10.5, origin: [0, 11.93, -49.267],
                intermissions: [.init(seconds: 2.375, resumeAt: -4.73, still: 2.25)])
        case .ascensionDesk:
            Cue(action: .sequence, range: -4.468...19.0, duration: 8.75, origin: [0.147, 7.064, -20.657],
                intermissions: [.init(seconds: 2.0, resumeAt: 6.837, still: 1.69)],
                contacts: [Self.bell])
        case .centuryAvenue: Cue(action: .sequence, range: -49...34, duration: 10, origin: [-6.31, 45.66, -191.11], cycles: true)
        case .mountainPatrol: Cue(action: .sequence, range: -27.3...0.31, duration: 15.5, origin: [0, 8.371, 9.477])
        case .qingyunDuel: Cue(action: .sequence, range: -4.17...10.4, duration: 7.25, origin: [-0.411, 10.77, -14.379])
        case .tianquan:
            Cue(action: .sequence, range: -4.83...24, duration: 19.75, origin: [0, 4.231, -11.51],
                intermissions: [.init(seconds: 12.875, resumeAt: 11.741, still: 2.39)])
        case .ascendantLodge: Cue(action: .sequence, range: 6.637...18.79, duration: 9.25, origin: [-0.284, 7.612, -21.61])
        case .deadSite:
            Cue(action: .sequence, range: -14.641...25, duration: 17.25, origin: [0.137, 2.106, -27.276],
                intermissions: [.init(seconds: 7.625, resumeAt: 9.73, still: 4.16)])
        case .linchuan:
            Cue(action: .sequence, range: -5.991...19, duration: 17.5, origin: [-4.969, 8.241, -5.019],
                intermissions: [.init(seconds: 9.25, resumeAt: 8.59, still: 4.96)],
                contacts: [Self.claw])
        case .bloodKiln: Cue(action: .sequence, range: -8.261...15, duration: 12.75, origin: [4.087, 2.61, -3.677])
        case .sectSendoff: Cue(action: .sequence, range: 9.083...23, duration: 12.25, origin: [0, 6.61, -25.361])
        case .sectStandoff: Cue(action: .sequence, range: -2.41...24, duration: 17.5, origin: [-3.871, 6.977, -15.356])
        case .ruins: Cue(action: .sequence, range: 36.17...50, duration: 12.5, origin: [-4.531, -2.251, -45.431])
        case .rosyCliff: Cue(action: .sequence, range: 8.187...22, duration: 13.25, origin: [0.239, 12.21, -25.947])
        case .soulEdge:
            Cue(action: .sequence, range: -19.7...64, duration: 18, origin: [4.831, 12.017, 6.77],
                intermissions: [.init(seconds: 9, resumeAt: 11.5, still: 5.5)])
        case .dragonBreath:
            Cue(action: .sequence, range: -26.3...64, duration: 19, origin: [5.067, 11.06, -21.81],
                intermissions: [.init(seconds: 7, resumeAt: 8.17, still: 4.71)])
        case .jadeReport:
            Cue(action: .sequence, range: -4.31...61, duration: 15, origin: [4.73, 14.17, -13.11])
        case .ghostDisc:
            Cue(action: .sequence, range: -24.237...67, duration: 20, origin: [4.71, 6.27, 11.41],
                intermissions: [.init(seconds: 9.5, resumeAt: 9.273, still: 6.125)])
        case .vacantCourt:
            Cue(action: .sequence, range: -11.81...62, duration: 19.5, origin: [4.17, 4.581, -4.73])
        case .wallStrike:
            Cue(action: .sequence, range: -9.37...61, duration: 16, origin: [4.57, 6.231, -5.71])
        case .yangMirror:
            Cue(action: .sequence, range: -13.747...62, duration: 20, origin: [4.317, 19.973, -4.271])
        case .hiddenSign:
            Cue(action: .sequence, range: -22.13...66, duration: 20, origin: [4.57, 15.71, 7.53],
                intermissions: [.init(seconds: 12, resumeAt: 8.31, still: 5.625)])
        case .immortalArray:
            Cue(action: .sequence, range: -17.91...61, duration: 16, origin: [7.417, 21.613, 0.03])
        case .silentNews:
            Cue(action: .sequence, range: 1.671...66, duration: 15, origin: [4.717, 17.671, -17.713])
        case .closedCity:
            Cue(action: .sequence, range: -31.71...73, duration: 20, origin: [4.33, 6.131, 0.13],
                intermissions: [.init(seconds: 10, resumeAt: 2.131, still: 5.25)])
        case .brokenIllusion:
            Cue(action: .sequence, range: -28.171...70, duration: 20, origin: [4.71, 5.671, -2.117],
                intermissions: [.init(seconds: 10, resumeAt: 8.113, still: 6.13)])
        case .twoLamps:
            Cue(action: .sequence, range: 1.671...66, duration: 15, origin: [4.717, 17.671, -17.713])
        case .jadeBoxes:
            Cue(action: .sequence, range: -6.33...78, duration: 17, origin: [4.83, 10.453, -6.171])
        case .oneUse:
            Cue(action: .sequence, range: -6.317...72, duration: 17, origin: [4.81, 14.171, -6.137])
        case .twinManuals:
            Cue(action: .sequence, range: -7.911...61, duration: 16, origin: [4.573, 6.321, -10.471])
        case .fourPatients:
            Cue(action: .sequence, range: 14.137...78, duration: 20, origin: [4.513, 10.431, -31.713])
        case .crystalCrossing:
            Cue(action: .sequence, range: -3.737...140, duration: 20, origin: [4.81, 14.137, -6.137],
                intermissions: [.init(seconds: 9.5, resumeAt: 94.417, still: 6.5)])
        case .yaochiCell: Cue(action: .sequence, range: 9.741...20, duration: 13.75, origin: [-0.161, 2.556, -22.137],
            contacts: [Contact(233, .summons), Contact(249, .summons)])
        case .soulBloom:
            Cue(action: .sequence, range: -17.31...45, duration: 20, origin: [5.317, 7.313, -31.047],
                intermissions: [.init(seconds: 9.25, resumeAt: 15.41, still: 4.211)])
        case .huntBriefing:
            Cue(action: .sequence, range: -12.3...26.4, duration: 15, origin: [4.377, 6.73, -10.87])
        case .summitPost:
            Cue(action: .sequence, range: -24.53...36.5, duration: 20, origin: [4.797, 33.07, 3.61],
                intermissions: [.init(seconds: 8, resumeAt: -5.731, still: 6.7)])
        case .quietReply:
            Cue(action: .sequence, range: -8.117...26.37, duration: 10, origin: [3.819, 7.681, -6.502])
        case .arrayEdge:
            Cue(action: .sequence, range: -14.317...74, duration: 20, origin: [5.133, 18.67, 1.487],
                intermissions: [.init(seconds: RidgeCast.change, resumeAt: 3.861, still: 4.31)])
        case .silentPeak:
            Cue(action: .sequence, range: -11.31...72, duration: 20, origin: [4.137, 25.183, -1.17],
                intermissions: [.init(seconds: 8.25, resumeAt: 3.791, still: 3.917)])
        case .intercept:
            Cue(action: .sequence, range: -10.1...62, duration: 15, origin: [3.731, 11.673, -1.047],
                intermissions: [.init(seconds: 7.5, resumeAt: 2.891, still: 5.631)])
        case .dragonLake:
            Cue(action: .sequence, range: -48...70, duration: 20, origin: [39, 1.1, -2],
                intermissions: [
                    .init(seconds: 4.5, resumeAt: -25.4, still: 2.75),
                    .init(seconds: 10.25, resumeAt: 7.3, still: 8.3),
                    .init(seconds: 15.5, resumeAt: 33.1, still: 14.2)
                ])
        case .returnedGift:
            Cue(action: .sequence, range: -15.31...71, duration: 20, origin: [4.33, 15.113, -0.429],
                intermissions: [
                    .init(seconds: 5.5, resumeAt: -6.17, still: 4.31),
                    .init(seconds: 9.5, resumeAt: 0.47, still: 7.29)
                ])
        case .starChart:
            Cue(action: .sequence, range: -13.1...68, duration: 20, origin: [4.327, 25.597, -0.379],
                intermissions: [.init(seconds: 13, resumeAt: 3.271, still: 8.5)])
        case .auction:
            Cue(action: .sequence, range: -18.11...67, duration: 20, origin: [4.72, 18.761, -0.113],
                intermissions: [.init(seconds: 7.5, resumeAt: -5.71, still: 4.37)])
        case .spiritSight:
            Cue(action: .sequence, range: -16.13...71, duration: 20, origin: [4.513, 20.643, 0.013],
                intermissions: [.init(seconds: 7.25, resumeAt: -1.813, still: 3.93),
                                .init(seconds: 13.75, resumeAt: 6.317, still: 11.31)])
        case .reversedRite:
            Cue(action: .sequence, range: -19.317...77, duration: 20, origin: [5.213, 15.13, -0.771],
                intermissions: [.init(seconds: 8.5, resumeAt: -5.87, still: 7.17)])
        case .emberArm:
            Cue(action: .sequence, range: -17.41...77, duration: 20, origin: [5.653, 19.641, -0.713],
                intermissions: [.init(seconds: 7, resumeAt: -1.57, still: 4.13),
                                .init(seconds: 13.75, resumeAt: 5.913, still: 10.11)])
        case .osakaHeight:
            Cue(action: .sequence, range: -18.11...71, duration: 17.5, origin: [4.713, 75.71, -0.11],
                intermissions: [.init(seconds: 9.5, resumeAt: 1.73, still: 5.717)])
        case .soulVisit:
            Cue(action: .sequence, range: -8.765...25.61, duration: 17.25,
                origin: [3.847, 1.731, -11.124],
                intermissions: [.init(seconds: 8, resumeAt: 7.171, still: 5.25)])
        case .pepperMemory:
            Cue(action: .sequence, range: -18.41 ... -1.025, duration: 11.5,
                origin: [3.551, 7.57, 8.437])
        case .rovingHealers:
            Cue(action: .sequence, range: -30.083...34.1, duration: 18.5,
                origin: [3.617, 8.515, -19.712],
                intermissions: [.init(seconds: 7.25, resumeAt: 8.071, still: 3.75)])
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
                intermissions: [.init(seconds: 7.375, resumeAt: 7.61, still: 5.625)])
        case .council:
            Cue(action: .sequence, range: -9.71...25.4, duration: 18.75,
                origin: ChapterCharacter.councilMark + [0, 1, 0],
                intermissions: [.init(seconds: 8.25, resumeAt: 10.81, still: 7.625)])
        case .danRuins: Cue(action: .sequence, range: 15.481...29, duration: 14.75, origin: [-3.33, 10.149, -23.51])
        case .lingxiStorm: Cue(action: .sequence, range: -8.91...23.99, duration: 15.5, origin: [1.873, 12.291, -11.157])
        case .yaochiGarden: Cue(action: .sequence, range: -30.94 ... -8.71, duration: 15.75, origin: [4.077, 10.392, 17.233])
        case .yaochiElixir:
            Cue(action: .sequence, range: -13.17...26.94, duration: 19.75, origin: [4.26, 14.43, -6.319],
                intermissions: [.init(seconds: 7.5, resumeAt: 7.43, still: 4.0)])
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
    /// Highest station reached on this visit. Walking back to an earlier
    /// point does not rewind the cast, even when the player is sprinting.
    private var section = 0

    private var nextStop: Intermission? {
        guard let cue, section < cue.intermissions.count else { return nil }
        return cue.intermissions[section]
    }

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
        case "soul_edge.recoil": (age ?? -1) >= 3.87
        case "soul_edge.missing": (age ?? -1) >= 13.67
        case "dragon_breath.tablet": (age ?? -1) >= 2.71
        case "dragon_breath.spirit": (age ?? -1) >= 9.41
        case "dragon_breath.meridian": (age ?? -1) >= 14.17
        case "jade_report.question": (age ?? -1) >= 3.17
        case "jade_report.answer": (age ?? -1) >= 9.13
        case "ghost_disc.request": (age ?? -1) >= 2.91
        case "ghost_disc.refusal": (age ?? -1) >= 5.47
        case "ghost_disc.disc": (age ?? -1) >= 12.617
        case "ghost_disc.heir": (age ?? -1) >= 15.181
        case "vacant_court.owner": (age ?? -1) >= 4.13
        case "vacant_court.marks": (age ?? -1) >= 9.331
        case "wall_strike.strike": (age ?? -1) >= 3.291
        case "wall_strike.breach": (age ?? -1) >= 5.71
        case "wall_strike.fingers": (age ?? -1) >= 10.91
        case "yang_mirror.guard": (age ?? -1) >= 1.471
        case "yang_mirror.give": (age ?? -1) >= 5.971
        case "yang_mirror.mirror": (age ?? -1) >= 10.871
        case "yang_mirror.returning": (age ?? -1) >= 16.13
        case "hidden_sign.listen": (age ?? -1) >= 1.271
        case "hidden_sign.offer": (age ?? -1) >= 4.317
        case "hidden_sign.rebuke": (age ?? -1) >= 8.313
        case "hidden_sign.conceal": (age ?? -1) >= 3.713
        case "immortal_array.smile": (age ?? -1) >= 3.171
        case "immortal_array.below": (age ?? -1) >= 7.071
        case "immortal_array.seal": (age ?? -1) >= 10.317
        case "silent_news.tidings": (age ?? -1) >= 1.317
        case "silent_news.awake": (age ?? -1) >= 3.271
        case "silent_news.fear": (age ?? -1) >= 9.731
        case "closed_city.tale": (age ?? -1) >= 2.13
        case "closed_city.listener": (age ?? -1) >= 6.711
        case "closed_city.cry": (age ?? -1) >= 2.93
        case "closed_city.vault": (age ?? -1) >= 5.131
        case "broken_illusion.name": (age ?? -1) >= 1.37
        case "broken_illusion.stand": (age ?? -1) >= 4.13
        case "broken_illusion.cut": (age ?? -1) >= 8.57
        case "broken_illusion.look": (age ?? -1) >= 1.117
        case "broken_illusion.search": (age ?? -1) >= 5.711
        case "two_lamps.kneel": (age ?? -1) >= 1.317
        case "two_lamps.lamps": (age ?? -1) >= 5.471
        case "two_lamps.rise": (age ?? -1) >= 7.517
        case "two_lamps.answer": (age ?? -1) >= 12.671
        case "jade_boxes.open": (age ?? -1) >= 1.711
        case "jade_boxes.reply": (age ?? -1) >= 6.313
        case "jade_boxes.retort": (age ?? -1) >= 8.313
        case "jade_boxes.herbs": (age ?? -1) >= 12.013
        case "one_use.reward": (age ?? -1) >= 0.37
        case "one_use.think": (age ?? -1) >= 2.31
        case "one_use.exit": (age ?? -1) >= 7.117
        case "one_use.offer": (age ?? -1) >= 11.71
        case "twin_manuals.pass": (age ?? -1) >= 3.271
        case "twin_manuals.arts": (age ?? -1) >= 5.73
        case "twin_manuals.accept": (age ?? -1) >= 9.113
        case "twin_manuals.wave": (age ?? -1) >= 12.891
        case "four_patients.first": (age ?? -1) >= 1.375
        case "four_patients.last": (age ?? -1) >= 9.125
        case "four_patients.returning": (age ?? -1) >= 11.042
        case "four_patients.explain": (age ?? -1) >= 18.971
        case "crystal_crossing.orb": (age ?? -1) >= 0.271
        case "crystal_crossing.glass": (age ?? -1) >= 6.5
        case "crystal_crossing.pocket": (age ?? -1) >= 7.331
        case "crystal_crossing.again": (age ?? -1) >= 10.917
        case "crystal_crossing.quiet": (age ?? -1) >= 11.73
        case "crystal_crossing.shut": (age ?? -1) >= 15.97
        case "crystal_crossing.waiting": (age ?? -1) >= 18.817
        case "spring_witness.lean": (age ?? -1) >= 2.17
        case "spring_witness.look": (age ?? -1) >= 7.1
        case "spring_witness.quiet": (age ?? -1) >= 10.07
        case "spring_witness.reply": (age ?? -1) >= 13.53
        case "two_skies.awe": (age ?? -1) >= 1.97
        case "two_skies.above": (age ?? -1) >= 3.37
        case "two_skies.stars": (age ?? -1) >= 7.17
        case "two_skies.cross": (age ?? -1) >= 11.47
        case "moon_rescue.lids": (age ?? -1) >= 2.713
        case "moon_rescue.moon": (age ?? -1) >= 4.37
        case "moon_rescue.silver": (age ?? -1) >= 7.13
        case "moon_rescue.palm": (age ?? -1) >= 11.97
        case "moon_rescue.laugh": (age ?? -1) >= 14.17
        case "held_answer.ask": (age ?? -1) >= 1.17
        case "held_answer.lift": (age ?? -1) >= 4.83
        case "held_answer.reply": (age ?? -1) >= 7.73
        case "held_answer.news": (age ?? -1) >= 10.93
        case "held_answer.wait": (age ?? -1) >= 12.31
        case "held_answer.sigh": (age ?? -1) >= 15.87
        case "bait_plan.boast": (age ?? -1) >= 1.31
        case "bait_plan.pride": (age ?? -1) >= 3.73
        case "bait_plan.bait": (age ?? -1) >= 6.37
        case "bait_plan.rescue": (age ?? -1) >= 9.43
        case "bait_plan.remember": (age ?? -1) >= 14.17
        case "bait_plan.answer": (age ?? -1) >= 16.73
        case "bare_scroll.tablet": (age ?? -1) >= 1.17
        case "bare_scroll.surface": (age ?? -1) >= 4.13
        case "bare_scroll.first": (age ?? -1) >= 6.47
        case "bare_scroll.second": (age ?? -1) >= 10.317
        case "bare_scroll.light": (age ?? -1) >= 15.37
        case "soul_lamp.trial": (age ?? -1) >= 1.13
        case "soul_lamp.blade": (age ?? -1) >= 3.37
        case "soul_lamp.signal": (age ?? -1) >= 6.173
        case "soul_lamp.footsteps": (age ?? -1) >= 10.33
        case "soul_lamp.pair": (age ?? -1) >= 13.13
        case "soul_lamp.third": (age ?? -1) >= 16.73
        case "inverted_pool.floor": (age ?? -1) >= 1.117
        case "inverted_pool.waves": (age ?? -1) >= 3.137
        case "inverted_pool.fish": (age ?? -1) >= 5.713
        case "inverted_pool.back": (age ?? -1) >= 8.13
        case "inverted_pool.box": (age ?? -1) >= 10.31
        case "inverted_pool.voice": (age ?? -1) >= 12.413
        case "inverted_pool.again": (age ?? -1) >= 16.37
        case "parting_bank.vanish": (age ?? -1) >= 1.317
        case "parting_bank.quiet": (age ?? -1) >= 4.913
        case "parting_bank.earlier": (age ?? -1) >= 6.717
        case "parting_bank.follow": (age ?? -1) >= 9.731
        case "parting_bank.watch": (age ?? -1) >= 14.31
        case "river_pass.sword": (age ?? -1) >= 1.317
        case "river_pass.draw": (age ?? -1) >= 2.731
        case "river_pass.level": (age ?? -1) >= 5.171
        case "river_pass.hair": (age ?? -1) >= 7.13
        case "river_pass.pass": (age ?? -1) >= 10.71
        case "river_pass.river": (age ?? -1) >= 14.13
        case "river_pass.horizon": (age ?? -1) >= 17.11
        case "returning_flame.fist": (age ?? -1) >= 1.77
        case "returning_flame.borrow": (age ?? -1) >= 5.37
        case "returning_flame.answer": (age ?? -1) >= 7.137
        case "returning_flame.fall": (age ?? -1) >= 9.25
        case "returning_flame.crest": (age ?? -1) >= 11.131
        case "returning_flame.wall": (age ?? -1) >= 12.471
        case "returning_flame.sand": (age ?? -1) >= 14.17
        case "returning_flame.report": (age ?? -1) >= 16.137
        case "muted_jade.aside": (age ?? -1) >= 0.41
        case "muted_jade.step": (age ?? -1) >= 3.37
        case "muted_jade.seal": (age ?? -1) >= 8.73
        case "muted_jade.slip": (age ?? -1) >= 10.37
        case "muted_jade.ask": (age ?? -1) >= 11.13
        case "muted_jade.sole": (age ?? -1) >= 12.371
        case "muted_jade.call": (age ?? -1) >= 15.37
        case "muted_jade.return": (age ?? -1) >= 17.31
        case "zhenwu_array.order": (age ?? -1) >= 0.671
        case "zhenwu_array.rank": (age ?? -1) >= 1.31
        case "zhenwu_array.leave": (age ?? -1) >= 6.31
        case "zhenwu_array.blade": (age ?? -1) >= 8.73
        case "zhenwu_array.error": (age ?? -1) >= 10.21
        case "zhenwu_array.recognise": (age ?? -1) >= 12.31
        case "zhenwu_array.spent": (age ?? -1) >= 15.713
        case "zhenwu_array.elders": (age ?? -1) >= 18.417
        case "zhenwu_array.lotus": (age ?? -1) >= 20.73
        case "zhenwu_array.seed": (age ?? -1) >= 23.37
        case "zhenwu_array.first": (age ?? -1) >= 25.71
        case "zhenwu_array.others": (age ?? -1) >= 27.31
        case "zhenwu_array.roots": (age ?? -1) >= 29.31
        case "zhenwu_array.fade": (age ?? -1) >= 33.713
        case "needle_light.fold": (age ?? -1) >= 1.17
        case "needle_light.draw": (age ?? -1) >= 4.37
        case "needle_light.loop": (age ?? -1) >= 7.73
        case "needle_light.pause": (age ?? -1) >= 9.93
        case "needle_light.resume": (age ?? -1) >= 13.77
        case "needle_light.log": (age ?? -1) >= 16.83
        case "black_tide.tide": (age ?? -1) >= 0.87
        case "black_tide.home": (age ?? -1) >= 2.731
        case "black_tide.kin": (age ?? -1) >= 4.71
        case "black_tide.king": (age ?? -1) >= 8.41
        case "black_tide.alone": (age ?? -1) >= 11.87
        case "black_tide.why": (age ?? -1) >= 14.71
        case "black_tide.silent": (age ?? -1) >= 17.71
        case "roof_watch.earlier": (age ?? -1) >= 0.717
        case "roof_watch.eye": (age ?? -1) >= 3.171
        case "roof_watch.drink": (age ?? -1) >= 6.933
        case "roof_watch.sect": (age ?? -1) >= 9.831
        case "roof_watch.advance": (age ?? -1) >= 12.317
        case "roof_watch.sweep": (age ?? -1) >= 15.47
        case "roof_watch.returning": (age ?? -1) >= 17.971
        case "black_saber.scar": (age ?? -1) >= 0.713
        case "black_saber.look": (age ?? -1) >= 2.573
        case "black_saber.root": (age ?? -1) >= 4.43
        case "black_saber.edge": (age ?? -1) >= 6.213
        case "black_saber.rise": (age ?? -1) >= 9.113
        case "black_saber.invite": (age ?? -1) >= 12.213
        case "black_saber.response": (age ?? -1) >= 16.37
        case "scarred_gate.return": (age ?? -1) >= 0.713
        case "scarred_gate.pile": (age ?? -1) >= 2.91
        case "scarred_gate.scorch": (age ?? -1) >= 5.113
        case "scarred_gate.scar": (age ?? -1) >= 7.731
        case "scarred_gate.doubt": (age ?? -1) >= 9.917
        case "scarred_gate.sword": (age ?? -1) >= 12.731
        case "scarred_gate.gate": (age ?? -1) >= 15.171
        case "qingfeng_visit.welcome": (age ?? -1) >= 0.717
        case "qingfeng_visit.praise": (age ?? -1) >= 3.17
        case "qingfeng_visit.guests": (age ?? -1) >= 6.17
        case "qingfeng_visit.leave": (age ?? -1) >= 9.137
        case "qingfeng_visit.medicine": (age ?? -1) >= 12.917
        case "qingfeng_visit.gifts": (age ?? -1) >= 15.917
        case "unfamiliar_jade.look": (age ?? -1) >= 0.713
        case "unfamiliar_jade.slips": (age ?? -1) >= 3.171
        case "unfamiliar_jade.question": (age ?? -1) >= 5.713
        case "unfamiliar_jade.closer": (age ?? -1) >= 7.931
        case "unfamiliar_jade.breath": (age ?? -1) >= 9.417
        case "unfamiliar_jade.hand": (age ?? -1) >= 11.713
        case "unfamiliar_jade.second": (age ?? -1) >= 14.817
        case "night_dispatch.ponder": (age ?? -1) >= 0.717
        case "night_dispatch.street": (age ?? -1) >= 2.913
        case "night_dispatch.pass": (age ?? -1) >= 4.917
        case "night_dispatch.wind": (age ?? -1) >= 6.737
        case "night_dispatch.signal": (age ?? -1) >= 8.117
        case "night_dispatch.listen": (age ?? -1) >= 11.217
        case "night_dispatch.sky": (age ?? -1) >= 14.71
        case "street_supper.talk": (age ?? -1) >= 0.61
        case "street_supper.priority": (age ?? -1) >= 2.317
        case "street_supper.handful": (age ?? -1) >= 4.317
        case "street_supper.tower": (age ?? -1) >= 7.173
        case "street_supper.strip": (age ?? -1) >= 9.313
        case "street_supper.take": (age ?? -1) >= 11.137
        case "street_supper.answer": (age ?? -1) >= 15.317
        case "quiet_mirror.hear": (age ?? -1) >= 0.613
        case "quiet_mirror.relief": (age ?? -1) >= 3.417
        case "quiet_mirror.bank": (age ?? -1) >= 6.073
        case "quiet_mirror.lift": (age ?? -1) >= 8.43
        case "quiet_mirror.mirror": (age ?? -1) >= 10.317
        case "quiet_mirror.wait": (age ?? -1) >= 14.71
        case "golden_flame.learn": (age ?? -1) >= 0.713
        case "golden_flame.request": (age ?? -1) >= 4.31
        case "golden_flame.urgent": (age ?? -1) >= 7.117
        case "golden_flame.flame": (age ?? -1) >= 13.113
        case "golden_flame.gold": (age ?? -1) >= 15.273
        case "golden_flame.sight": (age ?? -1) >= 17.31
        case "golden_flame.marvel": (age ?? -1) >= 18.617
        case "golden_flame.years": (age ?? -1) >= 20.317
        case "black_smoke.steam": (age ?? -1) >= 0.617
        case "black_smoke.stare": (age ?? -1) >= 2.131
        case "black_smoke.smoke": (age ?? -1) >= 5.317
        case "black_smoke.catch": (age ?? -1) >= 7.31
        case "black_smoke.bend": (age ?? -1) >= 10.117
        case "black_smoke.jest": (age ?? -1) >= 12.317
        case "black_smoke.dregs": (age ?? -1) >= 14.71
        case "chorus.sound": (age ?? -1) >= 0.53
        case "chorus.turn": (age ?? -1) >= 1.731
        case "chorus.press": (age ?? -1) >= 3.317
        case "chorus.master": (age ?? -1) >= 5.917
        case "chorus.tower": (age ?? -1) >= 8.73
        case "chorus.who": (age ?? -1) >= 11.317
        case "chorus.figure": (age ?? -1) >= 14.131
        case "elder_warning.elder": (age ?? -1) >= 0.617
        case "elder_warning.look": (age ?? -1) >= 2.917
        case "elder_warning.ancestor": (age ?? -1) >= 5.31
        case "elder_warning.tail": (age ?? -1) >= 7.31
        case "elder_warning.soft": (age ?? -1) >= 9.713
        case "elder_warning.scare": (age ?? -1) >= 13.137
        case "closed_week.week": (age ?? -1) >= 0.713
        case "closed_week.narrow": (age ?? -1) >= 3.131
        case "closed_week.barrier": (age ?? -1) >= 6.417
        case "closed_week.close": (age ?? -1) >= 9.71
        case "closed_week.grip": (age ?? -1) >= 11.173
        case "closed_week.decision": (age ?? -1) >= 13.117
        case "stitched_turtle.ask": (age ?? -1) >= 1.13
        case "stitched_turtle.green": (age ?? -1) >= 3.713
        case "stitched_turtle.lower": (age ?? -1) >= 5.731
        case "stitched_turtle.reply": (age ?? -1) >= 6.913
        case "stitched_turtle.shell": (age ?? -1) >= 9.71
        case "stitched_turtle.agree": (age ?? -1) >= 12.137
        case "stitched_turtle.red": (age ?? -1) >= 14.713
        case "stitched_turtle.glance": (age ?? -1) >= 16.817
        case "unraised_hand.wait": (age ?? -1) >= 0.537
        case "unraised_hand.pace": (age ?? -1) >= 2.37
        case "unraised_hand.tray": (age ?? -1) >= 4.717
        case "unraised_hand.door": (age ?? -1) >= 6.17
        case "unraised_hand.again": (age ?? -1) >= 8.37
        case "unraised_hand.tide": (age ?? -1) >= 10.17
        case "rain_stag.high": (age ?? -1) >= 0.771
        case "rain_stag.land": (age ?? -1) >= 3.75
        case "rain_stag.four": (age ?? -1) >= 4.625
        case "rain_stag.hair": (age ?? -1) >= 6.917
        case "rain_stag.shells": (age ?? -1) >= 9.831
        case "rain_stag.junior": (age ?? -1) >= 15.113
        case "rain_stag.choose": (age ?? -1) >= 17.13
        case "rain_stag.turn": (age ?? -1) >= 18.73
        case "rain_stag.master": (age ?? -1) >= 20.731
        case "rain_stag.ready": (age ?? -1) >= 23.171
        case "rain_stag.bow": (age ?? -1) >= 25.73
        case "rain_stag.hoof": (age ?? -1) >= 26.5
        case "rain_stag.stop": (age ?? -1) >= 28.217
        case "sword_praise.pair": (age ?? -1) >= 1.73
        case "sword_praise.sway": (age ?? -1) >= 4.813
        case "sword_praise.explain": (age ?? -1) >= 7.117
        case "sword_praise.wait": (age ?? -1) >= 10.313
        case "sword_praise.ask": (age ?? -1) >= 13.731
        case "sword_praise.still": (age ?? -1) >= 17.917
        case "grey_omen.pause": (age ?? -1) >= 1.313
        case "grey_omen.face": (age ?? -1) >= 4.13
        case "grey_omen.omen": (age ?? -1) >= 5.717
        case "grey_omen.eyes": (age ?? -1) >= 8.031
        case "grey_omen.travellers": (age ?? -1) >= 11.937
        case "grey_omen.come": (age ?? -1) >= 13.73
        case "grey_omen.wang": (age ?? -1) >= 18.13
        case "grey_omen.bow": (age ?? -1) >= 19.917
        case "grey_omen.ask": (age ?? -1) >= 23.317
        case "grey_omen.shake": (age ?? -1) >= 25.973
        case "grey_omen.no": (age ?? -1) >= 28.137
        case "grey_omen.hand": (age ?? -1) >= 30.173
        case "grey_omen.rail": (age ?? -1) >= 31.63
        case "grey_omen.expel": (age ?? -1) >= 33.73
        case "yaochi_cell.look": (age ?? -1) >= 3.47
        case "yaochi_furnace.dust": (age ?? -1) >= 3.63
        case "sword_tomb.promise": (age ?? -1) >= 4.37
        case "sword_tomb.startle": (age ?? -1) >= 14.23
        case "soul_bloom.roots": (age ?? -1) >= 3.51
        case "soul_bloom.aside": (age ?? -1) >= 7.95
        case "soul_bloom.soul": (age ?? -1) >= 11.61
        case "soul_bloom.cocoon": (age ?? -1) >= 15.87
        case "soul_bloom.thread": (age ?? -1) >= 16.79
        case "hunt_briefing.chart": (age ?? -1) >= 5.641
        case "hunt_briefing.delegate": (age ?? -1) >= 1.37
        case "summit_post.flight": (age ?? -1) >= 3.441
        case "summit_post.entrance": (age ?? -1) >= 14.717
        case "summit_post.nothing": (age ?? -1) >= 17.671
        case "quiet_reply.reply": (age ?? -1) >= 1.937
        case "quiet_reply.palm": (age ?? -1) >= 5.671
        case "array_edge.hilt": (age ?? -1) >= 1.253
        case "array_edge.stubble": (age ?? -1) >= 3.871
        case "array_edge.pursuit": (age ?? -1) >= 12.437
        case "array_edge.siege": (age ?? -1) >= 15.561
        case "silent_peak.eyelash": (age ?? -1) >= 0.713
        case "silent_peak.pause": (age ?? -1) >= 3.581
        case "silent_peak.stillness": (age ?? -1) >= 10.531
        case "silent_peak.moon": (age ?? -1) >= 10.917
        case "intercept.news": (age ?? -1) >= 1.313
        case "intercept.smile": (age ?? -1) >= 9.841
        case "intercept.map": (age ?? -1) >= 11.991
        case "dragon_lake.chain": (age ?? -1) >= 2.5
        case "dragon_lake.seal": (age ?? -1) >= 8.5
        case "dragon_lake.remains": (age ?? -1) >= 10.25
        case "dragon_lake.order": (age ?? -1) >= 14.25
        case "dragon_lake.eddy": (age ?? -1) >= 18.5
        case "returned_gift.breath": (age ?? -1) >= 2.63
        case "returned_gift.consider": (age ?? -1) >= 6.771
        case "returned_gift.porcelain": (age ?? -1) >= 11.531
        case "returned_gift.farewell": (age ?? -1) >= 16.17
        case "star_chart.vault": (age ?? -1) >= 2.873
        case "star_chart.taishan": (age ?? -1) >= 6.487
        case "star_chart.palm": (age ?? -1) >= 15.43
        case "auction.cost": (age ?? -1) >= 2.371
        case "auction.decision": (age ?? -1) >= 11.271
        case "auction.bidder": (age ?? -1) >= 14.23
        case "spirit_sight.fist": (age ?? -1) >= 2.341
        case "spirit_sight.threads": (age ?? -1) >= 8.31
        case "spirit_sight.nose": (age ?? -1) >= 15.93
        case "reversed_rite.seal": (age ?? -1) >= 3.31
        case "reversed_rite.offer": (age ?? -1) >= 11.37
        case "reversed_rite.bow": (age ?? -1) >= 16.311
        case "ember_arm.ashes": (age ?? -1) >= 2.79
        case "ember_arm.scars": (age ?? -1) >= 8.89
        case "ember_arm.blow": (age ?? -1) >= 15.177
        case "osaka_height.cracks": (age ?? -1) >= 2.61
        case "osaka_height.outlook": (age ?? -1) >= 11.417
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

    enum Sound: Equatable, Sendable { case deskBell, talonStrike, summons, knuckles, landing, whiteStag, deckLeft, deckRight }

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

    /// Preserve the host interval while accumulating. Converting 1/24 to Float
    /// here shifts later shots off their authored tick during a 24 Hz replay.
    mutating func advance(distance: Float, seconds: Double) {
        guard let cue, distance.isFinite, seconds.isFinite, seconds > 0 else { return }
        if distance < cue.range.lowerBound - 7 || distance > cue.range.upperBound + 7 {
            elapsedSeconds = nil
            section = 0
            return
        }
        guard age != nil || cue.range.contains(distance) else { return }
        while let pause = nextStop, distance >= pause.resumeAt {
            section += 1
        }
        if let elapsedSeconds {
            let end = Double(nextStop?.seconds ?? cue.duration)
            let elapsed = elapsedSeconds + seconds
            self.elapsedSeconds = cue.cycles ? elapsed.truncatingRemainder(dividingBy: end) : min(end, elapsed)
        } else {
            // Restore to this stretch's opening pose. Do not synthesize
            // sounds or rewards for events that preceded the checkpoint.
            elapsedSeconds = section == 0 ? 0 : Double(cue.intermissions[section - 1].seconds)
        }
    }

    static func chartLight(at seconds: Float) -> Float {
        func rise(from start: Float, through end: Float) -> Float {
            let a = min(1, max(0, (seconds - start) / (end - start)))
            return a * a * (3 - 2 * a)
        }
        let envelope = rise(from: 2.81, through: 4.13) * (1 - rise(from: 10.17, through: 11.073))
        return envelope * (0.259 + 0.067 * sin(seconds * 4.37))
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
                elapsed = nextStop?.still ?? cue.duration
            case .convergence, .restoration, .assay: elapsed = cue.duration
            }
        } else {
            elapsed = age ?? -1
        }
        var phase = Phase(action: cue.action, originAndAge: SIMD4(cue.origin, elapsed))
        if route == .goldenFlame && elapsed > 15.13 {
            // The aureole and the light cast on the two faces share
            // the same centre, including during scrubbing and low motion.
            let rise = min(1, (elapsed - 15.13) / 0.48)
            let heat = rise * rise * (3 - 2 * rise)
            let pulse = 0.77 + 0.071 * sin(7.31 * elapsed) + 0.047 * sin(11.13 * elapsed)
            phase.impactLight = SIMD4(cue.origin + [0, 0.171 * heat, 0], pulse * heat)
        }
        if route == .starChart {
            // Hold the plate still for the low-motion view. Its light and
            // the mapped relief stay on the same clock when seeking.
            let power = Self.chartLight(at: elapsed)
            if power > 0 {
                phase.impactLight = SIMD4(cue.origin + [0, 0.271, 0], power)
            }
        }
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
