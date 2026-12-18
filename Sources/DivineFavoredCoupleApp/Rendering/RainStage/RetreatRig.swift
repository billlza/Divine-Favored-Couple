import SceneKit
import simd

/// Overlay the escape on the breathing clip. USD supplies transforms for all
/// joints, including stationary ones. A local constraint takes over only the
/// selected joints and releases them together when the shot ends.
final class RetreatRig {
    typealias Point = RetreatPath.Point
    typealias Pose = RetreatPath.Pose

    private final class Joint {
        let pivot: Point
        let rest: simd_quatf
        private let driver = SCNNode()
        private let constraint: SCNTransformConstraint

        init(_ bones: [SCNNode], _ name: String, parent: String) throws {
            guard let node = bones.first(where: { $0.name == name }), node.parent?.name == parent,
                  node.constraints?.isEmpty != false else { throw StageAssetError.missing("归屋骨骼 " + name) }
            pivot = node.simdPosition
            rest = node.simdOrientation
            driver.simdTransform = node.simdTransform
            constraint = SCNTransformConstraint(inWorldSpace: false) { [driver] _, _ in driver.transform }
            constraint.isIncremental = false
            constraint.influenceFactor = 0
            node.constraints = [constraint]
        }

        func set(_ rotation: simd_quatf, offset: Point = .zero) {
            var transform = simd_float4x4(rotation)
            transform.columns.3 = SIMD4(pivot + offset, 1)
            driver.simdTransform = transform
            constraint.influenceFactor = 1
        }

        func release() { constraint.influenceFactor = 0 }
    }

    /// Two rigid segments with a fixed bend direction. An unreachable
    /// handle is approached at arm's length without stretching the bones.
    private static func solve(upper: Point, lower: Point, target: Point, pole: Point) -> (simd_quatf, simd_quatf) {
        let a = simd_length(upper), b = simd_length(lower)
        let length = simd_clamp(simd_length(target), abs(a - b) + 0.003, a + b - 0.003)
        let axis = simd_normalize(target)
        let forward = simd_normalize(pole - simd_dot(pole, axis) * axis)
        let along = (a * a - b * b + length * length) / (2 * length)
        let joint = axis * along + forward * sqrt(max(0, a * a - along * along))
        return (simd_quatf(from: simd_normalize(upper), to: simd_normalize(joint)),
                simd_quatf(from: simd_normalize(lower), to: simd_normalize(axis * length - joint)))
    }

    private struct Side {
        let thigh, calf, foot, kneeFold, hem, shoulder, elbow: Joint
        let sign: Float
        let shadow: SCNNode

        init(_ bones: [SCNNode], set: RainSet, left: Bool) throws {
            let side = left ? "L" : "R"
            sign = left ? 1 : -1
            thigh = try Joint(bones, "thigh_" + side, parent: "root")
            calf = try Joint(bones, "calf_" + side, parent: "thigh_" + side)
            foot = try Joint(bones, "foot_" + side, parent: "calf_" + side)
            kneeFold = try Joint(bones, left ? "skirt_0" : "skirt_1", parent: "root")
            hem = try Joint(bones, left ? "skirt_2" : "skirt_3", parent: "root")
            shoulder = try Joint(bones, "Reach_" + side, parent: "root")
            elbow = try Joint(bones, "Brace_" + side, parent: "Reach_" + side)
            shadow = try set.required("Footfall_" + side)
            guard abs(simd_length(calf.pivot) - 0.441) < 0.002, abs(simd_length(foot.pivot) - 0.416) < 0.002
            else { throw StageAssetError.missing("归屋步幅 " + side) }
        }

        func reset() {
            for joint in [thigh, calf, foot, kneeFold, hem, shoulder, elbow] { joint.release() }
            shadow.isHidden = true
        }

        // Solve the knee in the actor's frame. The thigh and shin lengths come
        // from the exported rest matrices. Counter-rotate the planted ankle.
        func plant(_ target: Pose, in stride: RetreatPath.Stride, root: Point, t: Float) {
            let hip = root + thigh.pivot
            let upper = thigh.rest.act(calf.pivot)
            let lower = (thigh.rest * calf.rest).act(foot.pivot)
            let ankle = stride.body.local(target.position)
            let (swingThigh, swingShin) = RetreatRig.solve(upper: upper, lower: lower,
                                                          target: ankle - hip, pole: Point(0.17 * sign, 0, 1))
            let top = swingThigh * thigh.rest
            let shin = swingShin * thigh.rest * calf.rest
            thigh.set(top)
            calf.set(top.inverse * shin)
            foot.set(shin.inverse * stride.body.rotation.inverse * target.rotation * thigh.rest * calf.rest * foot.rest)

            let kneeShift = swingThigh.act(upper) - upper
            let heelShift = ankle - (hip + upper + lower)
            let wind = RetreatPath.ease(t, RetreatPath.rise, 3.14) * (1 - RetreatPath.ease(t, 4.57, 5.27))
            let swing = sin(.pi * (stride.phase - 0.38)) * sign
            let sail = wind * Point(0.035 * sign, 0.048 + 0.028 * swing, -0.11 + 0.041 * swing)
            // When crouched the folds gather around the shins. Carrying
            // the entire knee's rise to the front pleat would invert it.
            let gathering = RetreatPath.ease(t, RetreatPath.rise, 2.88)
            let lift = (1 - gathering) * Point(0, 0.071, 0.038)
                + RetreatPath.weightOnTable(t) * Point(0, 0.066, -0.018)
            let crease = kneeShift * Point(0.88, 0.60 + 0.28 * gathering, 0.79)
            kneeFold.set(kneeFold.rest, offset: crease + 0.24 * sail)
            hem.set(hem.rest, offset: heelShift * 0.89 + 0.11 * kneeShift + sail + lift)

            let floor: Float = target.position.x < 2.08 ? 0.0215 : 0.001
            shadow.simdPosition = Point(target.position.x, -target.position.z - 0.041, floor)
            shadow.opacity = CGFloat(0.59 * (1 - RetreatPath.ease(target.position.y - floor, 0.1, 0.24)))
            shadow.isHidden = false
        }

