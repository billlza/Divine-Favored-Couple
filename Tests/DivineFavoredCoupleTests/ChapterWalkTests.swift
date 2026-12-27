import CoreImage
import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

/// Render the public resource path all the way to the application's presentation pass.
/// Positions are metres on the playable ground, with yaw and pitch in radians.
@MainActor
final class ChapterWalkTests: XCTestCase {
    private typealias View = (x: Float, distance: Float, yaw: Float, pitch: Float)
    private let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive

    func testQingyun() throws {
        try visit(.qingyun, through: [(0, -32, 0, -0.11), (0, -7, 0, 0), (-0.7, 6, 0, 0.06),
                                      (0, 12.3, 0, 0.12),
                                      (1.7, 18, .pi, 0.15), (0, 24, 0, -0.07)])
    }

    func testWanqing() throws {
        try visit(.wanqing, through: [(-5.5, -18, 0.33, 0),
                                         (-2.1, -9, 0.19, 0),
                                         (0, -3.5, 0.267, 0.094),
                                         (0, -0.23, 0, 0),
                                         (0, 1.362, 0.106, 0.035),
                                         (0, 2.87, 0, 0.17),
                                         (0, 2.85, .pi, 0)])
    }

    func testJiange() throws {
        try visit(.jiange, through: [(-4.6, -50, 0, 0.11),
                                        (-4.63, -39, 0.081, -0.079),
                                        (-4.81, -32, 0.075, -0.163),
                                        (-4.19, -12, 0.09, 0.124),
                                        (-2.3, 3, -0.39, -0.096),
                                        (0.37, 24, 0.49, -0.11),
                                        (0.07, 41, -0.28, 0.032),
                                        (-0.22, 55.3, .pi, 0.11)])
    }

    func testYueying() throws {
        try visit(.yueying, through: [(0, -20, 0, 0.139),
                                         (0.02, -8, 0.04, 0.11),
                                         (0, 6, 0.249, 0.037),
                                         (0.93, 10.81, 0.86, -0.21),
                                         (0, 19, 0.02, 0.07),
                                         (-0.64, 30, 0.29, 0.075), (0, 40.12, .pi, 0.07)])
    }

    func testCangbo() throws {
        try visit(.cangbo, through: [(0.79, -27, 0, -0.13),
                                        (0.77, -16, 0, 0.086),
                                        (-0.76, -6, 0.05, -0.19),
                                        (-0.83, 3.36, -0.78, -0.065),
                                        (1.29, 15, 0.31, -0.037),
                                        (1.35, 18.45, 0.129, 0.037), (1, 14, -.pi / 2, 0.145), (0, 6, .pi, 0.113)])
    }

    func testYoudu() throws {
        try visit(.youdu, through: [(2.82, 1.07, 0, 0.113),
                                       (2.52, 14.31, -0.99, 0.041),
                                       (1.591, 26.68, 0.18, 0.054),
                                       (1.4, 31.22, 1.219, 0.038),
                                       (1.55, 46, 0.48, 0.03),
                                       (4.68, 62, -0.24, 0.084),
                                       (5.247, 77.5, 0.69, 0.071),
                                       (5.12, 97.8, 0, 0.079)])
    }

    func testNorthGate() throws {
        try visit(.northGate, through: [(1.43, -24, 0, 0.21),
                                           (0.74, -5, 0, 0.2),
                                           (0.17, 5.1, 0, 0.296),
                                           (0, 9, 0, 0.32),
                                           (-1.21, 15, 0.21, 0.511),
                                           (0, 20.1, 0, 0.436),
                                           (1.19, 26, .pi, 0.235)])
    }

    func testWetland() throws {
        try visit(.wetland, through: [(1.36, -32, -0.29, 0.09),
                                         (-1.01, -22, 0.22, 0.08),
                                         (0, -10, 0, 0.061),
                                         (0, -3, 0, 0.112),
                                         (0.16, 4.3, -0.16, 0.11),
                                         (0.979, 8.12, -0.35, -0.096),
                                         (1.223, 12.4, -1.39, -0.367),
                                         (1.443, 15.97, 0, 0.106),
                                         (1.1, 16.11, .pi, 0.19)])
    }

