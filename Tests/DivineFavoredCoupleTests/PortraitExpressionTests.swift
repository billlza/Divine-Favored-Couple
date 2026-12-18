import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

/// Check the scene as it was actually presented. USD animation can silently override
/// the values on the model node, or animate an eyelid without moving both lashes.
@MainActor
final class PortraitExpressionTests: XCTestCase {
    func testLidCurvatureBetweenImportedFramesAndDuringTheRequest() throws {
        for stage in [RainStageSet.hut, .flute] {
            let shot = try Performance(stage)
            shot.set.performance?.stage(.reply(.voice), reducedMotion: false)
            _ = try shot.draw(0)
            var midway = 0
            let start = stage == .hut ? 27 : 59
            for tick in 0...32 {
                let time = (Double(start) + Double(tick) / 4) / 24
                let blink = try shot.draw(time)
                if blink > 0.4, blink < 0.8 { midway += 1 }
            }
            XCTAssertGreaterThan(midway, 1, stage.rawValue)
            if let performance = shot.set.performance {
                performance.stage(.meal, reducedMotion: false)
                _ = try shot.draw(2)
                var closing = 0
                for frame in 0...24 {
                    let weight = try shot.draw(5.75 + Double(frame) / 40)
                    if weight > 0, weight < 1 { closing += 1 }
                }
                XCTAssertGreaterThan(closing, 4)
                performance.stage(.reply(.voice), reducedMotion: true)
                XCTAssertEqual(try shot.draw(6.5), 0, accuracy: 0.0001)
            }
        }
    }

    func testAllThreeLidSurfacesFollowTheImportedBlink() throws {
        for stage in [RainStageSet.hut, .flute] {
            let shot = try Performance(stage)
            shot.set.performance?.stage(.leak, reducedMotion: false)
            shot.set.articulate(0.5)
            _ = try shot.draw(0)
            var closure: [CGFloat] = []
            for t in [0.5, 1.15, 1.2, 1.25, 1.4, 2.0, 2.55, 2.60, 2.7, 3.0] {
                closure.append(try shot.draw(t))
                XCTAssertEqual(try shot.weight("Speak"), 0.75, accuracy: 0.0001)
                XCTAssertEqual(try shot.weight("Embouchure"), stage == .flute ? 1 : 0, accuracy: 0.0001)
                if stage == .hut {
                    XCTAssertEqual(try shot.weight("Pain"), 0.84, accuracy: 0.0001)
                    XCTAssertEqual(try shot.weight("Composed"), 1, accuracy: 0.0001)
                }
            }
            XCTAssertGreaterThan(try XCTUnwrap(closure.max()) - XCTUnwrap(closure.min()), 0.5, stage.rawValue)
        }
    }

    func testSheWaitsWithEyesClosedAndCanBeInterrupted() throws {
        let shot = try Performance(.hut)
        let table = try XCTUnwrap(shot.set.performance)
        table.stage(.meal, reducedMotion: false)
        for frame in 0...24 {
            if frame == 10 { table.stage(.meal, reducedMotion: false) }
            let closure = try shot.draw(Double(frame) / 5)
            if frame < 19 { XCTAssertEqual(closure, 0, accuracy: 0.0001) }
            if frame >= 22 { XCTAssertEqual(closure, 1, accuracy: 0.0001) }
        }
        table.stage(.reply(.voice), reducedMotion: false)
        XCTAssertEqual(try shot.draw(5), 0, accuracy: 0.0001)
        XCTAssertEqual(try shot.weight("Pain"), 0, accuracy: 0.0001)
        XCTAssertEqual(try shot.weight("Composed"), 0.16, accuracy: 0.0001)
        table.stage(.meal, reducedMotion: false)
        _ = try shot.draw(5.4)
        table.stage(.reply(.gesture), reducedMotion: false)
        _ = try shot.draw(5.6)
        for frame in 29...51 { _ = try shot.draw(Double(frame) / 5) }
        XCTAssertEqual(try shot.draw(10.4), 0, accuracy: 0.0001, "A cancelled request closed her eyes in another shot")
        table.stage(.meal, reducedMotion: true)
        XCTAssertEqual(try shot.draw(10.6), 1, accuracy: 0.0001)
        table.stage(.safe, reducedMotion: true)
        XCTAssertEqual(try shot.draw(10.8), 0, accuracy: 0.0001)
        XCTAssertEqual(try shot.weight("Pain"), 0.52, accuracy: 0.0001)
    }

