import AppKit
import SwiftUI
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class JourneyFinderTests: XCTestCase {
    func testFieldEditorRoutesNavigationButLeavesChineseCompositionAlone() {
        _ = NSApplication.shared
        var moves: [Int] = []
        var selected = 0
        var closed = 0
        let connection = ChapterField(
            text: .constant("294"), move: { moves.append($0) },
            submit: { selected += 1 }, close: { closed += 1 }
        ).makeCoordinator()
        let field = NSTextField()
        let view = NSTextView()
        let commands = [#selector(NSResponder.moveDown(_:)), #selector(NSResponder.moveUp(_:)),
                        #selector(NSResponder.insertNewline(_:)), #selector(NSResponder.cancelOperation(_:))]
        view.setMarkedText("qing", selectedRange: NSRange(location: 4, length: 0),
                           replacementRange: NSRange(location: NSNotFound, length: 0))
        XCTAssertTrue(view.hasMarkedText())
        for command in commands {
            XCTAssertFalse(connection.control(field, textView: view, doCommandBy: command))
        }
        XCTAssertTrue(moves.isEmpty)
        XCTAssertEqual(selected + closed, 0)
        view.unmarkText()
        XCTAssertFalse(connection.control(field, textView: view, doCommandBy: #selector(NSResponder.moveLeft(_:))))
        for command in commands {
            XCTAssertTrue(connection.control(field, textView: view, doCommandBy: command))
        }
        XCTAssertEqual(moves, [1, -1])
        XCTAssertEqual(selected, 1)
        XCTAssertEqual(closed, 1)
    }
}
