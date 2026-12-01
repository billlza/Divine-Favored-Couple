import GameKernel
import simd
import XCTest

final class FirstPersonRigTests: XCTestCase {
    private typealias Rig = FirstPersonRig
    private let floor = SIMD3<Float>(0.19, 0, -0.62)

    private func rig(_ stance: Rig.Stance = .standing, facing: Float = 0, fieldOfView: Float = 50, headBob: Bool = true) throws -> Rig {
        try Rig(position: floor, facing: facing, stance: stance,
                look: try LookSettings(firstPersonFOV: fieldOfView, headBob: headBob))
    }

    /// The picture after an update that takes no time while standing still.
    private func picture(_ rig: inout Rig) throws -> CameraPose {
        try rig.update(position: floor, gaitPhase: 0, travelWeight: 0, seconds: 0, reduceMotion: false)
    }

    func testTheEyeIsAtTheHeightOfTheStanceAndTheLensIsThePlayers() throws {
        XCTAssertEqual(Rig.eyeHeight(of: .standing), 1.60)
        XCTAssertEqual(Rig.eyeHeight(of: .seated), 1.377)
        XCTAssertEqual(Rig.eyeHeight(of: .threshold), 0.46)
        XCTAssertEqual(Rig.referenceFieldOfView, 50)
        XCTAssertEqual(Rig.verticalBob, 0.006)
        XCTAssertEqual(Rig.lateralBob, 0.003)

        for stance in Rig.Stance.allCases {
            var camera = try rig(stance)
            XCTAssertEqual(camera.stance, stance)
            XCTAssertClose(camera.pose.eye, floor + SIMD3(0, Rig.eyeHeight(of: stance), 0))
            XCTAssertClose(camera.pose.target - camera.pose.eye, SIMD3(0, 0, -1), "facing 0 looks along -z")
            XCTAssertEqual(camera.pose.fieldOfView, 50)
            XCTAssertEqual(try picture(&camera), camera.pose)
        }
        XCTAssertEqual(try rig(fieldOfView: 44).pose.fieldOfView, 44)
        XCTAssertEqual(try rig(fieldOfView: 60).fieldOfView, 60)
        XCTAssertTrue(try rig().headBob)
        XCTAssertFalse(try rig(headBob: false).headBob)
        // The lens cannot be set outside 44 to 60 degrees in the first place.
        XCTAssertThrowsError(try LookSettings(firstPersonFOV: 61))
        XCTAssertThrowsError(try LookSettings(firstPersonFOV: 43))

        var side = try rig(facing: 90 * degrees)
        XCTAssertClose(try picture(&side).target - side.pose.eye, SIMD3(1, 0, 0), "a positive facing turns towards +x")
    }

    func testStandingLooksSeventyDegreesUpAndDownAndAllTheWayRound() throws {
        XCTAssertEqual(Rig.standingPitchRange.lowerBound, -70 * degrees, accuracy: 1e-6)
        XCTAssertEqual(Rig.standingPitchRange.upperBound, 70 * degrees, accuracy: 1e-6)
        var camera = try rig()
        camera.look(SIMD2(0.5, 0.25))
        XCTAssertEqual(camera.yaw, 0.5, accuracy: 1e-6)
        XCTAssertEqual(camera.pitch, 0.25, accuracy: 1e-6)
        let pose = try picture(&camera)
        XCTAssertClose(pose.target - pose.eye, SIMD3(sin(0.5) * cos(0.25), sin(0.25), -cos(0.5) * cos(0.25)))
        XCTAssertEqual(simd_distance(pose.eye, pose.target), 1, accuracy: 1e-6)

        camera.look(SIMD2(0, 5))
        XCTAssertEqual(camera.pitch, Rig.standingPitchRange.upperBound)
        camera.look(SIMD2(0, -5))
        XCTAssertEqual(camera.pitch, Rig.standingPitchRange.lowerBound)
        XCTAssertNoThrow(try picture(&camera).viewMatrix(), "the steepest view still has a horizon")

        camera.look(SIMD2(7, 0))
        XCTAssertTrue((-Float.pi...Float.pi).contains(camera.yaw))
        XCTAssertEqual(turn(from: camera.yaw, to: 7.5), 0, accuracy: 1e-5)
    }

