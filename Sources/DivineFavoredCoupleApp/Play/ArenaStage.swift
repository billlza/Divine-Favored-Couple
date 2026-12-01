import GameKernel
import simd

/// The arena's camera: the road's follow camera, opening in front of the traveller as the arena always has,
/// over a level floor and out to 100 m.
struct ArenaStage: Sendable {
    let projection: CameraProjection
    /// Height of the floor the lens keeps above.
    let floor: Float
    private(set) var rig: OrbitCameraRig
    private var encounterWeight: Float = 0
    private var encounterSide: Float = 1

    /// Keep both bodies in frame during melee. Raising the boom clears the wolf even
    /// when the player chooses to look directly along the line between them.
    mutating func frameEncounter(_ base: CameraPose, player: SIMD3<Float>, enemy: SIMD3<Float>?,
                                 seconds: Float, defeated: Bool) -> CameraPose {
        let separation = (enemy ?? player) - player
        let distance = hypot(separation.x, separation.z)
        let goal: Float = enemy == nil ? 0 : 1 - SwordMoment.ease(2.15,4.15,distance)
        let blend = 1 - exp(-9*max(0,seconds))
        encounterWeight += (goal-encounterWeight)*blend
        guard encounterWeight > 0.001 else { return base }
        let boom = base.eye - base.target
        let horizontal = max(0.01,hypot(boom.x,boom.z))
        let ray = SIMD3(boom.x/horizontal,0,boom.z/horizontal)
        let alignment = distance > 0.001 ? (ray.x*separation.x+ray.z*separation.z)/distance : 1
        let above = SwordMoment.ease(0.14,0.88,alignment)
        let pivot = SIMD3(player.x,player.y+(defeated ? 0.64 : 0.96),player.z)
            + SIMD3(separation.x,0,separation.z)*0.29
        var clearRay = ray
        if distance > 0.01, alignment > 0.67 {
            let between = SIMD3(separation.x,0,separation.z) / distance
            let side = SIMD3(-between.z,0,between.x)
            let lateral = simd_dot(side,ray)
            if abs(lateral) > 0.45 { encounterSide = lateral < 0 ? -1 : 1 }
            let flank = between*cos(0.89) + side*(encounterSide*sin(0.89))
            clearRay = simd_normalize(simd_mix(ray,flank,SIMD3(repeating:SwordMoment.ease(0.67,0.98,alignment))))
        }
        let eye = pivot + clearRay*max(4.8,horizontal) + SIMD3(0,max(1.38+0.92*above,boom.y),0)
        let scale = SIMD3<Float>(repeating:encounterWeight)
        return CameraPose(eye:simd_mix(base.eye,eye,scale),target:simd_mix(base.target,pivot,scale),
                          fieldOfView:base.fieldOfView + 2*encounterWeight)
    }

    /// A camera in front of `subject`, looking at her.
    init(facing subject: OrbitCameraRig.Subject, floor: Float) throws(CameraFault) {
        projection = try CameraProjection(near: 0.1, far: 100)
        var rig = try OrbitCameraRig(subject: subject)
        // From behind her round to her front.
        rig.look(SIMD2(-.pi, 0))
        self.rig = rig
        self.floor = floor
    }

    /// Where the camera stands around the traveller: 0 at her +z side, growing towards +x.
    var azimuth: Float { rig.azimuth }

    /// Turns the camera as one frame of arena input asks. The arena reads no zoom: the wheel belongs to the road.
    mutating func look(_ input: InputFrame) {
        rig.look(input.lookRadians)
    }

    /// Follows `subject` for `seconds` and returns the picture. When it throws, nothing has changed.
    mutating func update(
        following subject: OrbitCameraRig.Subject, seconds: Float, conditions: OrbitCameraRig.Conditions
    ) throws(CameraFault) -> CameraPose {
        let floor = floor
        return try rig.update(following: subject, seconds: seconds, conditions: conditions) { probe in
            Self.clearance(probe, above: floor)
        }
    }

    /// The free distance along `probe` over a level floor at `floor`: the lens keeps
    /// `SurfaceClearance.groundMargin` above it. A probe that is not made of finite numbers, or has no positive
    /// reach, finds no room at all.
    static func clearance(_ probe: CameraProbe, above floor: Float) -> Float {
        let origin = probe.origin, direction = probe.direction, reach = probe.reach
        guard [origin.x, origin.y, origin.z, direction.x, direction.y, direction.z, reach].allSatisfy(\.isFinite),
              reach > 0 else { return 0 }
        let lowest = floor + SurfaceClearance.groundMargin
        guard origin.y >= lowest else { return 0 }
        guard direction.y < 0 else { return reach }
        return min(reach, (origin.y - lowest) / -direction.y)
    }
}
