import Foundation
import Metal
import simd

/// One or two measured locations per shoe mesh in the baked pose.
/// Moving shoes inherit the same transform already used for shadow depth.
struct ChapterFooting: Decodable, Sendable {
    let centre: SIMD3<Float>
    let forward: SIMD2<Float>
    let track: Int?

    static let limit = 24

    static func validate(_ records: [Self], tracks: [JourneyMotion.Track]) throws {
        guard (1...limit).contains(records.count) else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        for record in records {
            guard simd_length(record.centre) < 1000, (0.77...1.3).contains(simd_length(record.forward))
            else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            if let id = record.track {
                guard tracks.indices.contains(id), tracks[id].hemScale == nil, tracks[id].appearance == nil
                else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                for frame in tracks[id].samples {
                    let up = frame.rotation.act(SIMD3<Float>(0, 1, 0))
                    guard up.y > 0.999 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                }
            }
        }
    }

    struct Contact: Sendable {
        var sole: SIMD4<Float>
        var axis: SIMD4<Float>
    }

    func contact(pose: [simd_float4x4]) -> Contact {
        let motion = track.map { pose[$0] } ?? matrix_identity_float4x4
        let p = motion * SIMD4(centre, 1)
        let vector = motion * SIMD4(forward.x, 0, forward.y, 0)
        let scale = simd_length(forward)
        let direction = simd_normalize(SIMD2(vector.x, vector.z))
        return Contact(sole: [p.x, p.y, p.z, 0.57], axis: [direction.x, direction.y, 1 / scale, 0])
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
