import Foundation
import GameKernel
import Metal
import simd

/// A dense pair of shape keys over one contiguous, joint-local draw range.
/// Positions are deltas in the exported still. Normals are absolute so seams
/// that appear only when the cloth folds survive indexing.
struct JourneyMorph {
    enum Purpose: Equatable {
        case collapse, prostration, offering, ascent, procession, speech, counsel, protest, astonishment
        case inquiry, memory, summons, diagnosis, departure, rising, pursuit, retreat, question, disbelief
        case testimony, demand, inheritance, clench
        case urgentRise, wonder, rebuke, confidence, tidings, tavernNews, askMore, failureReport
        case care, rounds, quietWalk, withdrawal, seeking, doorPull, stitching
        case swallow(Int)
        case defiance
        case dreaming
        case reportNews, officerReport, recruitment
        case relief, challengeKunlun, sweptHem
        case rebuff, gratitude, boarding
        case warmReply, shouyi, pacing, approachSlip, restrain, slipstream
        case elderInquiry
        case quietQuery
        case summonReinforcements
        case confirmation, report, thanks, insight, decision, objection

        static func grip(for route: CangyunWalkRoute.ID?) -> Self? {
            switch route {
            case .wallStrike: .clench
            case .unfamiliarJade, .closedWeek: .restrain
            case .crystalCrossing: .doorPull
            default: nil
            }
        }

        static func garment(for route: CangyunWalkRoute.ID?) -> Self? {
            switch route {
            case .dragonLake: .pursuit
            case .arenaFinal: .collapse
            case .danRuins: .prostration
            case .reversedRite: .offering
            case .yaochiGarden: .ascent
            case .soulLamp, .mutedJade: .seeking
            case .partingBank: .withdrawal
            case .needleLight: .stitching
            case .crystalCrossing: .quietWalk
            case .unraisedHand: .pacing
            case .unfamiliarJade: .approachSlip
            case .greyOmen: .boarding
            case .rainStag: .sweptHem
            case .nightDispatch: .slipstream
            case .fourPatients: .rounds
            case .rovingHealers: .departure
            case .phoenixLitter: .rising
            case .twoLamps: .urgentRise
            case .yaochiElixir: .procession
            default: nil
            }
        }

        static func expression(for route: CangyunWalkRoute.ID?) -> Self? {
            switch route {
            case .zhenwuArray: .summonReinforcements
            case .mutedJade: .quietQuery
            case .invertedPool: .elderInquiry
            case .blackSaber: .recruitment
            case .qingfengVisit: .decision
            case .unfamiliarJade: .shouyi
            case .nightDispatch: .shouyi
            case .streetSupper: .shouyi
            case .quietMirror: .relief
            case .goldenFlame: .protest
            case .blackSmoke: .shouyi
            case .elderWarning: .rebuke
            case .closedWeek: .decision
            case .stitchedTurtle: .decision
            case .unraisedHand: .shouyi
            case .rainStag: .challengeKunlun
            case .greyOmen: .rebuff
            case .roofWatch: .recruitment
            case .blackTide, .baitPlan: .decision
            case .heldAnswer: .counsel
            case .moonRescue: .dreaming
            case .twoSkies: .summons
            case .springWitness: .defiance
            case .fourPatients: .care
            case .crystalCrossing, .twinManuals: .decision
            case .jadeBoxes: .rebuke
            case .closedCity: .tavernNews
            case .silentNews: .tidings
            case .immortalArray: .confidence
            case .wallStrike: .wonder
            case .ghostDisc: .demand
            case .bloodKiln: .speech
            case .sectSendoff, .sectStandoff, .rosyCliff, .swordTomb, .jiangeAssembly, .pepperMemory:
                .counsel
            case .yaochiCell, .strangeIngredient: .protest
            case .hiddenErrand: .inquiry
            case .hiddenSign, .quietReply: .question
            case .silentPeak: .disbelief
            case .intercept: .confirmation
            case .brokenIllusion, .yangMirror, .returnedGift: .thanks
            case .starChart: .insight
            case .auction: .decision
            case .lostDisciple: .memory
            case .twoLamps, .jadeReport, .phoenixLitter: .summons
            case .rovingHealers: .diagnosis
            case .council: .astonishment
            default: nil
            }
        }

