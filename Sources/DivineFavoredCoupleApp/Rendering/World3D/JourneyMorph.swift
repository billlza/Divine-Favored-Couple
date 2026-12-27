import Foundation
import GameKernel
import Metal
import simd

/// A dense pair of shape keys over one contiguous, joint-local draw range.
/// Positions are deltas in the exported still. Normals are absolute so seams
/// that appear only when the cloth folds survive indexing.
struct JourneyMorph {
    enum Purpose: Equatable {
        case collapse, speech, counsel, protest

        static func expression(for route: CangyunWalkRoute.ID?) -> Self? {
            switch route {
            case .bloodKiln: .speech
            case .sectSendoff, .sectStandoff, .rosyCliff, .swordTomb: .counsel
            case .yaochiCell: .protest
            default: nil
            }
        }

        var joint: String {
            switch self {
            case .collapse: "Tang | stride"
            case .speech: "Broadcast | expression"
            case .counsel: "Su | expression"
            case .protest: "Danyun | expression"
            }
        }

        var minimumExcursion: Float { self == .collapse ? 0.01 : 0.003 }
        var maximumExcursion: Float { self == .collapse ? 0.5 : 0.021 }
    }
    let purpose: Purpose

    struct Binding: Decodable {
        let track: Int
        let firstVertex: Int
        let vertexCount: Int
        let targets: Data
        let weights: [SIMD2<Float>]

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
            try validateSpan(parts, indices)
            try targets.withUnsafeBytes { raw in
                var largest = SIMD2<Float>.zero
                try vertices.withUnsafeBytes { rest in
                    for i in 0..<vertexCount {
                        let point = raw.loadUnaligned(fromByteOffset: i * Point.byteCount, as: Point.self)
                        let normal = try WalkVertexLayout.painted.normal(at: firstVertex + i, in: rest)
                        let a = try point.first.distance(normal, maximum: purpose.maximumExcursion)
                        let b = try point.second.distance(normal, maximum: purpose.maximumExcursion)
                        largest = simd_max(largest, SIMD2(a, b))
                    }
                }
                guard min(largest.x, largest.y) > purpose.minimumExcursion else { throw Failure.invalidAsset }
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

    let buffer: MTLBuffer
    private let stride: Int
    private let soles: SIMD3<Float>
    private let range: SIMD2<Float>
    private let weights: [SIMD2<Float>]

    init(_ binding: Binding, for purpose: Purpose, motion: JourneyMotion, parts: [CangyunRuntimeScene.Part],
         vertices: Data, indices: Data, device: MTLDevice) throws {
        self.purpose = purpose
        try binding.validate(for: purpose, motion: motion, parts: parts, vertices: vertices, indices: indices)
        let allocation = binding.targets.withUnsafeBytes { raw -> MTLBuffer? in
            guard let address = raw.baseAddress else { return nil }
            return device.makeBuffer(bytes: address, length: raw.count, options: .storageModeShared)
        }
        guard let allocation else { throw Failure.allocationFailed }
        buffer = allocation
        stride = binding.track
        soles = motion.tracks[stride].pivot
        range = SIMD2(Float(binding.firstVertex), Float(binding.vertexCount))
        weights = binding.weights
    }

    /// The stride pivot is at the soles on a level floor. As the body
    /// rolls, widen the diffuse contact shadow along that same moving axis.
    func contact(in pose: [simd_float4x4]) -> (foot: SIMD4<Float>, back: SIMD4<Float>)? {
        guard purpose == .collapse else { return nil }
        let transform = pose[stride]
        let foot = transform * SIMD4(soles + SIMD3(0, 0.12, 0), 1)
        let back = transform * SIMD4(soles + SIMD3(0, 1.58, 0), 1)
        let span = max(0, min(1, (0.57 - (back.y - soles.y)) / 0.30))
        return (SIMD4(foot.x, soles.y, foot.z, 0.58), SIMD4(back.x, soles.y, back.z, span))
    }

    func uniform(at frame: Float) -> SIMD4<Float> {
        let i = Int(frame)
        let a = weights[i], b = weights[min(i + 1, weights.count - 1)]
        let w = a + (b - a) * (frame - Float(i))
        return SIMD4(range.x, range.y, w.x, w.y)
    }
}
