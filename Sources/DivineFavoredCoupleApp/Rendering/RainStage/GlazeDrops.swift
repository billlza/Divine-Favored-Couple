import SceneKit
import simd

/// Two small beads of hot oil follow the roasted skin. The tracks are sampled
/// in Blender from the same triangles as the static highlights beneath them.
final class GlazeDrops {
    private struct Track {
        let drop: SCNNode
        let knots: [SIMD3<Float>]
        let resting: SIMD3<Float>
        let duration: TimeInterval

        init(_ set: RainSet, index: Int, duration: TimeInterval) throws {
            let holder = try set.required("GlazeTrack" + String(index))
            let bead = try set.required("GlazeDrop" + String(index))
            let marks = try (0...16).map { try set.required("Amber\(index)_\($0)") }
            let authored = marks.map(\.simdWorldPosition)
            guard bead.parent === holder, marks.allSatisfy({ $0.parent === holder }),
                  simd_distance(bead.simdPosition, marks[11].simdPosition) < 0.00001,
                  zip(authored, authored.dropFirst()).allSatisfy({ upper, lower in
                      upper.y > lower.y && simd_distance(upper, lower) < 0.009
                  }) else {
                throw StageAssetError.missing("烤鸭油滴轨迹 " + String(index))
            }
            drop = bead
            knots = marks.map(\.simdPosition)
            resting = bead.simdPosition
            self.duration = duration
        }

        func motion() -> SCNAction {
            let slide = SCNAction.customAction(duration: duration) { [knots, duration] node, elapsed in
                let t = min(1, max(0, Float(elapsed / duration)))
                // The bead collects, accelerates down the flank and merges with the film.
                let f = (0.27 * t + 0.73 * t * t) * Float(knots.count - 1)
                let i = min(Int(f), knots.count - 2)
                node.simdPosition = knots[i] + (knots[i + 1] - knots[i]) * (f - Float(i))
                let size = min(1, t / 0.28, (1 - t) / 0.12)
                node.simdScale = SIMD3(repeating: max(0.005, size * size * (3 - 2 * size)))
            }
            return .repeatForever(slide)
        }
    }

    private let tracks: [Track]
    private var moving = false
    private static let key = "glaze-slide"

    init(_ set: RainSet) throws {
        tracks = try [2.81, 4.13].enumerated().map { try Track(set, index: $0.offset, duration: $0.element) }
    }

    func stage(visible: Bool, reducedMotion: Bool) {
        let active = visible && !reducedMotion
        guard active != moving else { return }
        moving = active
        for track in tracks {
            if active {
                track.drop.runAction(track.motion(), forKey: Self.key)
            } else {
                track.drop.removeAction(forKey: Self.key)
                track.drop.simdPosition = track.resting
                track.drop.simdScale = SIMD3(repeating: 1)
            }
        }
    }
}
