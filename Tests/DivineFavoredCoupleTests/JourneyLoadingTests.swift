import ImageIO
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor final class JourneyLoadingTests: XCTestCase {
    func testOpeningArtIsBundledAndDecodable() throws {
        for name in ["wanqing_rain", "chapter_window", "chapter_amulet"] {
            let url = try XCTUnwrap(AppResources.bundle.url(forResource: name, withExtension: "jpg"))
            let source = try XCTUnwrap(CGImageSourceCreateWithURL(url as CFURL, nil))
            let image = try XCTUnwrap(CGImageSourceCreateImageAtIndex(source, 0, nil))
            XCTAssertGreaterThanOrEqual(image.width, 1100, name)
            XCTAssertGreaterThanOrEqual(image.height, 720, name)
            if name == "wanqing_rain" {
                XCTAssertEqual(CGSize(width: image.width, height: image.height), WanqingLamplight.painting)
            }
        }
    }

    func testLanternFollowsTheRightAnchoredCropAcrossWindowShapes() {
        let painting = WanqingLamplight.painting
        for viewport in [WindowConfig.minimumSize, WindowConfig.defaultSize, CGSize(width: 1960, height: 810)] {
            let frame = WanqingLamplight.frame(in: viewport)
            let scale = max(viewport.width / painting.width, viewport.height / painting.height)
            let lamp = CGPoint(x: frame.minX + 246 * scale, y: frame.minY + 138 * scale)
            XCTAssertEqual(lamp.x, viewport.width - (painting.width - 1286) * scale, accuracy: 0.01)
            XCTAssertEqual(lamp.y, viewport.height / 2 + (528 - painting.height / 2) * scale, accuracy: 0.01)
            XCTAssertTrue(CGRect(origin: .zero, size: viewport).contains(lamp))
        }
    }

    func testReducedMotionParksTheRippleAndARealDropPrecedesTheWave() {
        let parked = InkRipple(time: 0, still: true)
        for sample in -120...120 {
            let time = Double(sample) / 24
            XCTAssertEqual(InkRipple(time: time, still: true), parked)
            let moving = InkRipple(time: time, still: false)
            XCTAssertTrue((0...1).contains(moving.drop))
            XCTAssertTrue((0...1).contains(moving.spread))
            if moving.drop < 1 { XCTAssertEqual(moving.spread, 0) }
        }
        XCTAssertLessThan(InkRipple(time: 0.25, still: false).drop, InkRipple(time: 0.78, still: false).drop)
        XCTAssertGreaterThan(InkRipple(time: 1.5, still: false).spread, 0)
    }

    func testTurningTheAtlasOrRetryingRejectsAnOldFailure() async throws {
        var preview = AtlasPreview()
        let initial = preview.ticket
        preview.turnPage()
        let next = preview.ticket
        preview.finish(.failure(StageAssetError.missing("上页")), ticket: initial)
        guard case .reading = preview.page else { return XCTFail("A superseded page covered the new read") }

        preview.finish(.failure(StageAssetError.missing("山河图志")), ticket: next)
        guard case .failed(let message) = preview.page else { return XCTFail("Import failure not visible") }
        XCTAssertTrue(message.contains("山河图志"))

        preview.turnPage()
        let retry = preview.ticket
        XCTAssertNotEqual(next, retry)
        let landscape = try await AtlasLandscapeLoader.shared.load("wanqing")
        preview.finish(.success(landscape), ticket: next)
        guard case .reading = preview.page else { return XCTFail("An older ticket completed the retry") }
        preview.finish(.success(landscape), ticket: retry)
        preview.finish(.failure(StageAssetError.missing("迟到的失败")), ticket: retry)
        guard case .ready(let shown) = preview.page else { return XCTFail("A later callback hid the scene") }
        XCTAssertTrue(shown === landscape)
    }

    func testJoinedPreparationOnlyReportsTheVisibleImportAndNeverAResidentSet() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 640, height: 420))
        let player = RainStagePlayer(view)
        view.player = player
        defer { view.close() }
        let assets = player.assets
        assets.preload(.rental)
        let ready = expectation(description: "The visible camera is ready")
        let cancelled = RainStagePlayer.State(moment: .meal, active: false, inspecting: false, handset: false,
                                              clay: false, reducedMotion: true)
        let current = RainStagePlayer.State(moment: .desk, active: false, inspecting: false, handset: false,
                                            clay: false, reducedMotion: true)
        var progress: [RainStagePreparation] = []
        view.present(cancelled, readAhead: false, pending: { _ in
            XCTFail("The superseded set acquired the loading curtain")
        }, report: { _ in XCTFail("The superseded camera became visible") })
        view.present(current, readAhead: false, pending: { progress.append($0) }) { display in
            XCTAssertTrue(display.isReady(for: current))
            XCTAssertFalse(display.isReady(for: cancelled))
            ready.fulfill()
        }
        await fulfillment(of: [ready], timeout: 45)
        XCTAssertEqual(progress.map(\.stage), [.rental])
        XCTAssertTrue(try XCTUnwrap(progress.first).preparingSurfaces)
        let room = try assets.require(.rental)
        XCTAssertTrue(room.scene === view.scene)
        try await assets.prepare([.rental]) { _ in XCTFail("The warm camera flashed a loading curtain") }
    }
}
