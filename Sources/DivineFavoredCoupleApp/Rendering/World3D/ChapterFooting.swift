import Foundation
import GameKernel
import Metal
import simd

/// One or two measured locations per shoe mesh in the baked pose.
/// Moving shoes inherit the same transform already used for shadow depth.
struct ChapterFooting: Decodable, Sendable {
    let centre: SIMD3<Float>
    let forward: SIMD2<Float>
    let track: Int?

    static let limit = 24

    static func validate(_ records: [Self], tracks: [JourneyMotion.Track],
                         route: CangyunWalkRoute? = nil) throws {
        guard (1...limit).contains(records.count) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        if route?.id == .yaochiGarden {
            let required: Set<String> = ["Zhang | sole -1", "Zhang | sole +1", "Yuyao | sole -1", "Yuyao | sole +1"]
            let names = records.compactMap { record -> String? in
                guard let track = record.track, tracks.indices.contains(track) else { return nil }
                return tracks[track].name
            }
            guard records.count == required.count, Set(names) == required else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
        }
        for record in records {
            guard simd_length(record.centre) < 1000, (0.77...1.3).contains(simd_length(record.forward))
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            if let id = record.track {
                guard tracks.indices.contains(id), tracks[id].hemScale == nil, tracks[id].uniformScale == nil else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
                if let window = tracks[id].appearance {
                    guard route?.id == .emberArm, tracks[id].name == "Oni | station",
                          window == JourneyMotion.breakup else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                }
                if let route, route.id == .yaochiGarden {
                    try record.validateGrade(track: tracks[id], route: route)
                    continue
                }
                for frame in tracks[id].samples {
                    let up = frame.rotation.act(SIMD3<Float>(0, 1, 0))
                    guard up.y > 0.999 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                }
            }
        }
    }

    /// Match the actual heel-to-toe run of the Yaochi shoe. A vertical
    /// ankle is wrong on the approach, just as a tilted shoe is wrong
    /// on the level landing. The track pivot sits between the heels.
    func validateGrade(track: JourneyMotion.Track, route: CangyunWalkRoute) throws {
        let direction: Float = track.name.hasPrefix("Zhang |") ? -1 : 1
        let side: Float = track.name.hasSuffix("+1") ? 1 : -1
        let fit = SIMD3(0.107 * side * direction, 0.006, 0.037 * direction)
        guard simd_distance(forward, [0, direction]) < 0.0001,
              simd_distance(centre - track.pivot, fit) < 0.0001 else {
            throw CangyunRuntimeScene.LoadError.invalidAsset
        }
        for frame in track.samples {
            let ankle = track.pivot + frame.offset
            let point = ankle + frame.rotation.act(centre - track.pivot)
            guard let front = route.profileHeight(at: -ankle.z + 0.167),
                  let rear = route.profileHeight(at: -ankle.z - 0.091),
                  let ground = route.profileHeight(at: -point.z),
                  (-0.0001...0.078).contains(point.y - ground) else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
            let normal = simd_normalize(SIMD3<Float>(0, 1, (front - rear) / 0.258))
            guard simd_distance(frame.rotation.act([0, 1, 0]), normal) < 0.0001,
                  simd_distance(frame.rotation.act([1, 0, 0]), [1, 0, 0]) < 0.0001 else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
        }
    }

    struct Contact: Sendable {
        var sole: SIMD4<Float>
        var axis: SIMD4<Float>
    }

    func contact(pose: [simd_float4x4], coverage: Float = 1) -> Contact {
        let motion = track.map { pose[$0] } ?? matrix_identity_float4x4
        let p = motion * SIMD4(centre, 1)
        let vector = motion * SIMD4(forward.x, 0, forward.y, 0)
        let scale = simd_length(forward)
        let run = simd_length(SIMD2(vector.x, vector.z))
        let direction = SIMD2(vector.x, vector.z) / run
        return Contact(sole: [p.x, p.y, p.z, 0.57 * coverage], axis: [direction.x, direction.y, 1 / scale, vector.y / run])
    }

    /// Supply a valid binding even for an empty list. The fragment shader
    /// reads exactly the entries counted in the current walk frame.
    static func bind(_ contacts: [Contact], encoder: MTLRenderCommandEncoder) {
        if contacts.isEmpty {
            var empty = Contact(sole: .zero, axis: .zero)
            encoder.setFragmentBytes(&empty, length: MemoryLayout<Contact>.stride, index: 8)
        } else {
            encoder.setFragmentBytes(contacts, length: contacts.count * MemoryLayout<Contact>.stride, index: 8)
        }
    }
}
