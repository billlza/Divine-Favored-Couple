import GameKernel
import simd

/// The exported rest shape carries the crosswind of the lake. Under cover
/// let the trailing lengths fall behind the back. There is no mutable solver
/// state to carry over a pause, a seek, a change of chapter or a sword cast.
struct ChapterDrape {
    let shelter: Float
    let reach: Float
    let still: Bool
    var strike: Float = 0
    var take: ChapterTake.Sample?
    /// Absolute closure for an authored hold. Other chapters retain the
    /// natural blink driven by the ambient clock.
    var eyelids: Float?
    /// Fitted brow, speech and expression deltas, evaluated in the neutral mesh.
    var stageWeights = SIMD3<Float>.zero
    var lipPress: Float = 0
    /// Transient light at the moment of the Golden Core breakthrough.
    var awakening: Float = 0
    /// Local cheek colour follows the reversible chapter clock.
    var blush: Float = 0
    /// Tangential iris displacement in metres on the fitted eye chart.
    var irisTravel = SIMD2<Float>.zero
    /// The same wind envelope drives the loose hair and the mountain pines.
    /// Unlike shelter, it has no effect on the bind shape at the nape.
    var stillAir: Float = 0

    static func calm(at time: Float) -> Float {
        simd_smoothstep(8.317, 10.531, time)
    }

    static let openAir = ChapterDrape(shelter: 0, reach: 0, still: false)

    struct Joints {
        let root: Int
        let middle: Int
        let end: Int
        let arm: Int
        let forearm: Int
        let wrist: Int
        let leftForearm, leftWrist: Int
        let leftKnee, rightKnee, leftShoe, rightShoe: Int

        init(bones: [CharacterRigAnimation.Bone], head: Int) throws {
            func named(_ name: String) -> Int? { bones.firstIndex { $0.name == name } }
            guard let root = named("hair_0"), bones[root].parent == head,
                  let middle = named("hair_1"), bones[middle].parent == root,
                  let end = named("hair_2"), bones[end].parent == middle,
                  let arm = named("upperarm_R"), let forearm = named("forearm_R"), bones[forearm].parent == arm,
                  let hand = named("hand_R"), bones[hand].parent == forearm else {
                throw CharacterNativePackage.PackageError.invalid("rig hair chain and right wrist")
            }
            guard let shoulder = named("upperarm_L"), let elbow = named("forearm_L"),
                  bones[elbow].parent == shoulder, let wristL = named("hand_L"), bones[wristL].parent == elbow
            else { throw CharacterNativePackage.PackageError.invalid("left wrist") }
            leftForearm = elbow
            leftWrist = wristL
            guard let left = named("calf_L"), let right = named("calf_R"),
                  let footL = named("foot_L"), let footR = named("foot_R"),
                  bones[footL].parent == left, bones[footR].parent == right else {
                throw CharacterNativePackage.PackageError.invalid("rig knee and ankle joints")
            }
            leftKnee = left
            rightKnee = right
            leftShoe = footL
            rightShoe = footR
            self.root = root
            self.middle = middle
            self.end = end
            self.arm = arm
            self.forearm = forearm
            wrist = hand
        }
    }

    /// Model metres. The leading knee and the trailing shoe set opposite
    /// sides of the skirt. The waistband remains at the animated root.
    func skirt(in world: [simd_float4x4], joints: Joints, height: Float) -> SIMD4<Float> {
        guard let take, take.clip.name == ChapterTake.Performance.recovery.rawValue else { return .zero }
        let hip = world[0].columns.3
        let knee = min(world[joints.leftKnee].columns.3.z, world[joints.rightKnee].columns.3.z)
        let ankle = max(world[joints.leftShoe].columns.3.z, world[joints.rightShoe].columns.3.z)
        return SIMD4(max(0, height - hip.y), max(0, hip.z - knee - 0.024), max(0, ankle - hip.z - 0.088), 1)
            * take.influence
    }

    static let lowerLayers: Set<String> = ["Tailored skirt_0", "Tailored sheer_0",
                                           "Rolled edge sheer_0", "Tailored tails_0"]

    /// The rig composes these additional rotations around posed joints in
    /// character space. The small delayed oscillations follow her steps.
    func apply(_ joints: Joints, gaze: SIMD2<Float>, time: Double, gait: Float, weight: Float,
               to turns: inout [Int: simd_quatf]) -> Float {
        guard shelter > 0 else { return 0 }
        let x = SIMD3<Float>(1, 0, 0), y = SIMD3<Float>(0, 1, 0), z = SIMD3<Float>(0, 0, 1)
        let t = Float(time.truncatingRemainder(dividingBy: 12)) * .pi / 6
        func sway(_ delay: Float) -> Float {
            if still { return 0 }
            return 0.011*sin(3*t-delay) + weight * 0.043*sin(2 * .pi * gait - delay)
        }
        // A 0.29 m lateral sweep over 0.49 m of drop in the authored locks.
        let settle = simd_quatf(angle: -0.537 + sway(0.24), axis: z)
        let shoulder = 0.024 + 0.25 * max(0, gaze.y) + 0.067 * abs(gaze.x)
        let tilt = simd_quatf(angle: -shoulder, axis: x)
        let follow = simd_quatf(angle: -0.81*gaze.y, axis: x) * simd_quatf(angle: gaze.x, axis: y)
        turns[joints.root] = simd_slerp(simd_quatf(angle: 0, axis: z), tilt * settle * follow, shelter)
        turns[joints.middle] = simd_quatf(angle: (-0.036 + sway(0.87)) * shelter, axis: z)
        turns[joints.end] = simd_quatf(angle: (0.127 + sway(1.51)) * shelter, axis: z)
        if strike > 0 {
            turns[joints.arm] = simd_quatf(angle: 0.238*strike, axis: y) * simd_quatf(angle: 1.264*strike, axis: x)
            turns[joints.forearm] = simd_quatf(angle: -0.121*strike, axis: x)
            turns[joints.wrist] = simd_quatf(angle: -0.143*strike, axis: z)
        } else if reach > 0 {
            let lift = 1.213 * reach
            let raise = simd_quatf(angle: -0.24*lift, axis: z) * simd_quatf(angle: lift, axis: x)
            // A small turn at the elbow lets the cuff hang under its own
            // weight. Finish the open-palm gesture around the wrist.
            let twist = reach * reach
            let roll = simd_quatf(angle: 0.161 * twist, axis: simd_normalize(SIMD3(0.423, -0.023, -1)))
            turns[joints.forearm] = roll * raise
            turns[joints.wrist] = simd_quatf(angle: 0.843 * twist, axis: simd_normalize(SIMD3(-0.27, 0.11, -1)))
        }
        // Make room for the back of the collar as the head turns.
        return (0.046*gaze.x*gaze.x + 0.015*abs(gaze.x) + 0.012*max(0,gaze.y)) * shelter
    }
}
