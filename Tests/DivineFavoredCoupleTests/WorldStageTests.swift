import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class WorldStageTests: XCTestCase {
    private let step = FixedStepClock.stepSeconds
    private let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
    private let talking = PlayModeMachine(scene: .world, activity: .conversation, overlay: .none, host: .active).directive
    /// A panel over the road, a page that hides it, and a window that is not being used.
    private let held = [
        PlayModeMachine(scene: .world, activity: .roaming, overlay: .translucent, host: .active).directive,
        PlayModeMachine(scene: .world, activity: .roaming, overlay: .opaque, host: .active).directive,
        PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .inactive).directive,
    ]
    private let gate = CangyunWalkPoint(x: -0.18, distance: 13.201722)
    /// Metres from her pivot to the lens at the spawn, where the start of the route pulls the boom in; see
    /// `SurfaceClearanceTests.testAtTheSpawnTheBoomPullsInBeforeTheEndOfTheRoute`.
    private static let spawnBoom: Float = 3.2450

    private func input(
        _ context: InputContext = .world, move: SIMD2<Float> = .zero, analog: Bool = false, down: ActionSet = [],
        look: SIMD2<Float> = .zero, zoom: Float = 0
    ) -> InputFrame {
        var frame = InputFrame(context: context, device: .keyboardMouse)
        frame.move = move
        frame.moveIsAnalog = analog
        frame.down = down
        frame.lookRadians = look
        frame.zoom = zoom
        return frame
    }

    private func stage(at checkpoint: CangyunWalkCheckpoint? = nil, clips: LocomotionClipSet? = nil) throws -> WorldStage {
        try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: checkpoint,
                       clips: clips ?? LegacyLocomotion.walkOnly(), settings: PlaySettings())
    }

    /// Runs `steps` frames of one simulation step each, calls `each` after every frame, and returns the footsteps.
    @discardableResult
    private func run(
        _ stage: inout WorldStage, _ frame: InputFrame, steps: Int, directive: PlayDirective? = nil,
        each: (WorldStage) -> Void = { _ in }
    ) throws -> [Footstep] {
        var footsteps: [Footstep] = []
        for _ in 0..<steps {
            footsteps += try stage.advance(frame, frameSeconds: step, directive: directive ?? roaming).footsteps
            each(stage)
        }
        return footsteps
    }

    private func horizontal(_ position: SIMD3<Float>) -> SIMD2<Float> {
        SIMD2(position.x, position.z)
    }

    func testTheConversationLensFramesHerWithoutMovingHerAndHandsTheCameraBackUntouched() throws {
        var stage = try stage(at: CangyunWalkCheckpoint(route: .pingxi, point: CangyunWalkPoint(x: 0.6, distance: 11),
                                                        facing: 0.32))
        try run(&stage, input(look: SIMD2(0.3, 0.1), zoom: -0.2), steps: 1)
        // A second for the boom to settle where the player left it.
        try run(&stage, input(), steps: 120)
        let camera = stage.simulation.camera
        let position = stage.simulation.motor.position

        // Forward, Shift, looking and zooming are all held through the conversation.
        let pressing = input(.dialogue, move: SIMD2(0, 1), down: [.moveForward, .sprint], look: SIMD2(0.5, 0.2), zoom: 1)
        let footsteps = try run(&stage, pressing, steps: 200, directive: talking) { stage in
            XCTAssertEqual(stage.simulation.motor.position, position)
            XCTAssertEqual(stage.simulation.motor.speed, 0)
        }
        XCTAssertEqual(footsteps, [], "no foot lands while she stands")
        let lens = stage.simulation.camera.pose
        // 1.26 m out, 0.06 m above and 0.14 m beside what it looks at.
        XCTAssertEqual(simd_distance(lens.eye, lens.target), 1.27, accuracy: 0.035)
        let reach: Float = 1.26, shift: Float = 0.14, rise: Float = 0.06
        let distanceSquared = reach * reach + rise * rise + shift * shift
        XCTAssertEqual(simd_distance(lens.eye, lens.target), distanceSquared.squareRoot(), accuracy: 1e-4)
        XCTAssertTrue(stage.route.isWalkable(horizontal(lens.eye)))

        try run(&stage, input(), steps: 200)
        XCTAssertEqual(stage.simulation.camera.azimuth.bitPattern, camera.azimuth.bitPattern)
        XCTAssertEqual(stage.simulation.camera.elevation.bitPattern, camera.elevation.bitPattern)
        XCTAssertEqual(stage.simulation.camera.arm.bitPattern, camera.arm.bitPattern)
        XCTAssertEqual(stage.simulation.motor.position, position)
        // The picture is the one the player had before the conversation.
        XCTAssertClose(stage.simulation.camera.pose.eye, camera.pose.eye)
        XCTAssertClose(stage.simulation.camera.pose.target, camera.pose.target)
        XCTAssertEqual(stage.simulation.camera.pose.fieldOfView, camera.pose.fieldOfView)
    }

    /// On the road the lens looks past her right shoulder. Wherever she walks it has room for a lens and keeps
    /// `SurfaceClearance.groundMargin` above the ground. Straight ahead or along the left wall nothing pulls it in
    /// further than the start of the route does at the spawn. Along the right wall, which closes in behind her by
    /// up to 0.152 m for every metre, it comes in, but never nearer than the 0.41 m that leaves room for: the
    /// lens's 0.14 m (× hypot(1, 0.152)) beside her is used up at 0.28 / 3.4115 + 0.152 × 0.98693 per metre of
    /// boom, and 0.2 m of that boom is kept for the lens itself.
    func testOnTheRoadTheLensLooksPastHerShoulderAndKeepsItsRoomAlongBothWalls() throws {
        // At the gate, facing along the road, nothing is in the camera's way.
        let atTheGate = try stage(at: CangyunWalkCheckpoint(route: .pingxi, point: gate, facing: 0))
        let soles = atTheGate.simulation.motor.position
        let lift = OrbitCameraRig.defaultArm * sin(OrbitCameraRig.defaultElevation)
        let back = OrbitCameraRig.defaultArm * cos(OrbitCameraRig.defaultElevation)
        let pivot = OrbitCameraRig.pivotHeight, shoulder = OrbitCameraRig.shoulderOffset
        XCTAssertClose(atTheGate.shown.camera.target, soles + SIMD3(shoulder, pivot, 0))
        XCTAssertClose(atTheGate.shown.camera.eye, soles + SIMD3(shoulder, pivot + lift, back))
        XCTAssertEqual(atTheGate.shown.camera.fieldOfView, OrbitCameraRig.fieldOfView)

        let boom = SIMD3(shoulder, lift, back)
        let way = simd_normalize(boom)
        let steepest: Float = 0.152
        let room = (CangyunWalkRoute.bodyRadius - OrbitCameraRig.cameraRadius) * hypot(1, steepest)
        let againstTheRightWall = room / (way.x + steepest * way.z) - OrbitCameraRig.cameraRadius
        XCTAssertEqual(againstTheRightWall, 0.41, accuracy: 0.005)
        let walks: [(stick: SIMD2<Float>, nearest: Float)] = [
            (SIMD2(0, 1), Self.spawnBoom), (SIMD2(-1, 1), Self.spawnBoom),
            (SIMD2(0.14, 1), againstTheRightWall), (SIMD2(1, 1), againstTheRightWall),
        ]
        for (stick, nearest) in walks {
            var stage = try stage()
            let route = stage.route
            var shortest = Float.infinity
            try run(&stage, input(move: stick, analog: true), steps: 4800) { stage in
                let eye = stage.shown.camera.eye
                let floor = route.lensGroundHeight(at: self.horizontal(eye))
                XCTAssertNotNil(floor, "\(stick): \(eye)")
                XCTAssertGreaterThanOrEqual(eye.y - (floor ?? .nan), SurfaceClearance.groundMargin, "\(stick): \(eye)")
                let pivot = stage.simulation.motor.position + SIMD3(0, OrbitCameraRig.pivotHeight, 0)
                shortest = min(shortest, simd_distance(pivot, eye))
            }
            XCTAssertGreaterThan(-stage.simulation.motor.position.z, route.townEntrance, "\(stick)")
            XCTAssertGreaterThanOrEqual(shortest, nearest - 0.0005, "\(stick)")
        }
    }

    func testTheRoadIsWalkedOnItsGroundPastTheGateHeldStillAndResumedFromItsCheckpoint() throws {
        var stage = try stage()
        let route = stage.route
        // The stick held a little to the right of straight ahead, as the former scene test held it.
        try run(&stage, input(move: SIMD2(0.14, 1), analog: true), steps: 4800) { stage in
            let position = stage.simulation.motor.position
            XCTAssertTrue(route.isWalkable(self.horizontal(position)), "\(position)")
            XCTAssertEqual(position.y, route.groundHeight(at: self.horizontal(position)) ?? .nan, accuracy: 0.001)
        }
        let destination = stage.simulation.motor.position
        XCTAssertGreaterThan(-destination.z, route.townEntrance)
        XCTAssertTrue(stage.isInTown)

        // At the end of the road, the stick pulled back moves nobody while the road is held, whatever holds it and
        // however long its frames are; played, the same frames walk her back towards the gate.
        let back = input(move: SIMD2(0, -1), down: [.moveBack])
        for (seconds, frames) in [(1.0 / 60, 60), (0.2, 10)] {
            for directive in held {
                for _ in 0..<frames {
                    let frame = try stage.advance(back, frameSeconds: seconds, directive: directive)
                    XCTAssertEqual(frame.footsteps, [], "no foot lands while the road is held")
                }
                XCTAssertEqual(stage.simulation.motor.position, destination, "\(directive), \(seconds)")
            }
            var played = stage
            for _ in 0..<frames {
                _ = try played.advance(back, frameSeconds: seconds, directive: roaming)
            }
            XCTAssertGreaterThan(simd_distance(played.simulation.motor.position, destination), 0.3, "\(seconds)")
        }

        var again = try self.stage(at: stage.checkpoint)
        XCTAssertEqual(again.simulation.motor.position, destination)
        try run(&again, input(), steps: 2)
        XCTAssertEqual(again.simulation.motor.position, destination)
    }

    /// The figure walks the road from the spawn into the town in twelve seconds and stays on the ground.
    func testTwelveSecondsOfForwardTakeHerFromTheSpawnIntoTheTown() throws {
        var stage = try stage()
        let route = stage.route
        XCTAssertFalse(stage.isInTown)
        XCTAssertEqual(stage.location, "平西镇外树林")
        try run(&stage, input(move: SIMD2(0, 1), down: [.moveForward]), steps: 1440)
        let end = stage.simulation.motor.position
        XCTAssertGreaterThan(-end.z, route.townEntrance)
        XCTAssertEqual(end.y, route.groundHeight(at: horizontal(end)) ?? .nan, accuracy: 0.001)
        XCTAssertTrue(route.isWalkable(horizontal(end)))
        XCTAssertEqual(stage.location, "平西镇街口")

        // Held behind a panel for a second with forward still pressed, she stays where she stopped; played, the
        // same frames walk her on along the street.
        let forward = input(move: SIMD2(0, 1), down: [.moveForward])
        var played = stage
        for _ in 0..<60 {
            _ = try stage.advance(forward, frameSeconds: 1.0 / 60, directive: held[0])
            _ = try played.advance(forward, frameSeconds: 1.0 / 60, directive: roaming)
        }
        XCTAssertEqual(stage.simulation.motor.position, end)
        XCTAssertGreaterThan(-played.simulation.motor.position.z, -end.z + 0.5)
    }

    /// Until running clips arrive the shipping clips only walk: Shift changes nothing.
    func testWithTheShippingClipsShiftWalksExactlyAsFarAsWalking() throws {
        var walking = try stage(), hurrying = try stage()
        XCTAssertEqual(walking.simulation.motor.gaitLimit, .walk)
        try run(&walking, input(move: SIMD2(0, 1), down: [.moveForward]), steps: 120)
        try run(&hurrying, input(move: SIMD2(0, 1), down: [.moveForward, .sprint]), steps: 120)
        XCTAssertEqual(hurrying.simulation.motor.position, walking.simulation.motor.position)
        XCTAssertGreaterThan(simd_distance(walking.simulation.motor.position, try stage().simulation.motor.position), 1)
    }

    /// With the clips she is authored to have, a sprint covers more ground than a jog and lands at least twice.
    func testWithRunningClipsASprintOutrunsAJogAndLandsAtLeastTwice() throws {
        let start = try stage(clips: .authored).simulation.motor.position
        var jogging = try stage(clips: .authored), sprinting = try stage(clips: .authored)
        try run(&jogging, input(move: SIMD2(0, 1), down: [.moveForward]), steps: 120)
        let landings = try run(&sprinting, input(move: SIMD2(0, 1), down: [.moveForward, .sprint]), steps: 120)
        XCTAssertGreaterThan(simd_distance(sprinting.simulation.motor.position, start),
                             simd_distance(jogging.simulation.motor.position, start))
        XCTAssertGreaterThanOrEqual(landings.count, 2)
        // Starting on her left foot's contact, she lands on her right first and then on each foot in turn.
        XCTAssertEqual(landings.map(\.foot), landings.indices.map { $0.isMultiple(of: 2) ? .right : .left })
    }

    /// Walking the road, a foot lands every time she has covered another half of the walking clip's stride, the right
    /// foot first and then each in turn, at the speed of the step it lands in.
    func testWalkingTheRoadAFootLandsEveryHalfStride() throws {
        var stage = try stage()
        var travelled: Float = 0
        var landings: [(foot: Foot, at: Float)] = []
        // Five seconds take her well past ten landings; a walk that stalls fails instead of running on.
        for _ in 0..<600 where landings.count < 10 {
            let before = horizontal(stage.simulation.motor.position)
            let landed = try run(&stage, input(move: SIMD2(0, 1), down: [.moveForward]), steps: 1)
            let covered = simd_distance(before, horizontal(stage.simulation.motor.position))
            travelled += covered
            XCTAssertLessThanOrEqual(landed.count, 1, "one step of walking covers far less than half a stride")
            for footstep in landed {
                XCTAssertEqual(footstep.speed, covered / CharacterMotor.stepSeconds, accuracy: 1e-3)
                landings.append((foot: footstep.foot, at: travelled))
            }
        }
        XCTAssertEqual(landings.count, 10)
        XCTAssertEqual(landings.map(\.foot), landings.indices.map { $0.isMultiple(of: 2) ? .right : .left })
        let step = CharacterMotor.speed(of: .walk) * CharacterMotor.stepSeconds
        // Setting off, her steps are no longer than her stride at full pace: the first foot lands within half of it.
        XCTAssertGreaterThan(landings[0].at, 0)
        XCTAssertLessThanOrEqual(landings[0].at, LegacyLocomotion.walkStride / 2 + step)
        // Once she walks at full pace, the clip plays inside its window and its stride is not shortened: from then on
        // a foot lands each half stride, give or take the ground one step covers.
        for (earlier, later) in zip(landings.dropFirst(), landings.dropFirst(2)) {
            XCTAssertEqual(later.at - earlier.at, LegacyLocomotion.walkStride / 2, accuracy: step + 1e-4,
                           "\(later.foot) at \(later.at) m")
        }
    }

    /// How far along the way each foot of the bundled rig is in every frame of its walking clip, and the frames the
    /// clip plays per second. She travels along -z in the clip's own space, so the way forward is -z.
    private func walkingFeet() throws -> (left: [Float], right: [Float], fps: Float) {
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.rig", withExtension: "json"))
        let rig = try JSONDecoder().decode(CharacterRigAnimation.self, from: Data(contentsOf: url))
        try rig.validate()
        let walking = try XCTUnwrap(rig.clips.first { $0.name == "walking" })
        let left = try XCTUnwrap(rig.bones.firstIndex { $0.name == "foot_L" })
        let right = try XCTUnwrap(rig.bones.firstIndex { $0.name == "foot_R" })
        var feet: (left: [Float], right: [Float], fps: Float) = ([], [], walking.fps)
        for frame in walking.frames {
            var world: [simd_float4x4] = []
            for (index, bone) in rig.bones.enumerated() {
                world.append((bone.parent.map { world[$0] } ?? matrix_identity_float4x4) * frame[index].matrix)
            }
            feet.left.append(-world[left].columns.3.z)
            feet.right.append(-world[right].columns.3.z)
        }
        return feet
    }

    /// The clip's stride is twice the widest the feet stand apart along the way, as the bundled clip has it.
    func testTheWalkingClipsStrideIsMeasuredFromTheBundledClip() throws {
        let feet = try walkingFeet()
        let widest = zip(feet.left, feet.right).reduce(Float(0)) { max($0, abs($1.0 - $1.1)) }
        XCTAssertEqual(2 * widest, LegacyLocomotion.walkStride, accuracy: 0.0005)
        XCTAssertEqual(Float(feet.left.count) / feet.fps, LegacyLocomotion.walkPeriod)

        let clips = try LegacyLocomotion.walkOnly()
        XCTAssertEqual(clips.clips, [try LocomotionClip(gait: .walk, stride: LegacyLocomotion.walkStride,
                                                        period: LegacyLocomotion.walkPeriod)])
        XCTAssertEqual(clips.gaitLimit, .walk)
        // At walking pace the clip plays a third faster than authored, inside the window that still looks like walking.
        let rate = CharacterMotor.speed(of: .walk) * LegacyLocomotion.walkPeriod / LegacyLocomotion.walkStride
        XCTAssertEqual(rate, 1.316, accuracy: 0.001)
        XCTAssertTrue(LocomotionClipSet.playbackRates.contains(rate))
    }

    /// A foot lands where it is furthest forward. Cycles begin where the left foot lands, so the clip is entered at
    /// the first frame in which the left foot is furthest forward, and the right foot lands where it is furthest
    /// forward in turn, as the bundled clip has it.
    func testTheWalksContactsAreTheFramesAtWhichEachFootIsFurthestForwardInTheBundledClip() throws {
        let feet = try walkingFeet()
        func furthestForward(_ foot: [Float]) -> Int {
            foot.indices.reduce(0) { foot[$1] > foot[$0] ? $1 : $0 }
        }
        let frames = feet.left.count, left = furthestForward(feet.left), right = furthestForward(feet.right)
        XCTAssertEqual(LegacyLocomotion.leftContactPhase, Float(left) / Float(frames))
        let clips = try LegacyLocomotion.walkOnly()
        XCTAssertEqual(clips.clips.map(\.rightContact), [Float((right - left + frames) % frames) / Float(frames)])
    }

    /// Looking and zooming by amounts that are not numbers leave the camera where it was.
    func testALookOrZoomThatIsNotANumberLeavesTheCameraWhereItWas() throws {
        var stage = try stage(at: CangyunWalkCheckpoint(route: .pingxi, point: gate, facing: 0))
        try run(&stage, input(look: SIMD2(0.4, -0.1), zoom: 1), steps: 1)
        let camera = stage.simulation.camera
        for look in [SIMD2<Float>(.infinity, 0), SIMD2(-.infinity, .nan), SIMD2(.nan, .infinity), SIMD2(0, -.infinity)] {
            for zoom in [Float.infinity, -.infinity, .nan] {
                try run(&stage, input(look: look, zoom: zoom), steps: 1)
                XCTAssertTrue(stage.simulation.camera.azimuth.isFinite)
                XCTAssertEqual(stage.simulation.camera.azimuth.bitPattern, camera.azimuth.bitPattern, "\(look), \(zoom)")
                XCTAssertEqual(stage.simulation.camera.elevation.bitPattern, camera.elevation.bitPattern, "\(look), \(zoom)")
                XCTAssertEqual(stage.simulation.camera.arm.bitPattern, camera.arm.bitPattern, "\(look), \(zoom)")
            }
        }
    }

    func testWithoutACheckpointSheStartsAtTheSpawnFacingAlongTheRoadAndAPlaceOffTheRouteIsRefused() throws {
        let stage = try stage()
        let route = stage.route
        let spawn = try route.restore(CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0))
        XCTAssertEqual(stage.simulation.motor.position, spawn)
        XCTAssertEqual(stage.simulation.motor.facing, 0)
        XCTAssertEqual(stage.checkpoint, CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0))

        let offRoute = CangyunWalkCheckpoint(route: .pingxi, point: CangyunWalkPoint(x: 40, distance: 0), facing: 0)
        XCTAssertThrowsError(try self.stage(at: offRoute)) { error in
            guard case CangyunWalkRoute.RouteError.invalidCheckpoint(.pingxi)? = error as? CangyunWalkRoute.RouteError else {
                return XCTFail("\(error)")
            }
            XCTAssertEqual(error.localizedDescription, "落点超出可行走范围（pingxi）")
        }
    }

    /// The first picture of the road is taken after the camera has found its place: at the spawn the boom is
    /// already pulled in short of the end of the route, as `SurfaceClearanceTests` measures it, and no time has passed.
    func testTheFirstPictureOfTheRoadAlreadyKeepsTheLensClear() throws {
        let stage = try stage()
        let soles = stage.simulation.motor.position
        let shown = stage.shown
        XCTAssertEqual(shown.steps, 0)
        XCTAssertEqual(shown.footsteps, [])
        XCTAssertEqual(stage.simulation.clock.stepCount, 0)
        XCTAssertEqual(shown.traveller.position, soles)
        XCTAssertEqual(shown.traveller.travelWeight, 0)
        XCTAssertEqual(shown.camera, stage.simulation.camera.pose)
        XCTAssertEqual(simd_distance(soles + SIMD3(0, OrbitCameraRig.pivotHeight, 0), shown.camera.eye), Self.spawnBoom,
                       accuracy: 0.0005)

        // Every frame after that is the picture the stage shows until the next one.
        var walking = stage
        let frame = try walking.advance(input(move: SIMD2(0, 1)), frameSeconds: step, directive: roaming)
        XCTAssertEqual(walking.shown, frame)
        XCTAssertEqual(frame.steps, 1)
    }
}
