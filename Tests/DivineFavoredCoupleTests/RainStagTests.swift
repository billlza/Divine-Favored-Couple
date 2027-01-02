import Foundation
import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class RainStagTests: XCTestCase {
    func testFourLandingsThenTheSwordAndNoSoundsWhenRestoring() {
        for hz in [24, 60, 120] {
            var clock = ChapterPerformance(route: .rainStag)
            clock.advance(distance: -63, seconds: 1)
            var events: [ChapterPerformance.Sound] = []
            var ticks: [Int] = []
            for i in 1...(36 * hz) {
                let previous = clock
                clock.advance(distance: i <= 16 * hz ? -63 : -50, seconds: 1 / Double(hz))
                for sound in clock.sounds(since: previous) {
                    events.append(sound)
                    ticks.append(i)
                }
            }
            XCTAssertEqual(events, [.landing, .landing, .landing, .landing, .whiteStag])
            let expected = [90, 96, 103, 111, 606 + 24].map { ($0 * hz + 23) / 24 }
            XCTAssertEqual(ticks, expected)
            XCTAssertEqual(clock.age, 35)
            let previous = clock
            clock.advance(distance: -100, seconds: 1)
            XCTAssertNil(clock.age)
            XCTAssertTrue(clock.sounds(since: previous).isEmpty)
            let outside = clock
            clock.advance(distance: -49, seconds: 1)
            XCTAssertEqual(clock.age, 15)
            XCTAssertTrue(clock.sounds(since: outside).isEmpty)
        }
    }

    func testLeadingHoofMeetsTheBreakInTheScreenOnTheSourceAction() throws {
        let time: Float = 26.5
        let before = try XCTUnwrap(RainStag.stroke(at: time - 1 / 48))
        let impact = try XCTUnwrap(RainStag.stroke(at: time))
        let after = try XCTUnwrap(RainStag.stroke(at: time + 1 / 48))
        XCTAssertEqual(impact.form, .whiteStag)
        XCTAssertEqual(impact.seconds * 30, 38, accuracy: 0.0001)
        XCTAssertFalse(before.connected)
        XCTAssertEqual(impact.sinceContact, 0)
        XCTAssertEqual(try XCTUnwrap(after.sinceContact), 1 / 48, accuracy: 0.00001)
        XCTAssertEqual(RainStag.stroke(at: time), impact)
        XCTAssertNil(RainStag.stroke(at: 25.21))
        XCTAssertNil(RainStag.stroke(at: 27.14))
        XCTAssertNil(RainStag.stroke(at: 35))
    }

    func testFootShadowsLiftOffAndInvalidSoleAssignmentsAreRejected() throws {
        struct Packet: Decodable { let motion: JourneyMotion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "rain_stag.runtime", withExtension: "json"))
        let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
        let route = try CangyunWalkRoute.load(.rainStag)
        var records = try XCTUnwrap(motion.soles)
        let first = try XCTUnwrap(records.firstIndex {
            $0.track.map { motion.tracks[$0].name == "Li Buyi | sole -1" } == true
        })
        let last = try XCTUnwrap(records.firstIndex {
            $0.track.map { motion.tracks[$0].name == "Li Buyi | sole +1" } == true
        })
        try ChapterFooting.validate(records, tracks: motion.tracks, route: route)
        let contact = records[first].contact(pose: motion.pose(seconds: 3.75))
        XCTAssertEqual(contact.sole.y, 5.24351, accuracy: 0.00017)
        XCTAssertGreaterThan(contact.sole.w, 0.5)
        let settled = records[first].contact(pose: motion.pose(seconds: 29))
        XCTAssertEqual(settled.sole.w, 0)
        XCTAssertTrue(simd_length(settled.axis).isFinite)
        records[first] = records[last]
        XCTAssertThrowsError(try ChapterFooting.validate(records, tracks: motion.tracks, route: route))
        records.removeLast()
        XCTAssertThrowsError(try ChapterFooting.validate(records, tracks: motion.tracks, route: route))
    }
}
