import XCTest
@testable import DivineFavoredCoupleApp

/// What is said at the Pingxi town gate today, who says it, and in which order.
/// The conversation is about to become script data; that data has to say the same.
final class PingxiGateConversationTests: XCTestCase {
    private let lines: [DialogueLine] = [.streetQuestion, .streetSleeves, .streetAnswer]

    func testTheGateConversationIsThreeLinesBetweenChenAndLi() {
        XCTAssertEqual(lines.map(\.words), [
            "剑已经收了，衣裳也换过了。怎么还有人回头看？",
            "你看人家的袖口。洗了又补，补了又洗。我们这身布，在这里还是太新。",
            "那就慢点走。总不能进了人家的镇子，还只顾看自己的脚。",
        ])
        XCTAssertEqual(lines.map(\.voice), [.chen, .li, .chen])
        XCTAssertEqual(lines.map(\.voice.rawValue), ["陈怀安", "李清然", "陈怀安"])
        // No other recorded line belongs to the street.
        XCTAssertEqual(DialogueLine.allCases.filter { $0.rawValue.hasPrefix("street") }, lines)
    }

    func testEachLineIsSpokenFromItsOwnRecording() {
        let recordings = ["voice_streetQuestion", "voice_streetSleeves", "voice_streetAnswer"]
        XCTAssertEqual(lines.map(\.recording), recordings)
        for name in recordings {
            XCTAssertNotNil(AppResources.bundle.url(forResource: name, withExtension: "wav"), name)
        }
    }

    /// The table of lines is private to the view that plays it, so it is read from the source the view ships from.
    func testTheViewPlaysTheLinesInOrderWithTheirAuthoredGlances() throws {
        let file = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("Sources/DivineFavoredCoupleApp/Views/Components/StreetConversationView.swift")
        let source = try String(contentsOf: file, encoding: .utf8)
        let start = try XCTUnwrap(source.range(of: "private static let lines: [(take: DialogueLine, look: SIMD2<Float>)] = ["))
        let end = try XCTUnwrap(source.range(of: "\n    ]\n", range: start.upperBound..<source.endIndex))
        let table = source[start.upperBound..<end.lowerBound]
        let entries = table.matches(of: #/\(\.(\w+), SIMD2\((-?[\d.]+), (-?[\d.]+)\)\)/#)
        XCTAssertEqual(entries.map { String($0.output.1) }, lines.map(\.rawValue))
        let glances = try entries.map { SIMD2(try XCTUnwrap(Float($0.output.2)), try XCTUnwrap(Float($0.output.3))) }
        // The authored looks, with a positive yaw to her right as her gaze has it: right, left, right; up, down, down.
        XCTAssertEqual(glances, [SIMD2(0.12, 0.025), SIMD2(-0.20, -0.045), SIMD2(0.09, -0.055)])
    }
}
