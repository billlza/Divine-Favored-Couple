import GameKernel
import simd
import XCTest

final class OrbitCameraRigTests: XCTestCase {
    private typealias Rig = OrbitCameraRig
    private let dt: Float = 1 / 120
    private let calm = Rig.Conditions()
    private let gamepad = Rig.Conditions(device: .gamepad)
    /// Nothing is in the camera's way.
    private let open: (CameraProbe) -> Float = { $0.reach }

    private func rig(at position: SIMD3<Float> = .zero, facing: Float = 0) throws -> Rig {
        try Rig(subject: Rig.Subject(position: position, facing: facing))
    }

    /// Runs `updates` updates of `seconds` each and returns the last picture.
    @discardableResult
    private func run(_ rig: inout Rig, following subject: Rig.Subject, updates: Int, seconds: Float? = nil,
                     conditions: Rig.Conditions? = nil) throws -> CameraPose {
        var pose = rig.pose
        for _ in 0..<updates {
            pose = try rig.update(following: subject, seconds: seconds ?? dt, conditions: conditions ?? calm, clearance: open)
        }
        return pose
    }

    /// The view's yaw (0 looks along -z, positive to the right) and pitch (positive up).
    private func view(_ pose: CameraPose) -> (yaw: Float, pitch: Float) {
        let forward = simd_normalize(pose.target - pose.eye)
        return (atan2(forward.x, -forward.z), asin(forward.y))
    }

