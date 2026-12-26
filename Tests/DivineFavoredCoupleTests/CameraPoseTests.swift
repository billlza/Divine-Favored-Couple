import GameKernel
import simd
import XCTest

final class CameraPoseTests: XCTestCase {
    private func assertEqual(_ actual: simd_float4x4, _ expected: simd_float4x4, accuracy: Float = 1e-5,
                             file: StaticString = #filePath, line: UInt = #line) {
        for column in 0..<4 {
            XCTAssertLessThanOrEqual(simd_reduce_max(simd_abs(actual[column] - expected[column])), accuracy,
                                     "column \(column): \(actual[column]) is not \(expected[column])", file: file, line: line)
        }
    }

    // MARK: - View

    func testTheViewLooksDownMinusZWithYUp() throws {
        let pose = CameraPose(eye: SIMD3(0, 1, 5), target: SIMD3(0, 1, 0), fieldOfView: 50)
        let view = try pose.viewMatrix()
        func seen(_ point: SIMD3<Float>) -> SIMD3<Float> {
            let transformed = view * SIMD4(point.x, point.y, point.z, 1)
            XCTAssertEqual(transformed.w, 1)
            return SIMD3(transformed.x, transformed.y, transformed.z)
        }
        XCTAssertClose(seen(pose.eye), .zero)
        XCTAssertClose(seen(pose.target), SIMD3(0, 0, -5))
        XCTAssertClose(seen(SIMD3(1, 1, 0)), SIMD3(1, 0, -5), "world +x is to the right of this camera")
        XCTAssertClose(seen(SIMD3(0, 2, 0)), SIMD3(0, 1, -5))
    }

    func testTheViewMatrixIsTheOneTheRendererBuilds() throws {
        // The renderer's own look-at, written out, for a camera that looks down and sideways.
        let eye = SIMD3<Float>(3.2, 2.4, -7.5), target = SIMD3<Float>(1.1, 1.38, -4.0)
        let f = simd_normalize(target - eye)
        let s = simd_normalize(simd_cross(f, SIMD3(0, 1, 0)))
        let u = simd_cross(s, f)
        let expected = simd_float4x4(columns: (
            SIMD4(s.x, u.x, -f.x, 0), SIMD4(s.y, u.y, -f.y, 0), SIMD4(s.z, u.z, -f.z, 0),
            SIMD4(-simd_dot(s, eye), -simd_dot(u, eye), simd_dot(f, eye), 1)))
        assertEqual(try CameraPose(eye: eye, target: target, fieldOfView: 45).viewMatrix(), expected)
    }

    func testAViewWithoutADirectionOrAHorizonIsRefused() {
        let eye = SIMD3<Float>(1, 2, 3)
        for target in [eye, eye + SIMD3(0, 4, 0), eye - SIMD3(0, 0.5, 0), SIMD3(.nan, 0, 0), SIMD3(0, 0, .infinity)] {
            XCTAssertThrowsError(try CameraPose(eye: eye, target: target, fieldOfView: 50).viewMatrix(), "\(target)") {
                XCTAssertEqual($0 as? CameraFault, .degenerateView)
            }
        }
        // Steep is fine; only the vertical itself is not.
        XCTAssertNoThrow(try CameraPose(eye: eye, target: eye + SIMD3(0.01, 4, 0), fieldOfView: 50).viewMatrix())
    }

    // MARK: - Projection

    func testTheProjectionIsTheOneTheRendererBuilds() throws {
        XCTAssertEqual(CameraProjection.outdoor.near, 0.1)
        XCTAssertEqual(CameraProjection.outdoor.far, 900)
        XCTAssertEqual(try CameraProjection(near: 0.1, far: 900), .outdoor)

        // The renderer's projection for a 45 degree lens, written out.
        let aspect: Float = 1.6, near: Float = 0.1, far: Float = 900
        let y = 1 / tan(45 * Float.pi / 180 * 0.5)
        let z = far / (near - far)
        let expected = simd_float4x4(columns: (
            SIMD4(y / aspect, 0, 0, 0), SIMD4(0, y, 0, 0), SIMD4(0, 0, z, -1), SIMD4(0, 0, z * near, 0)))
        assertEqual(try CameraProjection.outdoor.matrix(fieldOfView: 45, aspect: aspect), expected, accuracy: 1e-6)
    }