    func testTwoBowsThenOneThankYouAndAnInterruptedRequest() throws {
        let shot = try Performance(.hut)
        let table = try XCTUnwrap(shot.set.performance)
        let head = try XCTUnwrap(shot.face.skinner?.bones.first { $0.name == "head" })
        table.stage(.meal, reducedMotion: false)
        var tilt: [Float] = []
        for frame in 0...81 {
            switch frame {
            case 5, 60: table.stage(.meal, reducedMotion: false)
            case 39: table.stage(.reply(.voice), reducedMotion: false)
            case 71: table.stage(.meal, reducedMotion: true)
            default: break
            }
            _ = try shot.draw(Double(frame) / 10)
            tilt.append(head.presentation.simdWorldFront.y)
        }
        // The local front of this imported joint points back. Breathing accounts
        // for at most 0.06 of vertical travel. Reframing must not restart a bow.
        XCTAssertGreaterThan(tilt[10] - tilt[0], 0.25)
        XCTAssertGreaterThan(tilt[27] - tilt[18], 0.19)
        XCTAssertGreaterThan(tilt[10], tilt[27])
        XCTAssertGreaterThan(tilt[49] - tilt[39], 0.13)
        XCTAssertLessThan(tilt[49], tilt[10])
        XCTAssertGreaterThan(tilt[70] - tilt[60], 0.25)
        for frame in [18, 38, 59] + Array(71...81) {
            XCTAssertEqual(tilt[frame], tilt[0], accuracy: 0.07, "Head still bowed at frame \(frame)")
        }
    }

