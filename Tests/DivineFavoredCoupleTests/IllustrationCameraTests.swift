import MetalKit
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp
@testable import GameKernel

extension CharacterNativeRuntimeTests {
    /// The reference is used only to choose the camera. No illustration enters the render pass.
    func testIllustrationCameras() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let renderer = try Character3DRenderer(device: device, asset: asset)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let scale = ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"] == nil ? 1 : 2

        @discardableResult
        func photograph(_ name: String, height: Float, yaw: Float = 0, roll: Float = 0,
                        target: SIMD3<Float> = [0, 1.542, -0.065], distance: Float = 1.6,
                        width: Int = 960, rows: Int = 1080, gaze: GazePose = .ahead,
                        scenery: CangyunRuntimeScene? = nil, time: Double = 0) throws -> [UInt8] {
            let angle = yaw * .pi / 180
            let back = SIMD3<Float>(sin(angle), 0, -cos(angle))
            renderer.update(time: time, seconds: 0, traveller: stage.shown.traveller, gaze: gaze)
            let framing = Framing.portrait(width: width * scale, height: rows * scale, metres: height,
                                           distance: distance, roll: roll * .pi / 180)
            let origin = scenery == nil ? SIMD3<Float>.zero : stage.simulation.motor.position
            let unit = CharacterPlacement.metresPerUnit
            renderer.modelMatrix = CharacterPlacement.model(at: origin, facing: 0, metreCoordinates: true)
            let focus = origin + target * unit
            return try capture(renderer, device: device, eye: focus + distance * unit * back, target: focus,
                        name: name, scene: scenery, framing: framing)
        }

        // The line through the pupils rises towards the right in the portrait.
        // Keep an upright view, an oblique view and a profile of the same pose.
        try photograph("ReferenceFace", height: 0.30, yaw: 3, roll: 9.7)
        try photograph("Front", height: 0.34)
        try photograph("Turn", height: 0.34, yaw: 32)
        let profile = try photograph("Profile", height: 0.34, yaw: -85)
        checkNeckLighting(profile, scale: scale)
        // Move into the opening between the short locks, then around
        // the cheek to inspect overlapping hair at a grazing angle.
        try photograph("Eye", height: 0.067, target: [-0.033, 1.551, -0.09], width: 624, rows: 468)
        try photograph("Temple", height: 0.161, yaw: -68, target: [-0.061, 1.515, -0.072],
                       distance: 1.04, width: 480, rows: 540)
        try photograph("Hand", height: 0.205, yaw: 33, target: [0.28, 0.858, -0.201],
                       distance: 0.67, width: 474, rows: 512)
        // Check the relief from an oblique angle, the waist drop and
        // the short teal fibres against the longer dark hair.
        try photograph("Pendant", height: 0.082, yaw: 14, target: [-0.046, 1.004, -0.145],
                       distance: 0.52, width: 448, rows: 542)
        try photograph("SilkTips", height: 0.153, yaw: -9, target: [-0.046, 0.953, -0.153],
                       distance: 0.57, width: 376, rows: 562)
        try photograph("Lobe", height: 0.137, yaw: 13, target: [0.074, 1.483, -0.024],
                       distance: 0.62, width: 364, rows: 518)
        // In the white costume illustration the shoulders turn away while
        // the eyes return towards the viewer. Use the in-game gaze limits.
        let turn: Float = 24 * .pi / 180
        let gaze = try XCTUnwrap(GazeSolver.solve(eye: .zero, facing: 0, target: [sin(turn), -0.076, -cos(turn)]))
        try photograph("Collar", height: 0.66, yaw: 29, target: [0, 1.205, -0.08], width: 864, rows: 1152, gaze: gaze)
        try photograph("WhiteRobe", height: 1.34, yaw: 31, roll: 2, target: [0, 1.115, 0], distance: 4.4,
                       width: 1160, rows: 1290, gaze: gaze)
        try photograph("Silhouette", height: 1.94, target: [0, 0.88, 0], distance: 4.9, width: 900, rows: 1400)
        try photograph("Back", height: 1.24, yaw: 163, target: [0, 1.165, 0], distance: 3.4)
        try photograph("PingxiDay", height: 0.62, yaw: -18, target: [0, 1.42, -0.052],
                       scenery: CangyunRuntimeScene.load(.pingxi, device: device))

        let knotWidth = 758
        let knot = try photograph("Knot", height: 0.211, yaw: -18, target: [0, 1.669, -0.019],
                                  width: knotWidth, rows: 580)
        try checkCrownSheen(knot, width: knotWidth * scale, scale: scale)

