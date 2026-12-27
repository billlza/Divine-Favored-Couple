import Foundation
import GameKernel
import simd

/// A Blender reference pose is already baked into the mesh in game metres.
/// Each sample rotates around that pose's joint before translating it. Using
/// a pivot avoids an arc through the origin for distant moving objects.
struct JourneyMotion: Decodable, Sendable {
    struct Sample: Decodable, Sendable {
        let offset: SIMD3<Float>
        let rotation: simd_quatf

        init(from decoder: Decoder) throws {
            var row = try decoder.unkeyedContainer()
            let offset = try SIMD3<Float>(row.decode(Float.self), row.decode(Float.self), row.decode(Float.self))
            let q = try SIMD4<Float>(row.decode(Float.self), row.decode(Float.self),
                                     row.decode(Float.self), row.decode(Float.self))
            guard row.isAtEnd, simd_length(offset) <= 300, abs(simd_length(q) - 1) < 0.0001 else {
                throw DecodingError.dataCorruptedError(in: row, debugDescription: "Invalid joint transform")
            }
            self.offset = offset
            rotation = simd_quatf(vector: simd_normalize(q))
        }
    }

    struct Track: Decodable, Sendable {
        let name: String
        let pivot: SIMD3<Float>
        let samples: [Sample]
        let appearance: SIMD4<Float>?
        /// Only the lower robe may gather vertically relative to its
        /// standing length. Soles and upper body have their own joints.
        let hemScale: [Float]?

        /// Entrance and exit intervals in clip seconds. A zero-length ramp
        /// at a clip endpoint means the actor already occupies that frame.
        func coverage(at time: Float) -> Float {
            guard let limits = appearance else { return 1 }
            func ease(_ value: Float) -> Float {
                let t = min(1, max(0, value))
                return t*t*(3 - 2*t)
            }
            if limits.y > limits.x && time < limits.y {
                return ease((time - limits.x) / (limits.y - limits.x))
            }
            if limits.w > limits.z && time > limits.z {
                return ease((limits.w - time) / (limits.w - limits.z))
            }
            return 1
        }

        func matrix(at frame: Float) -> simd_float4x4 {
            let i = Int(frame)
            let a = samples[i], b = samples[min(i + 1, samples.count - 1)]
            let fraction = frame - Float(i)
            if let hemScale {
                let h = hemScale[i] + (hemScale[min(i+1, samples.count-1)] - hemScale[i]) * fraction
                var cloth = matrix_identity_float4x4
                cloth.columns.1.y = h
                cloth.columns.3.y = pivot.y * (1-h)
                return cloth
            }
            let rotation = simd_slerp(a.rotation, b.rotation, fraction)
            let delta = a.offset + (b.offset - a.offset) * fraction
            var matrix = simd_float4x4(rotation)
            matrix.columns.3 = SIMD4(delta + (pivot - rotation.act(pivot)), 1)
            return matrix
        }
    }

    let fps: Int
    let focus: SIMD3<Float>
    let radius: Float
    let still: Int
    let tracks: [Track]
    let heroine: ChapterTake?
    let soles: [ChapterFooting]?

    func validate(duration: Float, used: Set<Int>, route: CangyunWalkRoute? = nil) throws {
        guard fps == 24, simd_length(focus) < 1_000, (0.1...150).contains(radius),
              (1...64).contains(tracks.count), Set(tracks.map(\.name)).count == tracks.count,
              Set(tracks.indices) == used, let count = tracks.first?.samples.count,
              (2...481).contains(count), (0..<count).contains(still),
              abs(duration * Float(fps) - Float(count-1)) <= 0.5 else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        if route?.id == .yaochiGarden && soles == nil { throw CangyunRuntimeScene.LoadError.invalidAsset }
        if let soles { try ChapterFooting.validate(soles, tracks: tracks, route: route) }
        for track in tracks {
            guard (1...128).contains(track.name.utf8.count), simd_length(track.pivot) <= 1_000,
                  track.samples.count == count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            if let lengths = track.hemScale {
                guard lengths.count == count, abs(lengths[still]-1) < 0.0001,
                      lengths.allSatisfy({ (0.22...1.18).contains($0) }),
                      track.samples.allSatisfy({
                          simd_length($0.offset) < 0.00001 && simd_length($0.rotation.imag) < 0.00001
                      }) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            }
            if let a = track.appearance {
                guard a.x >= 0, a.x <= a.y, a.y < a.z, a.z <= a.w, a.w <= duration,
                      a.x < a.y || a.x == 0, a.z < a.w || a.w == duration else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
            }
            let reference = track.samples[still]
            guard simd_length(reference.offset) < 0.0001, abs(reference.rotation.real) > 0.99999 else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
        }
    }

    /// Validated on load, sampled once per presentation and shared by both passes.
    func sampleFrame(seconds: Float) -> Float {
        let last = Float(tracks[0].samples.count - 1)
        return min(last, max(0, seconds * Float(fps)))
    }

    func pose(seconds: Float) -> [simd_float4x4] {
        let t = sampleFrame(seconds: seconds)
        return tracks.map { $0.matrix(at: t) }
    }
}