    func testAnchoredStancesLookLessFarAndOnlyToEitherSideOfTheirSeat() throws {
        XCTAssertEqual(Rig.anchoredPitchRange.lowerBound, -55 * degrees, accuracy: 1e-6)
        XCTAssertEqual(Rig.anchoredPitchRange.upperBound, 50 * degrees, accuracy: 1e-6)
        XCTAssertEqual(Rig.anchoredYawReach, 120 * degrees, accuracy: 1e-6)
        for stance in [Rig.Stance.seated, .threshold] {
            // A seat that faces almost backwards, so that its limits lie on both sides of ±180 degrees.
            let seat = 170 * degrees
            var camera = try rig(stance, facing: seat)
            camera.look(SIMD2(0, 5))
            XCTAssertEqual(camera.pitch, Rig.anchoredPitchRange.upperBound)
            camera.look(SIMD2(0, -5))
            XCTAssertEqual(camera.pitch, Rig.anchoredPitchRange.lowerBound)

            camera.look(SIMD2(100 * degrees, 0))
            XCTAssertEqual(turn(from: seat, to: camera.yaw), 100 * degrees, accuracy: 1e-5)
            camera.look(SIMD2(100 * degrees, 0))
            XCTAssertEqual(turn(from: seat, to: camera.yaw), 120 * degrees, accuracy: 1e-5, "\(stance)")
            camera.look(SIMD2(9, 0))
            XCTAssertEqual(turn(from: seat, to: camera.yaw), 120 * degrees, accuracy: 1e-5)
            camera.look(SIMD2(-200 * degrees, 0))
            XCTAssertEqual(turn(from: seat, to: camera.yaw), -80 * degrees, accuracy: 1e-5)
            camera.look(SIMD2(-9, 0))
            XCTAssertEqual(turn(from: seat, to: camera.yaw), -120 * degrees, accuracy: 1e-5)
        }
    }

    func testTakingAStanceBringsTheViewInsideWhatItAllows() throws {
        var camera = try rig()
        camera.look(SIMD2(160 * degrees, 65 * degrees))
        camera.take(.seated, facing: 0)
        XCTAssertEqual(camera.stance, .seated)
        XCTAssertEqual(camera.yaw, 120 * degrees, accuracy: 1e-5)
        XCTAssertEqual(camera.pitch, 50 * degrees, accuracy: 1e-5)

        // Standing up keeps the view and frees it.
        camera.take(.standing, facing: 0)
        XCTAssertEqual(camera.yaw, 120 * degrees, accuracy: 1e-5)
        camera.look(SIMD2(40 * degrees, 15 * degrees))
        XCTAssertEqual(camera.yaw, 160 * degrees, accuracy: 1e-5)
        XCTAssertEqual(camera.pitch, 65 * degrees, accuracy: 1e-5)

        // A view inside the new limits is left alone; a seat facing that is not a number is not taken.
        camera.take(.standing, facing: 0)
        camera.look(SIMD2(-150 * degrees, -60 * degrees))
        camera.take(.threshold, facing: 30 * degrees)
        XCTAssertEqual(camera.yaw, 10 * degrees, accuracy: 1e-5)
        XCTAssertEqual(camera.pitch, 5 * degrees, accuracy: 1e-5)
        let before = camera
        camera.take(.seated, facing: .nan)
        camera.take(.standing, facing: .infinity)
        XCTAssertEqual(camera, before)

        // The reach of a seat is measured from where the seat faces, not from where the viewer faced before.
        var turned = try rig()
        turned.take(.seated, facing: 90 * degrees)
        turned.look(SIMD2(9, 0))
        XCTAssertEqual(turn(from: 90 * degrees, to: turned.yaw), 120 * degrees, accuracy: 1e-5)
    }

    func testAWiderLensTurnsProportionallyFaster() throws {
        for (fieldOfView, factor) in [(Float(50), Float(1)), (60, 1.2), (44, 0.88)] {
            var camera = try rig(fieldOfView: fieldOfView)
            camera.look(SIMD2(0.1, 0.05))
            XCTAssertEqual(camera.yaw, 0.1 * factor, accuracy: 1e-6, "\(fieldOfView)")
            XCTAssertEqual(camera.pitch, 0.05 * factor, accuracy: 1e-6, "\(fieldOfView)")
        }
    }

