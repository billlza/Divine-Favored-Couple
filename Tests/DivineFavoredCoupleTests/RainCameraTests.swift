import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RainCameraTests: XCTestCase {
    func testOrbitStopsBeforeSceneryAndReturnsToEachAuthoredEye() throws {
        let setups: [(RainStageSet, [RainShot])] = [
            (.rental, [.frame(.desk, paper: false, throughHandset: false),
                       .frame(.desk, paper: true, throughHandset: false),
                       .frame(.home, paper: false, throughHandset: false),
                       .frame(.leak, paper: false, throughHandset: true)]),
            (.hut, [RentalMoment.leak, .repaired, .meal, .reply(.voice), .reply(.gesture), .wolves, .warning, .safe].map {
                RainShot.frame($0, paper: false, throughHandset: false)
            }),
            (.flute, [.frame(.meal, paper: false, throughHandset: false, flute: true)]),
            (.landing, [.frame(.landing, paper: false, throughHandset: false),
                        .frame(.parcel, paper: false, throughHandset: false)])
        ]
        for (stage, shots) in setups {
            let set = try RainSet(stage)
            for shot in shots {
                let aim = try set.required(shot.name + "Aim").simdWorldPosition
                let eye = try set.required(shot.name + "Eye").simdWorldPosition
                var low = eye, high = eye
                for yaw: Float in [-1.48, -0.82, 0, 0.65, 1.48] {
                    for pitch: Float in [-0.67, 0, 0.77] {
                        for zoom: Float in [0.55, 1, 1.7] {
                            try set.pose(shot, yaw: yaw, elevation: pitch, zoom: zoom)
                            let position = set.camera.simdWorldPosition
                            let direction = aim - position
                            XCTAssertGreaterThan(simd_length(direction), 0.055, shot.name)
                            XCTAssertGreaterThan(simd_dot(set.camera.simdWorldFront, simd_normalize(direction)), 0.9999, shot.name)
                            XCTAssertEqual(set.camera.simdWorldRight.y, 0, accuracy: 0.00001, shot.name)
                            let focus = try XCTUnwrap(set.camera.camera?.focusDistance)
                            let offset: CGFloat = shot.name == "Desk" ? 1.083 : 1
                            XCTAssertEqual(focus, CGFloat(simd_length(direction)) * offset, accuracy: 0.00001, shot.name)
                            low = simd_min(low, position)
                            high = simd_max(high, position)
                        }
                    }
                }
                XCTAssertGreaterThan(simd_length(high - low), 0.12, shot.name)
                try set.pose(shot, yaw: 0, elevation: 0, zoom: 1)
                XCTAssertLessThan(simd_distance(eye, set.camera.simdWorldPosition), 0.00001, shot.name)
                try checkClearance(shot, in: set, low: low, high: high)
            }
        }
    }

    /// Measure against the exported furniture and walls independently of the camera markers.
    private func checkClearance(_ shot: RainShot, in set: RainSet, low: SIMD3<Float>, high: SIMD3<Float>) throws {
        func point(_ name: String) throws -> SIMD3<Float> { try set.required(name).simdWorldPosition }
        XCTAssertGreaterThan(low.y, 0, shot.name)
        switch shot.set {
        case .rental:
            XCTAssertGreaterThan(low.x, try point("Left_wall").x + 0.1)
            XCTAssertLessThan(high.x, try point("Right_wall").x - 0.1)
            XCTAssertGreaterThan(low.y, try point("Bookmatched_plank_0").y + 0.05)
        case .hut:
            if shot.name == "Wolves" || shot.name == "Rinse" {
                XCTAssertGreaterThan(low.x, try point("Door").x + 0.2)
                XCTAssertGreaterThan(low.y, 0.3)
                XCTAssertGreaterThan(low.z, try point("WashBasin").z + 0.45)
            } else {
                XCTAssertGreaterThan(low.x, try point("West_stone_wall").x + 0.1, shot.name)
                XCTAssertLessThan(high.x, try point("Door").x - 0.1, shot.name)
                XCTAssertLessThan(high.y, try point("Roof_board").y - 0.15, shot.name)
                if shot.name == "Renewal" {
                    XCTAssertLessThan(high.y, try point("Bedstead").y - 0.07)
                    XCTAssertGreaterThan(low.x, try point("Worn_seat").x + 0.26)
                    XCTAssertLessThan(high.x, 0.699, "Near table leg")
                } else if shot.name != "Leak" {
                    XCTAssertGreaterThan(low.y, try point("Plank").y + 0.1, shot.name)
                }
            }
        case .flute: XCTAssertGreaterThan(low.y, 0.2)
        case .landing: XCTAssertGreaterThan(low.y, 0.06)
        }
    }

    func testBadCameraDataIsReportedBeforeMovingTheView() throws {
        let room = try RainSet(.rental)
        let shot = RainShot.frame(.desk, paper: false, throughHandset: false)
        let high = try room.required("DeskTravelMax")
        let prior = room.camera.simdPosition
        XCTAssertThrowsError(try room.pose(shot, yaw: .nan, elevation: 0, zoom: 1))
        XCTAssertThrowsError(try room.pose(shot, yaw: 0, elevation: 0, zoom: .infinity))
        XCTAssertThrowsError(try room.pose(shot, yaw: 0, elevation: 0, zoom: 0))
        XCTAssertThrowsError(try room.pose(shot, yaw: 0, elevation: 0, zoom: 1, aspect: -.infinity))
        high.simdWorldPosition = try room.required("DeskTravelMin").simdWorldPosition
        XCTAssertThrowsError(try room.pose(shot, yaw: 0.3, elevation: 0.1, zoom: 1))
        high.removeFromParentNode()
        XCTAssertThrowsError(try room.pose(shot, yaw: 0, elevation: 0, zoom: 1))
        XCTAssertEqual(prior, room.camera.simdPosition)
    }
}
