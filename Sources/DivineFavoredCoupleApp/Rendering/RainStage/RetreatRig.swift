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

    /// The rinse grip travels with the arm. Only open it as the wrist
    /// approaches the boards. Keep all five nails on the distal joints.
    private struct Hand {
        let wrist, knuckles, thumb: Joint
        let inward, hinge: Point

        init(_ bones: [SCNNode], side: String) throws {
            wrist = try Joint(bones, "Wrist_" + side, parent: "Brace_" + side)
            knuckles = try Joint(bones, "Knuckles_" + side, parent: "Wrist_" + side)
            thumb = try Joint(bones, "Thumb_" + side, parent: "Wrist_" + side)
            // The same bind-plane normals as the basin pose in gestures.py.
            let normal = side == "L" ? Point(-0.57, -0.81, -0.23) : Point(0.55, -0.82, -0.16)
            let fingers = simd_normalize(knuckles.pivot)
            hinge = simd_normalize(simd_cross(fingers, -normal))
            inward = simd_cross(fingers, hinge)
        }

        func open(forearm: simd_quatf, down: Point, amount: Float) {
            let flat = simd_quatf(from: inward, to: forearm.inverse.act(down))
            let turn = simd_slerp(simd_quatf(real: 1, imag: .zero), flat, amount)
            wrist.set(turn * wrist.rest)
            knuckles.set(simd_quatf(angle: 0.58 * amount, axis: hinge) * knuckles.rest)
            thumb.set(simd_quatf(angle: 0.67 * amount, axis: hinge) * thumb.rest)
        }

        func release() {
            wrist.release()
            knuckles.release()
            thumb.release()
        }
    }

    private struct Side {
        let thigh, calf, foot, kneeFold, hem, shoulder, elbow: Joint
        let sign: Float
        let hand: Hand
        let shadow, handShadow: SCNNode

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
            hand = try Hand(bones, side: side)
            shadow = try set.required("Footfall_" + side)
            handShadow = shadow.clone()
            handShadow.name = "PalmContact_" + side
            handShadow.simdScale *= Point(0.58, 0.58, 1)
            handShadow.simdOrientation = RetreatPath.roll(WindowSalute.direction)
            shadow.parent?.addChildNode(handShadow)
            guard abs(simd_length(calf.pivot) - 0.441) < 0.002, abs(simd_length(foot.pivot) - 0.416) < 0.002
            else { throw StageAssetError.missing("归屋步幅 " + side) }
        }

        func reset() {
            for joint in [thigh, calf, foot, kneeFold, hem, shoulder, elbow] { joint.release() }
            shadow.isHidden = true
            handShadow.isHidden = true
            hand.release()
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

        // Palm centres relative to Brace in the two asymmetric rinse poses.
        var forearm: Point {
            sign > 0 ? Point(-0.110, 0.068, 0.234) : Point(0.064, 0.061, 0.265)
        }

        /// The left palm catches the outer grip and then the inner rail. Bend
        /// the elbow towards the floor while pulling, preserving both lengths.
        func guide(_ hand: Point, from joint: Point, upper: inout simd_quatf, bend: inout simd_quatf, weight: Float) {
            let (top, lower) = RetreatRig.solve(upper: elbow.pivot, lower: forearm,
                                                target: hand - joint, pole: Point(0.54, -1, 0))
            upper = simd_slerp(upper, top, weight)
            bend = simd_slerp(bend, top.inverse * lower, weight)
        }

        func kneel(_ pose: WindowSalute, root: Point) {
            let lock = pose.body.rotation.inverse * WindowSalute.heading
            let patch = WindowSalute.anchor + WindowSalute.heading.act(Point(0.103 * sign, 0, 0.17))
            shadow.simdPosition = [patch.x, -patch.z, 0.0215]
            shadow.opacity = 0.52
            shadow.isHidden = false

            let target = pose.wrist(sign) - (root + shoulder.pivot)
            let pole = lock.act(Point(0.92 * sign, -0.22 + 2.48 * pose.hands, -0.24))
            let shaft = hand.wrist.pivot
            let (upper, lower) = RetreatRig.solve(upper: elbow.pivot, lower: shaft, target: target, pole: pole)
            // Pronation about the forearm preserves the solved reach. Roll
            // each palm towards the floor as weight transfers to the hands.
            let axis = simd_normalize(lower.act(shaft))
            let normal = lower.act(hand.inward)
            let down = lock.act(Point(0, -1, 0))
            let angle = atan2(simd_dot(axis, simd_cross(normal, down)),
                              simd_dot(normal, down) - simd_dot(normal, axis) * simd_dot(down, axis))
            let twist = simd_quatf(angle: angle * pose.hands, axis: axis)
            shoulder.set(upper)
            let forearm = twist * lower
            elbow.set(upper.inverse * forearm)
            hand.open(forearm: forearm, down: down, amount: pose.hands)

            let wrist = root + shoulder.pivot + upper.act(elbow.pivot) + forearm.act(shaft)
            let centre = pose.body.point(wrist + forearm.act(hand.knuckles.pivot) * 0.72)
            handShadow.simdPosition = [centre.x, -centre.z, 0.0216]
            handShadow.isHidden = centre.y > 0.19
            handShadow.opacity = CGFloat(0.62 * (1 - RetreatPath.ease(centre.y, 0.033, 0.19)))
        }

        /// Carry the platter in the forearm frame until the release.
        func reach(t: Float, phase: Float, root: Point, handle: Point? = nil, table: Point? = nil, apply: Bool = true) -> Pose {
            if apply {
                handShadow.isHidden = true
                hand.release()
            }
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
    private let lap, planted: Joint
    private let hair: [Joint]
    private let releaseHand: Pose

    init(in set: RainSet, actor: SCNNode) throws {
        guard let face = actor.childNodes(passingTest: { node, _ in node.geometry?.name == "Qingran_complexion" }).first,
              let bones = face.skinner?.bones, let base = bones.first(where: { $0.name == "root" }) else {
            throw StageAssetError.missing("归屋骨架")
        }
        root = base.simdConvertPosition(.zero, to: actor)
        left = try Side(bones, set: set, left: true)
        right = try Side(bones, set: set, left: false)
        lap = try Joint(bones, "Kneel_lap", parent: "root")
        planted = try Joint(bones, "Kneel_hem", parent: "root")
        hair = try [("hair_0", "head"), ("hair_1", "hair_0"), ("hair_2", "hair_1")].map {
            try Joint(bones, $0.0, parent: $0.1)
        }
        releaseHand = right.reach(t: RetreatPath.release, phase: 0, root: root, apply: false)
    }

    func reset() {
        left.reset()
        right.reset()
        lap.release()
        planted.release()
        for joint in hair { joint.release() }
    }

    private func drape(_ pose: WindowSalute) {
        // Lock the hem to the boards while the top courses move with
        // the torso. The middle courses gather over the knees.
        let lock = pose.body.rotation.inverse * WindowSalute.heading
        let pivot = root + planted.pivot
        planted.set(lock * planted.rest, offset: pose.fixed(pivot) - pivot)
        let thigh = root + lap.pivot
        let grip: Float = 0.81
        let turn = simd_slerp(simd_quatf(real: 1, imag: .zero), lock, grip)
        lap.set(turn * lap.rest, offset: grip * (pose.fixed(thigh) - thigh))
    }

    func pose(at t: Float, stride: RetreatPath.Stride, handle: Point,
              grips: (left: Point, right: Point), salute: WindowSalute?) -> Pose {
        if t >= RetreatPath.fold {
            reset()
            return releaseHand
        }
        for (index, joint) in hair.enumerated() {
            if t < WindowSalute.watch {
                joint.release()
            } else {
                joint.set(joint.rest * WindowSalute.hair(at: t, segment: index))
            }
        }
        if let salute {
            drape(salute)
            left.kneel(salute, root: root)
            right.kneel(salute, root: root)
            return releaseHand
        }
        planted.release()
        lap.release()
        if t >= RetreatPath.rise {
            left.plant(stride.left, in: stride, root: root, t: t)
            right.plant(stride.right, in: stride, root: root, t: t)
        }
        _ = left.reach(t: t, phase: stride.phase, root: root, handle: handle, table: grips.left)
        let palm = right.reach(t: t, phase: stride.phase, root: root, table: grips.right)
        return t <= RetreatPath.release ? palm : releaseHand
    }
}