        // The full costume, both sides of the face and the end of the
        // unbound hair are hard to judge in the dialogue framing.
        if ProcessInfo.processInfo.environment["DFC_PORTRAIT_DETAILS"] == "1" {
            _ = try XCTUnwrap(ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"])
            try photograph("Standing", height: 1.885, yaw: 31, roll: 2, target: [0, 0.872, 0],
                           distance: 4.55, width: 960, rows: 1440, gaze: gaze)
            try photograph("Contour", height: 0.245, yaw: -75, target: [0, 1.534, -0.05],
                           distance: 1.39, width: 676, rows: 750)
            try photograph("Counter", height: 0.31, yaw: 72, target: [0, 1.538, -0.05], width: 650, rows: 800)
            try photograph("Nape", height: 0.565, yaw: 165, target: [0, 1.461, 0], width: 605, rows: 642)
            try photograph("Lengths", height: 0.782, yaw: 179, target: [0.148, 1.232, 0], width: 658, rows: 758)
            try photograph("Tie", height: 0.345, yaw: 28, target: [0, 1.106, -0.086], width: 693, rows: 605)
            try photograph("Trim", height: 0.35, yaw: -24, target: [0, 1.324, -0.109], width: 640, rows: 623)
            try photograph("Weave", height: 0.51, yaw: -31, target: [-0.251, 0.841, -0.165], width: 618, rows: 702)
            try photograph("Drape", height: 1.27, yaw: 26, target: [0, 0.60, 0],
                           distance: 3.2, width: 700, rows: 865)
            try photograph("Sash", height: 0.79, yaw: 22, target: [0, 0.865, -0.115], width: 658, rows: 867)
            try photograph("Foot", height: 0.383, yaw: 21, target: [0, 0.134, 0], width: 694, rows: 539)
            try photograph("DrapeRear", height: 1.27, yaw: 187, target: [0, 0.6, 0], distance: 3.2, width: 700, rows: 865)
            // Track the same collar wisps from a frontal and a moving camera.
            for (side, lift) in [(-60, -20), (24, 0), (60, -20)] {
                let angle = Float(side) * .pi / 180, up = Float(lift) * .pi / 180
                let look = try XCTUnwrap(GazeSolver.solve(eye: .zero, facing: 0,
                    target: [sin(angle) * cos(up), sin(up), -cos(angle) * cos(up)]))
                let suffix = "\(side)x\(lift)"
                try photograph("Drape" + suffix, height: 0.549, yaw: Float(side), target: [0, 1.447, -0.07],
                               distance: 1.48, width: 640, rows: 740, gaze: look)
                if lift < 0 {
                    try photograph("Look" + suffix, height: 0.543, yaw: 4, target: [0, 1.431, -0.07],
                                   distance: 1.48, width: 580, rows: 646, gaze: look)
                }
            }
            // Same times as the binary cornea masks in the lid contact test.
            for (index, moment) in [2.51, 2.565, 2.58, 2.625, 2.72].enumerated() {
                try photograph("Blink\(index)", height: 0.047, target: [-0.033, 1.551, -0.09],
                               width: 620, rows: 384, time: moment)
            }
            for yaw in [-16, 16] {
                try photograph("Gleam\(yaw)", height: 0.067, yaw: Float(yaw), target: [-0.033, 1.551, -0.09],
                               width: 624, rows: 468)
            }
        }

        // Optional review export. Move only the camera, keeping the idle frame,
        // gaze and game lights fixed for both views of each angle.
        if ProcessInfo.processInfo.environment["DFC_PORTRAIT_TURNTABLE"] == "1" {
            _ = try XCTUnwrap(ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"])
            for degrees in stride(from: 0, to: 360, by: 3) {
                try autoreleasepool {
                    let suffix = String(format: "%03d", degrees)
                    let yaw = Float(degrees)
                    try photograph("Head" + suffix, height: 0.392, yaw: yaw, target: [0, 1.559, -0.006],
                                   width: 648, rows: 720)
                    try photograph("Figure" + suffix, height: 1.94, yaw: yaw, target: [0, 0.88, 0],
                                   distance: 4.9, width: 594, rows: 864)
                }
            }
        }
    }

    /// The window between the bangs and the outer locks exposes the dense cap.
    /// A narrow white reflection there used to stop abruptly at the card edge.
    private func checkCrownSheen(_ bgra: [UInt8], width: Int, scale: Int) throws {
        func green(columns: Range<Int>, rows: Range<Int>) -> [UInt8] {
            var samples: [UInt8] = []
            for y in (rows.lowerBound * scale)..<(rows.upperBound * scale) {
                for x in (columns.lowerBound * scale)..<(columns.upperBound * scale) {
                    samples.append(bgra[4 * (y * width + x) + 1])
                }
            }
            return samples
        }

        let roots = green(columns: 490..<537, rows: 335..<384)
        let sheen = try XCTUnwrap(roots.max())
        XCTAssertLessThan(sheen, 112, "A clipped highlight is showing through the forelocks")
        XCTAssertGreaterThan(sheen, 35, "The inner crown has lost its sheen")
        // The undercoat shares its atlas with the locks. Their travelling
        // highlights must retain both the bright fibres and the dark gaps.
        let locks = green(columns: 544..<609, rows: 400..<519)
        XCTAssertGreaterThan(locks.filter { $0 > 100 }.count, locks.count / 25)
        XCTAssertGreaterThan(locks.filter { $0 < 48 }.count, locks.count / 4)
    }

    /// The two UV islands meet below the ear, diagonally across this
    /// patch of the profile. Measure the strongest RGB step on each
    /// scan line. The median ignores single glints and isolated hairs.
    private func checkNeckLighting(_ bgra: [UInt8], scale: Int) {
        let width = 960 * scale
        let columns = (680 * scale)..<(735 * scale)
        let rows = (756 * scale)..<(902 * scale)
        var peaks: [Int] = []
        var red = 0
        for row in rows {
            var peak = 0
            for x in columns {
                let offset = (row * width + x) * 4
                red += Int(bgra[offset + 2])
                var step = 0
                for i in offset..<(offset + 3) {
                    step += abs(Int(bgra[i]) - Int(bgra[i + 4]))
                }
                peak = max(step, peak)
            }
            peaks.append(peak)
        }
        XCTAssertGreaterThan(red / (columns.count * rows.count), 160, "Profile crop missed the neck")
        let median = Double(peaks.sorted()[peaks.count / 2]) / 3
        XCTAssertLessThan(median, 4.0, "Visible hard edge at the lower boundary of the portrait texture")
    }
}

@MainActor
final class PortraitStageTests: XCTestCase {
    private struct Closeup {
        let name: String
        let moment: RentalMoment
        /// Coordinates in the unzoomed frame, relative to the upper left corner.
        let aim: CGPoint
        let power: CGFloat
        var flute = false
    }

