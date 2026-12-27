import SceneKit
import simd

/// Add a bow at the table or a glance towards the door to the shared
/// breathing clip. The washing hands stay fixed to the basin.
final class HutGesture {
    private enum Cue: Equatable, Sendable {
        case none, request, gratitude, warning, alerted

        var duration: TimeInterval {
            switch self {
            case .none, .alerted: 0
            case .request: 3.6
            case .gratitude: 1.9
            case .warning: 1.32
            }
        }

        func amount(at time: CGFloat) -> CGFloat {
            func dip(from start: CGFloat, to end: CGFloat) -> CGFloat {
                guard time > start && time < end else { return 0 }
                let phase = (time - start) / (end - start)
                return 0.5 - 0.5 * cos(2 * .pi * phase)
            }
            switch self {
            case .none: return 0
            case .alerted: return 1
            case .warning:
                let lift = min(1, max(0, (time - 0.08) / 0.64))
                return lift * lift * (3 - 2 * lift) - 0.09 * dip(from: 0.72, to: 1.32)
            case .request: return dip(from: 0.12, to: 1.78) + 0.78 * dip(from: 1.76, to: 3.58)
            case .gratitude: return 0.53 * dip(from: 0.12, to: 1.87)
            }
        }
    }

    private static let key = "hut-gesture"
    private struct Joint {
        let bone: SCNNode
        let bow, glance, sky, incline, turn: SCNTransformConstraint
    }

    private let joints: [Joint]
    private var current = Cue.none

    init(actor: SCNNode) throws {
        guard let bones = actor.childNodes(passingTest: { node, _ in node.geometry?.name == "Qingran_complexion" }).first?.skinner?.bones
        else { throw StageAssetError.missing("行礼骨架") }
        let turns: [(String, Float, Float, Float)] = [
            ("chest", 0.072, 0, 0), ("neck", 0.094, -0.072, -0.158), ("head", 0.176, -0.173, -0.365)
        ]
        joints = try turns.map { name, angle, lift, yaw in
            guard let joint = bones.first(where: { $0.name == name }), joint.constraints?.isEmpty != false
            else { throw StageAssetError.missing("行礼骨骼 " + name) }
            let bow = Self.rotation(pitch: angle, yaw: 0)
            let turn = Self.rotation(pitch: lift, yaw: yaw)
            let glance = Self.rotation(pitch: 0, yaw: -1.18 * yaw)
            let across = WindowSalute.heading.act([1, 0, 0])
            let sky = Self.rotation(pitch: 1.33 * lift, yaw: 0, axis: across)
            let incline = Self.rotation(pitch: -lift, yaw: 0, axis: across)
            joint.constraints = [bow, glance, sky, incline, turn]
            return Joint(bone: joint, bow: bow, glance: glance, sky: sky, incline: incline, turn: turn)
        }
    }

    private static func rotation(pitch: Float, yaw: Float,
                                 axis: SIMD3<Float> = [1, 0, 0]) -> SCNTransformConstraint {
        let horizontal = simd_quatf(angle: yaw, axis: [0, 1, 0])
        let vertical = simd_quatf(angle: pitch, axis: axis)
        let rotation = simd_float4x4(horizontal * vertical)
        let constraint = SCNTransformConstraint(inWorldSpace: true) { _, original in
            let matrix = simd_float4x4(original)
            var result = rotation * matrix
            result.columns.3 = matrix.columns.3
            return SCNMatrix4(result)
        }
        constraint.isIncremental = false
        constraint.influenceFactor = 0
        return constraint
    }

    func warning(at t: Float) {
        guard current == .warning, t >= RetreatPath.lift else { return }
        let first = 1 - RetreatPath.ease(t, RetreatPath.lift, 1.91)
        let glance = RetreatPath.ease(t, 10.45, 11.07) * (1 - RetreatPath.ease(t, 11.38, 11.86))
            + RetreatPath.ease(t, 16.03, 16.87) * (1 - RetreatPath.ease(t, 16.94, WindowSalute.kneel))
        let shake = WindowSalute.hesitation(t)
        let blink = WindowSalute.recoil(t + 0.095)
        let resolve = RetreatPath.ease(t, 18.15, 18.47) - RetreatPath.ease(t, 18.52, 18.97)
        let sky = RetreatPath.ease(t, WindowSalute.kneel, 20.93) - RetreatPath.ease(t, 21.13, 21.84)
        // The gaze leaves the sky before the shoulders fold and returns
        // after the wrists have cleared the boards. At the opposite wall
        // the same transverse axis points back towards the window.
        let bow = RetreatPath.ease(t, 21.16, 21.71) - RetreatPath.ease(t, 21.83, 22.60)
        let lift = RetreatPath.ease(t, 23.52, 24.18) - RetreatPath.ease(t, 24.30, 25.13)
        let sit = RetreatPath.ease(t, 31.47, 32.28) - RetreatPath.ease(t, 32.52, RetreatPath.rest)
        let checkBolt = RetreatPath.ease(t, 29.97, 30.88) - RetreatPath.ease(t, 31.26, 32.08)
        let effort = 0.30 * RetreatPath.weightOnTable(t) + 0.52 * RetreatPath.flinch(t)
        for joint in joints {
            // A cold renderer may have missed the whole initial turn.
            if joint.bone.hasActions { joint.bone.removeAction(forKey: Self.key) }
            joint.bow.influenceFactor = CGFloat(effort)
            joint.glance.influenceFactor = CGFloat(min(1, glance + 0.38 * max(0, shake) + 0.89 * checkBolt))
            joint.turn.influenceFactor = CGFloat(first + 0.46 * max(0, -shake))
            joint.sky.influenceFactor = CGFloat(sky + 0.32 * sit + 0.22 * resolve)
            joint.incline.influenceFactor = CGFloat(0.60 * bow + 0.47 * lift + 0.41 * blink)
        }
    }

    func stage(_ moment: RentalMoment, reducedMotion: Bool) {
        let cue: Cue = switch moment {
        case .meal where !reducedMotion: .request
        case .reply(.voice) where !reducedMotion: .gratitude
        case .warning: reducedMotion ? .alerted : .warning
        default: .none
        }
        guard cue != current else { return }
        current = cue
        let turning = cue == .warning || cue == .alerted
        for joint in joints {
            joint.bone.removeAction(forKey: Self.key)
            joint.bow.influenceFactor = 0
            joint.glance.influenceFactor = 0
            joint.sky.influenceFactor = 0
            joint.incline.influenceFactor = 0
            joint.turn.influenceFactor = 0
            let constraint = turning ? joint.turn : joint.bow
            constraint.influenceFactor = cue.amount(at: 0)
            guard cue.duration > 0 else { continue }
            let move = SCNAction.customAction(duration: cue.duration) { node, elapsed in
                // Bow and turn bookend the window glance.
                let active = turning ? node.constraints?.last : node.constraints?.first
                active?.influenceFactor = cue.amount(at: elapsed)
            }
            joint.bone.runAction(move, forKey: Self.key)
        }
    }
}
