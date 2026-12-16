import AVFoundation
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RiverPerformanceTests: XCTestCase {
    func testTheTubeFollowsTheMouthOverManyLoopsAndTheNextPerformanceStartsAtRest() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 480, height: 288))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.flute, .rental])
        let bank = try player.assets.require(.flute)
        let tube = try bank.required("FlutePerformance")
        let actor = try XCTUnwrap(bank.actor)
        let hands = actor.childNodes { node, _ in
            node.geometry?.name?.hasPrefix("Playing_hand_") == true && node.skinner != nil
        }
        let skin = try XCTUnwrap(hands.first?.skinner)
        let head = try XCTUnwrap(skin.bones.first { $0.name == "head" })
        let fingers = try fluteFingersFromMouthpiece.map { name in
            try XCTUnwrap(skin.bones.first { $0.name == name })
        }
        let closed = fingers.map { $0.presentation.simdOrientation }
        let atLips = head.simdConvertPosition(tube.simdWorldPosition, from: nil)
        let rig = try XCTUnwrap(skin.skeleton)
        let skeleton = try XCTUnwrap(rig.animationPlayer(forKey: XCTUnwrap(rig.animationKeys.first)))
        let interval = skeleton.animation.duration
        let audio = try AVAudioFile(forReading: XCTUnwrap(AppResources.bundle.url(forResource: "hut_flute_phrase", withExtension: "wav")))
        XCTAssertEqual(interval, Double(audio.length) / audio.processingFormat.sampleRate, accuracy: 0.00001)
        XCTAssertEqual(try XCTUnwrap(tube.animationPlayer(forKey: "transform")).animation.duration, interval, accuracy: 0.00001)

        func play(_ flute: Bool, active: Bool = true, clay: Bool = false) throws {
            try player.update(.init(moment: flute ? .meal : .desk, active: active, inspecting: false, handset: false,
                                    clay: clay, reducedMotion: false, flute: flute))
        }
        try play(true)
        let renderer = SCNRenderer(device: try XCTUnwrap(view.device), options: nil)
        renderer.scene = bank.scene
        renderer.pointOfView = bank.camera
        renderer.autoenablesDefaultLighting = false
        renderer.isPlaying = true
        var furthest: Float = 0

        func draw(_ time: Double, lifted: Set<Int>? = nil) {
            renderer.sceneTime = time
            _ = renderer.snapshot(atTime: time, with: CGSize(width: 160, height: 96), antialiasingMode: .none)
            let mouth = head.presentation.simdConvertPosition(tube.presentation.simdWorldPosition, from: nil)
            furthest = max(furthest, simd_distance(mouth, atLips))
            if let lifted {
                for i in fingers.indices {
                    let angle = (fingers[i].presentation.simdOrientation * closed[i].inverse).angle
                    XCTAssertEqual(angle, lifted.contains(i) ? 0.163 : 0, accuracy: 0.005, "\(i) at \(time)")
                }
            }
        }

        draw(0, lifted: [])
        for repeatIndex: Double in [0, 1, 5, 20, 50] {
            let start = interval * repeatIndex
            for frame: Double in [1, 2, 9, 17, 29] { draw(start + frame / 24) }
            draw(start + 1.42, lifted: [5])
            draw(start + 2.98, lifted: [2, 4, 5])
            draw(start + 12.52, lifted: [1, 2, 4, 5])
            if repeatIndex < 50 {
                for fraction in [0.0625, 0.25, 0.5, 0.75] { draw(start + (575 + fraction) / 24) }
            }
        }
        // Changing the surface while playing must not start the animation over.
        let ending = interval * 50 + 12.57
        try play(true, clay: true)
        draw(ending, lifted: [1, 2, 4, 5])
        try play(false)
        let replay = ending + 1
        try play(true)
        draw(replay, lifted: [])
        draw(replay + 1.42, lifted: [5])
        draw(replay + 2.98, lifted: [2, 4, 5])
        try play(true, active: false)
        try play(true)
        draw(replay + 4, lifted: [])
        draw(replay + 5.42, lifted: [5])
        // Measured in the head's frame. The clearance at the lips is about 0.2 mm.
        XCTAssertLessThan(furthest, 0.000002, "The instrument slipped relative to the lips")
    }
}