    private func levelDistance(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float {
        hypot(a.x - b.x, a.z - b.z)
    }

    // MARK: - Defaults

    func testTheRigStartsBehindTheTravellerWithTheSpecifiedNumbers() throws {
        XCTAssertEqual(Rig.pivotHeight, 1.38)
        XCTAssertEqual(Rig.shoulderOffset, 0.28)
        XCTAssertEqual(Rig.defaultArm, 3.4)
        XCTAssertEqual(Rig.armRange, 2.0...5.5)
        XCTAssertEqual(Rig.defaultElevation, 8 * degrees, accuracy: 1e-6)
        XCTAssertEqual(Rig.elevationRange.lowerBound, -35 * degrees, accuracy: 1e-6)
        XCTAssertEqual(Rig.elevationRange.upperBound, 60 * degrees, accuracy: 1e-6)
        XCTAssertEqual(Rig.fieldOfView, 50)
        XCTAssertEqual(Rig.sprintFieldOfView, 4)
        XCTAssertEqual(Rig.levelFollowRate, 18)
        XCTAssertEqual(Rig.verticalFollowRate, 10)
        XCTAssertEqual(Rig.maximumLag, 0.6)
        XCTAssertEqual(Rig.releaseSpeed, 3)
        XCTAssertEqual(Rig.cameraRadius, 0.2)
        XCTAssertEqual(Rig.recentreSeconds, 0.35)
        XCTAssertEqual(Rig.autoRecentreDelay, 1.2)
        XCTAssertEqual(Rig.autoRecentreRate, 25 * degrees, accuracy: 1e-6)
        XCTAssertEqual(Rig.zoomPerNotch, 0.12)
        XCTAssertEqual(Rig.shotBlendRate, 10)
        XCTAssertEqual(Rig.fieldOfViewRate, 6)

        // Facing -z: the camera is at +z, up and to the right of her, looking down at her right shoulder.
        var behind = try rig()
        XCTAssertEqual(behind.azimuth, 0)
        XCTAssertEqual(behind.elevation, Rig.defaultElevation)
        XCTAssertEqual(behind.arm, 3.4)
        let lift = 3.4 * sin(8 * degrees), back = 3.4 * cos(8 * degrees)
        XCTAssertClose(behind.pose.target, SIMD3(0.28, 1.38, 0))
        XCTAssertClose(behind.pose.eye, SIMD3(0.28, 1.38 + lift, back))
        XCTAssertEqual(behind.pose.fieldOfView, 50)
        XCTAssertEqual(view(behind.pose).yaw, 0, accuracy: 1e-5)
        XCTAssertEqual(view(behind.pose).pitch, -8 * degrees, accuracy: 1e-5)
        let first = behind.pose
        XCTAssertClose(try run(&behind, following: .init(position: .zero, facing: 0), updates: 30).eye, first.eye)
        XCTAssertClose(behind.pose.target, first.target)

        // Facing +x: behind her is -x, and her right is +z.
        let side = try rig(at: SIMD3(5, 2, -1), facing: 90 * degrees)
        XCTAssertEqual(side.azimuth, -90 * degrees, accuracy: 1e-6)
        XCTAssertClose(side.pose.target, SIMD3(5, 3.38, -0.72))
        XCTAssertClose(side.pose.eye, SIMD3(5 - back, 3.38 + lift, -0.72))
    }

    // MARK: - Looking and zooming

    func testLookingTurnsTheViewAndStopsAtTheElevationLimits() throws {
        let subject = Rig.Subject(position: .zero, facing: 0)
        var camera = try rig()
        camera.look(SIMD2(0.3, 0))
        XCTAssertEqual(camera.azimuth, -0.3, accuracy: 1e-6, "turning the view right carries the camera round to the left")
        XCTAssertEqual(view(try run(&camera, following: subject, updates: 1)).yaw, 0.3, accuracy: 1e-4)

        camera.look(SIMD2(0, 0.2))
        XCTAssertEqual(camera.elevation, 8 * degrees - 0.2, accuracy: 1e-6, "looking up lowers the camera")
        XCTAssertEqual(view(try run(&camera, following: subject, updates: 1)).pitch, 0.2 - 8 * degrees, accuracy: 1e-4)

        camera.look(SIMD2(0, -5))
        XCTAssertEqual(camera.elevation, Rig.elevationRange.upperBound)
        camera.look(SIMD2(0, 5))
        XCTAssertEqual(camera.elevation, Rig.elevationRange.lowerBound)
        XCTAssertEqual(view(try run(&camera, following: subject, updates: 1)).pitch, 35 * degrees, accuracy: 1e-4)

        camera.look(SIMD2(40, 0))
        XCTAssertTrue((-Float.pi...Float.pi).contains(camera.azimuth))
        XCTAssertEqual(turn(from: camera.azimuth, to: -40.3), 0, accuracy: 1e-4)

        let before = camera
        for broken in [SIMD2<Float>(.infinity, 0), SIMD2(0, -.infinity), SIMD2(.nan, 0.1), SIMD2(0.1, .nan), .zero] {
            camera.look(broken)
            XCTAssertEqual(camera, before, "\(broken)")
            XCTAssertEqual(camera.azimuth.bitPattern, before.azimuth.bitPattern)
            XCTAssertEqual(camera.elevation.bitPattern, before.elevation.bitPattern)
        }
        XCTAssertTrue(camera.azimuth.isFinite)
    }

    func testZoomMovesAlongTheBoomBetweenTwoAndFiveAndAHalfMetres() throws {
        let subject = Rig.Subject(position: .zero, facing: 0)
        var camera = try rig()
        camera.zoom(1)
        XCTAssertEqual(camera.arm, 3.4 * exp(-Rig.zoomPerNotch), accuracy: 1e-6)
        XCTAssertLessThan(camera.arm, 3.4, "a positive notch moves closer")
        let closer = try run(&camera, following: subject, updates: 1)
        XCTAssertEqual(simd_distance(closer.eye, closer.target), camera.arm, accuracy: 1e-5)
        camera.zoom(-2)
        XCTAssertEqual(camera.arm, 3.4 * exp(Rig.zoomPerNotch), accuracy: 1e-5)

        camera.zoom(-100)
        XCTAssertEqual(camera.arm, 5.5)
        camera.zoom(-1e9)
        XCTAssertEqual(camera.arm, 5.5)
        camera.zoom(100)
        XCTAssertEqual(camera.arm, 2.0)
        camera.zoom(1e9)
        XCTAssertEqual(camera.arm, 2.0)
        let before = camera
        for broken: Float in [.nan, .infinity, -.infinity, 0] {
            camera.zoom(broken)
            XCTAssertEqual(camera, before, "\(broken)")
        }
    }

    // MARK: - Recentring

    func testAHalfTurnRecentreTravelsRoundTheTravellerAtAConstantDistance() throws {
        let position = SIMD3<Float>(2, 0, -3)
        for seconds: Float in [1 / 60, 1 / 120] {
            var camera = try rig(at: position)
            camera.zoom(-log(4.65 / cos(8 * degrees) / 3.4) / Rig.zoomPerNotch)
            XCTAssertEqual(camera.arm * cos(camera.elevation), 4.65, accuracy: 1e-5)

            // She has turned to face the camera, and the player asks for it behind her again.
            let turned = Rig.Subject(position: position, facing: .pi)
            camera.recentre()
            var previous = camera.azimuth, direction: Float = 0, travelled: Float = 0
            for update in 1...120 {
                let pose = try camera.update(following: turned, seconds: seconds, conditions: calm, clearance: open)
                XCTAssertEqual(levelDistance(pose.eye, pose.target), 4.65, accuracy: 0.001, "update \(update) at \(seconds)")
                XCTAssertEqual(levelDistance(pose.eye, position), hypot(4.65, 0.28), accuracy: 0.001, "update \(update)")
                let step = turn(from: previous, to: camera.azimuth)
                if step != 0 {
                    if direction == 0 { direction = step.sign == .minus ? -1 : 1 }
                    XCTAssertGreaterThan(step * direction, 0, "the camera never turns back, update \(update)")
                }
                travelled += abs(step)
                previous = camera.azimuth
            }
            XCTAssertEqual(travelled, .pi, accuracy: 1e-3)
            XCTAssertEqual(abs(camera.azimuth), .pi, accuracy: 1e-6)
            XCTAssertLessThan(camera.pose.eye.z, position.z - 4)
            XCTAssertEqual(camera.elevation, Rig.defaultElevation)
        }
    }

    func testAManualRecentreTakesAThirdOfASecondAndEndsExactlyBehind() throws {
        let subject = Rig.Subject(position: .zero, facing: 0.7)
        var camera = try rig(facing: 0.7)
        camera.look(SIMD2(-1, -22 * degrees))
        let behind = -Float(0.7)
        XCTAssertEqual(turn(from: behind, to: camera.azimuth), 1, accuracy: 1e-5)
        XCTAssertEqual(camera.elevation, 30 * degrees, accuracy: 1e-5)

        camera.recentre()
        try run(&camera, following: subject, updates: 10)
        // The move starts gently: after 10 of its 42 steps, 14% of the turn is done, not 24%.
        XCTAssertEqual(turn(from: behind, to: camera.azimuth), 1 - 0.1431, accuracy: 0.005)
        try run(&camera, following: subject, updates: 11)
        // Half way through the time, half of the turn is done, and the elevation comes along.
        XCTAssertEqual(turn(from: behind, to: camera.azimuth), 0.5, accuracy: 0.01)
        XCTAssertEqual(camera.elevation, 19 * degrees, accuracy: 0.01)
        try run(&camera, following: subject, updates: 19)
        XCTAssertNotEqual(camera.azimuth, behind, "40 steps are a little short of 0.35 s")
        try run(&camera, following: subject, updates: 3)
        XCTAssertEqual(camera.azimuth, behind)
        XCTAssertEqual(camera.elevation, Rig.defaultElevation)
        let settled = camera
        try run(&camera, following: subject, updates: 60)
        XCTAssertEqual(camera.azimuth, settled.azimuth)

        // Touching the view takes the camera back from the recentre.
        camera.look(SIMD2(-1, 0))
        camera.recentre()
        try run(&camera, following: subject, updates: 10)
        camera.look(SIMD2(0.05, 0))
        let taken = camera.azimuth
        try run(&camera, following: subject, updates: 60)
        XCTAssertEqual(camera.azimuth, taken)

        // The move ends behind a traveller who went on turning while it lasted.
        camera.recentre()
        var facing: Float = 0.7
        var behindHer: [Float] = []
        for _ in 0..<50 {
            facing += 0.01
            try run(&camera, following: .init(position: .zero, facing: facing), updates: 1)
            behindHer.append(-facing)
        }
        // 0.35 s are 42 steps: the move ended exactly behind where she faced then, and the camera stayed there.
        XCTAssertTrue(camera.azimuth == behindHer[41] || camera.azimuth == behindHer[42],
                      "\(camera.azimuth) is neither \(behindHer[41]) nor \(behindHer[42])")

        // Across the seam at ±180 degrees the camera takes the short way round: half a radian, not almost six.
        var seam = try rig(facing: -3)
        seam.look(SIMD2(-0.5, 0))
        XCTAssertEqual(turn(from: 3, to: seam.azimuth), 0.5, accuracy: 1e-5)
        seam.recentre()
        try run(&seam, following: .init(position: .zero, facing: -3), updates: 21)
        XCTAssertEqual(turn(from: 3, to: seam.azimuth), 0.25, accuracy: 0.01)

        // With reduced motion the recentre is a cut.
        var reduced = try rig(facing: 0.7)
        reduced.look(SIMD2(2, 0.3))
        reduced.recentre()
        try run(&reduced, following: subject, updates: 1, conditions: Rig.Conditions(reduceMotion: true))
        XCTAssertEqual(reduced.azimuth, behind)
        XCTAssertEqual(reduced.elevation, Rig.defaultElevation)
    }

    func testOnlyAGamepadDriftsBackBehindAMovingTravellerAfterAQuietSpell() throws {
        let moving = Rig.Subject(position: .zero, facing: 0, isMoving: true)
        func offset() throws -> Rig {
            var camera = try rig()
            camera.look(SIMD2(-1, 0))
            XCTAssertEqual(camera.azimuth, 1, accuracy: 1e-6)
            return camera
        }

        var drifting = try offset()
        try run(&drifting, following: moving, updates: 140, conditions: gamepad)
        XCTAssertEqual(drifting.azimuth, 1, accuracy: 1e-6, "nothing happens during the first 1.2 s")
        try run(&drifting, following: moving, updates: 124, conditions: gamepad)
        // One second of drifting at 25 degrees per second.
        XCTAssertEqual(drifting.azimuth, 1 - 25 * degrees, accuracy: 0.01)
        try run(&drifting, following: moving, updates: 600, conditions: gamepad)
        XCTAssertEqual(drifting.azimuth, 0, "it stops exactly behind her")
        XCTAssertEqual(drifting.elevation, Rig.defaultElevation)
        // Once it is there it is at rest: nothing in it goes on counting.
        var sooner = try offset()
        try run(&sooner, following: moving, updates: 500, conditions: gamepad)
        XCTAssertEqual(sooner, drifting)

        // An update that reaches past the quiet spell drifts only for the part of it that lies beyond.
        var coarse = try offset()
        try run(&coarse, following: moving, updates: 1, seconds: 0.7, conditions: gamepad)
        XCTAssertEqual(coarse.azimuth, 1, accuracy: 1e-6)
        try run(&coarse, following: moving, updates: 1, seconds: 1.0, conditions: gamepad)
        XCTAssertEqual(coarse.azimuth, 1 - 12.5 * degrees, accuracy: 1e-4)

        // Not with a mouse, not when switched off, not with reduced motion, not while she stands.
        let still = Rig.Subject(position: .zero, facing: 0)
        let cases: [(Rig.Subject, Rig.Conditions)] = [
            (moving, Rig.Conditions(device: .keyboardMouse)),
            (moving, Rig.Conditions(device: .gamepad, autoRecentre: false)),
            (moving, Rig.Conditions(device: .gamepad, reduceMotion: true)),
            (still, gamepad),
        ]
        for (subject, conditions) in cases {
            var camera = try offset()
            let before = camera.azimuth
            try run(&camera, following: subject, updates: 600, conditions: conditions)
            XCTAssertEqual(camera.azimuth, before, "\(conditions) moving \(subject.isMoving)")
        }

        // Standing still or touching the view starts the quiet spell afresh.
        var interrupted = try offset()
        try run(&interrupted, following: moving, updates: 130, conditions: gamepad)
        try run(&interrupted, following: still, updates: 1, conditions: gamepad)
        try run(&interrupted, following: moving, updates: 130, conditions: gamepad)
        XCTAssertEqual(interrupted.azimuth, 1, accuracy: 1e-6)
        interrupted.look(SIMD2(0.01, 0))
        let touched = interrupted.azimuth
        try run(&interrupted, following: moving, updates: 130, conditions: gamepad)
        XCTAssertEqual(interrupted.azimuth, touched)
        try run(&interrupted, following: moving, updates: 60, conditions: gamepad)
        XCTAssertLessThan(interrupted.azimuth, touched)

        // A recentre the player asks for is a hand on the camera too: the quiet spell starts afresh after it.
        var asked = try offset()
        try run(&asked, following: moving, updates: 200, conditions: gamepad)
        XCTAssertLessThan(asked.azimuth, 0.9, "it was drifting")
        asked.recentre()
        try run(&asked, following: moving, updates: 43, conditions: gamepad)
        XCTAssertEqual(asked.azimuth, 0)
        let turned = Rig.Subject(position: .zero, facing: 1, isMoving: true)
        try run(&asked, following: turned, updates: 140, conditions: gamepad)
        XCTAssertEqual(asked.azimuth, 0, "nothing happens during the first 1.2 s after it")
        try run(&asked, following: turned, updates: 30, conditions: gamepad)
        XCTAssertLessThan(asked.azimuth, 0)
    }

    // MARK: - Following

    func testThePivotFollowsOnSpringsAndNeverTrailsByMoreThanSixtyCentimetres() throws {
        // A sideways and upward jump of 0.3 m each: the level spring (18 rad/s) closes faster than the vertical (10 rad/s).
        let jumped = Rig.Subject(position: SIMD3(0.3, 0.3, 0), facing: 0)
        let levelLeft = 0.3 * (1 + 1.8) * exp(Float(-1.8)), heightLeft = 0.3 * 2 * exp(Float(-1))
        var stepped = try rig()
        let late = try run(&stepped, following: jumped, updates: 12)
        XCTAssertEqual(0.3 + 0.28 - late.target.x, levelLeft, accuracy: 1e-3)
        XCTAssertEqual(0.3 + 1.38 - late.target.y, heightLeft, accuracy: 1e-3)
        // The springs are integrated exactly, so one long update lands where twelve short ones do.
        var leapt = try rig()
        let once = try run(&leapt, following: jumped, updates: 1, seconds: 0.1)
        XCTAssertClose(once.target, late.target, accuracy: 1e-4)
        try run(&stepped, following: jumped, updates: 240)
        XCTAssertClose(stepped.pose.target, SIMD3(0.58, 1.68, 0), accuracy: 1e-4)

        // Behind a steady jog the pivot trails by about twice the speed over the spring's rate.
        var trailing = try rig()
        var position = SIMD3<Float>.zero
        for _ in 0..<360 {
            position.z -= 3.3 * dt
            try run(&trailing, following: .init(position: position, facing: 0, isMoving: true), updates: 1)
        }
        let lag = trailing.pose.target.z - position.z
        XCTAssertEqual(lag, 2 * 3.3 / 18, accuracy: 0.03)

        // However far she gets ahead, the pivot is never more than 0.6 m behind.
        var left = try rig()
        let far = Rig.Subject(position: SIMD3(6, 1, -8), facing: 0)
        let caught = try run(&left, following: far, updates: 1)
        XCTAssertLessThanOrEqual(simd_distance(caught.target, far.position + SIMD3(0.28, 1.38, 0)), 0.6 + 1e-4)
        for _ in 0..<200 {
            position.z -= 9 * dt
            let pose = try run(&trailing, following: .init(position: position, facing: 0, isMoving: true), updates: 1)
            XCTAssertLessThanOrEqual(simd_distance(pose.target, position + SIMD3(0.28, 1.38, 0)), 0.6 + 1e-4)
        }
        XCTAssertGreaterThan(trailing.pose.target.z - position.z, 0.55, "at that pace the limit is what holds it")
    }

    // MARK: - Collision

    func testTheBoomShortensAtOnceKeepsTheLensClearAndLetsOutAtThreeMetresPerSecond() throws {
        let still = Rig.Subject(position: .zero, facing: 0)
        let axis = SIMD3<Float>(0, 1.38, 0)
        var camera = try rig()
        let free = try run(&camera, following: still, updates: 1)
        let boom = simd_distance(free.eye, axis)
        XCTAssertEqual(boom, (3.4 * 3.4 + 0.28 * 0.28).squareRoot(), accuracy: 1e-5)

        // Something two metres out along the boom.
        var probes: [CameraProbe] = []
        let blocked = try camera.update(following: still, seconds: dt, conditions: calm) { probe in
            probes.append(probe)
            return min(probe.reach, 2)
        }
        XCTAssertEqual(probes.count, 1)
        XCTAssertClose(probes[0].origin, axis, "the way is measured from her own axis")
        XCTAssertEqual(simd_length(probes[0].direction), 1, accuracy: 1e-6)
        XCTAssertClose(axis + probes[0].direction * boom, free.eye)
        XCTAssertEqual(probes[0].reach, boom + 0.2, accuracy: 1e-5)
        XCTAssertEqual(simd_distance(blocked.eye, axis), 1.8, accuracy: 1e-5, "at once, and a lens radius short of the obstacle")
        XCTAssertClose(blocked.eye, axis + probes[0].direction * 1.8)
        XCTAssertClose(blocked.target - blocked.eye, free.target - free.eye, "the picture keeps its direction")
        XCTAssertEqual(blocked.fieldOfView, 50)

        // The way is clear again: 2.5 cm more boom every 1/120 s.
        var length: Float = 1.8
        var updates = 0
        while length < boom, updates < 80 {
            let pose = try run(&camera, following: still, updates: 1)
            let now = simd_distance(pose.eye, axis)
            XCTAssertEqual(now, min(boom, length + 3 * dt), accuracy: 1e-5, "update \(updates)")
            length = now
            updates += 1
        }
        XCTAssertEqual(updates, 65, "1.61 m at 3 m/s")
        XCTAssertClose(camera.pose.eye, free.eye)
        XCTAssertClose(camera.pose.target, free.target)

        // While letting out, something nearer pulls it in again at once.
        _ = try camera.update(following: still, seconds: dt, conditions: calm) { _ in 1.5 }
        try run(&camera, following: still, updates: 4)
        let nearer = try camera.update(following: still, seconds: dt, conditions: calm) { _ in 1.0 }
        XCTAssertEqual(simd_distance(nearer.eye, axis), 0.8, accuracy: 1e-5)
    }

    func testTheLensRadiusIsKeptOnEverySideOfTheLimit() throws {
        let still = Rig.Subject(position: .zero, facing: 0)
        let axis = SIMD3<Float>(0, 1.38, 0)
        let boom = (Float(3.4) * 3.4 + 0.28 * 0.28).squareRoot()
        func eyeDistance(free: @escaping (CameraProbe) -> Float) throws -> Float {
            var camera = try rig()
            return simd_distance(try camera.update(following: still, seconds: dt, conditions: calm, clearance: free).eye, axis)
        }
        // Room for the boom and the radius: untouched. A little less: shortened by exactly what is missing.
        XCTAssertEqual(try eyeDistance { $0.reach }, boom, accuracy: 1e-5)
        XCTAssertEqual(try eyeDistance { _ in .infinity }, boom, accuracy: 1e-5)
        XCTAssertEqual(try eyeDistance { $0.reach - 0.05 }, boom - 0.05, accuracy: 1e-5)
        XCTAssertEqual(try eyeDistance { $0.reach - 0.2 }, boom - 0.2, accuracy: 1e-5)
        XCTAssertEqual(try eyeDistance { _ in 0.75 }, 0.55, accuracy: 1e-5)
        // Less room than the lens needs: it ends up on her axis and no further.
        XCTAssertEqual(try eyeDistance { _ in 0.2 }, 0, accuracy: 1e-5)
        XCTAssertEqual(try eyeDistance { _ in 0.05 }, 0, accuracy: 1e-5)
        XCTAssertEqual(try eyeDistance { _ in 0 }, 0, accuracy: 1e-5)

        // An answer that is no distance is a fault, and the camera stays as it was: in the middle of a
        // recentre, trailing a traveller who sprints, nothing of the refused update is kept.
        var camera = try rig()
        camera.look(SIMD2(0.8, 0.2))
        camera.recentre()
        let running = Rig.Subject(position: SIMD3(0.4, 0, -1), facing: 0.3, isMoving: true, isSprinting: true)
        try run(&camera, following: running, updates: 3)
        let before = camera
        for broken: Float in [.nan, -0.01, -.infinity] {
            XCTAssertThrowsError(try camera.update(following: running, seconds: dt, conditions: calm) { _ in broken }, "\(broken)") {
                XCTAssertEqual($0 as? CameraFault, .invalidClearance)
            }
            XCTAssertEqual(camera, before)
        }
    }

    // MARK: - Shots

    func testTheDialogueShotTakesThePictureAndGivesItBackUntouched() throws {
        let player = SIMD3<Float>(1.5, 0, -2), facing: Float = 0.3
        let subject = Rig.Subject(position: player, facing: facing)
        var camera = try rig(at: player, facing: facing)
        camera.look(SIMD2(0.4, -0.1))
        camera.zoom(-1.5)
        let follow = try run(&camera, following: subject, updates: 2)
        let held = (camera.azimuth, camera.elevation, camera.arm)
        let untouched = camera

        camera.frame(.dialogue)
        let partial = try run(&camera, following: subject, updates: 1, seconds: 0.1)
        // One step of 0.1 s at 10 per second covers 1 - 1/e of the way.
        XCTAssertEqual(partial.fieldOfView, 50 - 5 * (1 - exp(Float(-1))), accuracy: 1e-4)
        func bearing(_ pose: CameraPose) -> Float { atan2(pose.eye.x - player.x, pose.eye.z - player.z) }
        var pose = partial
        var swept = abs(turn(from: bearing(follow), to: bearing(partial)))
        for _ in 0..<200 {
            let before = bearing(pose)
            pose = try run(&camera, following: subject, updates: 1)
            swept += abs(turn(from: before, to: bearing(pose)))
            XCTAssertGreaterThan(levelDistance(pose.eye, player), 1.25, "the camera goes round her, not through her")
        }
        // From 0.4 rad left of her back to 0.46 rad past her front is 2.28 rad the short way and 4 rad the long way.
        XCTAssertEqual(swept, 2 * .pi - 4, accuracy: 0.15)
        let lens = OrbitShot.dialogue.pose(around: player, facing: facing)
        XCTAssertClose(pose.eye, lens.eye, accuracy: 1e-4)
        XCTAssertClose(pose.target, lens.target, accuracy: 1e-4)
        XCTAssertEqual(pose.fieldOfView, 45)
        XCTAssertEqual(simd_distance(pose.eye, pose.target), 1.27, accuracy: 0.035)

        // While the shot has the picture the player's hand is not on the camera, and it does not drift
        // back behind her either, however long she walks with a gamepad in her hands.
        camera.frame(.dialogue)
        camera.look(SIMD2(1, 1))
        camera.zoom(3)
        camera.recentre()
        pose = try run(&camera, following: subject, updates: 60, conditions: gamepad)
        XCTAssertClose(pose.eye, lens.eye, accuracy: 1e-4, "asking for the shot it already has does not start it again")
        let walking = Rig.Subject(position: player, facing: facing, isMoving: true)
        pose = try run(&camera, following: walking, updates: 200, conditions: gamepad)
        XCTAssertClose(pose.eye, lens.eye, accuracy: 1e-4)
        XCTAssertEqual(camera.azimuth.bitPattern, held.0.bitPattern)
        XCTAssertEqual(camera.elevation.bitPattern, held.1.bitPattern)
        XCTAssertEqual(camera.arm.bitPattern, held.2.bitPattern)

        // Handing it back is a blend as well, and returns to exactly where the follow camera was left.
        camera.frame(nil)
        camera.frame(nil)
        let leaving = try run(&camera, following: subject, updates: 1, seconds: 0.1)
        XCTAssertEqual(leaving.fieldOfView, 45 + 5 * (1 - exp(Float(-1))), accuracy: 1e-4)
        pose = try run(&camera, following: subject, updates: 200)
        XCTAssertClose(pose.eye, follow.eye, accuracy: 1e-5)
        XCTAssertClose(pose.target, follow.target, accuracy: 1e-5)
        XCTAssertEqual(pose.fieldOfView, 50)
        XCTAssertEqual(camera.azimuth.bitPattern, held.0.bitPattern)
        XCTAssertEqual(camera.elevation.bitPattern, held.1.bitPattern)
        XCTAssertEqual(camera.arm.bitPattern, held.2.bitPattern)
        XCTAssertEqual(camera, untouched, "nothing of the shot is left in the camera")
        // And the hand is back on it, even before the blend has finished.
        camera.frame(.dialogue)
        try run(&camera, following: subject, updates: 200)
        camera.frame(nil)
        camera.look(SIMD2(0.1, 0))
        XCTAssertEqual(camera.azimuth, held.0 - 0.1, accuracy: 1e-6)

        // A shot ends a recentre that was under way, and the camera is given back where it stood then.
        var turning = try rig(at: player, facing: facing)
        turning.look(SIMD2(1, 0))
        turning.recentre()
        try run(&turning, following: subject, updates: 10)
        let reached = turning.azimuth
        XCTAssertNotEqual(reached, -facing)
        turning.frame(.dialogue)
        try run(&turning, following: subject, updates: 100)
        turning.frame(nil)
        try run(&turning, following: subject, updates: 100)
        XCTAssertEqual(turning.azimuth.bitPattern, reached.bitPattern)
    }

    // MARK: - Reduced motion

    func testReducedMotionCutsBetweenShotsAndKeepsTheLensStill() throws {
        let player = SIMD3<Float>(1.5, 0, -2), facing: Float = 0.3
        let subject = Rig.Subject(position: player, facing: facing)
        let reduced = Rig.Conditions(device: .gamepad, reduceMotion: true)
        var camera = try rig(at: player, facing: facing)
        let follow = try run(&camera, following: subject, updates: 1, conditions: reduced)
        camera.frame(.dialogue)
        let cut = try run(&camera, following: subject, updates: 1, conditions: reduced)
        let lens = OrbitShot.dialogue.pose(around: player, facing: facing)
        XCTAssertClose(cut.eye, lens.eye)
        XCTAssertClose(cut.target, lens.target)
        XCTAssertEqual(cut.fieldOfView, 45)
        camera.frame(nil)
        let back = try run(&camera, following: subject, updates: 1, conditions: reduced)
        XCTAssertClose(back.eye, follow.eye)
        XCTAssertEqual(back.fieldOfView, 50)

        // Sprinting widens the lens by four degrees, and narrows it again afterwards.
        let sprinting = Rig.Subject(position: player, facing: facing, isMoving: true, isSprinting: true)
        var lively = try rig(at: player, facing: facing)
        let early = try run(&lively, following: sprinting, updates: 12)
        XCTAssertEqual(early.fieldOfView, 50 + 4 * (1 - exp(Float(-0.6))), accuracy: 1e-3, "it eases in at 6 per second")
        XCTAssertEqual(try run(&lively, following: sprinting, updates: 360).fieldOfView, 54, accuracy: 0.01)
        XCTAssertEqual(try run(&lively, following: subject, updates: 360).fieldOfView, 50, accuracy: 0.01)

        // With reduced motion it never moves, and switching the option on stills it at once.
        var steady = try rig(at: player, facing: facing)
        for _ in 0..<120 {
            XCTAssertEqual(try run(&steady, following: sprinting, updates: 1, conditions: reduced).fieldOfView, 50)
        }
        try run(&lively, following: sprinting, updates: 120)
        XCTAssertGreaterThan(lively.pose.fieldOfView, 53)
        XCTAssertEqual(try run(&lively, following: sprinting, updates: 1, conditions: reduced).fieldOfView, 50)
    }

    // MARK: - Broken input

    func testDurationsAndSubjectsThatAreNotNumbersLeaveTheCameraAsItWas() throws {
        for subject in [Rig.Subject(position: SIMD3(.nan, 0, 0), facing: 0), .init(position: SIMD3(0, .infinity, 0), facing: 0),
                        .init(position: .zero, facing: .nan), .init(position: SIMD3(0, 0, -.infinity), facing: 1)] {
            XCTAssertThrowsError(try Rig(subject: subject)) { XCTAssertEqual($0 as? CameraFault, .nonFiniteSubject) }
        }
        let moving = Rig.Subject(position: SIMD3(1, 0, -4), facing: 0.2, isMoving: true, isSprinting: true)
        var camera = try rig()
        camera.look(SIMD2(0.3, 0.1))
        camera.recentre()
        try run(&camera, following: moving, updates: 5, conditions: gamepad)
        let before = camera
        for seconds: Float in [.nan, -.infinity, .infinity, -0.01, .signalingNaN] {
            // The clearance is not even asked.
            let pose = try camera.update(following: moving, seconds: seconds, conditions: gamepad) { _ in .nan }
            XCTAssertEqual(pose, before.pose, "\(seconds)")
            XCTAssertEqual(camera, before, "\(seconds)")
        }
        for subject in [Rig.Subject(position: SIMD3(.nan, 0, 0), facing: 0), .init(position: moving.position, facing: .infinity)] {
            XCTAssertThrowsError(try camera.update(following: subject, seconds: dt, conditions: gamepad, clearance: open)) {
                XCTAssertEqual($0 as? CameraFault, .nonFiniteSubject)
            }
            XCTAssertEqual(camera, before)
        }
        // A frame that took no time moves nothing either.
        XCTAssertEqual(try camera.update(following: moving, seconds: 0, conditions: gamepad, clearance: open), before.pose)
        XCTAssertEqual(camera.azimuth, before.azimuth)
    }

    func testAnIntervalOfAnyLengthLeavesTheCameraAtRestBehindWhatItFollows() throws {
        let far = Rig.Subject(position: SIMD3(40, 3, -70), facing: 2, isMoving: true, isSprinting: true)
        for seconds: Float in [30, 1e6, 1e30, .greatestFiniteMagnitude] {
            var camera = try rig()
            camera.look(SIMD2(1, 0.2))
            camera.recentre()
            try run(&camera, following: .init(position: SIMD3(0, 0, -1), facing: 0, isMoving: true), updates: 3, conditions: gamepad)
            let pose = try camera.update(following: far, seconds: seconds, conditions: gamepad) { _ in 1 }
            let expected = try Rig(subject: far).pose
            XCTAssertClose(pose.target - pose.eye, expected.target - expected.eye, accuracy: 1e-4, "\(seconds)")
            XCTAssertEqual(turn(from: camera.azimuth, to: -2), 0, accuracy: 1e-6, "\(seconds)")
            XCTAssertEqual(camera.elevation, Rig.defaultElevation)
            // The pivot has caught up, and the obstacle one metre out still holds the lens 0.8 m from her axis.
            XCTAssertEqual(simd_distance(pose.eye, far.position + SIMD3(0, 1.38, 0)), 0.8, accuracy: 1e-4, "\(seconds)")
            XCTAssertEqual(pose.fieldOfView, 54, accuracy: 1e-3, "\(seconds)")
            // And it goes on working afterwards.
            let next = try camera.update(following: far, seconds: dt, conditions: gamepad, clearance: open)
            XCTAssertTrue(next.eye.x.isFinite && next.eye.y.isFinite && next.eye.z.isFinite)
            XCTAssertEqual(simd_distance(next.eye, far.position + SIMD3(0, 1.38, 0)), 0.8 + 3 * dt, accuracy: 1e-4)
        }
    }

    func testAShorterBoomIsNeverShortenedByMoreThanItsLength() throws {
        // The follow camera is squeezed against something right behind her, then the picture cuts to the close lens in the open.
        let subject = Rig.Subject(position: .zero, facing: 0)
        let cut = Rig.Conditions(reduceMotion: true)
        var camera = try rig()
        let squeezed = try camera.update(following: subject, seconds: dt, conditions: cut) { _ in 0.5 }
        XCTAssertEqual(simd_distance(squeezed.eye, SIMD3(0, 1.38, 0)), 0.3, accuracy: 1e-5)
        camera.frame(.dialogue)
        let lens = OrbitShot.dialogue.pose(around: .zero, facing: 0)
        let axis = SIMD3<Float>(0, 1.52, 0)
        let boom = simd_distance(lens.eye, axis)
        var previous: Float = 0
        for update in 0..<60 {
            let pose = try camera.update(following: subject, seconds: dt, conditions: cut, clearance: open)
            let along = simd_dot(pose.eye - axis, simd_normalize(lens.eye - axis))
            XCTAssertEqual(simd_distance(pose.eye, axis), along, accuracy: 1e-5, "the lens stays on its boom, update \(update)")
            XCTAssertEqual(along, min(boom, Float(update + 1) * 3 * dt), accuracy: 1e-4, "update \(update)")
            XCTAssertGreaterThanOrEqual(along, previous)
            previous = along
        }
        XCTAssertClose(camera.pose.eye, lens.eye)
    }

    func testAShotWhoseLensStandsOnTheAxisHasNoBoomToClear() throws {
        let subject = Rig.Subject(position: SIMD3(2, 0, 1), facing: 0)
        var camera = try rig(at: subject.position)
        camera.frame(try OrbitShot(yawOffset: 0, distance: 0, eyeHeight: 1.5, targetHeight: 1.5, eyeShift: 0,
                                   targetShift: 1, fieldOfView: 40))
        var asked = 0
        let pose = try camera.update(following: subject, seconds: dt, conditions: Rig.Conditions(reduceMotion: true)) { _ in
            asked += 1
            return .nan
        }
        XCTAssertEqual(asked, 0)
        XCTAssertClose(pose.eye, SIMD3(2, 1.5, 1))
        XCTAssertClose(pose.target, SIMD3(3, 1.5, 1))
        XCTAssertEqual(pose.fieldOfView, 40)
    }
}