        static func companionExpression(for route: CangyunWalkRoute.ID?) -> Self? {
            switch route {
            case .blackSaber: .decision
            case .qingfengVisit: .warmReply
            case .nightDispatch: .decision
            case .streetSupper: .decision
            case .goldenFlame: .decision
            case .blackSmoke: .decision
            case .rainStag: .shouyi
            case .greyOmen: .gratitude
            case .roofWatch: .tavernNews
            case .blackTide: .officerReport
            case .heldAnswer: .reportNews
            case .twinManuals: .wonder
            case .jadeBoxes: .counsel
            case .twoLamps: .failureReport
            case .closedCity: .askMore
            case .springWitness, .silentNews: .summons
            case .hiddenSign: .rebuke
            case .ghostDisc: .inheritance
            case .jadeReport: .testimony
            case .intercept: .report
            case .auction: .objection
            default: nil
            }
        }

        static func companionGarment(for route: CangyunWalkRoute.ID?) -> Self? {
            route == .dragonLake ? .retreat : nil
        }

        var appearance: SIMD4<Float>? {
            switch self {
            case .pursuit, .retreat: [12.61, 13.31, 20, 20]
            case .disbelief: [8.25, 8.667, 20, 20]
            default: nil
            }
        }

        var joint: String {
            switch self {
            case .pursuit: "Xu An | current"
            case .retreat: "Elder | current"
            case .warmReply: "Qingfeng guest | expression"
            case .shouyi: "Wang Shouyi | expression"
            case .rebuff: "Ren Xiaozhao | expression"
            case .gratitude: "Wang Debiao | expression"
            case .boarding: "Wang Debiao | stride"
            case .sweptHem: "Li Buyi | stride"
            case .challengeKunlun: "Li Buyi | expression"
            case .slipstream: "Wang Shouyi | wind"
            case .pacing, .approachSlip: "Wang Shouyi | stride"
            case .restrain: "Chen | sleeve +1 | wrist"
            case .relief: "Baiyu | expression"
            case .recruitment: "Ren Wuchang | expression"
            case .officerReport: "Zhao Ying | expression"
            case .clench: "Zhao Ying | sleeve +1 | wrist"
            case .doorPull: "Chen | arm +1 | wrist"
            case .collapse: "Tang | stride"
            case .prostration: "Zhou | silk"
            case .offering: "Daliang | silk"
            case .swallow(let index): "Bed \(index + 1) | expression"
            case .seeking: "Ziping | stride"
            case .withdrawal: "Pilgrim | stride"
            case .stitching: "Mending | tension"
            case .quietWalk: "Chen | stride"
            case .rounds: "Dan Bai | stride"
            case .departure: "Messenger | stride"
            case .urgentRise, .rising: "Yuyao | stride"
            case .ascent: "Zhang | stride"
            case .procession: "Danyun | stride"
            case .speech: "Broadcast | expression"
            case .counsel: "Su | expression"
            case .protest: "Danyun | expression"
            case .astonishment: "Zhang | expression"
            case .inquiry: "Dan pupil | expression"
            case .question: "Mei | expression"
            case .disbelief: "Luo | expression"
            case .confirmation: "Daliang | expression"
            case .testimony: "Yuning | expression"
            case .demand: "Visitor | expression"
            case .inheritance: "Tokugawa | expression"
            case .wonder: "Lin | expression"
            case .rebuke: "Liu | expression"
            case .confidence: "Yuning | expression"
            case .tidings: "Herald | expression"
            case .tavernNews: "Guest | expression"
            case .askMore: "Sleeper | expression"
            case .failureReport: "Envoy | expression"
            case .care: "Dan Bai | expression"
            case .defiance: "Zhang | expression"
            case .dreaming: "Yue | expression"
            case .reportNews: "Yue | expression"
            case .elderInquiry: "Keeper | expression"
            case .quietQuery: "Ziping | expression"
            case .summonReinforcements: "Qingzhu | expression"
            case .report: "Courier | expression"
            case .objection: "Bidder | expression"
            case .thanks, .decision: "Chen | expression"
            case .insight: "Wang | expression"
            case .memory: "Taoist | expression"
            case .summons: "Yuyao | expression"
            case .diagnosis: "Healer | expression"
            }
        }

