import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor final class RainPreparationTests: XCTestCase {
    private func scene(_ moment: RentalMoment, handset: Bool = false, inspecting: Bool = false,
                       active: Bool = true, flute: Bool = false) -> RainStagePlayer.State {
        .init(moment: moment, active: active, inspecting: inspecting, handset: handset,
              clay: false, reducedMotion: true, flute: flute)
    }

    func testHandsetAndPaperUseOnlyTheSetsActuallyDrawn() {
        XCTAssertEqual(scene(.television).stages, [.rental])
        XCTAssertEqual(scene(.home, handset: true).stages, [.rental])
        XCTAssertEqual(scene(.leak, handset: true).stages, [.rental, .hut])
        XCTAssertEqual(scene(.meal, handset: true, inspecting: true).stages, [.rental])
        XCTAssertEqual(scene(.meal, handset: true, flute: true).stages, [.rental, .flute])
        XCTAssertEqual(scene(.meal, flute: true).stages, [.flute])
        XCTAssertEqual(scene(.reply(.gesture)).stages, [.hut])
        XCTAssertEqual(scene(.parcel).stages, [.landing])
        XCTAssertEqual(scene(.television).upcoming, .hut)
        XCTAssertEqual(scene(.leak).upcoming, .flute)
        XCTAssertEqual(scene(.wolves).upcoming, .landing)
        XCTAssertNil(scene(.television, active: false).upcoming)
        XCTAssertNil(scene(.meal, inspecting: true).upcoming)
        XCTAssertNil(scene(.parcel).upcoming)

        let playing = scene(.meal, flute: true)
        let inHands = scene(.meal, handset: true, flute: true)
        XCTAssertFalse(RainStageDisplay.waiting.isReady(for: playing))
        XCTAssertFalse(RainStageDisplay.failed("missing").isReady(for: playing))
        XCTAssertFalse(RainStageDisplay.ready([.rental]).isReady(for: inHands))
        let warm = RainStageDisplay.ready([.rental, .flute])
        XCTAssertTrue(warm.isReady(for: playing))
        XCTAssertTrue(warm.isReady(for: inHands))
        XCTAssertFalse(warm.isReady(for: scene(.meal)))
    }

    func testARepeatedOrSupersededRequestDoesNotPublishAnOldShot() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 960, height: 600))
        let player = RainStagePlayer(view)
        view.player = player
        defer { view.close() }

        player.assets.preload(.rental)
        player.assets.preload(.rental)
        let held = scene(.balance, active: false)
        let prepared = expectation(description: "The last request became visible")
        var reports: [RainStageDisplay] = []
        view.present(scene(.television), readAhead: false) { _ in XCTFail("Published the cancelled television") }
        view.present(held, readAhead: false) { display in
            reports.append(display)
            prepared.fulfill()
        }
        view.present(held, readAhead: false) { _ in XCTFail("Repeated the same import") }
        await fulfillment(of: [prepared], timeout: 45)
        XCTAssertEqual(reports, [.ready([.rental])])
        let room = try player.assets.require(.rental)
        XCTAssertTrue(view.scene === room.scene)
        XCTAssertTrue(view.pointOfView === room.camera)
        // A paused view will not draw a second frame to correct the initial pick ray.
        for item in [room.camera, try room.required("DisplayPixels")] {
            for column in 0..<4 {
                XCTAssertLessThan(simd_distance(item.simdWorldTransform[column], item.presentation.simdWorldTransform[column]), 0.00001)
            }
        }
        XCTAssertTrue(try room.required("Grip").isHidden)
        XCTAssertFalse(try room.required("PortraitGrip").isHidden)
        try await player.assets.prepare([.rental])
        XCTAssertTrue(try player.assets.require(.rental) === room)

        // A live display is an atomic pair. With only the desk prepared, a
        // request for the hut must leave the phone and its upright grip intact.
        XCTAssertThrowsError(try player.update(scene(.leak, handset: true))) { error in
            guard case StageAssetError.preparation(.hut) = error else { return XCTFail("Unexpected error \(error)") }
        }
        XCTAssertFalse(try room.required("PortraitGrip").isHidden)
        XCTAssertTrue(view.scene === room.scene)
    }

    func testClosingWhileWaitingForTheCharacterCannotPublishItsScene() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 960, height: 600))
        let player = RainStagePlayer(view)
        view.player = player
        defer { view.close() }
        view.onError = { _ in XCTFail("A closed scene reported an error") }
        view.present(scene(.meal), readAhead: true) { _ in XCTFail("A closed scene updated its view") }

        // Join the same read. Once this main actor task suspends, the import
        // belongs to the view and closing that view must cancel it for everyone.
        let joined = expectation(description: "Second request joined the in-flight import")
        let other = Task { @MainActor in
            joined.fulfill()
            try await player.assets.prepare([.hut])
        }
        await fulfillment(of: [joined], timeout: 10)
        view.close()
        do {
            try await other.value
            XCTFail("A closed view retained the pending import")
        } catch {
            XCTAssertTrue(error is CancellationError)
        }
        XCTAssertNil(view.onError)
        XCTAssertNil(view.scene)
        XCTAssertNil(view.pointOfView)
        XCTAssertTrue(player.assets.sets.isEmpty)
    }

    func testClosingBeforeActivationReleasesThePendingPresentation() async throws {
        let view = StageInputView(frame: .zero)
        let player = RainStagePlayer(view)
        view.player = player
        view.present(scene(.meal), readAhead: true) { _ in XCTFail("Published after close") }
        player.assets.preload(.hut)
        view.close()
        await Task.yield()
        XCTAssertNil(view.player)
        XCTAssertNil(view.pointOfView)
        XCTAssertNil(view.scene)
        XCTAssertTrue(player.assets.sets.isEmpty)
        do {
            try await player.assets.prepare([.hut])
            XCTFail("An abandoned view imported another scene")
        } catch {
            XCTAssertTrue(error is CancellationError)
        }
    }
}
