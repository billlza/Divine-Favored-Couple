import XCTest
@testable import GameKernel

final class EngineVersionTests: XCTestCase {
    func testLuckScoreMilliInitClampsToRange() {
        XCTAssertEqual(LuckScore(milli: 0).value, 0)
        XCTAssertEqual(LuckScore(milli: 200_000).value, 100_000)
        XCTAssertEqual(LuckScore(milli: -200_000).value, -100_000)
    }
}