        var excursion: ClosedRange<Float> {
            switch self {
            case .pursuit, .retreat: 0.181...0.491
            case .clench, .restrain: 0.011...0.034
            case .stitching: 0.09...0.19
            case .sweptHem: 0.06...0.49
            case .slipstream: 0.137...0.481
            case .doorPull: 0.04...0.08
            case .collapse: 0.01...0.5
            case .prostration, .offering: 0.45...0.61
            case .ascent, .procession, .departure, .rounds, .seeking, .withdrawal, .quietWalk, .pacing, .approachSlip, .boarding: 0.06...0.231
            case .urgentRise, .rising: 0.043...0.79
            case .warmReply, .shouyi, .challengeKunlun, .rebuff, .gratitude,
                 .relief,
                 .testimony, .summonReinforcements, .quietQuery, .elderInquiry, .reportNews, .officerReport, .recruitment, .dreaming, .defiance, .care, .swallow, .failureReport, .askMore, .tavernNews, .tidings, .confidence, .rebuke, .wonder, .inheritance, .demand,
                 .speech, .counsel, .protest, .astonishment, .inquiry, .memory, .summons, .diagnosis,
                 .question, .disbelief, .confirmation, .report, .thanks, .insight, .decision, .objection: 0.003...0.021
            }
        }
    }
    struct Binding: Decodable {
        let track: Int
        let firstVertex: Int
        let vertexCount: Int
        let targets: Data
        let weights: [SIMD2<Float>]

        /// The pleats open over the leading foot. Count the holds at
        /// full extension once, including a hold across two film ticks.
        func validateWalk(steps: Int, fps: Int) throws {
            guard steps >= 2, fps == 24, weights.first == .zero, weights.last == .zero else {
                throw Failure.invalidAsset
            }
            var prior = SIMD2<Float>.zero
            var holds = 0
            for pose in weights {
                let change = simd_abs(prior - pose)
                guard min(pose.x, pose.y) == 0, max(change.x, change.y) <= 0.351 else {
                    throw Failure.invalidAsset
                }
                if max(pose.x, pose.y) > 0.97 && max(prior.x, prior.y) <= 0.97 {
                    guard pose[holds % 2] > 0.97 else { throw Failure.invalidAsset }
                    holds += 1
                }
                prior = pose
            }
            guard holds == steps else { throw Failure.invalidAsset }
        }

        /// The delayed recovery must follow both swings. These frames
        /// are counted on the shared 24 Hz lake clock, before resampling.
        func validateFlight(fps: Int, trailing: Bool) throws {
            let (first, second, rebound, rest) = trailing ? (386, 413, 430, 441) : (378, 406, 424, 434)
            guard fps == 24, weights.count == 481,
                  weights[first].x >= 0.99, weights[second].y >= 0.99,
                  weights[rebound].x > 0.159, weights[rebound].x < 0.251 else {
                throw Failure.invalidAsset
            }
            var previous = SIMD2<Float>.zero
            var peaks = SIMD2<Float>.zero
            var at = SIMD2<Int>.zero
            for (tick, w) in weights.enumerated() {
                let jump = simd_abs(w - previous)
                guard min(w.x, w.y) == 0, max(jump.x, jump.y) <= 0.151,
                      (344..<rest).contains(tick) || w == .zero else { throw Failure.invalidAsset }
                if w.x > peaks.x { at.x = tick }
                if w.y > peaks.y { at.y = tick }
                peaks = simd_max(peaks, w)
                previous = w
            }
            guard at == SIMD2(first, second) else { throw Failure.invalidAsset }
        }

