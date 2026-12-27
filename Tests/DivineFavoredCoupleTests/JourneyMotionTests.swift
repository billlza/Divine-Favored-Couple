import Foundation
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
