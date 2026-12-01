import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class WorldFrameTests: XCTestCase {
    /// The renderer's projection as it was built inside the renderer before frames carried the camera:
    /// a 45° vertical field of view, reversed z into 0...1, and the follow camera's eye and target as the view.
    private func formerViewProjection(eye: SIMD3<Float>, target: SIMD3<Float>, far: Float, aspect: Float) -> simd_float4x4 {
        let fov: Float = 45.0 * .pi / 180.0
        let near: Float = 0.1
        let y = 1.0 / tan(fov * 0.5)
        let x = y / aspect
        let z = far / (near - far)
        let projection = simd_float4x4(columns: (
            SIMD4<Float>(x, 0, 0, 0),
            SIMD4<Float>(0, y, 0, 0),
            SIMD4<Float>(0, 0, z, -1),
            SIMD4<Float>(0, 0, z * near, 0)
        ))
        let f = normalize(target - eye)
        let s = normalize(cross(f, SIMD3<Float>(0, 1, 0)))
        let u = cross(s, f)
        let view = simd_float4x4(columns: (
            SIMD4<Float>(s.x, u.x, -f.x, 0),
            SIMD4<Float>(s.y, u.y, -f.y, 0),
            SIMD4<Float>(s.z, u.z, -f.z, 0),
            SIMD4<Float>(-dot(s, eye), -dot(u, eye), dot(f, eye), 1)
        ))
        return projection * view
    }

    private func frame(camera: CameraPose, projection: CameraProjection) -> WorldFrame {
        WorldFrame(
            ordinal: 1, interval: 1.0 / 60, ambienceSeconds: 1.0 / 60, ambienceTime: 1.0 / 60,
            figure: WorldFrame.Figure(position: .zero, facing: 0, ground: 0), camera: camera, projection: projection,
            scene: nil, godRays: RenderState.GodRayRenderState(), reduceMotion: false)
    }

    func testTheViewProjectionIsTheOneTheRendererUsedToBuild() throws {
        let poses: [(eye: SIMD3<Float>, target: SIMD3<Float>)] = [
            // The arena's follow camera at rest, turned, past the shoulder on the road, and close at face height.
            (SIMD3(0, 1.55, -4.65), SIMD3(0, 1.15, 0)),
            (SIMD3(2 + sin(0.7) * 4.65, 1.55, -3 + cos(0.7) * 4.65), SIMD3(2, 1.15, -3)),
            (SIMD3(0.31, 2.1, 3.9), SIMD3(0.31, 1.15, 0)),
            (SIMD3(1.5 + sin(Float.pi + 0.16) * 1.26, 1.58, -2 + cos(Float.pi + 0.16) * 1.26), SIMD3(1.36, 1.52, -2)),
        ]
        for far: Float in [100, 900] {
            let projection = try CameraProjection(near: 0.1, far: far)
            for pose in poses {
                for aspect: Float in [0.5, 1, 16.0 / 9.0] {
                    let drawn = try frame(camera: CameraPose(eye: pose.eye, target: pose.target, fieldOfView: 45),
                                          projection: projection).viewProjection(aspect: aspect)
                    let former = formerViewProjection(eye: pose.eye, target: pose.target, far: far, aspect: aspect)
                    for column in 0..<4 {
                        XCTAssertLessThanOrEqual(simd_reduce_max(simd_abs(drawn[column] - former[column])), 1e-6,
                                                 "far \(far), \(pose), aspect \(aspect), column \(column)")
                    }
                }
            }
        }
        XCTAssertEqual(CameraProjection.outdoor, try CameraProjection(near: 0.1, far: 900))
    }

    func testAViewThatCannotBeProjectedIsReportedNotDrawn() throws {
        let projection = try CameraProjection(near: 0.1, far: 100)
        let level = CameraPose(eye: SIMD3(0, 1.5, 3), target: SIMD3(0, 1.5, 0), fieldOfView: 45)
        XCTAssertThrowsError(try frame(camera: level, projection: projection).viewProjection(aspect: 0)) {
            XCTAssertEqual($0 as? CameraFault, .invalidLens)
        }
        XCTAssertThrowsError(try frame(camera: level, projection: projection).viewProjection(aspect: .nan)) {
            XCTAssertEqual($0 as? CameraFault, .invalidLens)
        }
        let blind = CameraPose(eye: SIMD3(0, 1.5, 0), target: SIMD3(0, 1.5, 0), fieldOfView: 45)
        XCTAssertThrowsError(try frame(camera: blind, projection: projection).viewProjection(aspect: 1)) {
            XCTAssertEqual($0 as? CameraFault, .degenerateView)
        }
    }

    func testAmbienceAddsUpExactlyTheFramesItRunsFor() {
        var clock = AmbienceClock()
        XCTAssertEqual(clock.advance(by: 1.0 / 60, running: true), 1.0 / 60)
        XCTAssertEqual(clock.advance(by: 1.0 / 60, running: true), 1.0 / 60)
        XCTAssertEqual(clock.time.bitPattern, (1.0 / 60 + 1.0 / 60).bitPattern)

        // Neither what is not a duration, nor a stall, nor a held frame moves it.
        let before = clock.time
        for interval in [Double.nan, -.infinity, .infinity, 0.3, 0, -1.0 / 60] {
            XCTAssertEqual(clock.advance(by: interval, running: true), 0, "\(interval)")
        }
        XCTAssertEqual(clock.advance(by: 1.0 / 60, running: false), 0)
        XCTAssertEqual(clock.time.bitPattern, before.bitPattern)

        // A slow frame counts for no more than the simulation catches up on in one frame.
        let catchUp = Double(FixedStepClock.maximumStepsPerFrame) * FixedStepClock.stepSeconds
        XCTAssertEqual(clock.advance(by: 0.2, running: true), catchUp)
        XCTAssertEqual(clock.advance(by: FixedStepClock.longestInterval, running: true), catchUp)
        XCTAssertEqual(clock.advance(by: FixedStepClock.longestInterval.nextUp, running: true), 0)
        XCTAssertEqual(clock.time.bitPattern, (before + catchUp + catchUp).bitPattern)
        XCTAssertEqual(catchUp, 0.05, accuracy: 1e-12)
    }
}
