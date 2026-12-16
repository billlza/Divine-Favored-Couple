import AppKit
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class CloseupTests: XCTestCase {
    func testCloseupKeepsFiniteAnglesAndOpticalLimits() throws {
        XCTAssertNil(RainCloseup(eye: .zero, hit: .zero))
        XCTAssertNil(RainCloseup(eye: .zero, hit: [.nan, 0, 1]))
        XCTAssertNil(RainCloseup(eye: .zero, hit: [0, -1, 0]))
        var lens = try XCTUnwrap(RainCloseup(eye: [0, 1, 0.02], hit: .zero))
        let original = lens.back
        lens.adjust(dx: 1, dy: 2, scroll: 3, width: 0, fieldOfView: 35)
        XCTAssertEqual(lens.back, original)
        for (sign, power) in [(1.0, 1.35), (-1.0, 6.0)] {
            lens.adjust(dx: sign * 1e5, dy: sign * 1e5, scroll: sign * 1e5, width: 1200, fieldOfView: 35)
            XCTAssertEqual(lens.magnification, power)
            XCTAssertEqual(simd_length(lens.back), 1, accuracy: 0.00001)
            XCTAssertGreaterThan(simd_length(simd_cross(lens.back, [0, 1, 0])), 0.001)
        }
    }

    func testFocusStaysOnTheClickedFingerWhenTheRigRaisesTheFlute() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1600, height: 960))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.flute])
        view.onError = { XCTFail($0) }
        try player.update(.init(moment: .meal, active: true, inspecting: false, handset: false,
                                clay: false, reducedMotion: true, flute: true))
        _ = view.snapshot()
        let camera = try XCTUnwrap(view.pointOfView)
        let options = [SCNHitTestOption.searchMode: SCNHitTestSearchMode.all.rawValue]
        let eye = camera.simdWorldPosition
        let lens = try XCTUnwrap(camera.camera)
        let before = lens.fieldOfView

        func focus(_ point: CGPoint) -> CGFloat {
            // Two points on the ray must remain centred through a purely optical zoom.
            let samples = [0.98, 0.998].map { view.unprojectPoint(SCNVector3(point.x, point.y, $0)) }
            player.toggleCloseup(at: point)
            _ = view.snapshot()
            XCTAssertLessThan(lens.fieldOfView, before * 0.5)
            XCTAssertLessThan(simd_distance(camera.simdWorldPosition, eye), 0.00001)
            for sample in samples {
                let pixel = view.projectPoint(sample)
                XCTAssertEqual(pixel.x, view.bounds.midX, accuracy: 0.1)
                XCTAssertEqual(pixel.y, view.bounds.midY, accuracy: 0.1)
            }
            let distance = lens.focusDistance
            player.toggleCloseup(at: point)
            _ = view.snapshot()
            XCTAssertEqual(lens.fieldOfView, before, accuracy: 0.001)
            return distance
        }

        // The near hand shows its back, the far hand its palm. The tube occludes
        // the far hand, but the near finger must win over the tube on its ray.
        for (hand, x, y) in [("Playing_hand_R", 0.554, 0.711), ("Playing_hand_L", 0.591, 0.689)] {
            let finger = CGPoint(x: x * view.bounds.width, y: y * view.bounds.height)
            let hits = view.hitTest(finger, options: options)
            XCTAssertTrue(hits.contains { $0.node.name == hand && $0.node.skinner != nil })
            let shaft = try XCTUnwrap(hits.first { $0.node.name == "Hollow_bamboo_tube" })
            let depth = CGFloat(simd_distance(shaft.simdWorldCoordinates, eye))
            let distance = focus(finger)
            if hand == "Playing_hand_L" {
                XCTAssertEqual(distance, depth, accuracy: 0.0001)
            } else {
                XCTAssertLessThan(distance, depth - 0.01)
                XCTAssertGreaterThan(distance, depth - 0.045)
            }

            // Above the tube the fingertip alone stands in front of the trees.
            let tip = CGPoint(x: finger.x, y: (y + 0.013) * view.bounds.height)
            let tipHits = view.hitTest(tip, options: options)
            XCTAssertTrue(tipHits.contains { $0.node.name == hand && $0.node.skinner != nil })
            XCTAssertFalse(tipHits.contains { $0.node.name == "Hollow_bamboo_tube" })
            XCTAssertEqual(focus(tip), depth, accuracy: 0.04)
        }
    }

    func testFocusOnBreathingWolvesDoesNotTriggerTheWarning() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1600, height: 960))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.hut])
        view.player = player
        view.beginHold = { XCTFail("Framing the wolf started sending the warning") }
        view.choose = { _ in XCTFail("Framing the wolf advanced the chapter") }
        view.onError = { XCTFail($0) }
        try player.update(.init(moment: .wolves, active: true, inspecting: false, handset: false,
                                clay: false, reducedMotion: false))
        _ = view.snapshot()
        let point = CGPoint(x: view.bounds.width * 0.552, y: view.bounds.height * 0.665)
        let hit = try XCTUnwrap(view.hitTest(point, options: [.searchMode: SCNHitTestSearchMode.closest.rawValue]).first)
        XCTAssertEqual(hit.node.geometry?.firstMaterial?.name, "Winter_coat")
        XCTAssertEqual(hit.node.morpher?.targets.first?.name, "Inhale")
        let camera = try XCTUnwrap(view.pointOfView)
        let lens = try XCTUnwrap(camera.camera)
        let before = lens.fieldOfView
        let event = try XCTUnwrap(NSEvent.mouseEvent(with: .rightMouseDown, location: view.convert(point, to: nil),
                                                    modifierFlags: [], timestamp: 0, windowNumber: 0, context: nil,
                                                    eventNumber: 1, clickCount: 1, pressure: 1))
        view.rightMouseDown(with: event)
        _ = view.snapshot()
        XCTAssertLessThan(lens.fieldOfView, before * 0.5)
        let pixel = view.projectPoint(hit.worldCoordinates)
        XCTAssertEqual(pixel.x, view.bounds.midX, accuracy: 0.1)
        XCTAssertEqual(pixel.y, view.bounds.midY, accuracy: 0.1)
    }

    func testSecondaryClickFramesVisibleDetailWithoutChoosingAStoryBranch() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1200, height: 720))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.hut, .flute])
        view.player = player
        view.choose = { _ in XCTFail("A close-up triggered a story choice") }
        view.onError = { XCTFail($0) }
        func show(_ moment: RentalMoment, active: Bool = true, clay: Bool = false, flute: Bool = false) throws {
            try player.update(.init(moment: moment, active: active, inspecting: false, handset: false,
                                    clay: clay, reducedMotion: true, flute: flute))
            XCTAssertEqual(view.snapshot().size, view.bounds.size)
        }
        func rightClick(_ point: CGPoint) throws {
            let event = try XCTUnwrap(NSEvent.mouseEvent(with: .rightMouseDown, location: view.convert(point, to: nil),
                                                        modifierFlags: [], timestamp: 0, windowNumber: 0, context: nil,
                                                        eventNumber: 1, clickCount: 1, pressure: 1))
            view.rightMouseDown(with: event)
            XCTAssertEqual(view.snapshot().size, view.bounds.size)
        }
        try show(.meal)
        player.orbit(dx: -14, dy: 24, scroll: 4)
        _ = view.snapshot()
        let camera = try XCTUnwrap(view.pointOfView)
        let lens = try XCTUnwrap(camera.camera)
        let origin = camera.simdWorldTransform
        let initial = lens.fieldOfView
        let focus = lens.focusDistance
        let plate = try XCTUnwrap(view.scene?.rootNode.childNode(withName: "Duck_plate", recursively: true))
        let pixel = view.projectPoint(plate.convertPosition(SCNVector3(0, 0, 0.042), to: nil))
        let point = CGPoint(x: pixel.x, y: pixel.y)
        XCTAssertTrue(view.bounds.contains(point))
        let hit = try XCTUnwrap(view.hitTest(point, options: [.searchMode: SCNHitTestSearchMode.closest.rawValue]).first)
        let target = SIMD3<Float>(hit.worldCoordinates)
        XCTAssertNil(player.action(for: hit))
        try rightClick(point)
        XCTAssertLessThan(lens.fieldOfView, initial * 0.5)
        XCTAssertEqual(lens.focusDistance, CGFloat(simd_distance(target, camera.simdWorldPosition)), accuracy: 0.0001)
        XCTAssertGreaterThan(simd_dot(camera.simdWorldFront, simd_normalize(target - camera.simdWorldPosition)), 0.99999)
        let magnified = lens.fieldOfView
        try show(.meal, clay: true)
        XCTAssertEqual(lens.fieldOfView, magnified, accuracy: 0.0001)
        player.orbit(dx: 49, dy: -31, scroll: -46)
        XCTAssertLessThan(lens.fieldOfView, magnified)
        XCTAssertLessThan(simd_dot(camera.simdWorldFront, simd_normalize(target - camera.simdWorldPosition)), 0.99999)
        XCTAssertEqual(camera.simdWorldRight.y, 0, accuracy: 0.0001)
        XCTAssertLessThan(simd_distance(camera.simdWorldTransform.columns.3, origin.columns.3), 0.00001)
        try rightClick(.zero)
        for i in 0..<4 { XCTAssertLessThan(simd_distance(camera.simdWorldTransform[i], origin[i]), 0.00001) }
        XCTAssertEqual(lens.fieldOfView, initial, accuracy: 0.0001)
        XCTAssertEqual(lens.focusDistance, focus, accuracy: 0.0001)

        try rightClick(point)
        XCTAssertLessThan(lens.fieldOfView, initial * 0.5)
        try show(.meal, active: false)
        XCTAssertEqual(lens.fieldOfView, initial, accuracy: 0.0001)
        try rightClick(point)
        XCTAssertEqual(lens.fieldOfView, initial, accuracy: 0.0001)
        try show(.meal)
        try rightClick(point)
        try show(.meal, flute: true)
        let bank = try XCTUnwrap(view.pointOfView?.camera)
        XCTAssertEqual(bank.fieldOfView, 360 * atan(18.0 / 42.0) / .pi, accuracy: 0.0001)
        try show(.meal)
        XCTAssertEqual(lens.fieldOfView, initial, accuracy: 0.0001)
        XCTAssertEqual(lens.fStop, 2.45, accuracy: 0.0001)
    }
}