    func testZhongzhou() throws {
        try visit(.zhongzhou, through: [(0.61, -26, 0, 0.34),
                                           (0, -16, 0.04, 0.24),
                                           (0, -7, 0.032, 0.25),
                                           (-0.46, 0.217, 0.089, 0.34),
                                           (-5.85, 9, -0.037, 0.258),
                                           (-6.15, 13.7, 0, 0.287)])
    }

    func testRuins() throws {
        try visit(.ruins, through: [(-2.5, -24, 0.11, 0.16),
                                       (0.46, -10, 0.36, 0.05),
                                       (2, -4, 0.78, 0.034),
                                       (2.3, 7, 0.74, 0.14),
                                       (1.246, 14, -0.077, -0.21),
                                       (0.254, 22, -0.045, -0.17),
                                       (0, 32, 0, 0.014),
                                       (0, 39, 0.23, 0.09),
                                       (0, 47.7, -1.06, -0.02)])
    }

    func testWilds() throws {
        try visit(.wilds, through: [(-1.386, -27, 0.229, 0.087),
                                       (1.543, -20, -0.093, 0.056),
                                       (0.38, -10, 0, 0),
                                       (0, -0.155, 0.026, 0.013),
                                       (-0.97, 11, -0.031, -0.085),
                                       (-1.47, 19.071, .pi, -0.126)])
    }

    func testWedding() throws {
        try visit(.wedding, through: [(0.03, -20, 0.08, -0.073),
                                         (0, -14.41, 0.024, -0.103),
                                         (0, -9, 0, 0.098),
                                         (0.16, -0.7, 0.026, 0.12),
                                         (0.17, 7.78, 0.2, 0.103),
                                         (0, 15, 0, 0.18),
                                         (0, 22, 0, 0.179),
                                         (0, 28.27, 0, 0.059),
                                         (0, 22, .pi, -0.11),
                                         (0, -9, .pi, 0.11)])
    }

    func testCanglan() throws {
        try visit(.canglan, through: [(0.12, -14, 0, 0.059),
                                         (0, -7, 0.068, 0.063),
                                         (0.6, 2, 0.81, 0.042),
                                         (1.09, 5.633, 1.57, -0.13),
                                         (0, 6.214, -0.984, -0.086),
                                         (0.021, 11.68, 0, 0.061)])
    }

    func testFireBridge() throws {
        try visit(.fireBridge, through: [(0, -34, 0, -0.117),
                                            (0, -30, 0, -0.211),
                                            (0, -23, -0.96, -0.443),
                                            (0, -12, 0, 0.086),
                                            (0, 0, 0.761, -0.43),
                                            (0, 16, 0, 0.146),
                                            (0.34, 36, 0.04, 0.159),
                                            (1.13, 42.8, .pi, -0.139)])
    }

    func testTowerCity() throws {
        try visit(.towerCity, through: [(0.416, -33, 0, 0.17),
                                           (0.31, -26.49, 0.89, -0.174),
                                           (0.826, -24.91, 1.28, -0.329),
                                           (-0.167, -17, 0.06, 0.22),
                                           (0, 0, 0, 0.246),
                                           (0.06, 16, 0, 0.213),
                                           (0, 22, 0.12, 0.107),
                                           (0.04, 27, 0.12, 0),
                                           (-0.71, 38.69, 0.16, -0.269)])
    }

    func testSeaPalace() throws {
        try visit(.seaPalace, through: [(-1.68, -20, 0.077, 0.147),
                                           (-0.68, -8, 0, 0.198),
                                           (0.67, 0.5, 0, 0.31),
                                           (0.39, 3.41, 0, 0.52),
                                           (0.24, 5.27, 0.063, 0.83),
                                           (0, 8.2, 0.094, 0.68),
                                           (-0.21, 11, 0.44, 0.19),
                                           (-0.66, 17.7, -0.34, 0.16),
                                           (0, 24.89, .pi, 0.08)])
    }

    func testAbyss() throws {
        try visit(.abyss, through: [(0.991, -28, 0.071, 0.274),
                                       (-1.79, -18, 0.037, 0.374),
                                       (-2.61, -13, 0.037, 0.307),
                                       (-1.7, -6, 0.071, 0.556),
                                       (0, 1, 0.011, 0.61),
                                       (0.519, 8.5, 0.13, 0.72),
                                       (0.878, 16.3, 1.03, 0.167),
                                       (0.43, 21.37, .pi, 0.18)])
    }