        /// The left palm catches the outer grip and then the inner rail. Bend
        /// the elbow towards the floor while pulling, preserving both lengths.
        func guide(_ hand: Point, from joint: Point, upper: inout simd_quatf, bend: inout simd_quatf, weight: Float) {
            let forearm = sign > 0 ? Point(-0.110, 0.068, 0.234) : Point(0.064, 0.061, 0.265)
            let (top, lower) = RetreatRig.solve(upper: elbow.pivot, lower: forearm,
                                                target: hand - joint, pole: Point(0.54, -1, 0))
            upper = simd_slerp(upper, top, weight)
            bend = simd_slerp(bend, top.inverse * lower, weight)
        }

        /// Carry the platter in the forearm frame until the release.
        func reach(t: Float, phase: Float, root: Point, handle: Point? = nil, table: Point? = nil, apply: Bool = true) -> Pose {
            let tuck = RetreatPath.ease(t, RetreatPath.lift, 1.89)
            let stand = RetreatPath.ease(t, 2.39, 2.83)
            let sprint = RetreatPath.ease(t, 2.81, 3.18) * (1 - RetreatPath.ease(t, 4.58, 5.14))
            let cast = sign < 0 ? RetreatPath.ease(t, 2.51, RetreatPath.release)
                * (1 - RetreatPath.ease(t, RetreatPath.release, 3.25)) : 0
            let push = RetreatPath.ease(t, 3.50, 3.88) * (1 - RetreatPath.ease(t, 4.03, 4.24))
            let pull = RetreatPath.ease(t, 5.03, 5.21) * (1 - RetreatPath.ease(t, 5.92, 6.19))
            let swing = sprint * cos(.pi * phase) * sign
            let drop = 1.16 * tuck + 0.68 * stand + 0.83 * swing - 1.34 * cast
            let spread = sign * (0.33 * tuck - 0.17 * stand + 2.08 * cast)
            let lift = sin(.pi * RetreatPath.ease(t, RetreatPath.lift, 1.94))
            let alarm = RetreatPath.flinch(t)
            let run = RetreatPath.ease(t, 8.49, 8.97) * (1 - RetreatPath.ease(t, 10.3, RetreatPath.window))
            let cover = RetreatPath.ease(t, 10.32, 10.96)
            let guardFace = alarm * (sign > 0 ? 1 : 0.42)
            let sweep = run * cos(.pi * phase) * sign
            let raised = 0.43 * lift + 0.24 * run + 0.37 * cover + 0.69 * guardFace
            var upper = RetreatPath.yaw(spread - sign * (0.22 * cover + 0.21 * guardFace))
                * RetreatPath.pitch(drop - raised + 0.51 * sweep)
            var bend = RetreatPath.pitch(-1.65 * tuck + 0.37 * stand + 0.72 * cast - 0.46 * cover - 0.22 * alarm)
            let joint = root + shoulder.pivot
            if let handle, push + pull > 0 {
                guide(handle, from: joint, upper: &upper, bend: &bend, weight: push + pull)
            }
            let weight = RetreatPath.ease(t, 6.21, RetreatPath.grip) * (1 - RetreatPath.ease(t, RetreatPath.recoil, 8.79))
            if let table, weight > 0 {
                guide(table, from: joint, upper: &upper, bend: &bend, weight: weight)
            }
            if apply {
                shoulder.set(upper)
                elbow.set(bend)
            }
            let centre = joint + upper.act(elbow.pivot)
            let rotation = upper * bend
            return Pose(position: centre - rotation.act(joint + elbow.pivot), rotation: rotation)
        }
    }

    private let root: Point
    private let left, right: Side
    private let releaseHand: Pose

    init(in set: RainSet, actor: SCNNode) throws {
        guard let face = actor.childNodes(passingTest: { node, _ in node.geometry?.name == "Qingran_complexion" }).first,
              let bones = face.skinner?.bones, let base = bones.first(where: { $0.name == "root" }) else {
            throw StageAssetError.missing("归屋骨架")
        }
        root = base.simdConvertPosition(.zero, to: actor)
        left = try Side(bones, set: set, left: true)
        right = try Side(bones, set: set, left: false)
        releaseHand = right.reach(t: RetreatPath.release, phase: 0, root: root, apply: false)
    }

    func reset() {
        left.reset()
        right.reset()
    }

    func pose(at t: Float, stride: RetreatPath.Stride, handle: Point, grips: (left: Point, right: Point)) -> Pose {
        if t >= RetreatPath.fold {
            reset()
            return releaseHand
        }
        if t >= RetreatPath.rise {
            left.plant(stride.left, in: stride, root: root, t: t)
            right.plant(stride.right, in: stride, root: root, t: t)
        }
        _ = left.reach(t: t, phase: stride.phase, root: root, handle: handle, table: grips.left)
        let palm = right.reach(t: t, phase: stride.phase, root: root, table: grips.right)
        return t <= RetreatPath.release ? palm : releaseHand
    }
}
