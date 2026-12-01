import GameKernel
import simd
import XCTest

final class GazeSolverTests: XCTestCase {
    private let eye = SIMD3<Float>(2, 1.6, -3)

    /// A point `distance` away from the eye, `yaw` to the right of -z and `pitch` above the horizon.
    private func point(yaw: Float, pitch: Float = 0, distance: Float = 3) -> SIMD3<Float> {
        eye + SIMD3(sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch)) * distance
    }

    func testTheLimitsAndSharesAreTheSpecifiedOnes() {
        XCTAssertEqual(GazeSolver.yawLimit, 60 * degrees, accuracy: 1e-6)
        XCTAssertEqual(GazeSolver.pitchLimit, 20 * degrees, accuracy: 1e-6)
        XCTAssertEqual(GazeSolver.chestShare, 0.15)
        XCTAssertEqual(GazeSolver.neckShare, 0.30)
        XCTAssertEqual(GazeSolver.headShare, 0.55)
        XCTAssertEqual(GazeSolver.chestShare + GazeSolver.neckShare + GazeSolver.headShare, 1, accuracy: 1e-6)
    }

    func testTheTurnIsSharedBetweenChestNeckAndHead() throws {
        let ahead = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 0, target: point(yaw: 0)))
        XCTAssertEqual(ahead.total, .zero)
        XCTAssertEqual(ahead.head, .zero)

        let pose = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 0, target: point(yaw: 30 * degrees, pitch: 10 * degrees)))
        XCTAssertEqual(pose.total.x, 30 * degrees, accuracy: 1e-5)
        XCTAssertEqual(pose.total.y, 10 * degrees, accuracy: 1e-5)
        XCTAssertEqual(pose.chest.x, 4.5 * degrees, accuracy: 1e-5)
        XCTAssertEqual(pose.neck.x, 9 * degrees, accuracy: 1e-5)
        XCTAssertEqual(pose.head.x, 16.5 * degrees, accuracy: 1e-5)
        XCTAssertEqual(pose.chest.y, 1.5 * degrees, accuracy: 1e-5)
        XCTAssertEqual(pose.neck.y, 3 * degrees, accuracy: 1e-5)
        XCTAssertEqual(pose.head.y, 5.5 * degrees, accuracy: 1e-5)

        // To the left and downwards the signs turn round; the distance does not matter.
        let low = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 0, target: point(yaw: -45 * degrees, pitch: -15 * degrees, distance: 40)))
        XCTAssertEqual(low.total.x, -45 * degrees, accuracy: 1e-5)
        XCTAssertEqual(low.total.y, -15 * degrees, accuracy: 1e-5)
    }

    func testTheTurnIsMeasuredFromWhereTheBodyFaces() throws {
        let facing = 90 * degrees
        let straight = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: facing, target: point(yaw: facing)))
        XCTAssertEqual(straight.total.x, 0, accuracy: 1e-6)
        let right = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: facing, target: point(yaw: facing + 25 * degrees)))
        XCTAssertEqual(right.total.x, 25 * degrees, accuracy: 1e-5)

        // Across the seam at ±180 degrees the short way round is taken.
        let seam = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 170 * degrees, target: point(yaw: -170 * degrees)))
        XCTAssertEqual(seam.total.x, 20 * degrees, accuracy: 1e-4)
        let back = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: -170 * degrees, target: point(yaw: 170 * degrees)))
        XCTAssertEqual(back.total.x, -20 * degrees, accuracy: 1e-4)
    }

    func testANeckTurnsSixtyDegreesToTheSideAndTwentyUpOrDown() throws {
        for (yaw, expected) in [(Float(59), Float(59)), (61, 60), (100, 60), (-61, -60), (-150, -60)] {
            let pose = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 0, target: point(yaw: yaw * degrees)))
            XCTAssertEqual(pose.total.x, expected * degrees, accuracy: 1e-5, "\(yaw)")
        }
        for (pitch, expected) in [(Float(19), Float(19)), (21, 20), (80, 20), (-21, -20), (-80, -20)] {
            let pose = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 0, target: point(yaw: 0, pitch: pitch * degrees)))
            XCTAssertEqual(pose.total.y, expected * degrees, accuracy: 1e-5, "\(pitch)")
            XCTAssertEqual(pose.total.x, 0, accuracy: 1e-5)
        }
        // At the limit the shares are the shares of the limit.
        let turned = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 0, target: point(yaw: 100 * degrees, pitch: 80 * degrees)))
        XCTAssertEqual(turned.chest.x, 9 * degrees, accuracy: 1e-5)
        XCTAssertEqual(turned.neck.x, 18 * degrees, accuracy: 1e-5)
        XCTAssertEqual(turned.head.x, 33 * degrees, accuracy: 1e-5)
        XCTAssertEqual(turned.head.y, 11 * degrees, accuracy: 1e-5)

        // Straight overhead there is no side to turn to; straight behind, either side will do.
        let overhead = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 1, target: eye + SIMD3(0, 2, 0)))
        XCTAssertEqual(overhead.total.x, 0)
        XCTAssertEqual(overhead.total.y, 20 * degrees, accuracy: 1e-6)
        let behind = try XCTUnwrap(GazeSolver.solve(eye: eye, facing: 0, target: eye + SIMD3(0, 0, 2)))
        XCTAssertEqual(abs(behind.total.x), 60 * degrees, accuracy: 1e-6)
    }

    func testWithoutADirectionThereIsNoPose() {
        XCTAssertNil(GazeSolver.solve(eye: eye, facing: 0, target: eye))
        XCTAssertNil(GazeSolver.solve(eye: eye, facing: .nan, target: point(yaw: 0)))
        XCTAssertNil(GazeSolver.solve(eye: eye, facing: .infinity, target: point(yaw: 0)))
        XCTAssertNil(GazeSolver.solve(eye: SIMD3(.nan, 0, 0), facing: 0, target: point(yaw: 0)))
        XCTAssertNil(GazeSolver.solve(eye: eye, facing: 0, target: SIMD3(0, .infinity, 0)))
        XCTAssertNil(GazeSolver.solve(eye: SIMD3(0, 0, .infinity), facing: 0, target: SIMD3(0, 0, .infinity)))
    }
}