        /// The seated panels flatten once. Count the peaks in the moving
        /// folds separately before and after each pause at the curtain.
        func validateRise(fps: Int, urgent: Bool = false) throws {
            let walks = urgent ? [(186..<215, 2)] : [(208..<257, 4), (285..<354, 6)]
            guard fps == 24, weights.count == (urgent ? 361 : 409) else { throw Failure.invalidAsset }
            var seat: Float = 1
            var billow: Float = 0
            var peaks = Array(repeating: 0, count: walks.count)
            for (frame, pose) in weights.enumerated() {
                guard pose.x <= seat, seat - pose.x < 0.083, abs(pose.y - billow) < 0.33,
                      frame >= (urgent ? 159 : 166) || pose.x == 1,
                      frame < (urgent ? 185 : 207) || pose.x == 0
                else { throw Failure.invalidAsset }
                if let run = walks.firstIndex(where: { $0.0.contains(frame) }) {
                    if billow <= 0.97 && pose.y > 0.97 { peaks[run] += 1 }
                } else {
                    guard pose.y == 0 else { throw Failure.invalidAsset }
                }
                seat = pose.x
                billow = pose.y
            }
            guard peaks == walks.map({ $0.1 }) else { throw Failure.invalidAsset }
        }

        /// X is the tall kneel and Y the full weight on hands and knees.
        /// Count a bow only after the held low pose and require a recovery
        /// on the knees before rising or starting the next bow.
        func validateBows(fps: Int, offering: Bool = false) throws {
            let ending: SIMD2<Float> = offering ? [1, 0] : .zero
            guard fps == 24, weights.first == .zero, weights.last == ending else {
                throw Failure.invalidAsset
            }
            var upright = false, held = 0, count = 0
            var previous = SIMD2<Float>.zero
            for pose in weights {
                let step = simd_abs(pose - previous)
                guard max(step.x, step.y) <= 0.105 else { throw Failure.invalidAsset }
                previous = pose
                if pose.y >= 0.997 {
                    guard upright else { throw Failure.invalidAsset }
                    held += 1
                } else {
                    if held > 0 {
                        guard held * 5 >= fps else { throw Failure.invalidAsset }
                        count += 1
                        upright = false
                        held = 0
                    }
                    if pose.x > 0.97 { upright = true }
                }
            }
            guard count == (offering ? 1 : 3), upright else { throw Failure.invalidAsset }
        }

        /// The first shape is a curved hand, the second a closed fist.
        /// Skipping the intermediate shape makes the tips cut through the palm.
        func validateGrip(fps: Int) throws {
            guard fps == 24, weights.first == .zero, weights.last == .zero else {
                throw Failure.invalidAsset
            }
            var sequence = [Int]()
            var previous = SIMD2<Float>.zero
            for pose in weights {
                let delta = simd_abs(pose - previous)
                guard pose.x >= 0, pose.y >= 0, pose.x + pose.y <= 1.000001,
                      max(delta.x, delta.y) <= 0.19,
                      pose.y == 0 || pose.x + pose.y >= 0.99999 else {
                    throw Failure.invalidAsset
                }
                let step = pose.x >= 0.999 ? 1 : pose.y >= 0.999 ? 2 : 0
                if step != 0, sequence.last != step { sequence.append(step) }
                previous = pose
            }
            guard sequence == [1, 2, 1] else { throw Failure.invalidAsset }
        }

        /// Both fingers and door are attached for all of the sliding
        /// stroke. The palm has opened before the visitor leaves the room.
        func validatePull(fps: Int) throws {
            try validateGrip(fps: fps)
            guard weights.count == 481,
                  weights[...301].allSatisfy({ $0 == .zero }), weights[402...].allSatisfy({ $0 == .zero }),
                  weights[312] == [1, 0], weights[391] == [1, 0],
                  weights[323...382].allSatisfy({ $0 == [0, 1] }),
                  (312..<323).allSatisfy({ weights[$0].y < weights[$0 + 1].y }),
                  (382..<391).allSatisfy({ weights[$0].y > weights[$0 + 1].y })
            else { throw Failure.invalidAsset }
        }