    func testDepthRunsFromZeroAtTheNearPlaneToOneAtTheFarPlane() throws {
        let lens = try CameraProjection(near: 0.5, far: 200)
        let matrix = try lens.matrix(fieldOfView: 50, aspect: 2)
        func projected(_ point: SIMD3<Float>) -> SIMD3<Float> {
            let clip = matrix * SIMD4(point.x, point.y, point.z, 1)
            return SIMD3(clip.x, clip.y, clip.z) / clip.w
        }
        XCTAssertEqual(projected(SIMD3(0, 0, -0.5)).z, 0, accuracy: 1e-6)
        XCTAssertEqual(projected(SIMD3(0, 0, -200)).z, 1, accuracy: 1e-5)
        XCTAssertTrue((0...1).contains(projected(SIMD3(0, 0, -30)).z))
        // 25 degrees above the axis is the top edge of a 50 degree lens; twice as wide a picture reaches twice as far sideways.
        let edge = tan(25 * degrees) * 10
        XCTAssertEqual(projected(SIMD3(0, edge, -10)).y, 1, accuracy: 1e-5)
        XCTAssertEqual(projected(SIMD3(2 * edge, 0, -10)).x, 1, accuracy: 1e-5)
        XCTAssertEqual(projected(SIMD3(-2 * edge, -edge, -10)).x, -1, accuracy: 1e-5)

        // A wider lens shows more: the same point lands nearer the middle.
        let wide = try lens.matrix(fieldOfView: 54, aspect: 2) * SIMD4(0, edge, -10, 1)
        XCTAssertLessThan(wide.y / wide.w, 1)
    }

    func testImpossiblePlanesAndLensesAreRefused() throws {
        for (near, far) in [(Float(0), Float(10)), (-1, 10), (5, 5), (10, 5), (.nan, 10), (1, .nan), (1, .infinity),
                            (.infinity, .infinity)] {
            XCTAssertThrowsError(try CameraProjection(near: near, far: far), "\(near) \(far)") {
                XCTAssertEqual($0 as? CameraFault, .invalidClipPlanes)
            }
        }
        XCTAssertEqual(CameraProjection.fieldOfViewRange, 10...120)
        for (fieldOfView, aspect) in [(Float(9.9), Float(1.6)), (121, 1.6), (.nan, 1.6), (-50, 1.6), (50, 0), (50, -1.6),
                                      (50, .nan), (50, .infinity)] {
            XCTAssertThrowsError(try CameraProjection.outdoor.matrix(fieldOfView: fieldOfView, aspect: aspect),
                                 "\(fieldOfView) \(aspect)") { XCTAssertEqual($0 as? CameraFault, .invalidLens) }
        }
        XCTAssertNoThrow(try CameraProjection.outdoor.matrix(fieldOfView: 10, aspect: 0.5))
        XCTAssertNoThrow(try CameraProjection.outdoor.matrix(fieldOfView: 120, aspect: 3))
    }

    // MARK: - Shots

    func testAShotStandsOnACircleRoundItsSubject() throws {
        let shot = try OrbitShot(yawOffset: 0, distance: 4, eyeHeight: 2, targetHeight: 1.5, eyeShift: 0.5, targetShift: 0.25,
                                 fieldOfView: 40)
        // Behind a subject that faces -z is +z, and the camera's right is then the world's +x.
        let behind = shot.pose(around: SIMD3(1, 10, -2), facing: 0)
        XCTAssertClose(behind.eye, SIMD3(1.5, 12, 2))
        XCTAssertClose(behind.target, SIMD3(1.25, 11.5, -2))
        XCTAssertEqual(behind.fieldOfView, 40)

        // The shot turns with its subject: facing +x, behind is -x and the camera's right is +z.
        let turned = shot.pose(around: SIMD3(1, 10, -2), facing: 90 * degrees)
        XCTAssertClose(turned.eye, SIMD3(-3, 12, -1.5))
        XCTAssertClose(turned.target, SIMD3(1, 11.5, -1.75))

        // A positive offset goes round by the subject's right hand.
        let side = try OrbitShot(yawOffset: 90 * degrees, distance: 4, eyeHeight: 2, targetHeight: 1.5, eyeShift: 0,
                                 targetShift: 0, fieldOfView: 40)
        XCTAssertClose(side.pose(around: .zero, facing: 0).eye, SIMD3(4, 2, 0))
        XCTAssertClose(side.pose(around: .zero, facing: 0).target, SIMD3(0, 1.5, 0))
    }

