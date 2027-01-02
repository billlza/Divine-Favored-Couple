import Foundation
import GameKernel
import Metal
import simd

/// Rest transforms and animation samples exported from the same DCC armature
/// that supplied the mesh's weights. No synthetic bones replace missing data.
struct CharacterRigAnimation: Decodable {
    struct Transform: Decodable, Sendable {
        let translation: [Float]
        let rotation: [Float]

        var position: SIMD3<Float> { SIMD3(translation[0], translation[1], translation[2]) }
        var quaternion: simd_quatf { simd_quatf(vector: SIMD4(rotation[0], rotation[1], rotation[2], rotation[3])) }
        var matrix: simd_float4x4 {
            var result = simd_float4x4(quaternion)
            result.columns.3 = SIMD4(position, 1)
            return result
        }

        var isValid: Bool {
            translation.count == 3 && rotation.count == 4 &&
            translation.allSatisfy { $0.isFinite && abs($0) < 3 } && rotation.allSatisfy(\.isFinite) &&
            abs(rotation.reduce(0) { $0 + $1 * $1 } - 1) < 0.002
        }
    }

    struct Bone: Decodable {
        let name: String
        let parent: Int?
        let rest: Transform
        let inverseBind: [Float]
        var inverseBindMatrix: simd_float4x4 {
            simd_float4x4(columns: (
                SIMD4(inverseBind[0],inverseBind[1],inverseBind[2],inverseBind[3]),
                SIMD4(inverseBind[4],inverseBind[5],inverseBind[6],inverseBind[7]),
                SIMD4(inverseBind[8],inverseBind[9],inverseBind[10],inverseBind[11]),
                SIMD4(inverseBind[12],inverseBind[13],inverseBind[14],inverseBind[15])))
        }
    }

    struct Clip: Decodable, Sendable {
        let name: String
        let fps: Float
        let frames: [[Transform]]
    }

    let bones: [Bone]
    let clips: [Clip]
    var swordplay: SwordArtBank?

    func validate() throws {
        func fail(_ detail: String) -> CharacterNativePackage.PackageError { .invalid("rig \(detail)") }
        guard (20...64).contains(bones.count), Set(bones.map(\.name)).count == bones.count,
              bones.first?.name == "root", bones.first?.parent == nil else { throw fail("hierarchy") }
        var restWorld: [simd_float4x4] = []
        for (index, bone) in bones.enumerated() {
            guard !bone.name.isEmpty, bone.rest.isValid,
                  (index == 0 || bone.parent != nil),
                  bone.parent.map({ $0 >= 0 && $0 < index }) ?? true,
                  bone.inverseBind.count == 16, bone.inverseBind.allSatisfy(\.isFinite) else {
                throw fail("bone \(index)")
            }
            let world = (bone.parent.map { restWorld[$0] } ?? matrix_identity_float4x4) * bone.rest.matrix
            let identity = world * bone.inverseBindMatrix
            guard (0..<4).allSatisfy({ simd_length(identity[$0] - matrix_identity_float4x4[$0]) < 0.003 }) else {
                throw fail("inverse bind \(bone.name)")
            }
            restWorld.append(world)
        }
        guard Set(clips.map(\.name)) == ["idle", "walking"], clips.count == 2 else { throw fail("idle and walking clips") }
        for clip in clips {
            guard clip.fps.isFinite, (24...60).contains(clip.fps),
                  (20...600).contains(clip.frames.count), clip.frames.allSatisfy({
                      $0.count == bones.count && $0.allSatisfy(\.isValid)
                  }) else { throw fail("clip \(clip.name)") }
        }
    }
}

/// Poses the authored rig from what is to be shown, never from how it got there. The standing clip plays by the
/// ambience's time; the walking clip is shown at the traveller's place in her gait, entered where its left foot
/// lands; the two blend by how much she travels; she rolls into a turn about her soles; and her chest, neck and head
/// each take their share of her gaze. The same time, traveller and gaze always give the same bones.
final class CharacterRigPlayer {
    private struct Pose {
        var position: SIMD3<Float>
        var rotation: simd_quatf
        var matrix: simd_float4x4 {
            var m = simd_float4x4(rotation); m.columns.3 = SIMD4(position, 1); return m
        }
        static func mix(_ a: Self, _ b: Self, _ t: Float) -> Self {
            Self(position: simd_mix(a.position, b.position, SIMD3(repeating: t)),
                 rotation: simd_slerp(a.rotation, b.rotation, t))
        }
    }