        func validate(for purpose: Purpose, motion: JourneyMotion, parts: [CangyunRuntimeScene.Part],
                      vertices: Data, indices: Data) throws {
            let stride = WalkVertexLayout.painted.byteCount
            guard motion.tracks.indices.contains(track), (3...32_768).contains(vertexCount),
                  firstVertex >= 0, vertices.count.isMultiple(of: stride),
                  firstVertex <= vertices.count / stride - vertexCount,
                  targets.count == vertexCount * Point.byteCount else { throw Failure.invalidAsset }
            let joint = motion.tracks[track]
            guard joint.name == purpose.joint, joint.hemScale == nil, joint.appearance == purpose.appearance,
                  weights.count == joint.samples.count, weights.indices.contains(motion.still),
                  weights[motion.still] == .zero, weights.contains(where: { $0.x > 0.97 }),
                  weights.contains(where: { $0.y > 0.97 }),
                  weights.allSatisfy({ $0.x >= 0 && $0.y >= 0 && $0.x <= 1 && $0.y <= 1 && $0.x + $0.y <= 1.000001 })
            else { throw Failure.invalidAsset }
            switch purpose {
            case .pursuit, .retreat:
                try validateFlight(fps: motion.fps, trailing: purpose == .retreat)
            case .clench, .restrain: try validateGrip(fps: motion.fps)
            case .doorPull: try validatePull(fps: motion.fps)
            case .prostration: try validateBows(fps: motion.fps)
            case .offering: try validateBows(fps: motion.fps, offering: true)
            case .seeking: try validateWalk(steps: 12, fps: motion.fps)
            case .withdrawal: try validateWalk(steps: 14, fps: motion.fps)
            case .sweptHem:
                guard motion.fps == 24, weights.count == RainStag.last + 1 else { throw Failure.invalidAsset }
                for (tick, weight) in weights.enumerated() {
                    guard simd_distance(weight, RainStag.fold(at: tick)) < 0.00001 else { throw Failure.invalidAsset }
                }
            case .slipstream:
                guard motion.fps == 24, weights.count == 481,
                      weights[27] == SIMD2<Float>(1, 0), weights[240] == .zero,
                      weights[457] == SIMD2<Float>(0, 1),
                      zip(weights, weights.dropFirst()).allSatisfy({ a, b in
                          max(abs(a.x - b.x), abs(a.y - b.y)) <= 0.091
                      }) else { throw Failure.invalidAsset }
            case .stitching:
                guard motion.fps == 24, weights.count == 481 else { throw Failure.invalidAsset }
                for (tick, weight) in weights.enumerated() {
                    let stroke = NeedleStroke(at: Float(tick) / 24)
                    guard simd_distance(weight, [stroke.draw, stroke.slack]) < 0.00001 else {
                        throw Failure.invalidAsset
                    }
                }
            case .pacing: try validateWalk(steps: 15, fps: motion.fps)
            case .approachSlip, .boarding: try validateWalk(steps: 8, fps: motion.fps)
            case .quietWalk: try validateWalk(steps: 10, fps: motion.fps)
            case .departure: try validateWalk(steps: 12, fps: motion.fps)
            case .rising, .urgentRise: try validateRise(fps: motion.fps, urgent: purpose == .urgentRise)
            case .ascent: try validateWalk(steps: 18, fps: motion.fps)
            case .procession: try validateWalk(steps: 32, fps: motion.fps)
            default: break
            }
            try validateSpan(parts, indices)
            try targets.withUnsafeBytes { raw in
                var largest = SIMD2<Float>.zero
                try vertices.withUnsafeBytes { rest in
                    for i in 0..<vertexCount {
                        let point = raw.loadUnaligned(fromByteOffset: i * Point.byteCount, as: Point.self)
                        let normal = try WalkVertexLayout.painted.normal(at: firstVertex + i, in: rest)
                        let a = try point.first.distance(normal, maximum: purpose.excursion.upperBound)
                        let b = try point.second.distance(normal, maximum: purpose.excursion.upperBound)
                        largest = simd_max(largest, SIMD2(a, b))
                    }
                }
                guard min(largest.x, largest.y) > purpose.excursion.lowerBound else { throw Failure.invalidAsset }
            }
        }

        /// Metal's vertex_id is global across material batches. Sharing even
        /// one corner with a different joint would displace that joint too.
        private func validateSpan(_ parts: [CangyunRuntimeScene.Part], _ indices: Data) throws {
            let span = firstVertex..<(firstVertex + vertexCount)
            var touched = Array(repeating: false, count: vertexCount)
            try indices.withUnsafeBytes { data in
                for part in parts {
                    let included = part.track == track
                    guard part.start >= 0, part.count > 0, part.start <= data.count / 4 - part.count
                    else { throw Failure.invalidAsset }
                    for corner in part.start..<(part.start + part.count) {
                        let i = Int(data.loadUnaligned(fromByteOffset: 4 * corner, as: UInt32.self))
                        guard span.contains(i) == included else { throw Failure.invalidAsset }
                        if included { touched[i - firstVertex] = true }
                    }
                }
            }
            guard !touched.contains(false) else { throw Failure.invalidAsset }
        }
    }

