import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class GateFramingTests: XCTestCase {
    private let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
    private let talking = PlayModeMachine(scene: .world, activity: .conversation, overlay: .none, host: .active).directive

    /// The spot reached by walking straight into town from the atlas, then asking to talk.
    func testLookingBackFromTheGateDoesNotPutTheLensInsideHerHead() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let saved = CangyunWalkCheckpoint(route: .pingxi, point: .init(x: -0.18, distance: 12.65326), facing: 0)
        var stage = try WorldStage(route: route, checkpoint: saved, clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let walking = stage.shown.camera
        let foot = stage.shown.traveller.position
        let reference = OrbitShot.dialogue.pose(around: foot, facing: 0)
        XCTAssertNil(route.lensGroundHeight(at: SIMD2(reference.eye.x, reference.eye.z)))
        var shortest = Float.infinity
        var previous = simd_normalize(walking.target - walking.eye)
        var widestTurn: Float = 0
        for directive in [talking, roaming] {
            for _ in 0..<120 {
                let frame = try stage.advance(InputFrame(context: directive.inputContext), frameSeconds: 1.0 / 60,
                                              directive: directive)
                let lens = frame.camera.eye
                let direction = simd_normalize(frame.camera.target - lens)
                widestTurn = max(widestTurn, simd_distance(direction, previous))
                previous = direction
                let floor = try XCTUnwrap(route.lensGroundHeight(at: SIMD2(lens.x, lens.z)))
                XCTAssertGreaterThanOrEqual(lens.y - floor, SurfaceClearance.groundMargin)
                shortest = min(shortest, simd_length(SIMD2(lens.x - foot.x, lens.z - foot.z)))
                XCTAssertEqual(frame.traveller.position, foot)
                XCTAssertEqual(frame.traveller.facing, 0)
            }
            if directive.inputContext == .dialogue {
                let lens = stage.shown.camera
                XCTAssertEqual(lens.fieldOfView, 45)
                XCTAssertGreaterThan(foot.z - lens.eye.z, 1.0, "The camera should see her from the road ahead")
                XCTAssertEqual(simd_distance(lens.eye, foot + SIMD3(0, 1.58, 0)), 1.26, accuracy: 0.001)
            }
        }
        XCTAssertGreaterThan(shortest, 1.25, "The entire swing has room on the other side of the street")
        XCTAssertLessThan(widestTurn, 0.12, "Turning into the portrait should take more than a few frames")
        XCTAssertClose(stage.shown.camera.eye, walking.eye)
        XCTAssertClose(stage.shown.camera.target, walking.target)
        XCTAssertEqual(stage.checkpoint, saved)
    }

    /// Turn in place at the limits of travel. Check both the head and bun
    /// in the projected picture, including the frames on the way back out.
    func testBothSidesAndTheFarCornersKeepTheTravellerInFrame() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let clips = try LegacyLocomotion.walkOnly()
        let gate = CangyunWalkPoint(x: -0.18, distance: route.townEntrance)
        let projection = CameraProjection.outdoor
        for distance: Float in [0, 3.45, 12, 40] {
            let centre = route.move(from: gate, by: SIMD2(0, distance))
            for side: Float in [-10, 10] {
                let point = route.move(from: centre, by: SIMD2(side, 0))
                for index in -4..<4 {
                    let angle = Float(index) * .pi / 4
                    let saved = CangyunWalkCheckpoint(route: .pingxi, point: point, facing: angle)
                    var stage = try WorldStage(route: route, checkpoint: saved, clips: clips, settings: PlaySettings())
                    let walking = stage.shown.camera
                    let feet = stage.shown.traveller.position
                    var nearest = Float.infinity, largest: Float = 0
                    for directive in [talking, roaming] {
                        for _ in 0..<72 {
                            let frame = try stage.advance(.init(context: directive.inputContext), frameSeconds: 1.0 / 30,
                                                          directive: directive)
                            let lens = frame.camera
                            let floor = try XCTUnwrap(route.lensGroundHeight(at: SIMD2(lens.eye.x, lens.eye.z)))
                            XCTAssertGreaterThanOrEqual(lens.eye.y - floor, SurfaceClearance.groundMargin)
                            let matrix = try projection.matrix(fieldOfView: lens.fieldOfView, aspect: 1.55) * lens.viewMatrix()
                            for height: Float in [1.53, 1.74] {
                                let clip = matrix * SIMD4(feet + SIMD3(0, height, 0), 1)
                                nearest = min(nearest, clip.w)
                                largest = max(largest, max(abs(clip.x), abs(clip.y)) / clip.w)
                            }
                        }
                        if directive.inputContext == .dialogue {
                            let eye = stage.shown.camera.eye - feet
                            XCTAssertEqual(simd_length(SIMD2(eye.x, eye.z)), OrbitShot.dialogue.distance, accuracy: 0.001)
                        }
                    }
                    XCTAssertGreaterThan(nearest, 0.50, "\(saved)")
                    XCTAssertLessThan(largest, 0.95, "\(saved)")
                    XCTAssertClose(stage.shown.camera.eye, walking.eye)
                    XCTAssertClose(stage.shown.camera.target, walking.target)
                    XCTAssertEqual(stage.checkpoint.point, point)
                }
            }
        }
    }

    func testCutFromACrowdedWallHoldsTheHeadingAndReleasesThePreviousBoom() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let point = route.move(from: route.spawn, by: SIMD2(-12, 18))
        let saved = CangyunWalkCheckpoint(route: .pingxi, point: point, facing: .pi / 2)
        var stage = try WorldStage(route: route, checkpoint: saved, clips: LegacyLocomotion.walkOnly(),
                                   settings: PlaySettings(reduceMotion: true))
        let walking = stage.shown.camera
        XCTAssertGreaterThan(walking.eye.y - stage.shown.traveller.position.y, 1.74 + CameraProjection.outdoor.near)
        let forward = walking.target - walking.eye
        XCTAssertEqual(simd_normalize(SIMD2(forward.x, forward.z)).x, 1, accuracy: 0.0001)
        let close = try stage.advance(.init(context: .dialogue), frameSeconds: 1.0 / 120, directive: talking)
        let lens = OrbitShot.dialogue.pose(around: close.traveller.position, facing: close.traveller.facing)
        XCTAssertClose(close.camera.eye, lens.eye)
        XCTAssertClose(close.camera.target, lens.target)
        let back = try stage.advance(.init(context: .world), frameSeconds: 1.0 / 120, directive: roaming)
        XCTAssertClose(back.camera.eye, walking.eye)
        XCTAssertClose(back.camera.target, walking.target)
    }

    func testARefusedPortraitDoesNotLeaveAPartialCameraOrStepBehind() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let saved = CangyunWalkCheckpoint(route: .pingxi, point: .init(x: -0.18, distance: 12.65), facing: 0)
        var play = try PlaySimulation(surface: route, placement: route.placement(for: saved), clips: LegacyLocomotion.walkOnly())
        let original = play.camera
        let clock = play.clock
        for (answer, reason) in [(Float.zero, CameraFault.obstructedView), (.nan, .invalidClearance)] {
            var probes = 0
            XCTAssertThrowsError(try play.advance(.init(context: .dialogue), frameSeconds: 1.0 / 60, directive: talking) { _ in
                probes += 1
                return answer
            }) { error in
                XCTAssertEqual(error as? PlayFault, .camera(reason))
            }
            XCTAssertLessThanOrEqual(probes, reason == .invalidClearance ? 1 : 38)
            XCTAssertEqual(play.clock, clock)
            XCTAssertEqual(play.camera, original)
            XCTAssertEqual(play.checkpoint, saved)
        }
    }
}
