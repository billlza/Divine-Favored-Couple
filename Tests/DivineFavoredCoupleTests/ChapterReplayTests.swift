import Foundation
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class ChapterReplayTests: XCTestCase {
    private let first: [Float] = [0, 1.3, 0, 1, 1.27, -5, 30]
    private let second: [Float] = [0.02, 1.3, 0, 1, 1.27, -5, 31]

    private func take(_ samples: [[Float]], note: String = "ruins.cells") throws -> ChapterReplay.Take {
        let payload = try JSONSerialization.data(withJSONObject: ["note": note, "samples": samples])
        let track = try JSONDecoder().decode(ChapterReplay.Take.self, from: payload)
        try track.validate(noteID: "ruins.cells", length: 2, station: [0,1,0], reach: 7.5)
        return track
    }

    func testLensFollowsTheFractionalFrameAndStopsAtBothEnds() throws {
        let clip = try take([first, second])
        XCTAssertEqual(clip.camera(at: -1).eye, [0, 1.3, 0])
        XCTAssertEqual(clip.camera(at: 0.5).eye, [0.01, 1.3, 0])
        XCTAssertEqual(clip.camera(at: 0.5).fieldOfView, 30.5)
        XCTAssertEqual(clip.camera(at: 13).eye, [0.02, 1.3, 0])
    }

    func testRejectsUnboundTruncatedOrExtendedClips() {
        XCTAssertThrowsError(try take([first, second], note: "rosy_cliff.wounded"))
        XCTAssertThrowsError(try take([first]))
        XCTAssertThrowsError(try take([first, second, second]))
        XCTAssertThrowsError(try take([first, second + [0]]))
        XCTAssertThrowsError(try take([first, Array(second.dropLast())]))
        XCTAssertThrowsError(try take(Array(repeating: first, count: 482)))
    }

    func testRejectsCutsAndBetweenFrameSingularities() {
        XCTAssertThrowsError(try take([first, [0.201, 1.3, 0, 1, 1.27, -5, 30]]))
        XCTAssertThrowsError(try take([first, [0.02, 1.3, 0, 1, 1.27, -5, 35]]))
        XCTAssertThrowsError(try take([first, [0, 1.3, 0, -1, 1.27, 5, 30]]))
        let far: [Float] = [8, 1.3, 0, 9, 1.27, -5, 30]
        XCTAssertThrowsError(try take([far, far]))
        // The angular step is tiny and both endpoint views are legal.
        // Interpolation runs through a vertical look direction at 25%.
        let a: [Float] = [0,0,0,0,50,0.5,29]
        let b: [Float] = [0,0,0,0,50,-1.5,29]
        XCTAssertNoThrow(try take([a, a]))
        XCTAssertNoThrow(try take([b, b]))
        XCTAssertThrowsError(try take([a, b]))
    }
}
