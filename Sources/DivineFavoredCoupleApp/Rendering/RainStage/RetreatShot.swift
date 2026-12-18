import AppKit
import SceneKit
import simd

/// Blocking for the wolf attack. The wash bench stays at the right of the
/// lantern as the camera pulls back. Cut inside only as she crosses the sill.
final class RetreatShot {
    private typealias Path = RetreatPath
    private typealias Point = Path.Point
    private typealias Pose = Path.Pose

    private let rig: RetreatRig
    private let defence: ShelterDefence
    private let actor, door, bolt, plate, firstWolf, secondWolf: SCNNode
    private let camera, wash, refuge, rinseEye, rinseAim, shelterEye, shelterAim: SCNNode
    private let flash = SCNNode()
    private let plateRest, firstRest, secondRest, boltRest: simd_float4x4
    private let grip: Point
    private let localBasis, plateOrientation, firstOrientation, secondOrientation: simd_quatf
    private let scale: Float
    private let launch = Path.stride(at: Path.release).body
    private let bounce = SCNNode()

    init(_ set: RainSet, actor: SCNNode) throws {
        self.actor = actor
        rig = try RetreatRig(in: set, actor: actor)
        defence = try ShelterDefence(set)
        scale = set.stage.metresPerUnit
        camera = set.camera
        door = try set.required("DoorPivot")
        bolt = try set.required("DoorLatch")
        wash = try set.required("WashMark")
        refuge = try set.required("RefugeMark")
        rinseEye = try set.required("RinseEye")
        rinseAim = try set.required("RinseAim")
        shelterEye = try set.required("ShelterEye")
        shelterAim = try set.required("ShelterAim")
        firstWolf = try set.required("Wolf2")
        secondWolf = try set.required("Wolf0")
        plate = try set.required("Washed_platter")
        plateOrientation = plate.simdOrientation
        firstOrientation = firstWolf.simdOrientation
        secondOrientation = secondWolf.simdOrientation
        plateRest = plate.simdTransform
        firstRest = firstWolf.simdTransform
        secondRest = secondWolf.simdTransform
        boltRest = bolt.simdTransform
        guard try set.required("Door").parent === door, try set.required("DoorSeal").parent === door else {
            throw StageAssetError.missing("门扇与雷火符")
        }
        // The rig and the set have not yet been scaled to the chapter's height.
        // Blender's Z-up stage has a conversion node above the marks.
        // The actor is its sibling. Only the relative rotation belongs on it.
        localBasis = try set.required("ActorMark").simdWorldOrientation
        let initial = Pose(position: wash.simdWorldPosition, rotation: wash.simdWorldOrientation * localBasis.inverse)
        grip = initial.local(plate.simdWorldPosition)
        let light = SCNLight()
        light.type = .omni
        light.color = NSColor(srgbRed: 1, green: 0.72, blue: 0.27, alpha: 1)
        light.attenuationStartDistance = 0.15
        light.attenuationEndDistance = 2.85
        flash.light = light
        flash.name = "SealLight"
        door.addChildNode(flash)
        let reflected = SCNLight()
        reflected.type = .omni
        reflected.color = NSColor(srgbRed: 1, green: 0.79, blue: 0.58, alpha: 1)
        reflected.attenuationStartDistance = 0.34
        reflected.attenuationEndDistance = 2.7
        bounce.name = "DoorReturn"
        bounce.light = reflected
        set.scene.rootNode.addChildNode(bounce)
        flash.simdPosition = Point(-0.195, -0.549, 1.62)
        reset(afterAttack: false)
    }

    func reset(afterAttack: Bool) {
        defence.reset(afterAttack: afterAttack)
        rig.reset()
        door.simdOrientation = Path.yaw(0)
        bolt.simdTransform = boltRest
        plate.simdTransform = plateRest
        firstWolf.simdTransform = firstRest
        secondWolf.simdTransform = secondRest
        flash.isHidden = true
        bounce.isHidden = true
    }

    func holdAtDoor() {
        if let seated = RefugePath(Path.rest, refuge: pose(refuge)) {
            rig.returnToDoor(seated)
        }
    }

    private func pose(_ mark: SCNNode) -> Pose {
        Pose(position: mark.simdWorldPosition / scale, rotation: mark.simdWorldOrientation * localBasis.inverse)
    }

