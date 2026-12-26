import AppKit
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class FluteSurfaceTests: XCTestCase {
    func testBambooBetweenTheFingersAndGlancingLightAtTheTemple() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1600, height: 960))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.flute])
        view.onError = { XCTFail($0) }
        try player.update(.init(moment: .meal, active: true, inspecting: false, handset: false,
                                clay: false, reducedMotion: true, flute: true))
        view.isPlaying = false
        view.rendersContinuously = false
        let renderer = SCNRenderer(device: try XCTUnwrap(view.device), options: nil)
        let scene = try XCTUnwrap(view.scene)
        scene.isPaused = true
        renderer.scene = scene
        renderer.pointOfView = try XCTUnwrap(view.pointOfView)
        renderer.autoenablesDefaultLighting = false

        func focus(x: CGFloat, y: CGFloat, power: CGFloat) throws {
            _ = view.snapshot()
            let camera = try XCTUnwrap(view.pointOfView?.camera)
            let base = tan(camera.fieldOfView * .pi / 360)
            player.toggleCloseup(at: CGPoint(x: x * view.bounds.width, y: (1 - y) * view.bounds.height))
            let scale = tan(camera.fieldOfView * .pi / 360)
            XCTAssertLessThan(scale, base)
            player.orbit(dx: 0, dy: 0, scroll: -log(power * scale / base) / 0.014)
            SCNTransaction.flush()
            _ = view.snapshot()
            XCTAssertEqual(base / tan(camera.fieldOfView * .pi / 360), power, accuracy: 0.001)
        }

        // Look down the same gesture as the player. The old long n-gons produced a
        // discontinuity across the grain on the bridge between the last two fingers.
        player.orbit(dx: -0.194 / 0.007, dy: 0.77 / 0.005, scroll: log(0.55) / 0.014)
        try focus(x: 0.662, y: 0.257, power: 3.89)
        let bamboo = try patch(renderer, x: 1457, y: 803, width: 100, height: 38, channel: 0)
        let across = zip(bamboo, bamboo.dropFirst(100)).map { abs(Int($0) - Int($1)) }
        XCTAssertLessThan(try XCTUnwrap(across.max()), 30, "A dark split crosses the uncut bamboo")
        XCTAssertGreaterThan(try XCTUnwrap(bamboo.min()), 55)
        XCTAssertLessThan(try XCTUnwrap(bamboo.max()), 155)
        XCTAssertGreaterThan(Set(bamboo).count, 9, "Lost the bamboo grain")

        // The grazing highlight moves across the seam as the player zooms.
        for power: CGFloat in [3.24, 3.20] {
            player.resetLook()
            try focus(x: 0.451, y: 0.196, power: power)
            let hair = try patch(renderer, x: 1388, y: 365, width: 82, height: 84, channel: 1)
            XCTAssertLessThan(try XCTUnwrap(hair.max()), 150, "A sidelock reflected the backlight through the fringe")
            XCTAssertGreaterThan(try XCTUnwrap(hair.max()) - XCTUnwrap(hair.min()), 26, "Lost hair shading")

            // Follow the silhouette in each column. Above it, fine flyaways
            // can cross the sky. Below it the roots should cover the crown.
            let width = 131
            let crown = try patch(renderer, x: 1210, y: 207, width: width, height: 88, channel: 1)
            var brightest: UInt8 = 0
            for x in 0..<width {
                let column = stride(from: x, to: crown.count, by: width).map { crown[$0] }
                let edge = try XCTUnwrap(column.firstIndex { $0 < 88 }, "Missing crown at column \(x)")
                brightest = max(brightest, try XCTUnwrap(column[edge...].max()))
            }
            XCTAssertLessThan(brightest, 160, "Sky visible through the roots at \(power)×")
        }
    }

    private func patch(_ renderer: SCNRenderer, x: Int, y: Int, width: Int, height: Int, channel: Int) throws -> [UInt8] {
        let shot = renderer.snapshot(atTime: 0, with: CGSize(width: 2400, height: 1440), antialiasingMode: .multisampling4X)
        let image = try XCTUnwrap(shot.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let region = try XCTUnwrap(image.cropping(to: CGRect(x: x, y: y, width: width, height: height)))
        let format = CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue
        var bytes = [UInt8](repeating: 0, count: 4 * width * height)
        try bytes.withUnsafeMutableBytes { buffer in
            let context = try XCTUnwrap(CGContext(data: buffer.baseAddress, width: width, height: height,
                                                  bitsPerComponent: 8, bytesPerRow: width * 4,
                                                  space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: format))
            context.draw(region, in: CGRect(x: 0, y: 0, width: width, height: height))
        }
        // SceneKit can render its magenta shader error colour with a
        // perfectly plausible range in the green channel alone.
        let invalid = stride(from: 0, to: bytes.count, by: 4).contains { i in
            Int(min(bytes[i], bytes[i + 2])) - Int(bytes[i + 1]) > 90
        }
        XCTAssertFalse(invalid, "SceneKit error colour in the bamboo or hair at (\(x), \(y))")
        return stride(from: channel, to: bytes.count, by: 4).map { bytes[$0] }
    }
}