    func testAShotIsMadeOfFiniteNumbersAndAUsableLens() throws {
        func shot(yawOffset: Float = 1, distance: Float = 2, eyeHeight: Float = 1.6, targetHeight: Float = 1.5,
                  eyeShift: Float = 0.1, targetShift: Float = -0.1, fieldOfView: Float = 45) throws -> OrbitShot {
            try OrbitShot(yawOffset: yawOffset, distance: distance, eyeHeight: eyeHeight, targetHeight: targetHeight,
                          eyeShift: eyeShift, targetShift: targetShift, fieldOfView: fieldOfView)
        }
        XCTAssertNoThrow(try shot())
        XCTAssertNoThrow(try shot(distance: 0, eyeHeight: -3, fieldOfView: 10))
        XCTAssertEqual(try shot(yawOffset: .pi + 0.46, distance: 1.26, eyeHeight: 1.58, targetHeight: 1.52, eyeShift: 0,
                                targetShift: -0.14), .dialogue)
        let broken: [() throws -> OrbitShot] = [
            { try shot(yawOffset: .nan) }, { try shot(yawOffset: .infinity) }, { try shot(distance: -0.01) },
            { try shot(distance: .infinity) }, { try shot(eyeHeight: .nan) }, { try shot(targetHeight: -.infinity) },
            { try shot(eyeShift: .nan) }, { try shot(targetShift: .infinity) }, { try shot(fieldOfView: 9) },
            { try shot(fieldOfView: 121) }, { try shot(fieldOfView: .nan) },
        ]
        for (index, make) in broken.enumerated() {
            XCTAssertThrowsError(try make(), "case \(index)") { XCTAssertEqual($0 as? CameraFault, .invalidShot) }
        }
    }

    func testTheDialogueShotKeepsTheNumbersOfTheConversationLens() {
        let shot = OrbitShot.dialogue
        XCTAssertEqual(shot.yawOffset, .pi + 0.46)
        XCTAssertEqual(shot.distance, 1.26)
        XCTAssertEqual(shot.eyeHeight, 1.58)
        XCTAssertEqual(shot.targetHeight, 1.52)
        XCTAssertEqual(shot.eyeShift, 0)
        XCTAssertEqual(shot.targetShift, -0.14)
        XCTAssertEqual(shot.fieldOfView, 45)

        // The lens stands pi + 0.46 past the traveller's back, 1.26 m out and 1.58 m up, and looks
        // 1.52 m up at a point 0.14 m to the left of the traveller as the lens sees it.
        let player = SIMD3<Float>(1.5, 0, -2), facing: Float = 0.3
        let yaw = Float.pi + 0.46 - facing
        let pose = shot.pose(around: player, facing: facing)
        XCTAssertClose(pose.eye, player + SIMD3(sin(yaw) * 1.26, 1.58, cos(yaw) * 1.26))
        XCTAssertClose(pose.target, player + SIMD3(-0.14 * cos(yaw), 1.52, 0.14 * sin(yaw)))
        let reach: Float = 1.26, shift: Float = 0.14, rise: Float = 0.06
        let distanceSquared = reach * reach + shift * shift + rise * rise
        XCTAssertEqual(simd_distance(pose.eye, pose.target), distanceSquared.squareRoot(), accuracy: 1e-5)
        XCTAssertEqual(simd_distance(pose.eye, pose.target), 1.27, accuracy: 0.035)
        XCTAssertEqual(pose.fieldOfView, 45)
        // It faces her: it stands on the side she is looking towards.
        let ahead = SIMD3(sin(facing), 0, -cos(facing))
        XCTAssertGreaterThan(simd_dot(pose.eye - player, ahead), 1)
    }
}
