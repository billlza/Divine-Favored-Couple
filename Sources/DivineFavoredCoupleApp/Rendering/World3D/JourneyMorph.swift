import Foundation
import GameKernel
import Metal
import simd

/// A dense pair of shape keys over one contiguous, joint-local draw range.
/// Positions are deltas in the exported still. Normals are absolute so seams
/// that appear only when the cloth folds survive indexing.
struct JourneyMorph {
    enum Purpose: Equatable {
        case collapse, prostration, ascent, procession, speech, counsel, protest, astonishment
        case inquiry, memory, summons, diagnosis, departure, rising

        static func garment(for route: CangyunWalkRoute.ID?) -> Self? {
            switch route {
            case .arenaFinal: .collapse
            case .danRuins: .prostration
            case .yaochiGarden: .ascent
            case .rovingHealers: .departure
            case .phoenixLitter: .rising
            case .yaochiElixir: .procession
            default: nil
            }
        }

        static func expression(for route: CangyunWalkRoute.ID?) -> Self? {
            switch route {
            case .bloodKiln: .speech
            case .sectSendoff, .sectStandoff, .rosyCliff, .swordTomb, .jiangeAssembly, .pepperMemory:
                .counsel
            case .yaochiCell, .strangeIngredient: .protest
            case .hiddenErrand: .inquiry
            case .lostDisciple: .memory
            case .phoenixLitter: .summons
            case .rovingHealers: .diagnosis
            case .council: .astonishment
            default: nil
            }
        }

        var joint: String {
            switch self {
            case .collapse: "Tang | stride"
            case .prostration: "Zhou | silk"
            case .departure: "Messenger | stride"
            case .rising: "Yuyao | stride"
            case .ascent: "Zhang | stride"
            case .procession: "Danyun | stride"
            case .speech: "Broadcast | expression"
            case .counsel: "Su | expression"
            case .protest: "Danyun | expression"
            case .astonishment: "Zhang | expression"
            case .inquiry: "Dan pupil | expression"
            case .memory: "Taoist | expression"
            case .summons: "Yuyao | expression"
            case .diagnosis: "Healer | expression"
            }
        }

        var excursion: ClosedRange<Float> {
            switch self {
            case .collapse: 0.01...0.5
            case .prostration: 0.45...0.61
            case .ascent, .procession, .departure: 0.06...0.231
            case .rising: 0.043...0.79
            case .speech, .counsel, .protest, .astonishment, .inquiry, .memory, .summons, .diagnosis: 0.003...0.021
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

        /// The seated panels flatten once. The travelling panels lift
        /// on each support transfer and rest while Yuyao draws the curtain.
        func validateRise(fps: Int) throws {
            guard fps == 24, weights.count == 409 else { throw Failure.invalidAsset }
            var seat: Float = 1
            var billow: Float = 0
            var first = 0, second = 0
            for (frame, pose) in weights.enumerated() {
                guard pose.x <= seat, seat - pose.x < 0.083, abs(pose.y - billow) < 0.33,
                      frame >= 166 || pose.x == 1, frame < 207 || pose.x == 0
                else { throw Failure.invalidAsset }
                let lift = billow <= 0.97 && pose.y > 0.97
                switch frame {
                case 208..<257:
                    if lift { first += 1 }
                case 285..<354:
                    if lift { second += 1 }
                default:
                    guard pose.y == 0 else { throw Failure.invalidAsset }
                }
                seat = pose.x
                billow = pose.y
            }
            guard first == 4, second == 6 else { throw Failure.invalidAsset }
        }

        /// X is the tall kneel and Y the full weight on hands and knees.
        /// Count a bow only after the held low pose and require a recovery
        /// on the knees before rising or starting the next bow.
        func validateBows(fps: Int) throws {
            guard fps == 24, weights.first == .zero, weights.last == .zero else {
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
            guard count == 3, upright else { throw Failure.invalidAsset }
        }

        func validate(for purpose: Purpose, motion: JourneyMotion, parts: [CangyunRuntimeScene.Part],
                      vertices: Data, indices: Data) throws {
            let stride = WalkVertexLayout.painted.byteCount
            guard motion.tracks.indices.contains(track), (3...32_768).contains(vertexCount),
                  firstVertex >= 0, vertices.count.isMultiple(of: stride),
                  firstVertex <= vertices.count / stride - vertexCount,
                  targets.count == vertexCount * Point.byteCount else { throw Failure.invalidAsset }
            let joint = motion.tracks[track]
            guard joint.name == purpose.joint, joint.hemScale == nil, joint.appearance == nil,
                  weights.count == joint.samples.count, weights.indices.contains(motion.still),
                  weights[motion.still] == .zero, weights.contains(where: { $0.x > 0.97 }),
                  weights.contains(where: { $0.y > 0.97 }),
                  weights.allSatisfy({ $0.x >= 0 && $0.y >= 0 && $0.x <= 1 && $0.y <= 1 && $0.x + $0.y <= 1.000001 })
            else { throw Failure.invalidAsset }
            switch purpose {
            case .prostration: try validateBows(fps: motion.fps)
            case .departure: try validateWalk(steps: 12, fps: motion.fps)
            case .rising: try validateRise(fps: motion.fps)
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

    /// Two independent ranges share one immutable GPU allocation. Cloth
    /// comes first in the allocation, even when the facial vertices come
    /// first in the world mesh. Each range keeps its own animation curve.
    struct Channel {
        let purpose: Purpose
        let joint: Int
        let pivot: SIMD3<Float>
        private let range: SIMD2<Float>
        private let weights: [SIMD2<Float>]

        init(_ binding: Binding, purpose: Purpose, motion: JourneyMotion) {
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

    /// Must agree with the two float4 values in WalkFrame.
    struct Uniforms {
        var cloth: SIMD4<Float> = .zero
        var expression: SIMD4<Float> = .zero
    }

    let buffer: MTLBuffer
    let cloth: Channel?
    let expression: Channel?

    init?(cloth: Binding?, expression: Binding?, route: CangyunWalkRoute.ID?,
          motion: JourneyMotion?, parts: [CangyunRuntimeScene.Part],
          vertices: Data, indices: Data, device: MTLDevice) throws {
        let garment = Purpose.garment(for: route)
        let speaker = Purpose.expression(for: route)
        guard (garment != nil) == (cloth != nil), (speaker != nil) == (expression != nil) else {
            throw Failure.invalidAsset
        }
        guard cloth != nil || expression != nil else { return nil }
        guard let motion else { throw Failure.invalidAsset }

        var bytes = Data()
        func channel(_ source: Binding?, purpose: Purpose?) throws -> Channel? {
            guard let source, let purpose else { return nil }
            try source.validate(for: purpose, motion: motion, parts: parts, vertices: vertices, indices: indices)
            bytes.append(source.targets)
            return Channel(source, purpose: purpose, motion: motion)
        }
        self.cloth = try channel(cloth, purpose: garment)
        self.expression = try channel(expression, purpose: speaker)
        let allocation = bytes.withUnsafeBytes { raw -> MTLBuffer? in
            guard let address = raw.baseAddress else { return nil }
            return device.makeBuffer(bytes: address, length: raw.count, options: .storageModeShared)
        }
        guard let allocation else { throw Failure.allocationFailed }
        buffer = allocation
    }

    func uniform(at frame: Float) -> Uniforms {
        Uniforms(cloth: cloth?.uniform(at: frame) ?? .zero,
                 expression: expression?.uniform(at: frame) ?? .zero)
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