    private func dodge(_ t: Float, into stance: Pose) -> Pose {
        let start = pose(wash)
        let u = Path.ease(t, Path.lift, Path.rise)
        let pivot = Point(0, 1.19, 0.19)
        var centre = simd_mix(start.point(pivot), stance.point(pivot), Point(repeating: u))
        let angle = 2 * Float.pi * u
        // The folded body is widest over the shoulders. Bring the centre
        // lower when supported on the upper sleeve, then push off into a crouch.
        let gathering = sin(.pi * Path.ease(t, Path.lift, 1.92))
        centre.y += 0.116 * gathering + 0.13 * pow(sin(.pi * u), 2) - 0.091 * pow(sin(angle), 2)
        let turn = Path.roll(-angle) * simd_slerp(start.rotation, stance.rotation, u)
        return Pose(position: centre - turn.act(pivot), rotation: turn)
    }

    /// The renderer can advance several frames between screen refreshes.
    /// Compute the release position at the authored instant even if that
    /// particular frame was never displayed.
    private func throwPlate(_ t: Float, from body: Pose, hand: Pose) {
        let carried = body.point(hand.point(grip))
        let length: Float = 0.69
        let flight = min(length, max(0, t - Path.release))
        let end = Point(4.33, 0.123, -1.32)
        let u = flight / length
        var centre = carried + u * (end - carried)
        centre.y += 4.905 * flight * (length - flight)
        let settle = Path.ease(t, Path.release + length, Path.release + length + 0.24)
        centre += settle * Point(0.14, -0.092, -0.08)
        centre.y += 0.071 * sin(.pi * settle)
        plate.simdWorldPosition = scale * centre
        let spin = -8.4 * flight - 0.38 * settle
        let rotation = Path.pitch(spin) * Path.roll(0.43 * sin(5 * flight))
        let carriedRotation = body.rotation * hand.rotation * pose(wash).rotation.inverse
        plate.simdOrientation = simd_slerp(localBasis.inverse * rotation * carriedRotation * localBasis * plateOrientation,
                                          Path.yaw(0), settle)
    }

    private func attack(_ t: Float) {
        // The left wolf springs at the vacated place. The second shies away
        // from the white dish. Offsets are in the Z-up forest parent's frame.
        let lunge = Path.ease(t, 1.51, 2.33)
        let recoil = Path.ease(t, 3.17, 3.56)
        let arc = sin(.pi * lunge)
        firstWolf.simdPosition = firstRest.translation + Point(-0.081 * lunge, -1.04 * lunge, 0.237 * arc)
        firstWolf.simdOrientation = Path.roll(0.28 * lunge) * firstOrientation * Path.pitch(-0.19 * sin(2 * .pi * lunge))
        secondWolf.simdPosition = secondRest.translation + Point(0.53, 0.46, 0) * recoil + Point(0, 0, 0.115 * sin(.pi * recoil))
        secondWolf.simdOrientation = Path.roll(0.49 * recoil) * secondOrientation
    }

    private func secure(_ t: Float) {
        let swing = Path.ease(t, 3.90, 4.25) - Path.ease(t, Path.close, Path.shut)
        door.simdOrientation = Path.roll(-1.65 * swing)
        bolt.isHidden = t < Path.shut
        bolt.simdPosition = boltRest.translation + Point(0, 0, (1 - Path.ease(t, Path.shut, Path.barred)) * 0.146)
        let wake = Path.ease(t, Path.barred, 5.96) * (1 - Path.ease(t, 5.96, 6.34))
        let light = wake + 1.9 * Path.ease(t, 11.06, Path.doorStrike) * (1 - Path.ease(t, 11.53, 12.21))
        flash.isHidden = light == 0
        flash.light?.intensity = CGFloat(5.2 * light)
        let fill = Path.ease(t, 2.54, 3.33) * (1 - Path.ease(t, 8.34, 9.21))
        // Keep the lamp outside the route. A hard cut to the interior
        // also changes which wall contributes the reflected light.
        let wick = Path.ease(t, WindowSalute.watch, WindowSalute.kneel)
            * (1 - Path.ease(t, RefugePath.sit, Path.rest))
        if wick > 0 {
            bounce.simdWorldPosition = defence.lampPosition + scale * Point(-0.21, -0.16, 0.32)
        } else {
            bounce.simdPosition = scale * (t < Path.reverse ? Point(2.68, 2.04, 1.53) : Point(0.24, 1.72, 1.56))
        }
        let flutter = 1.63 + 0.142 * sin(9.32 * t) + 0.081 * sin(16.1 * t)
        bounce.isHidden = fill + wick == 0
        bounce.light?.intensity = CGFloat(2.9 * fill + wick * flutter)
    }