    func testTheHeadBobsSixMillimetresUpAndDownAndThreeFromSideToSide() throws {
        var camera = try rig()
        let rest = floor + SIMD3(0, 1.60, 0)
        func eye(phase: Float, weight: Float = 1, reduceMotion: Bool = false) throws -> SIMD3<Float> {
            try camera.update(position: floor, gaitPhase: phase, travelWeight: weight, seconds: 0, reduceMotion: reduceMotion).eye - rest
        }
        // Lowest as a foot lands, highest in between; leaning over the foot that carries the weight.
        XCTAssertClose(try eye(phase: 0), SIMD3(0, -0.006, 0), accuracy: 1e-6)
        XCTAssertClose(try eye(phase: 0.25), SIMD3(-0.003, 0.006, 0), accuracy: 1e-6)
        XCTAssertClose(try eye(phase: 0.5), SIMD3(0, -0.006, 0), accuracy: 1e-6)
        XCTAssertClose(try eye(phase: 0.75), SIMD3(0.003, 0.006, 0), accuracy: 1e-6)
        for step in 0..<200 {
            let offset = try eye(phase: Float(step) / 200)
            XCTAssertLessThanOrEqual(abs(offset.y), 0.006 + 1e-6)
            XCTAssertLessThanOrEqual(hypot(offset.x, offset.z), 0.003 + 1e-6)
        }
        // It grows with the walk and is not there at all while standing.
        XCTAssertClose(try eye(phase: 0.25, weight: 0.5), SIMD3(-0.0015, 0.003, 0), accuracy: 1e-6)
        XCTAssertClose(try eye(phase: 0.25, weight: 0), .zero, accuracy: 1e-7)
        XCTAssertClose(try eye(phase: 0.25, weight: 7), SIMD3(-0.003, 0.006, 0), accuracy: 1e-6)
        XCTAssertClose(try eye(phase: 0.25, weight: -3), .zero, accuracy: 1e-7)
        // The sway is to the viewer's own side, whichever way they look.
        camera.look(SIMD2(90 * degrees, 0))
        XCTAssertClose(try eye(phase: 0.75), SIMD3(0, 0.006, 0.003), accuracy: 1e-6)

        // It can be switched off, and reduced motion removes it too.
        XCTAssertClose(try eye(phase: 0.25, reduceMotion: true), .zero, accuracy: 1e-7)
        var still = try rig(headBob: false)
        let pose = try still.update(position: floor, gaitPhase: 0.25, travelWeight: 1, seconds: 0, reduceMotion: false)
        XCTAssertClose(pose.eye, rest, accuracy: 1e-7)
    }

    func testTheEyeTravelsBetweenStancesAndCutsWithReducedMotion() throws {
        var camera = try rig()
        camera.take(.seated, facing: 0)
        XCTAssertClose(camera.pose.eye, floor + SIMD3(0, 1.60, 0), "the picture changes with the next update")
        let early = try camera.update(position: floor, gaitPhase: 0, travelWeight: 0, seconds: 0.1, reduceMotion: false)
        XCTAssertEqual(early.eye.y, 1.377 + (1.60 - 1.377) * exp(Float(-0.8)), accuracy: 1e-5)
        var pose = early
        for _ in 0..<600 {
            pose = try camera.update(position: floor, gaitPhase: 0, travelWeight: 0, seconds: 1 / 120, reduceMotion: false)
        }
        XCTAssertEqual(pose.eye.y, 1.377, accuracy: 1e-5)

        camera.take(.threshold, facing: 0)
        let cut = try camera.update(position: floor, gaitPhase: 0, travelWeight: 0, seconds: 1 / 120, reduceMotion: true)
        XCTAssertEqual(cut.eye.y, 0.46, accuracy: 1e-6)
        // The eye goes where the viewer goes.
        let moved = try camera.update(position: SIMD3(1, 0.2, 2), gaitPhase: 0, travelWeight: 0, seconds: 0, reduceMotion: true)
        XCTAssertClose(moved.eye, SIMD3(1, 0.66, 2))
    }

    func testValuesThatAreNotNumbersLeaveTheCameraAsItWas() throws {
        for (position, facing) in [(SIMD3<Float>(.nan, 0, 0), Float(0)), (SIMD3(0, .infinity, 0), 0), (.zero, .nan), (.zero, -.infinity)] {
            XCTAssertThrowsError(try Rig(position: position, facing: facing, look: .defaults)) {
                XCTAssertEqual($0 as? CameraFault, .nonFiniteSubject)
            }
        }
        var camera = try rig()
        camera.look(SIMD2(0.3, 0.2))
        camera.take(.seated, facing: 0.1)
        _ = try camera.update(position: floor, gaitPhase: 0.3, travelWeight: 1, seconds: 0.05, reduceMotion: false)
        let before = camera
        for broken in [SIMD2<Float>(.infinity, 0), SIMD2(0, .nan), SIMD2(-.infinity, .infinity), .zero] {
            camera.look(broken)
            XCTAssertEqual(camera, before, "\(broken)")
        }
        for seconds: Float in [.nan, -.infinity, .infinity, -0.5] {
            let pose = try camera.update(position: SIMD3(.nan, 0, 0), gaitPhase: 0.6, travelWeight: 1, seconds: seconds, reduceMotion: false)
            XCTAssertEqual(pose, before.pose, "\(seconds)")
            XCTAssertEqual(camera, before, "\(seconds)")
        }
        let broken: [(SIMD3<Float>, Float, Float)] = [
            (SIMD3(.nan, 0, 0), 0.5, 1), (SIMD3(0, 0, .infinity), 0.5, 1), (floor, .nan, 1), (floor, 0.5, .infinity),
        ]
        for (position, phase, weight) in broken {
            XCTAssertThrowsError(try camera.update(position: position, gaitPhase: phase, travelWeight: weight, seconds: 0.01,
                                                   reduceMotion: false)) { XCTAssertEqual($0 as? CameraFault, .nonFiniteSubject) }
            XCTAssertEqual(camera, before)
        }
    }
}