    /// Responses sharing a projection slot have their own sampled shape
    /// curves. The same slot can be used only at disjoint times, including
    /// the interval interpolated between two consecutive film ticks.
    struct Responses: Decodable {
        let bindings: [Binding]

        init(from decoder: Decoder) throws {
            var list = try decoder.unkeyedContainer()
            var decoded = [Binding]()
            while !list.isAtEnd {
                guard decoded.count < 4 else { throw Failure.invalidAsset }
                decoded.append(try list.decode(Binding.self))
            }
            guard decoded.count == 4 else { throw Failure.invalidAsset }
            bindings = decoded
        }

        static func schedule(_ curves: [[SIMD2<Float>]], count: Int) throws -> [Int?] {
            guard (2...481).contains(count), curves.count == 4 else { throw Failure.invalidAsset }
            var owner = [Int?](repeating: nil, count: count)
            for (index, curve) in curves.enumerated() {
                guard curve.count == count else { throw Failure.invalidAsset }
                for i in curve.indices {
                    if curve[i] != .zero || (i + 1 < count && curve[i + 1] != .zero) {
                        guard owner[i] == nil else { throw Failure.invalidAsset }
                        owner[i] = index
                    }
                }
            }
            return owner
        }
    }

    private typealias Failure = CangyunRuntimeScene.LoadError

    private struct Target {
        let delta, normal: SIMD4<Float>

        func distance(_ rest: SIMD3<Float>, maximum: Float) throws -> Float {
            let length = simd_length(delta)
            guard delta.w == 0, normal.w == 0, length <= maximum,
                  abs(simd_length(normal) - 1) <= 0.001, simd_dot(normal, SIMD4(rest, 0)) > 0
            else { throw Failure.invalidAsset }
            return length
        }
    }

    /// Must agree with WalkMorphPoint in WalkLighting.metal.
    private struct Point {
        let first, second: Target
        static let byteCount = MemoryLayout<Self>.stride
    }

    /// Independent ranges share one immutable GPU allocation. Cloth
    /// comes first in the allocation, even when the facial vertices come
    /// first in the world mesh. Each range keeps its own animation curve.
    struct Channel {
        let purpose: Purpose
        let base: UInt32
        let joint: Int
        let pivot: SIMD3<Float>
        private let range: SIMD2<Float>
        private let weights: [SIMD2<Float>]

        init(_ binding: Binding, purpose: Purpose, motion: JourneyMotion, base: UInt32) {
            self.base = base
            self.purpose = purpose
            joint = binding.track
            pivot = motion.tracks[binding.track].pivot
            range = SIMD2(Float(binding.firstVertex), Float(binding.vertexCount))
            weights = binding.weights
        }

        func uniform(at frame: Float) -> SIMD4<Float> {
            let i = Int(frame)
            let a = weights[i], b = weights[min(i + 1, weights.count - 1)]
            let w = a + (b - a) * (frame - Float(i))
            return SIMD4(range.x, range.y, w.x, w.y)
        }
    }

    /// Three float4 ranges followed by uint4 point offsets, as in WalkFrame.
    struct Uniforms {
        var primary: SIMD4<Float> = .zero
        var secondary: SIMD4<Float> = .zero
        var tertiary: SIMD4<Float> = .zero
        var bases: SIMD4<UInt32> = .zero
    }

    let buffer: MTLBuffer
    let grip: Channel?
    let cloth: Channel?
    let expression: Channel?
    let companionCloth: Channel?
    let companionExpression: Channel?
    let responses: [Channel]
    private let responseByFrame: [Int?]

