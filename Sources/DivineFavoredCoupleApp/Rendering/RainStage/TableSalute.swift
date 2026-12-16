import SceneKit
import simd

/// A small bow laid over the imported breathing motion. Both hands are already bound
/// to the chest for this pose. The hips stay planted on the stool.
final class TableSalute {
    private enum Cue: Equatable, Sendable {
        case none, request, gratitude

        func amount(at time: CGFloat) -> CGFloat {
            func dip(from start: CGFloat, to end: CGFloat) -> CGFloat {
                guard time > start && time < end else { return 0 }
                let phase = (time - start) / (end - start)
                return 0.5 - 0.5 * cos(2 * .pi * phase)
            }
            switch self {
            case .none: return 0
            case .request: return dip(from: 0.12, to: 1.78) + 0.78 * dip(from: 1.76, to: 3.58)
            case .gratitude: return 0.53 * dip(from: 0.12, to: 1.87)
            }
        }
    }

    private static let key = "supper-salute"
    private let joints: [SCNNode]
    private var current = Cue.none

    init(actor: SCNNode) throws {
        guard let bones = actor.childNodes(passingTest: { node, _ in node.geometry?.name == "Qingran_complexion" }).first?.skinner?.bones
        else { throw StageAssetError.missing("行礼骨架") }
        let turns: [(String, Float)] = [("chest", 0.072), ("neck", 0.094), ("head", 0.176)]
        joints = try turns.map { name, angle in
            guard let joint = bones.first(where: { $0.name == name }), joint.constraints?.isEmpty != false
            else { throw StageAssetError.missing("行礼骨骼 " + name) }
            let turn = simd_float4x4(simd_quatf(angle: angle, axis: [1, 0, 0]))
            let tilt = SCNTransformConstraint(inWorldSpace: true) { _, original in
                let matrix = simd_float4x4(original)
                var result = turn * matrix
                result.columns.3 = matrix.columns.3
                return SCNMatrix4(result)
            }
            tilt.isIncremental = false
            tilt.influenceFactor = 0
            joint.constraints = [tilt]
            return joint
        }
    }

    func stage(_ moment: RentalMoment, reducedMotion: Bool) {
        let cue: Cue = switch moment {
        case .meal where !reducedMotion: .request
        case .reply(.voice) where !reducedMotion: .gratitude
        default: .none
        }
        guard cue != current else { return }
        current = cue
        for joint in joints {
            joint.removeAction(forKey: Self.key)
            joint.constraints?.first?.influenceFactor = 0
            guard cue != .none else { continue }
            let move = SCNAction.customAction(duration: cue == .request ? 3.6 : 1.9) { node, elapsed in
                node.constraints?.first?.influenceFactor = cue.amount(at: elapsed)
            }
            joint.runAction(move, forKey: Self.key)
        }
    }
}
