import GameKernel
import XCTest
import simd
@testable import DivineFavoredCoupleApp

final class ChapterIntervalTests: XCTestCase {
    private typealias Cue = ChapterPerformance.Cue
    private typealias Pause = ChapterPerformance.Intermission

    private func cue(_ stops: [Pause]) -> Cue {
        Cue(action: .sequence, range: -48...63, duration: 20, origin: .zero, intermissions: stops)
    }

    func testOnlyTheHeldPoseIsSharedBySuccessiveCameras() throws {
        let shot = cue([
            Pause(seconds: 4.5, resumeAt: -11, still: 2.25),
            Pause(seconds: 10.25, resumeAt: 21, still: 8.5),
            Pause(seconds: 15.5, resumeAt: 39, still: 13)
        ])
        let spans = try shot.intervals(fps: 24, sampleCount: 481)
        XCTAssertEqual(spans.map(\.distance), [-48, -11, 21, 39])
        XCTAssertEqual(spans.map(\.frames), [0...108, 108...246, 246...372, 372...480])
        XCTAssertEqual(spans.map { $0.frames.count }, [109, 139, 127, 109])
        XCTAssertEqual(try cue([]).intervals(fps: 24, sampleCount: 481).map(\.frames), [0...480])
    }

    func testLakeStopsHoldThroughBacktrackingAndRearmOnlyOutsideTheApproach() throws {
        var clock = ChapterPerformance(route: .dragonLake)
        func read(_ whereAt: Float, dt: Double, age: Float?, still: Float,
                  file: StaticString = #filePath, line: UInt = #line) throws {
            clock.advance(distance: whereAt, seconds: dt)
            XCTAssertEqual(clock.age, age, file: file, line: line)
            let frame = try XCTUnwrap(clock.phase(reduceMotion: true), file: file, line: line)
            XCTAssertEqual(frame.originAndAge.w, still, file: file, line: line)
        }
        try read(-51, dt: 1, age: nil, still: 2.75)
        try read(-48, dt: 1, age: 0, still: 2.75)
        try read(-26, dt: 69, age: 4.5, still: 2.75)
        try read(-25.4, dt: 0.5, age: 5, still: 8.3)
        try read(-29, dt: 66, age: 10.25, still: 8.3)
        try read(7.3, dt: 0.25, age: 10.5, still: 14.2)
        try read(-47.8, dt: 99, age: 15.5, still: 14.2)
        try read(33.1, dt: 99, age: 20, still: 20)
        try read(77, dt: 1, age: 20, still: 20)
        try read(77.1, dt: 1, age: nil, still: 2.75)
        try read(44, dt: 1, age: 15.5, still: 20)
        try read(-55.1, dt: 1, age: nil, still: 2.75)
        try read(-31, dt: 1, age: 0, still: 2.75)
        try read(48, dt: .nan, age: 0, still: 2.75)
        try read(.infinity, dt: 2, age: 0, still: 2.75)
        try read(48, dt: 0.5, age: 0.5, still: 20)
        try read(-37, dt: 20, age: 20, still: 20)
    }

    func testLakeRestoresAtEachStationWithTheCastAtItsPreviousBoundary() throws {
        for (meter, expected) in [(-37, 0), (-16, 4.5), (1, 4.5), (17, 10.25), (44, 15.5)] {
            var clock = ChapterPerformance(route: .dragonLake)
            clock.advance(distance: Float(meter), seconds: 0.1)
            XCTAssertEqual(clock.age, Float(expected))
        }
    }

    func testLakeFiveStridesEndOnTheShelfBeforeHerEyesFollowTheWater() {
        typealias Pose = ChapterCharacter.Lakeside
        var last = Pose(at: 0)
        var distance: Float = 0
        for tick in 1...480 {
            let pose = Pose(at: Float(tick) / 24)
            let delta = simd_distance(last.position, pose.position)
            distance += delta
            XCTAssertLessThan(delta, 0.067)
            XCTAssertLessThan(abs(pose.facing - last.facing), 0.073)
            XCTAssertEqual(pose.position.y, 12.31)
            XCTAssertEqual(pose.drape(reduced: true).eyelids, 0)
            if tick <= 108 || tick > 203 { XCTAssertEqual(delta, 0) }
            last = pose
        }
        XCTAssertEqual(distance, 5 * LegacyLocomotion.walkStride, accuracy: 0.001)
        XCTAssertGreaterThan(Pose(at: 9.6).focus.y, 35)
        XCTAssertLessThan(last.focus.y, 2)
    }

    func testRejectsUnreachableOrOutOfOrderSectionsAndStillFrames() throws {
        let first = Pause(seconds: 4, resumeAt: -1, still: 3)
        for next in [
            Pause(seconds: 4, resumeAt: 22, still: 4),
            Pause(seconds: 3, resumeAt: 22, still: 2),
            Pause(seconds: 20, resumeAt: 33, still: 17),
            Pause(seconds: 12.001, resumeAt: 30, still: 9),
            Pause(seconds: 9, resumeAt: -1, still: 8),
            Pause(seconds: 9, resumeAt: -2, still: 8),
            Pause(seconds: 10, resumeAt: 66, still: 8),
            Pause(seconds: 10, resumeAt: 30, still: 2),
            Pause(seconds: 10, resumeAt: 30, still: 14),
            Pause(seconds: .infinity, resumeAt: 30, still: 7),
            Pause(seconds: 10, resumeAt: .nan, still: 8),
            Pause(seconds: 10, resumeAt: 30, still: .nan)
        ] {
            XCTAssertThrowsError(try cue([first, next]).intervals(fps: 24, sampleCount: 481), "\(next)")
        }
        var loop = cue([first])
        loop.cycles = true
        XCTAssertThrowsError(try loop.intervals(fps: 24, sampleCount: 481))
    }
}