    func testStoryAndRiversidePortraits() async throws {
        let width: CGFloat = ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"] == nil ? 1200 : 2400
        let view = StageInputView.gameView(frame: CGRect(x: 0, y: 0, width: width, height: width * 0.6))
        let player = try XCTUnwrap(view.player)
        defer { view.close() }
        view.onError = { XCTFail($0) }
        try await player.assets.prepare([.hut, .flute])

        let shots: [Closeup] = [
            .init(name: "Rain", moment: .leak, aim: CGPoint(x: 0.577, y: 0.307), power: 3.25),
            .init(name: "Fold", moment: .leak, aim: CGPoint(x: 0.550, y: 0.523), power: 4.48),
            .init(name: "Bed", moment: .repaired, aim: CGPoint(x: 0.433, y: 0.551), power: 3.05),
            .init(name: "Voice", moment: .reply(.voice), aim: CGPoint(x: 0.491, y: 0.35), power: 2.35),
            .init(name: "Flute", moment: .meal, aim: CGPoint(x: 0.451, y: 0.196), power: 3.24, flute: true),
            .init(name: "River", moment: .meal, aim: CGPoint(x: 0.455, y: 0.316), power: 1.70, flute: true)
        ]
        for shot in shots {
            try autoreleasepool {
                try player.update(.init(moment: shot.moment, active: true, inspecting: false, handset: false,
                                        clay: false, reducedMotion: true, flute: shot.flute))
                player.resetLook()
                let full = try inspectStageFrame(view.snapshot(), named: "Stage" + shot.name)
                let point = CGPoint(x: shot.aim.x * width, y: (1 - shot.aim.y) * view.bounds.height)
                let hits = view.hitTest(point, options: [.searchMode: SCNHitTestSearchMode.closest.rawValue])
                let node = try XCTUnwrap(hits.first?.node, shot.name)
                let actor = try XCTUnwrap(player.assets.sets[shot.flute ? .flute : .hut]?.actor)
                XCTAssertFalse(actor.childNodes { candidate, _ in candidate === node }.isEmpty, "The close-up missed Qingran in \(shot.name)")

                let camera = try XCTUnwrap(view.pointOfView?.camera)
                let base = tan(camera.fieldOfView * .pi / 360)
                player.toggleCloseup(at: point)
                let close = tan(camera.fieldOfView * .pi / 360)
                XCTAssertLessThan(close, base)
                player.orbit(dx: 0, dy: 0, scroll: -log(shot.power * close / base) / 0.014)
                SCNTransaction.flush()
                let portrait = try inspectStageFrame(view.snapshot(), named: "Stage" + shot.name + "Close")
                XCTAssertEqual(base / tan(camera.fieldOfView * .pi / 360), shot.power, accuracy: 0.001)
                let changed = zip(full, portrait).count { abs(Int($0) - Int($1)) > 12 }
                XCTAssertGreaterThan(changed, full.count / 5, "Frozen view in \(shot.name)")
            }
        }
    }
}