    let rig: CharacterRigAnimation
    let buffer: MTLBuffer
    let swordActions: [String: SwordArtBank.Action]
    private let hand: Int?
    private let lengths: ChapterDrape.Joints
    /// Head joint, chest joint, shelter weight and reserved lane for the
    /// long-hair batches of the colour and character shadow passes.
    private(set) var nape = SIMD4<Float>.zero
    private(set) var skirt = SIMD4<Float>.zero
    private(set) var sleeve = ChapterDrape.Draw()
    private(set) var leftSleeve = ChapterDrape.Draw()
    private(set) var headSkin = matrix_identity_float4x4
    private(set) var handSkin = matrix_identity_float4x4
    private var headPivot = SIMD4<Float>(0, 0, 0, 1)
    private var backOfHead = SIMD4<Float>(0, 0, 1, 0)
    private let standing: CharacterRigAnimation.Clip
    private let walking: CharacterRigAnimation.Clip
    private let soles: TravelFooting.Pair?
    private(set) var footing: TravelFooting?
    /// The joints that turn to look, each lying below the one before it.
    private let chest: Int, neck: Int, head: Int

    init(rig: CharacterRigAnimation, device: MTLDevice, soles: TravelFooting.Pair? = nil) throws {
        try rig.validate()
        guard let standing = rig.clips.first(where: { $0.name == "idle" }),
              let walking = rig.clips.first(where: { $0.name == "walking" }) else {
            throw CharacterNativePackage.PackageError.invalid("rig idle and walking clips")
        }
        func bone(_ name: String) -> Int? { rig.bones.firstIndex { $0.name == name } }
        guard let chest = bone("chest"), let neck = bone("neck"), let head = bone("head"),
              Self.lies(head, below: neck, in: rig.bones), Self.lies(neck, below: chest, in: rig.bones) else {
            throw CharacterNativePackage.PackageError.invalid("rig chest, neck and head")
        }
        guard let buffer = device.makeBuffer(length: rig.bones.count * MemoryLayout<simd_float4x4>.stride) else {
            throw CharacterNativePackage.PackageError.invalid("rig GPU allocation")
        }
        lengths = try ChapterDrape.Joints(bones: rig.bones, head: head)
        hand = bone("hand_R")
        self.soles = soles
        swordActions = Dictionary(uniqueKeysWithValues: (rig.swordplay?.actions ?? []).map { ($0.clip.name, $0) })
        self.rig = rig
        self.standing = standing
        self.walking = walking
        self.chest = chest
        self.neck = neck
        self.head = head
        self.buffer = buffer
        pose(time: 0, gaitPhase: 0, travelWeight: 0, lean: 0, gaze: .ahead)
    }

    /// Poses her `time` seconds into the ambience, which is a finite number, travelling as `traveller` travels and
    /// turned to look as `gaze` turns her, and in the sword casts `swords` shows, oldest first.
    func show(time: Double, traveller: TravellerPose, gaze: GazePose, swords: [SwordMoment] = [],
              defeatSeconds: Float? = nil, drape: ChapterDrape = .openAir) {
        pose(time: time, gaitPhase: traveller.gaitPhase, travelWeight: traveller.travelWeight, lean: traveller.lean,
             gaze: gaze, swords: swords, defeatSeconds: defeatSeconds, drape: drape)
    }