    func testDaluo() throws {
        try visit(.daluo, through: [(-0.53, -29, -0.21, 0.146),
                                       (0, -20, 0.043, 0.29),
                                       (0, -11, -0.32, 0.277),
                                       (0, -4, 0.023, 0.172),
                                       (0, 7, 0.059, 0.164),
                                       (0, 19, -0.086, 0.16),
                                       (0, 31, 0.177, -0.089),
                                       (0.03, 35.23, 0.31, -0.32),
                                       (0.46, 35.37, 0.72, -0.29)])
    }

    private func visit(_ id: CangyunWalkRoute.ID, through frames: [View]) throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let format = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: .bgra8Unorm)
        let scene = try CangyunRuntimeScene.load(id, device: device, colorFormat: format)
        let route = try XCTUnwrap(scene.walkway)
        XCTAssertEqual(route.id, id)
        XCTAssertNotNil(scene.daylight.region)
        let state = RenderState()
        if !id.isObserver {
            state.initialize3DCharacter(with: device)
            state.enterArenaPhase(.hidden)
            XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
        }
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let layer = CAMetalLayer()
        layer.device = device
        layer.pixelFormat = .bgra8Unorm
        layer.framebufferOnly = false
        layer.drawableSize = CGSize(width: 1600, height: 1000)
        let context = CIContext(mtlDevice: device)
        let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        func present(_ frame: WorldFrame, _ label: String, _ recording: URL?) throws -> [UInt8] {
            let drawable = try XCTUnwrap(layer.nextDrawable())
            let done = expectation(description: "Presented \(label)")
            let submitted = try renderer.render(frame, renderState: state, outputSize: layer.drawableSize, scale: 1,
                takeDrawable: { drawable }, completed: { seconds in
                    XCTAssertNotNil(seconds)
                    done.fulfill()
                })
            XCTAssertEqual(submitted, .committed)
            wait(for: [done], timeout: 20)
            let raw = try XCTUnwrap(CIImage(mtlTexture: drawable.texture, options: [.colorSpace: srgb]))
            let transform = CGAffineTransform(translationX: 0, y: layer.drawableSize.height).scaledBy(x: 1, y: -1)
            let image = raw.transformed(by: transform)
            if let recording {
                try context.writeJPEGRepresentation(of: image, to: recording, colorSpace: srgb,
                    options: [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.96])
                return []
            }
            var pixels = [UInt8](repeating: 0, count: 160 * 100 * 4)
            context.render(image.transformed(by: CGAffineTransform(scaleX: 0.1, y: 0.1)), toBitmap: &pixels,
                           rowBytes: 160 * 4, bounds: CGRect(x: 0, y: 0, width: 160, height: 100),
                           format: .RGBA8, colorSpace: srgb)
            XCTAssertGreaterThan(sampledColorCount(in: pixels, byteStride: 28), 120, label)
            for channel in 0..<3 {
                let levels = Set(stride(from: channel, to: pixels.count, by: 4).map { pixels[$0] })
                XCTAssertGreaterThan(levels.count, 32, "Lost channel \(channel) in \(label)")
            }
            if let path = ProcessInfo.processInfo.environment["DFC_WORLD_EVIDENCE"] {
                let directory = URL(fileURLWithPath: path)
                try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
                try context.writePNGRepresentation(of: image, to: directory.appendingPathComponent(label + ".png"),
                                                   format: .RGBA8, colorSpace: srgb)
            }
            return pixels
        }

        let visits: [View] = [(route.spawn.x, route.spawn.distance, 0, 0)] + frames
        for (index, place) in visits.enumerated() {
            try autoreleasepool {
                let label = "Walk_\(id.rawValue)_\(index)"
                let point = CangyunWalkPoint(x: place.x, distance: place.distance)
                let saved = CangyunWalkCheckpoint(route: id, point: point, facing: place.yaw)
                var stage = try WorldStage(route: route, checkpoint: saved, clips: LegacyLocomotion.walkOnly(), settings: .init())
                var look = InputFrame(context: .world, device: .keyboardMouse)
                look.lookRadians.y = place.pitch
                _ = try stage.advance(look, frameSeconds: 1.0 / 60, directive: roaming)
                if stage.performance.age != nil {
                    let elapsed: Double = switch id {
                    case .northGate: max(0.5, Double(place.distance - 4.5) * 0.46)
                    case .zhongzhou: min(6.4, Double(place.distance + 20) * 0.42)
                    case .daluo: 2.9
                    case .seaPalace: min(5.2, Double(place.distance - 1.7) * 0.31)
                    default: 0.74
                    }
                    for _ in 0..<Int(30 * elapsed) {
                        _ = try stage.advance(InputFrame(context: .world), frameSeconds: 1.0 / 30, directive: roaming)
                    }
                }
                let subject = stage.shown.traveller
                let time = 2.7 + Double(index)
                if !id.isObserver {
                    state.update3DCharacter(time: time, seconds: 1.0 / 60, traveller: subject, gaze: stage.shown.gaze)
                }
                var light = state.godRayState
                light.enabled = false
                let frame = WorldFrame(
                    ordinal: index + 1, interval: 1.0 / 60, ambienceSeconds: 1.0 / 60, ambienceTime: time,
                    figure: .init(traveller: subject),
                    camera: stage.shown.camera, projection: .outdoor, scene: scene, godRays: light, reduceMotion: false,
                    performance: stage.performance)
                if id.isObserver { XCTAssertTrue(stage.shown.camera.atEyeLevel) }
                XCTAssertEqual(frame.showsTraveller, !stage.shown.camera.atEyeLevel)
                _ = try present(frame, label, nil)
            }
        }
        if let cue = ChapterPerformance.cue(for: id) {
            try verifyChange(cue, scene: scene, state: state, route: route, present: present)
        }
        if let output = ProcessInfo.processInfo.environment["DFC_RECORD_WALKS"],
           let plan = Self.sequences[id] {
            try record(plan, scene: scene, route: route, state: state, directory: URL(fileURLWithPath: output),
                       present: present)
        }
    }

    private typealias Present = (WorldFrame, String, URL?) throws -> [UInt8]

    /// Freeze the sun, camera, wind, foliage, player and post-processing clock.
    /// An identical frame must repeat, while changing the event alone must
    /// leave a visible difference. A moving sky cannot make this pass.
    private func verifyChange(_ cue: ChapterPerformance.Cue, scene: CangyunRuntimeScene, state: RenderState,
                              route: CangyunWalkRoute, present: Present) throws {
        let plan: (View, Float) = switch cue.action {
        case .impact: ((0, 12.3, 0, 0.12), 0.58)
        case .restoration: ((0, 9, 0, 0.32), 6.93)
        case .convergence: ((0, -16, 0.04, 0.24), 6.36)
        case .shatter: ((0.39, 3.41, 0, 0.52), 2.93)
        case .assay: ((0.03, 35.23, 0.31, -0.32), 3.25)
        }
        var stage = try placed(plan.0, on: route)
        let settled = stage.shown
        let rider = settled.traveller
        if !route.id.isObserver {
            state.update3DCharacter(time: 4, seconds: 1.0/60, traveller: rider, gaze: settled.gaze)
        }
        var light = state.godRayState
        light.enabled = false
        func snapshot(_ n: Int, _ label: String) throws -> [UInt8] {
            try autoreleasepool {
                let frame = WorldFrame(ordinal: 100+n, interval: 1.0 / 60, ambienceSeconds: 0, ambienceTime: 4,
                                       figure: .init(traveller: rider), camera: settled.camera,
                                       projection: .outdoor, scene: scene, godRays: light, reduceMotion: false,
                                       performance: stage.performance)
                return try present(frame, "Event_\(route.id.rawValue)_\(label)", nil)
            }
        }
        XCTAssertEqual(stage.performance.age, 0)
        let first = try snapshot(0, "start")
        let repeatFirst = try snapshot(1, "repeat")
        let reduced = stage.performance.phase(reduceMotion: true)
        for _ in 0..<Int(30 * plan.1) {
            _ = try stage.advance(InputFrame(context: .world), frameSeconds: 1.0 / 30, directive: roaming)
        }
        XCTAssertEqual(stage.performance.phase(reduceMotion: true), reduced)
        let played = try snapshot(2, "played")
        func changed(_ a: [UInt8], _ b: [UInt8]) -> Int {
            zip(a,b).reduce(0) { $0 + (abs(Int($1.0) - Int($1.1)) >= 3 ? 1 : 0) }
        }
        let noise = changed(first, repeatFirst)
        let action = changed(repeatFirst, played)
        print("Spatial cue \(route.id.rawValue) · controls \(noise), event \(action)")
        XCTAssertLessThan(noise, 9)
        XCTAssertGreaterThan(action, max(18, 10*noise), "Invisible \(cue.action)")
    }

    private func placed(_ pose: View, on route: CangyunWalkRoute) throws -> WorldStage {
        let point = CangyunWalkPoint(x: pose.x, distance: pose.distance)
        let checkpoint = CangyunWalkCheckpoint(route: route.id, point: point, facing: pose.yaw)
        var stage = try WorldStage(route: route, checkpoint: checkpoint, clips: LegacyLocomotion.walkOnly(),
                                   settings: PlaySettings(autoRecentre: false))
        var look = InputFrame(context: .world)
        look.lookRadians.y = pose.pitch
        _ = try stage.advance(look, frameSeconds: 1.0/60, directive: roaming)
        return stage
    }

    private struct Sequence {
        let start: View
        let seconds: Int
        let walk: ClosedRange<Double>
    }

    /// Optional high-frame-count evidence uses the very same presentation
    /// pass as the assertions. No pre-rendered stills or camera interpolation.
    private static let sequences: [CangyunWalkRoute.ID: Sequence] = [
        .wanqing: Sequence(start: (0, -6, 0, -0.11), seconds: 7, walk: 0.12...6.1),
        .qingyun: Sequence(start: (0, 9.8, 0, 0.1), seconds: 6, walk: 0...2.3),
        .jiange: Sequence(start: (-4.63, -44.9, 0, 0.085), seconds: 9, walk: 0...8.9),
        .wetland: Sequence(start: (0, -5, 0, 0.014), seconds: 8, walk: 0...7.9),
        .zhongzhou: Sequence(start: (0, -19, 0.03, 0.27), seconds: 8, walk: 0.13...7.85),
        .youdu: Sequence(start: (1.591, 26.68, 0.18, 0.054), seconds: 5, walk: 0...3.31),
        .northGate: Sequence(start: (0.17, 5.1, 0, 0.296), seconds: 8, walk: 0...5.2),
        .wedding: Sequence(start: (0, -19.87, 0, -0.039), seconds: 9, walk: 0.4...8.7),
        .canglan: Sequence(start: (0, -3, -0.46, 0.03), seconds: 7, walk: 0.21...3.14),
        .fireBridge: Sequence(start: (0, -17, 0, 0.031), seconds: 8, walk: 0...7.86),
        .seaPalace: Sequence(start: (0.39, 3.41, 0, 0.52), seconds: 6, walk: 0.56...1.47),
        .daluo: Sequence(start: (0, 29.41, 0, -0.108), seconds: 7, walk: 0.16...4.03)
    ]

    private func record(_ plan: Sequence, scene: CangyunRuntimeScene, route: CangyunWalkRoute,
                        state: RenderState, directory: URL, present: Present) throws {
        let output = directory.appendingPathComponent(route.id.rawValue)
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        var stage = try placed(plan.start, on: route)
        let seconds = 1.0/24
        for index in 0..<(plan.seconds * 24) {
            try autoreleasepool {
                let t = Double(index) * seconds
                var input = InputFrame(context: .world)
                if plan.walk.contains(t) {
                    input.move = [0, 1]
                    input.down = [.moveForward]
                }
                let shown = try stage.advance(input, frameSeconds: seconds, directive: roaming)
                state.update(dt: Float(seconds))
                if !route.id.isObserver {
                    state.update3DCharacter(time: t, seconds: Float(seconds), traveller: shown.traveller, gaze: shown.gaze)
                }
                var light = state.godRayState
                light.enabled = false
                let frame = WorldFrame(ordinal: 200+index, interval: seconds, ambienceSeconds: Float(seconds),
                                       ambienceTime: t, figure: .init(traveller: shown.traveller),
                                       camera: shown.camera, projection: .outdoor, scene: scene, godRays: light,
                                       reduceMotion: false, performance: stage.performance)
                let file = output.appendingPathComponent(String(format: "%04d.jpg", index))
                _ = try present(frame, file.lastPathComponent, file)
            }
        }
    }
}
