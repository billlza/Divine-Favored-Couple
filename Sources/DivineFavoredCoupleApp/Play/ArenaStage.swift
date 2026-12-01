import GameKernel

/// The arena's camera: the road's follow camera, opening in front of the traveller as the arena always has,
/// over a level floor and out to 100 m.
struct ArenaStage: Sendable {
    let projection: CameraProjection
    /// Height of the floor the lens keeps above.
    let floor: Float
    private(set) var rig: OrbitCameraRig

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