    private func pose(time: Double, gaitPhase: Float, travelWeight: Float, lean: Float, gaze: GazePose, swords: [SwordMoment] = [],
              defeatSeconds: Float? = nil, drape: ChapterDrape = .openAir) {
        precondition(time.isFinite, "the ambience's time is a number of seconds")
        let standingPeriod = Double(standing.frames.count) / Double(standing.fps)
        let intoStanding = time - (time / standingPeriod).rounded(.down) * standingPeriod
        let stood = Self.sample(standing, at: Float(intoStanding) * standing.fps)
        // Every gait cycle begins where the left foot lands, and so does the walking clip's shown cycle.
        let walkingFrame = (gaitPhase + LegacyLocomotion.leftContactPhase) * Float(walking.frames.count)
        var local = travelWeight > 0
            ? zip(stood, Self.sample(walking, at: walkingFrame)).map { Pose.mix($0, $1, travelWeight) }
            : stood
        if let take = drape.take {
            let staged = Self.sample(take.clip, at: take.frame)
            local = zip(local, staged).map { Pose.mix($0, $1, take.influence) }
        }
        if let defeatSeconds, let fall = rig.swordplay?.defeat {
            let frame = min(max(0,defeatSeconds)*fall.fps,Float(fall.frames.count-1))
            local = Self.sample(fall,at:frame)
        }
        // Each cast takes her from the pose beneath it, the oldest first, as far as it holds her: a cast cut short lets
        // go of her as its picture does, into her stance, her walk or her fall, and one started over it takes her from
        // wherever that leaves her.
        for sword in swords {
            // A cast with no action here is not drawn either: the sword's renderer refuses the frame for it, and the
            // game refuses to cast it in the first place.
            guard let action = swordActions[sword.form.rawValue] else { continue }
            let performance = Self.sample(action.clip, at: sword.progress * Float(action.clip.frames.count - 1))
            local = zip(local, performance).map { Pose.mix($0, $1, sword.hold) }
        }
        // Each joint is left turned by its own share of the gaze together with the shares of the joints below it.
        let toChest = gaze.chest, toNeck = toChest + gaze.neck, toHead = toNeck + gaze.head
        var turns = [chest: Self.looking(toChest),
                     neck: Self.looking(toNeck) * Self.looking(toChest).inverse,
                     head: Self.looking(toHead) * Self.looking(toNeck).inverse]
        var offset = drape.apply(lengths, gaze: toHead, time: time, gait: gaitPhase,
                                 weight: travelWeight, to: &turns)
        if let take = drape.take {
            // The chapter armature already carries its own gaze and locks.
            let neutral = simd_quatf(angle: 0, axis: SIMD3(0, 1, 0))
            turns = turns.mapValues { simd_slerp($0, neutral, take.influence) }
            offset *= 1 - take.influence
        }
        nape = SIMD4(Float(head), Float(chest), drape.shelter, 0)
        // She faces -z: a positive roll about her forward tips her head towards +x, her right, about her soles.
        let rolled = simd_float4x4(simd_quatf(angle: lean, axis: SIMD3(0, 0, -1)))
        var world: [simd_float4x4] = []
        var skin: [simd_float4x4] = []
        for (index, bone) in rig.bones.enumerated() {
            var transform = (bone.parent.map { world[$0] } ?? matrix_identity_float4x4) * local[index].matrix
            if let turn = turns[index] {
                let pivot = transform.columns.3
                transform = simd_float4x4(turn) * transform
                transform.columns.3 = pivot
            }
            if index == lengths.root { transform.columns.3.z += offset }
            world.append(transform)
            skin.append(rolled * transform * bone.inverseBindMatrix)
        }
        // The bind mesh faces -Z. The skin transform carries its +Z axis to
        // the nape, independent of the author's local bone axis convention.
        skirt = drape.skirt(in: world, joints: lengths, height: rig.bones[0].rest.position.y)
        sleeve = drape.hangingSleeve(forearm: skin[lengths.forearm], wrist: rolled * world[lengths.wrist].columns.3)
        leftSleeve = drape.hangingSleeve(forearm: skin[lengths.leftForearm],
                                          wrist: rolled * world[lengths.leftWrist].columns.3, left: true)
        headPivot = rolled * world[head].columns.3
        headSkin = skin[head]
        backOfHead = headSkin.columns.2
        if let hand { handSkin = skin[hand] }
        if let soles {
            footing = TravelFooting(left: soles.left.contact(in: world), right: soles.right.contact(in: world), lean: lean)
        }
        buffer.contents().copyMemory(from: skin, byteCount: skin.count * MemoryLayout<simd_float4x4>.stride)
    }

    /// Use the animated head, including gaze and the lean into a turn.
    /// The model is placed by a uniform scale, a yaw and a translation.
    func seesNape(from eye: SIMD3<Float>, model: simd_float4x4) -> Bool {
        simd_dot(model * backOfHead, SIMD4(eye, 1) - model * headPivot) > 0
    }

    /// `clip` `frame` frames from its start, which is not before it, between the two frames around it; its last
    /// frame runs on into its first, and on past its end the clip begins again.
    private static func sample(_ clip: CharacterRigAnimation.Clip, at frame: Float) -> [Pose] {
        let a = Int(frame) % clip.frames.count, b = (a + 1) % clip.frames.count
        let t = frame - frame.rounded(.down)
        return zip(clip.frames[a], clip.frames[b]).map { p, q in
            Pose.mix(Pose(position: p.position, rotation: p.quaternion), Pose(position: q.position, rotation: q.quaternion), t)
        }
    }

    /// The turn that leaves a joint looking `turn` away, as (yaw, pitch) in radians: pitched up by the pitch, then
    /// turned to her right by the yaw. She faces -z with +x to her right.
    private static func looking(_ turn: SIMD2<Float>) -> simd_quatf {
        simd_quatf(angle: -turn.x, axis: SIMD3(0, 1, 0)) * simd_quatf(angle: turn.y, axis: SIMD3(1, 0, 0))
    }

    /// Whether `bone` lies anywhere below `ancestor` in the hierarchy of `bones`.
    private static func lies(_ bone: Int, below ancestor: Int, in bones: [CharacterRigAnimation.Bone]) -> Bool {
        var parent = bones[bone].parent
        while let index = parent {
            if index == ancestor { return true }
            parent = bones[index].parent
        }
        return false
    }
}
