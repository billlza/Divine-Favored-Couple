import Foundation
import simd

/// World mark and joint-local animation from the Blender chapter armature.
/// A matching skeleton is mandatory. The playable mesh is never duplicated
/// in the scene buffers and no part of this pose is stored in the save file.
struct ChapterTake: Decodable, Sendable {
    let origin: SIMD3<Float>
    let facing: Float
    let rigSHA256: String
    let clip: CharacterRigAnimation.Clip
    var marks: [SIMD3<Float>]?
    var costume: SeatedCostume?

    enum Performance: String {
        case recovery = "gate_recovery"
        case reply = "quiet_reply"
        case grass = "array_edge"
        case peak = "silent_peak"
        case warning = "spirit_sight"
        case meditation = "crystal_crossing"
        case stitching = "needle_light"
        case refusal = "grey_omen"
        case praise = "sword_praise"
        case embroidery = "stitched_turtle"
        case apology = "held_answer"
        case question = "bait_plan"

        var seated: Bool { self == .meditation || self == .stitching }

        func accepts(origin: SIMD3<Float>, facing: Float, count: Int) -> Bool {
            switch self {
            case .question:
                count == 481 && simd_distance(origin, [4.217, 17.241, -12.417]) < 0.0002 && abs(facing) < 0.0002
            case .refusal:
                count == 913 && simd_distance(origin, [-4.831, 3.41, 2.511]) < 0.0002 && abs(facing - 0.241) < 0.0002
            case .praise:
                count == 481 && simd_distance(origin, [3.971, 5.243, 41.313]) < 0.0002 && abs(facing - .pi) < 0.0002
            case .embroidery:
                count == 481 && simd_distance(origin, [4.108, 1.917, -13.171]) < 0.0002 && abs(facing) < 0.0002
            case .apology:
                count == 481 && simd_distance(origin, [3.73, 9.855, -13.417]) < 0.0002 && abs(facing) < 0.0002
            case .stitching:
                count == 481 && simd_distance(origin, [4.417, 1.998, -13.417]) < 0.0002 && abs(facing) < 0.0002
            case .meditation:
                count == 481 && simd_distance(origin, [6.017, 18.998, -106.117]) < 0.0002
                    && abs(facing + Float.pi / 2) < 0.0002
            case .recovery:
                count == 163 && (-7 ... -4).contains(origin.x) && abs(origin.y - 2.731) < 0.003
                    && (-5 ... -3).contains(origin.z) && (2.1...2.5).contains(facing)
            case .grass:
                count == 481 && simd_distance(origin, [3.871, 18.67, -0.433]) < 0.0002 && abs(facing - .pi) < 0.0002
            case .warning:
                count == 481 && simd_distance(origin, [4.257, 19.21, -1.437]) < 0.0002 && abs(facing - .pi) < 0.0002
            case .peak:
                count == 481 && simd_distance(origin, [4.037, 23.671, -1.513]) < 0.0002 && abs(facing - .pi) < 0.0002
            case .reply:
                count == 241 && simd_distance(origin, [3.73, 6.37, -6.131]) < 0.0002 && abs(facing) < 0.0002
            }
        }
    }

    struct Sample {
        let clip: CharacterRigAnimation.Clip
        let frame: Float
        let influence: Float
    }

    func sample(at seconds: Float) -> Sample? {
        // Release the held pose to the breathing clip before her first step.
        let end = Float(clip.frames.count - 1)
        let time = max(0, seconds * clip.fps)
        // Only the gate hands control back to the travelling pose.
        if let performance = Performance(rawValue: clip.name), performance != .recovery {
            return Sample(clip: clip, frame: min(time, end), influence: 1)
        }
        guard time < end else { return nil }
        let t = min(1, (end - time) / 16)
        return Sample(clip: clip, frame: time, influence: t*t*(3 - 2*t))
    }

    /// Walk independently of the visitor. Root translation stays in
    /// metres local to the armature, including the rise and fall of the hips.
    func position(for sample: Sample?) -> SIMD3<Float> {
        guard let marks, let sample else { return origin }
        let i = Int(sample.frame)
        let next = min(i + 1, marks.count - 1)
        return marks[i] + (marks[next] - marks[i]) * (sample.frame - Float(i))
    }

    private func validatePath(_ performance: Performance) throws {
        typealias Failure = CangyunRuntimeScene.LoadError
        guard performance == .grass else {
            guard marks == nil else { throw Failure.invalidAsset }
            return
        }
        guard let marks, marks.count == clip.frames.count else { throw Failure.invalidAsset }
        // Eight full strides on the level shelf, then remain beyond the
        // formation during the siege. Both soles stay out of the footpath.
        let journey = 8 * LegacyLocomotion.walkStride
        for (i, mark) in marks.enumerated() {
            let delta = mark - origin
            guard abs(delta.x) < 0.0002, abs(delta.y) < 0.0002, delta.z.isFinite,
                  i > 131 || abs(delta.z) < 0.0002,
                  i < 292 || abs(delta.z - journey) < 0.0002
            else { throw Failure.invalidAsset }
            if i > 0 {
                let step = mark.z - marks[i-1].z
                guard (-0.00001...0.061).contains(step),
                      i < 142 || i > 282 || step > 0.048
                else { throw Failure.invalidAsset }
            }
        }
    }

