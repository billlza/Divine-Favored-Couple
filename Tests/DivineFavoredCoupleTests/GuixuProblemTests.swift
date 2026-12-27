import AppKit
import GameKernel
import SwiftUI
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class GuixuProblemTests: XCTestCase {
    func testOnlyLastLibertyRemovesTheEntireString() throws {
        let guide = try JourneyGuide(route: CangyunWalkRoute.load(.peachIsle))
        XCTAssertEqual(guide.notes.filter(\.isGoProblem).map(\.id.rawValue), ["peach_isle.game"])
        let original = GuixuProblem()
        var winning: [Int] = []
        for point in GuixuProblem.points {
            var study = original
            study.tryMove(at: point)
            if study.solved {
                winning.append(point)
                XCTAssertEqual(study.removed, Set([11, 12, 17]))
                XCTAssertEqual(study.stones[point], .white)
                XCTAssertFalse(study.stones.values.contains(.black))
                let result = study
                study.tryMove(at: 3)
                study.handle(.menuLeft)
                XCTAssertEqual(result, study)
            } else {
                XCTAssertEqual(study.stones, original.stones)
                XCTAssertEqual(study.feedback, original.stones[point] == nil ? .escaped : .occupied)
            }
        }
        XCTAssertEqual(winning, [18])
    }

    func testArrowInputCannotWrapAndCanSolveAfterTwoMisses() {
        var study = GuixuProblem()
        study.tryMove(at: -1)
        study.tryMove(at: GuixuProblem.points.upperBound)
        XCTAssertEqual(study, GuixuProblem())
        for _ in 0...5 { study.handle(.menuLeft) }
        study.handle(.menuUp)
        XCTAssertEqual(study.focus, 0)
        study.handle(.menuConfirm)
        XCTAssertEqual(study.feedback, .escaped)
        study.handle(.menuDown)
        study.handle(.menuRight)
        study.handle(.menuConfirm)
        XCTAssertEqual(study.feedback, .occupied)
        study.handle(.menuRight)
        XCTAssertEqual(study.feedback, .searching)
        study.handle(.menuDown)
        study.handle(.menuRight)
        study.handle(.menuDown)
        study.handle(.menuConfirm)
        XCTAssertTrue(study.solved)
    }

    func testStudyFitsANarrowAndAWideNotebook() throws {
        var study = GuixuProblem()
        for width in [CGFloat(288), CGFloat(596)] {
            for phase in ["trial", "capture"] {
                if phase == "capture" { study.tryMove(at: 18) }
                let panel = GuixuBoard(study: .constant(study)).frame(width: width)
                    .foregroundStyle(Folio.paper).padding(16).background(Folio.ink)
                let renderer = ImageRenderer(content: panel)
                renderer.scale = 2
                let image = try XCTUnwrap(renderer.cgImage)
                XCTAssertEqual(image.width, Int(width + 32) * 2)
                XCTAssertGreaterThanOrEqual(image.height, 528)
                if let folder = ProcessInfo.processInfo.environment["DFC_WORLD_EVIDENCE"] {
                    let bitmap = NSBitmapImageRep(cgImage: image)
                    let data = try XCTUnwrap(bitmap.representation(using: .png, properties: [:]))
                    let name = "Guixu_\(phase)_\(Int(width)).png"
                    try data.write(to: URL(fileURLWithPath: folder).appendingPathComponent(name), options: .atomic)
                }
            }
            study = GuixuProblem()
        }
    }
}
