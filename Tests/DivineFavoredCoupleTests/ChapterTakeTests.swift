import Foundation
import GameKernel
import XCTest
import simd
@testable import DivineFavoredCoupleApp

@MainActor
final class ChapterTakeTests: XCTestCase {
    private func packet() throws -> ChapterTake {
        struct Motion: Decodable { let heroine: ChapterTake }
        struct Packet: Decodable { let motion: Motion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "tianquan.runtime", withExtension: "json"))
        return try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion.heroine
    }

    func testBindPoseWrongSlotLengthsAndDiscontinuousFramesAreRejected() throws {
        let take = try packet()
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.rig", withExtension: "json"))
        let skeleton = try Data(contentsOf: url)
        try take.validate(rigData: skeleton)
        XCTAssertThrowsError(try take.validate(rigData: skeleton + Data([10])))
        func check(_ transform: (inout [[CharacterRigAnimation.Transform]]) -> Void) {
            var frames = take.clip.frames
            transform(&frames)
            let invalid = ChapterTake(origin: take.origin, facing: take.facing, rigSHA256: take.rigSHA256,
                clip: .init(name: take.clip.name, fps: take.clip.fps, frames: frames))
            XCTAssertThrowsError(try invalid.validate(rigData: skeleton))
        }
        check { $0[13].removeLast() }
        check { $0[29] = $0[0] }
        check { $0[37][1] = .init(translation: [0, 1, 0], rotation: [0, 0, 0, 1]) }
        check { $0[9][0] = .init(translation: [0, 0.88, 0], rotation: [0, 0, 0, 0]) }
        check { $0[30][43] = .init(translation: [], rotation: [0]) }
        XCTAssertEqual(take.sample(at: -1)?.frame, 0)
        XCTAssertEqual(take.sample(at: 1.5)?.influence, 1)
        XCTAssertNil(take.sample(at: 6.75))
    }

    func testSevenStridesCurvePastTheAttendantsAndBothGatePosts() throws {
        let take = try packet()
        let animator = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        let start = take.origin
        var last = start
        var travel: Float = 0
        var nearest: Float = .infinity
        let localToWorld = CharacterPlacement.model(at: start, facing: take.facing, metreCoordinates: true)
        for i in 0...960 {
            let hero = ChapterCharacter.leavingGate(take, at: Float(i)/48, standing: animator)
            let p = hero.figure.position
            let step = simd_distance(p, last)
            XCTAssertLessThan(step, 0.03)
            XCTAssertEqual(p.y, start.y)
            XCTAssertLessThan(p.x, -3.37)
            for side: Float in [-1, 1] {
                for mark in [SIMD2<Float>(1.049, -0.091), SIMD2<Float>(3.111, 1.061)] {
                    let local = SIMD3(side*mark.x, 0, mark.y) / CharacterPlacement.metresPerUnit
                    let world = localToWorld * SIMD4(local, 1)
                    nearest = min(nearest, simd_distance(SIMD4(p, 1), world))
                }
            }
            travel += step
            last = p
        }
        print("Tianquan gate · least centre distance", nearest)
        XCTAssertGreaterThan(nearest, 0.91)
        XCTAssertEqual(travel, 7*LegacyLocomotion.walkStride, accuracy: 0.002)
    }

    func testTwoPartsPauseAndReducedMotionDoNotMoveTheVisitor() throws {
        let route = try CangyunWalkRoute.load(.tianquan)
        let checkpoint = CangyunWalkCheckpoint(route: .tianquan, point: .init(x: 0, distance: 1.3), facing: -1.12)
        var visit = try WorldStage(route: route, checkpoint: checkpoint, clips: LegacyLocomotion.walkOnly(),
                                   settings: .init())
        let walk = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        let read = PlayModeMachine(scene: .world, activity: .roaming, overlay: .translucent, host: .active).directive
        XCTAssertTrue(route.id.hasIndependentHeroine && route.id.isObserver)
        let atDoor = visit.checkpoint
        for _ in 0..<54 {
            _ = try visit.advance(.init(context: .world), frameSeconds: 1.0/30, directive: walk)
        }
        let first = visit.performance
        XCTAssertEqual(first.phase(reduceMotion: true)?.originAndAge.w, 2.39)
        for _ in 0..<36 {
            _ = try visit.advance(.init(context: read.inputContext), frameSeconds: 1.0/30, directive: read)
        }
        XCTAssertEqual(visit.performance.age, first.age)
        XCTAssertEqual(visit.performance.phase(reduceMotion: false), first.phase(reduceMotion: false))
        XCTAssertEqual(visit.checkpoint, atDoor)
        var show = visit.performance
        show.advance(distance: 7, seconds: 18)
        XCTAssertEqual(show.age, 12.875)
        show.advance(distance: 15, seconds: 0.25)
        XCTAssertEqual(show.phase(reduceMotion: true)?.originAndAge.w, 19.75)
        show.advance(distance: 9, seconds: 0.25)
        XCTAssertEqual(show.age, 13.375)
        show.advance(distance: -24, seconds: 0.1)
        XCTAssertNil(show.age)
    }
}