    func validate(expecting performance: Performance) throws {
        guard let url = AppResources.bundle.url(forResource: "liqingran.rig", withExtension: "json")
        else { throw CangyunRuntimeScene.LoadError.invalidAsset }
        try validate(rigData: Data(contentsOf: url), expecting: performance)
    }

    func validate(rigData: Data, expecting performance: Performance) throws {
        typealias Failure = CangyunRuntimeScene.LoadError
        guard CharacterNativePackage.File.hash(rigData) == rigSHA256,
              clip.name == performance.rawValue, clip.fps == 24,
              performance.seated == (costume != nil),
              performance.accepts(origin: origin, facing: facing, count: clip.frames.count)
        else { throw Failure.invalidAsset }
        let rig = try JSONDecoder().decode(CharacterRigAnimation.self, from: rigData)
        try rig.validate()
        try validatePath(performance)
        let grip: GripPivots?
        switch performance {
        case .warning: grip = try GripPivots(rig: rig)
        case .stitching: grip = try GripPivots(rig: rig, action: .sewing(clip.frames[0]))
        default: grip = nil
        }
        var lowest = Float.infinity
        for (i, frame) in clip.frames.enumerated() {
            guard frame.count == rig.bones.count else { throw Failure.invalidAsset }
            for (index, local) in frame.enumerated() {
                guard local.isValid else { throw Failure.invalidAsset }
                let rest = rig.bones[index].rest
                let origin = try grip?.origin(index: index, rest: rest, pose: local, frame: i,
                                              last: clip.frames.count - 1) ?? rest.position
                if index != 0, simd_distance(local.position, origin) > 0.0002 {
                    throw Failure.invalidAsset
                }
                if i > 0 {
                    let previous = clip.frames[i - 1][index]
                    guard simd_distance(local.position, previous.position) < 0.12,
                          abs(simd_dot(previous.quaternion.vector, local.quaternion.vector)) > 0.92
                    else { throw Failure.invalidAsset }
                }
            }
            let root = frame[0].position
            if performance.seated {
                // The seat is fixed throughout. Do not require the standing
                // root at the end of this take or project her shoes downward.
                guard simd_distance(root, [0, 0.301, 0]) < 0.0002 else { throw Failure.invalidAsset }
                continue
            }
            guard abs(root.x) < 0.08, (0.52...1.04).contains(root.y), abs(root.z) < 0.51
            else { throw Failure.invalidAsset }
            let distance = simd_distance(root, rig.bones[0].rest.position)
            if performance == .grass && (distance > 0.063 || ((i <= 131 || i >= 292) && distance >= 0.0002)) {
                throw Failure.invalidAsset
            }
            if performance == .praise {
                // Travel is entirely in the hips. Bound the rate in metres per second.
                guard distance < 0.063, (71..<437).contains(i) || distance < 0.0002,
                      i == 0 || simd_distance(root, clip.frames[i - 1][0].position) * clip.fps < 0.1
                else { throw Failure.invalidAsset }
            }
            if [.reply, .peak, .warning, .question, .apology, .embroidery, .refusal].contains(performance) && distance >= 0.0002 {
                throw Failure.invalidAsset
            }
            lowest = min(lowest, root.y)
        }
        if performance == .praise {
            let poses = clip.frames
            guard poses[114][0].position.x > 0.055, poses[177][0].position.x < -0.047,
                  poses[249][0].position.x > 0.04, poses[321][0].position.x < -0.034,
                  poses[321][0].position.z < -0.029 else { throw Failure.invalidAsset }
        }
        if performance == .stitching {
            // A motionless arm would leave the needle floating between pulls.
            guard let upper = rig.bones.firstIndex(where: { $0.name == "upperarm_R" }),
                  abs(simd_dot(clip.frames[0][upper].quaternion.vector,
                               clip.frames[133][upper].quaternion.vector)) < 0.999
            else { throw Failure.invalidAsset }
            return
        }
        if performance == .meditation {
            // Require a real change between inspiration and expiration.
            guard let spine = rig.bones.firstIndex(where: { $0.name == "spine" }),
                  abs(simd_dot(clip.frames[30][spine].quaternion.vector,
                               clip.frames[90][spine].quaternion.vector)) < 0.99998
            else { throw Failure.invalidAsset }
            // Four complete breaths must join without a jump at the seam.
            for i in 120..<clip.frames.count {
                for (bone, start) in zip(clip.frames[i], clip.frames[i % 120]) {
                    guard simd_distance(bone.position, start.position) < 0.0002,
                          abs(simd_dot(bone.quaternion.vector, start.quaternion.vector)) > 0.999999
                    else { throw Failure.invalidAsset }
                }
            }
            return
        }
        guard performance != .recovery || lowest < 0.55, let last = clip.frames.last?.first,
              simd_distance(last.position, rig.bones[0].rest.position) < 0.0002 else {
            throw Failure.invalidAsset
        }
    }
}
