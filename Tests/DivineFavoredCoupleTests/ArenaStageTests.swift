import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class ArenaStageTests: XCTestCase {
    private let still = OrbitCameraRig.Subject(position: SIMD3(0.4, 0, -1.2), facing: 0)

    private func lookingAround(_ look: SIMD2<Float> = .zero, zoom: Float = 0) -> InputFrame {
        var frame = InputFrame(context: .arena, device: .keyboardMouse)
        frame.lookRadians = look
        frame.zoom = zoom
        return frame
    }

    func testTheArenaOpensInFrontOfTheTravellerLookingAtHer() throws {
        var stage = try ArenaStage(facing: still, floor: 0)
        XCTAssertEqual(stage.azimuth, .pi)
        XCTAssertEqual(stage.projection, try CameraProjection(near: 0.1, far: 100))
        let pose = try stage.update(following: still, seconds: 0, conditions: OrbitCameraRig.Conditions())
        // She faces -z, so the lens in front of her is on her -z side, a boom's length away and looking back at her.
        XCTAssertLessThan(pose.eye.z, still.position.z - 3)
        XCTAssertEqual(pose.target.y, OrbitCameraRig.pivotHeight, accuracy: 1e-4)
        XCTAssertEqual(simd_distance(SIMD2(pose.target.x, pose.target.z), SIMD2(still.position.x, still.position.z)),
                       OrbitCameraRig.shoulderOffset, accuracy: 1e-4)
        XCTAssertEqual(pose.fieldOfView, OrbitCameraRig.fieldOfView)
    }

    func testLookingTurnsTheCameraAndTheWheelLeavesIt() throws {
        var stage = try ArenaStage(facing: still, floor: 0)
        stage.look(lookingAround(SIMD2(0.3, -0.1)))
        XCTAssertEqual(stage.azimuth, Float.pi - 0.3, accuracy: 1e-6)
        XCTAssertEqual(stage.rig.elevation, OrbitCameraRig.defaultElevation + 0.1, accuracy: 1e-6)
        let turned = try stage.update(following: still, seconds: 0, conditions: OrbitCameraRig.Conditions())
        // The wheel belongs to the road: the arena reads no zoom.
        stage.look(lookingAround(zoom: 2))
        XCTAssertEqual(stage.rig.arm, OrbitCameraRig.defaultArm)
        XCTAssertEqual(try stage.update(following: still, seconds: 0, conditions: OrbitCameraRig.Conditions()), turned)
        // What is not a number turns nothing.
        let azimuth = stage.azimuth, elevation = stage.rig.elevation
        stage.look(lookingAround(SIMD2(.infinity, .nan)))
        stage.look(lookingAround(SIMD2(.nan, 0.2)))
        XCTAssertEqual(stage.azimuth.bitPattern, azimuth.bitPattern)
        XCTAssertEqual(stage.rig.elevation.bitPattern, elevation.bitPattern)
    }

    func testTheLensKeepsFourTenthsOfAMetreAboveTheFloor() throws {
        var stage = try ArenaStage(facing: still, floor: 0)
        // As far below the pivot as the camera may go.
        stage.look(lookingAround(SIMD2(0, 2)))
        XCTAssertEqual(stage.rig.elevation, OrbitCameraRig.elevationRange.lowerBound)
        let pose = try stage.update(following: still, seconds: 0, conditions: OrbitCameraRig.Conditions())
        // The boom runs down from the pivot at 35°, 3.4 m long and 0.28 m to the side. The lens stops where the
        // floor's margin plus the lens's own radius along the boom is left.
        let fall = OrbitCameraRig.defaultArm * sin(35 * Float.pi / 180)
        let boom = (OrbitCameraRig.defaultArm * OrbitCameraRig.defaultArm
            + OrbitCameraRig.shoulderOffset * OrbitCameraRig.shoulderOffset).squareRoot()
        XCTAssertEqual(pose.eye.y, SurfaceClearance.groundMargin + OrbitCameraRig.cameraRadius * fall / boom, accuracy: 1e-4)
        let pivot = still.position + SIMD3(0, OrbitCameraRig.pivotHeight, 0)
        XCTAssertEqual(simd_distance(pose.eye, pivot),
                       (OrbitCameraRig.pivotHeight - SurfaceClearance.groundMargin) * boom / fall - OrbitCameraRig.cameraRadius,
                       accuracy: 1e-4)

        let origin = SIMD3<Float>(0, 1.38, 0)
        XCTAssertEqual(ArenaStage.clearance(CameraProbe(origin: origin, direction: SIMD3(0, 0.6, 0.8), reach: 3.6), above: 0),
                       3.6)
        XCTAssertEqual(ArenaStage.clearance(CameraProbe(origin: origin, direction: SIMD3(0.6, -0.8, 0), reach: 3.6), above: 0),
                       0.98 / 0.8, accuracy: 1e-6)
        XCTAssertEqual(ArenaStage.clearance(CameraProbe(origin: origin, direction: SIMD3(0, -1, 0), reach: 3.6), above: 1.5), 0)
        for bad in [Float.nan, .infinity, -.infinity] {
            XCTAssertEqual(ArenaStage.clearance(CameraProbe(origin: SIMD3(bad, 1.38, 0), direction: SIMD3(0, 0, 1), reach: 3.6),
                                                above: 0), 0)
            XCTAssertEqual(ArenaStage.clearance(CameraProbe(origin: origin, direction: SIMD3(0, bad, 1), reach: 3.6), above: 0), 0)
            XCTAssertEqual(ArenaStage.clearance(CameraProbe(origin: origin, direction: SIMD3(0, 0, 1), reach: bad), above: 0), 0)
        }
    }

    func testATravellerWhoseWhereaboutsAreNotNumbersCannotBeFollowed() throws {
        XCTAssertThrowsError(try ArenaStage(facing: OrbitCameraRig.Subject(position: SIMD3(.nan, 0, 0), facing: 0), floor: 0)) {
            XCTAssertEqual($0 as? CameraFault, .nonFiniteSubject)
        }
        var stage = try ArenaStage(facing: still, floor: 0)
        let pose = try stage.update(following: still, seconds: 0, conditions: OrbitCameraRig.Conditions())
        XCTAssertThrowsError(try stage.update(following: OrbitCameraRig.Subject(position: .zero, facing: .infinity), seconds: 0.1,
                                              conditions: OrbitCameraRig.Conditions())) {
            XCTAssertEqual($0 as? CameraFault, .nonFiniteSubject)
        }
        XCTAssertEqual(stage.rig.pose, pose)
    }
}