    func testTheWarningTurnsHerHeadAndResetsWhenSheLeavesTheBasin() throws {
        let shot = try Performance(.hut)
        let scene = try XCTUnwrap(shot.set.performance)
        let head = try XCTUnwrap(shot.face.skinner?.bones.first { $0.name == "head" })
        let actor = try XCTUnwrap(shot.set.actor)
        let door = try shot.set.required("Door")
        let latch = try shot.set.required("DoorLatch")
        let mark = try shot.set.required("WashMark")
        let ferns = try shot.set.material("Wet_alder", below: shot.set.required("Rain_ferns"))
        let litter = try shot.set.material("Wet_alder", below: shot.set.required("Leaves_on_the_path"))
        XCTAssertFalse(ferns === litter)
        XCTAssertNotNil(ferns.shaderModifiers?[.geometry])
        XCTAssertNil(litter.shaderModifiers?[.geometry])
        try shot.set.pose(.frame(.warning, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        scene.stage(.wolves, reducedMotion: false)
        _ = try shot.draw(0)
        let initial = head.presentation.simdWorldFront
        let towardsDoor = simd_normalize(door.simdWorldPosition - head.presentation.simdWorldPosition)
        scene.stage(.warning, reducedMotion: false)
        for tick in 1...16 {
            if tick == 6 { scene.stage(.warning, reducedMotion: false) }
            _ = try shot.draw(Double(tick) / 10)
            XCTAssertLessThan(simd_distance(actor.presentation.simdWorldPosition, mark.simdWorldPosition), 0.00001)
            XCTAssertTrue(latch.isHidden)
        }
        // The local front of this imported head points back.
        let alerted = head.presentation.simdWorldFront
        XCTAssertGreaterThan(simd_dot(initial - alerted, towardsDoor), 0.12)
        XCTAssertGreaterThan(initial.y - alerted.y, 0.14)
        scene.stage(.safe, reducedMotion: false)
        _ = try shot.draw(1.7)
        XCTAssertFalse(latch.isHidden)
        XCTAssertFalse(head.hasActions)
        XCTAssertGreaterThan(simd_distance(actor.presentation.simdWorldPosition, mark.simdWorldPosition), 1)
        scene.stage(.warning, reducedMotion: true)
        _ = try shot.draw(1.8)
        XCTAssertLessThan(simd_distance(head.presentation.simdWorldFront, alerted), 0.1)
        XCTAssertFalse(head.hasActions)
        scene.stage(.wolves, reducedMotion: true)
        _ = try shot.draw(1.9)
        XCTAssertLessThan(simd_distance(head.presentation.simdWorldFront, initial), 0.1)
        XCTAssertEqual((ferns.value(forKey: "rainTimeScale") as? NSNumber)?.floatValue, 0)
    }

    func testGoldenReplyIsSingleShotAndCannotSurviveAChangeOfScene() throws {
        let shot = try Performance(.hut)
        let table = try XCTUnwrap(shot.set.performance)
        let answer = try shot.set.required("MealConsent")
        let strokes = try (0..<5).map { try shot.set.required("KeStroke" + String($0)) }
        table.stage(.meal, reducedMotion: false)
        _ = try shot.draw(0)
        XCTAssertTrue(answer.isHidden)
        table.stage(.reply(.gesture), reducedMotion: false)
        _ = try shot.draw(0.1)
        let start = answer.presentation.simdWorldPosition
        XCTAssertFalse(answer.isHidden)
        _ = try shot.draw(0.33)
        XCTAssertGreaterThan(try XCTUnwrap(strokes.first).presentation.opacity, 0.8)
        XCTAssertLessThan(try XCTUnwrap(strokes.last).presentation.opacity, 0.1)
        _ = try shot.draw(0.88)
        XCTAssertTrue(strokes.allSatisfy { $0.presentation.opacity > 0.95 })
        XCTAssertGreaterThan(answer.presentation.simdWorldPosition.y, start.y + 0.01)
        table.stage(.reply(.gesture), reducedMotion: false)
        for frame in 10...26 { _ = try shot.draw(Double(frame) / 10) }
        XCTAssertTrue(answer.isHidden)
        table.stage(.reply(.voice), reducedMotion: true)
        _ = try shot.draw(2.8)
        let still = answer.presentation.simdWorldPosition
        XCTAssertGreaterThan(still.y, start.y + 0.24)
        XCTAssertFalse(answer.isHidden)
        XCTAssertEqual(answer.presentation.opacity, 1, accuracy: 0.0001)
        _ = try shot.draw(3.3)
        XCTAssertEqual(simd_distance(still, answer.presentation.simdWorldPosition), 0, accuracy: 0.0001)
        table.stage(.reply(.gesture), reducedMotion: false)
        _ = try shot.draw(3.4)
        table.stage(.wolves, reducedMotion: false)
        _ = try shot.draw(3.5)
        XCTAssertTrue(answer.isHidden)
        XCTAssertFalse(answer.hasActions)
        XCTAssertTrue(strokes.allSatisfy { !$0.hasActions })
    }

    private struct Performance {
        let set: RainSet
        let renderer: SCNRenderer
        let face: SCNNode
        let lids: [(SCNNode, Int)]
        let brows: [(SCNNode, Int)]

        init(_ stage: RainStageSet) throws {
            set = try RainSet(stage)
            renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
            let actor = try XCTUnwrap(set.actor)
            let nodes = actor.childNodes { node, _ in node.morpher != nil }
            face = try XCTUnwrap(nodes.first { $0.geometry?.name == "Qingran_complexion" })
            lids = nodes.compactMap { node in
                guard let i = node.morpher?.targets.firstIndex(where: { $0.name == "Blink" }) else { return nil }
                return (node, i)
            }
            XCTAssertEqual(Set(lids.compactMap { $0.0.geometry?.name }),
                           ["Qingran_complexion", "Live_lashes_upper", "Live_lashes_lower"])
            let browNames = ["Brush_brow_R", "Brush_brow_L", "Sable_eyebrows"]
            brows = try browNames.map { name in
                let node = try XCTUnwrap(nodes.first { $0.geometry?.name == name }, name)
                let morpher = try XCTUnwrap(node.morpher, name)
                let pain = try XCTUnwrap(morpher.targets.firstIndex { $0.name == "Pain" }, name)
                let basis = try XCTUnwrap(node.geometry?.sources(for: .vertex).first, name)
                let target = try XCTUnwrap(morpher.targets[pain].sources(for: .vertex).first, name)
                XCTAssertEqual(target.vectorCount, basis.vectorCount, name)
                XCTAssertNotEqual(target.data, basis.data, name)
                return (node, pain)
            }
            renderer.scene = set.scene
            renderer.pointOfView = set.camera
            renderer.isPlaying = true
            try set.pose(.frame(.meal, paper: false, throughHandset: false, flute: stage == .flute),
                         yaw: 0, elevation: 0, zoom: 1)
        }

        func weight(_ key: String) throws -> CGFloat {
            let output = try XCTUnwrap(face.presentation.morpher)
            let i = try XCTUnwrap(output.targets.firstIndex { $0.name == key })
            return output.weight(forTargetAt: i)
        }

        func draw(_ time: TimeInterval) throws -> CGFloat {
            renderer.sceneTime = time
            _ = renderer.snapshot(atTime: time, with: CGSize(width: 240, height: 144), antialiasingMode: .none)
            let pain = try weight("Pain")
            for (node, slot) in brows {
                let surface = try XCTUnwrap(node.presentation.morpher)
                XCTAssertEqual(surface.weight(forTargetAt: slot), pain, accuracy: 0.0001,
                               "\(node.name ?? "brow") separated from the frown at \(time)")
            }
            let closure = try weight("Blink")
            let arc = try weight("LidArc")
            XCTAssertEqual(arc, 4 * closure * (1 - closure), accuracy: 0.005, "Lid follows a chord at \(time)")
            for (node, slot) in lids {
                let surface = try XCTUnwrap(node.presentation.morpher)
                XCTAssertEqual(surface.weight(forTargetAt: slot), closure, accuracy: 0.0001, "\(node.name ?? "lid") at \(time)")
                let correction = try XCTUnwrap(surface.targets.firstIndex { $0.name == "LidArc" })
                XCTAssertEqual(surface.weight(forTargetAt: correction), arc, accuracy: 0.0001, "\(node.name ?? "lid") at \(time)")
            }
            return closure
        }
    }
}