    init?(grip: Binding?, cloth: Binding?, expression: Binding?, companionCloth: Binding?,
          companionExpression: Binding?, responses: Responses?, route: CangyunWalkRoute.ID?,
          motion: JourneyMotion?, parts: [CangyunRuntimeScene.Part],
          vertices: Data, indices: Data, device: MTLDevice) throws {
        let fingers = Purpose.grip(for: route)
        let garment = Purpose.garment(for: route)
        let speaker = Purpose.expression(for: route)
        let companion = Purpose.companionGarment(for: route)
        let respondent = Purpose.companionExpression(for: route)
        // A second speaker may share the stage with a single garment.
        // A second garment uses its own joint and excludes both speakers.
        guard (responses != nil) == (route == .fourPatients),
              responses == nil || (garment != nil && speaker != nil && respondent == nil),
              (fingers != nil) == (grip != nil),
              fingers == nil || (companion == nil && respondent == nil && responses == nil),
              (garment != nil) == (cloth != nil), (speaker != nil) == (expression != nil),
              (companion != nil) == (companionCloth != nil),
              (respondent != nil) == (companionExpression != nil),
              companion == nil || (speaker == nil && garment != nil),
              respondent == nil || speaker != nil else {
            throw Failure.invalidAsset
        }
        guard grip != nil || cloth != nil || expression != nil else { return nil }
        guard let motion else { throw Failure.invalidAsset }

        var bytes = Data()
        func channel(_ source: Binding?, purpose: Purpose?) throws -> Channel? {
            guard let source, let purpose else { return nil }
            try source.validate(for: purpose, motion: motion, parts: parts, vertices: vertices, indices: indices)
            guard let start = UInt32(exactly: bytes.count / Point.byteCount) else { throw Failure.invalidAsset }
            bytes.append(source.targets)
            return Channel(source, purpose: purpose, motion: motion, base: start)
        }
        // Keep the first slot first in memory even when the reporting
        // actor follows the listener in the authored mesh.
        self.grip = try channel(grip, purpose: fingers)
        self.cloth = try channel(cloth, purpose: garment)
        self.companionExpression = try channel(companionExpression, purpose: respondent)
        self.expression = try channel(expression, purpose: speaker)
        self.companionCloth = try channel(companionCloth, purpose: companion)
        var extra: [Channel] = []
        if let responses {
            for (index, binding) in responses.bindings.enumerated() {
                guard let member = try channel(binding, purpose: .swallow(index)) else {
                    throw Failure.invalidAsset
                }
                extra.append(member)
            }
            responseByFrame = try Responses.schedule(responses.bindings.map(\.weights),
                                                     count: motion.tracks[0].samples.count)
        } else {
            responseByFrame = []
        }
        self.responses = extra
        let allocation = bytes.withUnsafeBytes { raw -> MTLBuffer? in
            guard let address = raw.baseAddress else { return nil }
            return device.makeBuffer(bytes: address, length: raw.count, options: .storageModeShared)
        }
        guard let allocation else { throw Failure.allocationFailed }
        buffer = allocation
    }

    func uniform(at frame: Float) -> Uniforms {
        let first = cloth ?? grip ?? companionExpression
        let second: Channel?
        let third: Channel?
        if cloth != nil, let companionExpression {
            second = companionExpression
            third = expression
        } else if cloth != nil, let grip {
            // Preserve the walk and dialogue slots while the independent
            // wrist closes. All three draws use the same fractional clock.
            second = expression
            third = grip
        } else {
            second = expression ?? companionCloth
            third = responseByFrame.isEmpty ? nil : responseByFrame[Int(frame)].map { responses[$0] }
        }
        return Uniforms(primary: first?.uniform(at: frame) ?? .zero,
                        secondary: second?.uniform(at: frame) ?? .zero,
                        tertiary: third?.uniform(at: frame) ?? .zero,
                        bases: SIMD4(first?.base ?? 0, second?.base ?? 0, third?.base ?? 0, 0))
    }

    func contact(in pose: [simd_float4x4]) -> (foot: SIMD4<Float>, back: SIMD4<Float>)? {
        guard let cloth, cloth.purpose == .collapse else { return nil }
        let transform = pose[cloth.joint]
        let foot = transform * SIMD4(cloth.pivot + SIMD3(0, 0.12, 0), 1)
        let back = transform * SIMD4(cloth.pivot + SIMD3(0, 1.58, 0), 1)
        let span = max(0, min(1, (0.57 - (back.y - cloth.pivot.y)) / 0.30))
        return (SIMD4(foot.x, cloth.pivot.y, foot.z, 0.58), SIMD4(back.x, cloth.pivot.y, back.z, span))
    }
}
