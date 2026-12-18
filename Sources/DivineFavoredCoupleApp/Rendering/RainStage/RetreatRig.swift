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

        func set(_ rotation: simd_quatf, offset: Point = .zero, stretch: Point = Point(repeating: 1)) {
            var transform = simd_float4x4(rotation)
            transform.columns.0 *= stretch.x
            transform.columns.1 *= stretch.y
            transform.columns.2 *= stretch.z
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

        func open(forearm: simd_quatf, down: Point, amount: Float, alongBar: Point?) {
            let vertical = forearm.inverse.act(down)
            var flat = simd_quatf(from: inward, to: vertical)
            if let alongBar {
                let reach = flat.act(simd_normalize(knuckles.pivot))
                let point = forearm.inverse.act(alongBar)
                let turn = atan2(simd_dot(vertical, simd_cross(reach, point)), simd_dot(reach, point))
                flat = simd_quatf(angle: turn, axis: vertical) * flat
            }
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
        let drape, fan: Joint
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
            drape = try Joint(bones, "Drape_" + side, parent: "Brace_" + side)
            fan = try Joint(bones, "Fan_" + side, parent: "Kneel_hem")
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
            for joint in [thigh, calf, foot, kneeFold, hem, shoulder, elbow, drape, fan] { joint.release() }
            shadow.isHidden = true
            handShadow.isHidden = true
            hand.release()
        }

        // Solve the knee in the actor's frame. The thigh and shin lengths come
        // from the exported rest matrices. Counter-rotate the planted ankle.
        func plant(_ target: Pose, in stride: RetreatPath.Stride, root: Point, t: Float, journey: RefugePath? = nil) {
            let hip = root + thigh.pivot
            let upper = thigh.rest.act(calf.pivot)
            let lower = (thigh.rest * calf.rest).act(foot.pivot)
            let ankle = stride.body.local(target.position)
            let direction = stride.body.rotation.inverse * (journey?.heading ?? stride.body.rotation)
            let splay = 0.17 - 0.095 * (journey?.kneeling ?? 0)
            let (swingThigh, swingShin) = RetreatRig.solve(upper: upper, lower: lower,
                                                          target: ankle - hip, pole: direction.act(Point(splay * sign, 0, 1)))
            let top = swingThigh * thigh.rest
            let shin = swingShin * thigh.rest * calf.rest
            thigh.set(top)
            calf.set(top.inverse * shin)
            foot.set(shin.inverse * stride.body.rotation.inverse * target.rotation * thigh.rest * calf.rest * foot.rest)

            let floor: Float = target.position.x < 2.08 ? 0.0215 : 0.001
            shadow.simdPosition = Point(target.position.x, -target.position.z - 0.041, floor)
            shadow.opacity = CGFloat(0.59 * (1 - RetreatPath.ease(target.position.y - floor, 0.1, 0.24)))
            shadow.isHidden = false
            if journey != nil { return }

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

        func returnToDoor(_ pose: RefugePath, root: Point) {
            let ankle = sign > 0 ? pose.stride.left : pose.stride.right
            plant(ankle, in: pose.stride, root: root, t: pose.time, journey: pose)
            let lock = pose.body.rotation.inverse * pose.heading
            let hands = pose.prayer?.placement(sign) ?? 0
            let patch = pose.support + pose.heading.act(Point(0.103 * sign, 0, 0.17))
            let contact = Point(patch.x, -patch.z, 0.0215)
            shadow.simdPosition += pose.kneeling * (contact - shadow.simdPosition)

            let target = pose.wrist(sign) - (root + shoulder.pivot)
            let free = 1 - pose.kneeling
            var pole = lock.act(Point((0.92 - 0.46 * free) * sign, -0.22 + 2.48 * hands, -0.24 - 0.58 * free))
            if sign > 0 {
                let clear = RetreatPath.ease(pose.time, 29.06, 30.21) - RetreatPath.ease(pose.time, 31.84, 32.55)
                // Carry the elbow outside the wrist on withdrawal. Holding
                // the approach direction here would pass through the IK axis.
                let leave = RetreatPath.ease(pose.time, 31.24, 32.02)
                let away = Point(-0.32, -0.36, 0.96) + leave * Point(0.96, 1.28, -0.44)
                pole += clear * (pose.body.rotation.inverse.act(away) - pole)
                let rest = RetreatPath.ease(pose.time, 32.15, 32.84)
                pole += rest * (lock.act(Point(0.87, 0.23, -0.47)) - pole)
            }
            let shaft = hand.wrist.pivot
            let (upper, lower) = RetreatRig.solve(upper: elbow.pivot, lower: shaft, target: target, pole: pole)
            // Pronation about the forearm preserves the solved reach. Roll
            // each palm towards the floor as weight transfers to the hands.
            let axis = simd_normalize(lower.act(shaft))
            let normal = lower.act(hand.inward)
            let down = lock.act(Point(0, -1, 0))
            let angle = atan2(simd_dot(axis, simd_cross(normal, down)),
                              simd_dot(normal, down) - simd_dot(normal, axis) * simd_dot(down, axis))
            let twist = simd_quatf(angle: angle * hands, axis: axis)
            var forearm = twist * lower
            if sign > 0 {
                // As she turns against the door, the forearm nearly
                // opposes its bind direction. Swing through a relaxed,
                // inward-pointing arm to avoid a half turn about the wrist.
                let reach = RetreatPath.ease(pose.time, 28.95, 29.61) - RetreatPath.ease(pose.time, 32.11, 32.95)
                if reach > 0 {
                    let rest = Point(-0.8, -0.6, 0)
                    let fold = simd_quatf(from: simd_normalize(shaft), to: rest)
                    let lifted = simd_quatf(from: rest, to: axis) * fold
                    forearm = simd_slerp(forearm, lifted, reach)
                }
            }
            let weight = RetreatPath.ease(pose.time, 17.44, 18.97)
            if weight < 1 {
                let guardPose = reach(t: WindowSalute.watch, phase: 0, root: root, apply: false)
                shoulder.set(simd_slerp(guardPose.upper, upper, weight))
                elbow.set(simd_slerp(guardPose.bend, upper.inverse * forearm, weight))
            } else {
                shoulder.set(upper)
                elbow.set(upper.inverse * forearm)
            }
            // Drape is a child of the solved forearm. A world-down pull
            // must not turn sideways when the palm rolls onto the floor.
            let cloth = RefugeCloth(pose, side: sign)
            let offset = forearm.inverse.act(lock.act(cloth.sleeve))
            drape.set(drape.rest, offset: offset)
            fan.set(RetreatPath.yaw(cloth.turn) * fan.rest, offset: cloth.skirt)
            let brace = sign > 0 ? pose.palmSupport : 0
            hand.open(forearm: forearm, down: down, amount: hands + brace,
                      alongBar: brace > 0 ? pose.body.rotation.inverse.act(Point(1, 0, 0)) : nil)

            let wrist = root + shoulder.pivot + upper.act(elbow.pivot) + forearm.act(shaft)
            let centre = pose.body.point(wrist + forearm.act(hand.knuckles.pivot) * 0.72)
            handShadow.simdPosition = [centre.x, -centre.z, 0.0216]
            handShadow.isHidden = centre.y > 0.19
            handShadow.opacity = CGFloat(0.62 * (1 - RetreatPath.ease(centre.y, 0.033, 0.19)))
        }

        /// Carry the platter in the forearm frame until the release.
        func reach(t: Float, phase: Float, root: Point, handle: Point? = nil, table: Point? = nil,
                   apply: Bool = true) -> (palm: Pose, upper: simd_quatf, bend: simd_quatf) {
            if apply {
                drape.release()
                fan.release()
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
            return (Pose(position: centre - rotation.act(joint + elbow.pivot), rotation: rotation), upper, bend)
        }
    }

    private let root: Point
    private let left, right: Side
    private let lap, planted, tuck: Joint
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
        tuck = try Joint(bones, "Kneel_tuck", parent: "Kneel_hem")
        hair = try [("hair_0", "head"), ("hair_1", "hair_0"), ("hair_2", "hair_1")].map {
            try Joint(bones, $0.0, parent: $0.1)
        }
        releaseHand = right.reach(t: RetreatPath.release, phase: 0, root: root, apply: false).palm
    }

    func reset() {
        left.reset()
        right.reset()
        lap.release()
        planted.release()
        tuck.release()
        for joint in hair { joint.release() }
    }

    func returnToDoor(_ pose: RefugePath) {
        // Both cloth pivots share the hip. Extend the pleats about the
        // waistband and take up slack as the knees approach the boards.
        let lock = pose.body.rotation.inverse * pose.heading
        let hem = root + planted.pivot
        let height = pose.support.y - WindowSalute.anchor.y
        let length = height / 0.627
        let step = pose.swing * pose.swing
        let gather = pose.breath + 0.42 * step
        let bow = pose.prayer?.depth ?? 0
        let lapReach = 0.057 * (1 - pose.kneeling) + 0.082 * gather + 0.125 * pose.sitting - 0.081 * bow
        func place(_ joint: Joint, grip: Float, overKnee: Bool) {
            // Let the leading knee carry the middle seam forward. The
            // lower return trails behind while remaining on the boards.
            let forward = overKnee ? lapReach : 0.081 * pose.sitting + 0.048 * gather
            let rise = overKnee ? 0.074 * gather + 0.185 * pose.sitting : 0
            let breeze = Point(0.014 * pose.swing, -0.197 * length + rise, forward)
            let stretch = Point(1 - 0.03 * length + 0.079 * gather, 1 + length, 1 - 0.12 * length + 0.15 * gather)
            let world = pose.support + pose.heading.act(hem - RetreatPath.hip + breeze)
            let turn = simd_slerp(simd_quatf(real: 1, imag: .zero), lock, grip)
            joint.set(turn * joint.rest, offset: grip * (pose.body.local(world) - hem), stretch: stretch)
        }
        place(planted, grip: 1, overKnee: false)
        place(lap, grip: 0.81, overKnee: true)
        // The chest takes up the loose folds between the knees. Work
        // in the planted hem frame, independent of the pitching spine.
        tuck.set(tuck.rest, offset: Point(0, -0.008, -0.135) * bow)
        for (index, joint) in hair.enumerated() {
            let motion = WindowSalute.hair(at: pose.time, segment: index)
            let scale = Float(index + 1)
            let follow = RetreatPath.pitch(0.032 * scale * pose.breath) * RetreatPath.roll(0.027 * scale * pose.swing)
            joint.set(joint.rest * motion * follow)
        }
        left.returnToDoor(pose, root: root)
        right.returnToDoor(pose, root: root)
    }

    func pose(at t: Float, stride: RetreatPath.Stride, handle: Point,
              grips: (left: Point, right: Point), journey: RefugePath?) -> Pose {
        if let journey {
            returnToDoor(journey)
            return releaseHand
        }
        for joint in hair { joint.release() }
        planted.release()
        tuck.release()
        lap.release()
        if t >= RetreatPath.rise {
            left.plant(stride.left, in: stride, root: root, t: t)
            right.plant(stride.right, in: stride, root: root, t: t)
        }
        _ = left.reach(t: t, phase: stride.phase, root: root, handle: handle, table: grips.left)
        let reach = right.reach(t: t, phase: stride.phase, root: root, table: grips.right)
        return t <= RetreatPath.release ? reach.palm : releaseHand
    }
}
