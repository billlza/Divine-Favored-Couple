import Foundation
import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class JourneyMotionTests: XCTestCase {
    private func decode(samples: [[Float]], still: Int = 0, fps: Int = 24,
                        appearance: [Float]? = nil, hemScale: [Float]? = nil) throws -> JourneyMotion {
        var track: [String: Any] = ["name": "Wrist", "pivot": [0, 2, 8], "samples": samples]
        if let appearance { track["appearance"] = appearance }
        if let hemScale { track["hemScale"] = hemScale }
        let motion: [String: Any] = ["tracks": [track], "radius": 8, "focus": [0, 2, 8],
                                     "still": still, "fps": fps]
        return try JSONDecoder().decode(JourneyMotion.self, from: JSONSerialization.data(withJSONObject: motion))
    }

    private let origin: [Float] = [0, 0, 0, 0, 0, 0, 1]
    private let turn: [Float] = [0, 2, 0, 0, 0, 1, 0]

    func testKitchenStepsLoopOnlyOnTheAmbientClock() throws {
        func decodeKitchen(indices: [Int]?, end: [Float], fades: Bool = false) throws -> JourneyMotion {
            let direct: [String: Any] = ["name": "Walker", "pivot": [0, 2, 8], "samples": [origin, turn, turn]]
            let activity: [Float] = [0.06, 0, 0, 0, 0, 0, 1]
            var tool: [String: Any] = ["name": "Kitchen | ladle", "pivot": [0, 2, 8],
                                       "samples": [origin, activity, end]]
            if fades { tool["appearance"] = [0.0, 0.01, 0.03, 0.05] }
            var payload: [String: Any] = ["tracks": [direct, tool], "radius": 8, "focus": [0, 2, 8],
                                          "still": 0, "fps": 24]
            if let indices { payload["ambientTracks"] = indices }
            let data = try JSONSerialization.data(withJSONObject: payload)
            return try JSONDecoder().decode(JourneyMotion.self, from: data)
        }
        let motion = try decodeKitchen(indices: [1], end: origin)
        try motion.validate(duration: 2/24, used: [0, 1])
        // A parked visitor can still see the ladle. Closing the loop or
        // changing the chapter pose cannot pull the other actor along.
        let anchor = SIMD4<Float>(0, 2, 8, 1)
        for lap: Double in [0, 1, 10_000_000] {
            let t = lap / 12
            let start = motion.pose(seconds: 2/24, ambience: t)
            let middle = motion.pose(seconds: -1, ambience: t + 1/24)
            XCTAssertEqual((start[1] * anchor).x, 0, accuracy: 0.00001)
            XCTAssertEqual((middle[1] * anchor).x, 0.06, accuracy: 0.00001)
            XCTAssertEqual((start[0] * anchor).y, 4, accuracy: 0.00001)
            XCTAssertEqual((middle[0] * anchor).y, 2, accuracy: 0.00001)
        }
        let malformed: [[Int]?] = [nil, [], [1, 1], [2], [0], [0, 1], [-1]]
        for ids in malformed {
            let bad = try decodeKitchen(indices: ids, end: origin)
            XCTAssertThrowsError(try bad.validate(duration: 2/24, used: [0, 1]))
        }
        let jump = try decodeKitchen(indices: [1], end: turn)
        let fades = try decodeKitchen(indices: [1], end: origin, fades: true)
        XCTAssertThrowsError(try jump.validate(duration: 2/24, used: [0, 1]))
        XCTAssertThrowsError(try fades.validate(duration: 2/24, used: [0, 1]))
    }

    func testGatheredHemStaysOnTheFloorWithoutMovingSideways() throws {
        let clip = try decode(samples: [origin, origin], hemScale: [1, 0.36])
        try clip.validate(duration: 1/24, used: [0])
        let heel = SIMD4<Float>(0.34, 2, 8.19, 1)
        let belt = heel + SIMD4(0, 1, 0, 0)
        for i in 0...24 {
            let t = Float(i)/24
            let model = clip.pose(seconds: t/24)[0]
            XCTAssertLessThan(simd_distance(model*heel, heel), 0.00001)
            XCTAssertEqual((model*belt).y, 3 - t*0.64, accuracy: 0.00001)
        }
        for scales: [Float] in [[], [1], [0.93, 1], [1, 0], [1, 1.19], [1, 0.21]] {
            let malformed = try decode(samples: [origin, origin], hemScale: scales)
            XCTAssertThrowsError(try malformed.validate(duration: 1/24, used: [0]))
        }
        let loose = try decode(samples: [origin, turn], hemScale: [1,0.62])
        XCTAssertThrowsError(try loose.validate(duration: 1/24, used: [0]))
    }

    func testWalkPlaybackRejectsOneFrameFlipsButAcceptsQuaternionSigns() throws {
        let negative: [Float] = [0, 0, 0, 0, 0, 0, -1]
        let slight: [Float] = [0, 0, 0, 0, 0, 0.5, sqrt(0.75)]
        let valid = try decode(samples: [origin, negative, slight])
        try valid.validatePlayback()
        let flip = try decode(samples: [origin, turn])
        XCTAssertThrowsError(try flip.validatePlayback())
        let leap: [Float] = [0, 0, 0, 0, 0, sin(.pi * 0.251), cos(.pi * 0.251)]
        XCTAssertThrowsError(try decode(samples: [origin, leap]).validatePlayback())
    }

    func testRegrowthFollowsTheMovingWristAndVanishesWithTheBody() throws {
        struct Take: Decodable {
            let motion: JourneyMotion
            let lighting: JourneyLighting
        }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "ember_arm.runtime", withExtension: "json"))
        let data = try Data(contentsOf: url)
        let take = try JSONDecoder().decode(Take.self, from: data)
        let clip = take.motion
        try clip.validateRegrowth(for: nil)
        let chain = try XCTUnwrap(clip.regrowth)
        let lower = clip.tracks[chain[1]]
        let age = try XCTUnwrap(lower.appearance).y
        let pose = clip.pose(seconds: age)
        let wrist = pose[chain[2]] * SIMD4(clip.tracks[chain[2]].pivot, 1)
        var lights = take.lighting.uniforms(eye: .zero)
        let backup = lights.near[1]
        lights.event.w = age
        clip.followFlame(&lights, pose: pose)
        XCTAssertEqual(lights.near[1], backup)
        XCTAssertTrue(clip.revealsAlongArm(at: age))
        XCTAssertFalse(clip.revealsAlongArm(at: 16.7))
        // There is a short overlap between the forearm and the palm.
        // Its front must still be within one hand of the moving wrist.
        let offset = lights.near[0] - wrist - [0, 0.139, 0, 0]
        XCTAssertLessThan(simd_length(SIMD3(offset.x, offset.y, offset.z)), 0.03)
        XCTAssertGreaterThan(lights.near[0].w, 0)
        for time: Float in [-1, 0, 7.5, 13.75, 18.5] {
            var idle = take.lighting.uniforms(eye: .zero)
            idle.event.w = time
            clip.followFlame(&idle, pose: clip.pose(seconds: time))
            XCTAssertEqual(idle.near[0].w, 0)
        }
        let marks = try XCTUnwrap(clip.soles)
        let foot = try XCTUnwrap(marks.first { record in
            record.track.map { clip.tracks[$0].name == "Oni | station" } == true
        })
        let root = clip.tracks[try XCTUnwrap(foot.track)]
        let pressure = root.coverage(at: 16.7)
        XCTAssertGreaterThan(pressure, 0)
        XCTAssertLessThan(pressure, 1)
        let contact = foot.contact(pose: pose, coverage: pressure)
        XCTAssertEqual(contact.sole.w, 0.57 * pressure)
        XCTAssertEqual(foot.contact(pose: pose, coverage: root.coverage(at: 18)).sole.w, 0)
        let doc = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        var edited = try XCTUnwrap(doc["motion"] as? [String: Any])
        for bad in [Array(chain.dropLast()), Array(chain.reversed()), [chain.count + clip.tracks.count] + Array(chain.dropFirst())] {
            edited["regrowth"] = bad
            let corrupt = try JSONDecoder().decode(JourneyMotion.self, from: JSONSerialization.data(withJSONObject: edited))
            XCTAssertThrowsError(try corrupt.validateRegrowth(for: nil))
        }
    }

    func testInterpolationKeepsTheGripAtItsPivotAndRetainsLength() throws {
        let clip = try decode(samples: [origin, turn])
        try clip.validate(duration: 1 / 24, used: [0])
        let grip = SIMD4<Float>(0, 2, 8, 1)
        let tip = grip + SIMD4(1, 0, 0, 0)
        XCTAssertEqual(clip.pose(seconds: -1)[0] * tip, tip)
        for i in 0...24 {
            let t = Float(i) / 24
            let frame = clip.pose(seconds: t / 24)[0]
            XCTAssertLessThan(simd_distance(frame * grip, grip + SIMD4(0, 2*t, 0, 0)), 0.00001)
            XCTAssertEqual(simd_distance(frame * grip, frame * tip), 1, accuracy: 0.00001)
        }
        XCTAssertEqual(clip.pose(seconds: 90)[0] * tip, SIMD4(-1, 4, 8, 1))
    }

    func testEntrancesAndDeparturesRespectTheClipAndDoNotPopAtEndpoints() throws {
        let samples = Array(repeating: origin, count: 49)
        let limits: [Float] = [0.25, 0.75, 1, 2]
        let clip = try decode(samples: samples, appearance: limits)
        try clip.validate(duration: 2, used: [0])
        let part = try XCTUnwrap(clip.tracks.first)
        for (t, expected): (Float, Float) in [(0, 0), (0.25, 0), (0.5, 0.5), (0.75, 1),
                                             (1, 1), (1.5, 0.5), (2, 0)] {
            XCTAssertEqual(part.coverage(at: t), expected, accuracy: 0.0001)
        }
        for invalid: [Float] in [[0, 0, 1, 3], [-1, 0, 1, 2], [0, 1, 1, 2],
                                 [1, 1, 1.5, 2], [0, 0, 1, 1], [0, 0, 2, 1]] {
            let broken = try decode(samples: samples, appearance: invalid)
            XCTAssertThrowsError(try broken.validate(duration: 2, used: [0]))
        }
        let still = try decode(samples: samples, appearance: [0, 0, 2, 2])
        try still.validate(duration: 2, used: [0])
        XCTAssertEqual(still.tracks[0].coverage(at: 2), 1)
        XCTAssertEqual(still.tracks[0].coverage(at: 0), 1)
    }

    func testALongCastNeedsTwoBoundedTakesAndTheDeclaredDuration() throws {
        let joined = try decode(samples: .init(repeating: origin, count: 865))
        let route = try CangyunWalkRoute.load(.zhenwuArray)
        try joined.validate(duration: 36, used: [0], route: route)
        XCTAssertThrowsError(try joined.validate(duration: 36, used: [0]))
        let unsplit = try CangyunWalkRoute.load(.riverPass)
        XCTAssertThrowsError(try joined.validate(duration: 36, used: [0], route: unsplit))
        let shorter = try decode(samples: .init(repeating: origin, count: 817))
        XCTAssertThrowsError(try shorter.validate(duration: 34, used: [0], route: route))
        let tooLong = try decode(samples: .init(repeating: origin, count: 962))
        XCTAssertThrowsError(try tooLong.validate(duration: 961.0/24, used: [0], route: route))
    }

    func testInvalidFrameReferenceAndUnboundChannelsCannotReachTheEncoder() throws {
        let clip = try decode(samples: [origin, turn])
        XCTAssertThrowsError(try clip.validate(duration: 1/24, used: []))
        XCTAssertThrowsError(try clip.validate(duration: 1/24, used: [0, 1]))
        XCTAssertThrowsError(try clip.validate(duration: 4.5, used: [0]))
        for (still, fps) in [(1, 24), (2, 24), (0, 0), (-1, 24)] {
            XCTAssertThrowsError(try decode(samples: [origin, turn], still: still, fps: fps)
                .validate(duration: 1/24, used: [0]))
        }
        for bad in [[Float](), [0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 1, 1], [301, 0, 0, 0, 0, 0, 1]] {
            XCTAssertThrowsError(try decode(samples: [origin, bad]))
        }
    }
}