    func frame(_ t: Float, aspect: Double) {
        let journey = RefugePath(t, refuge: pose(refuge))
        let stride = journey?.stride ?? Path.stride(at: t)
        let body = t < Path.rise ? dodge(t, into: stride.body) : stride.body
        actor.simdPosition = body.position
        actor.simdOrientation = body.rotation
        defence.stage(t)
        secure(t)
        // Targets move with the hinge and the bar, even on a skipped frame.
        let outside = t < Path.close
        // Reach around the free edge before taking hold of the inner rail.
        let around = Path.ease(t, 5.26, Path.shut)
        let contact = outside ? Point(0.159, -0.90, 1.13) : Point(-0.084, -1.235 + 0.275 * around, 1.19)
        let edge = door.simdConvertPosition(contact, to: nil) / scale
        let grip = bolt.simdConvertPosition(Point(-0.105, -0.082, 0), to: nil) / scale
        let target = simd_mix(edge, grip, Point(repeating: Path.ease(t, Path.shut, 5.69)))
        let grips = defence.tableGrips(at: t, body: body)
        let hand = rig.pose(at: t, stride: stride, handle: body.local(target), grips: grips, journey: journey)
        let origin = t > Path.release ? launch : body
        throwPlate(t, from: origin, hand: hand)
        attack(t)
        compose(t, aspect: aspect, journey: journey)
    }

    /// The eastern wall ends just beyond the door. Pan towards the bed
    /// only as far as needed to keep the wide phone image inside the set.
    /// Pitch makes the nearer of the two right corners the limiting ray.
    private func interiorAim(eye: Point, target: Point, slope: Float, aspect: Float) -> Point {
        let look = target - eye
        let heading = atan2(look.x, -look.z)
        let horizontal = simd_length(SIMD2(look.x, look.z))
        let corner = atan2(slope * simd_length(look), horizontal - abs(look.y) * slope / aspect)
        // Leave a 5 cm margin before the end of the boards at Z = 2.052.
        let wall = atan2(2.03 - eye.x, eye.z - 2.002)
        return eye + Path.yaw(max(0, heading + corner - wall)).act(look)
    }

    private func compose(_ t: Float, aspect: Double, journey: RefugePath?) {
        let eye, target: Point
        let lens: Float
        if t < Path.reverse {
            let wide = Path.ease(t, Path.widen, 2.18)
            let run = Path.ease(t, 2.92, Path.reverse)
            let dolly = Point(4.96, 1.22, 2.32) + run * Point(-0.08, 0.16, -0.52)
            let centre = Point(3.18, 0.82, -0.65) + run * Point(-0.18, 0.09, 0.87)
            eye = simd_mix(rinseEye.simdWorldPosition / scale, dolly, Point(repeating: wide))
            target = simd_mix(rinseAim.simdWorldPosition / scale, centre, Point(repeating: wide))
            lens = 36 - 11 * wide + 0.3 * run
        } else if let shot = defence.camera(at: t) {
            eye = shot.eye
            target = shot.aim
            lens = shot.lens
        } else if let journey {
            let shot = journey.camera(end: (shelterEye.simdWorldPosition / scale, shelterAim.simdWorldPosition / scale, 24))
            eye = shot.eye
            target = shot.aim
            lens = shot.lens
        } else {
            let enter = Path.ease(t, Path.reverse, 4.95)
            let sit = Path.ease(t, 5.99, 6.45)
            let close = Point(0.41, 1.12, 1.36) + enter * Point(-0.21, 0.16, 1.07)
            let centre = Point(2.16, 0.99, 0.31) + enter * Point(-0.824, -0.086, 0.36)
            eye = close + sit * Point(0.06, -0.17, 0)
            target = centre + sit * Point(0.14, -0.31, -0.04)
            lens = 17.2 + 1.4 * enter
        }
        let slope = 18 * max(1, aspect / RainShot.compositionAspect) / Double(lens)
        let interior = (Path.reverse..<ShelterDefence.cut).contains(t)
        let aim = interior ? interiorAim(eye: eye, target: target, slope: Float(slope), aspect: Float(aspect)) : target
        camera.simdWorldPosition = scale * eye
        camera.simdLook(at: scale * aim, up: Point(0, 1, 0), localFront: Point(0, 0, -1))
        camera.camera?.focusDistance = CGFloat(simd_distance(eye, aim) * scale)
        camera.camera?.fieldOfView = 2 * atan(slope) * 180 / .pi
    }
}

private extension simd_float4x4 {
    var translation: SIMD3<Float> { SIMD3(columns.3.x, columns.3.y, columns.3.z) }
}
