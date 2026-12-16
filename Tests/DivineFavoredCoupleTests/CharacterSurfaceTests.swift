import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp
@testable import GameKernel

extension CharacterNativeRuntimeTests {
    /// Inspect the actual Metal attachment. Only gauze extending beyond
    /// the opaque lining may reveal the backdrop, including at the ankles.
    func testGauzeFringesAnOpaqueUnderskirt() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let renderer = try Character3DRenderer(device: device, asset: asset)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: .ahead)
        renderer.modelMatrix = CharacterPlacement.model(at: .zero, facing: 0, metreCoordinates: true)
        let target = SIMD3<Float>(-0.048, 0.212, 0) * CharacterPlacement.metresPerUnit
        let framing = Framing.portrait(width: 1120, height: 540, metres: 0.46, distance: 2.15)
        let colour = try capture(renderer, device: device, eye: target + SIMD3(0, 0, -2.15), target: target,
                                 name: "Gauze", framing: framing, background: MTLClearColorMake(0, 0, 0, 0))
        var partial = 0
        var open = 0
        var opaque = 0
        for y in 0..<framing.height {
            for x in 0..<framing.width {
                let alpha = colour[(y * framing.width + x) * 4 + 3]
                if alpha == 0 { open += 1 }
                if (140...247).contains(alpha) { partial += 1 }
                if alpha == 255 && (500..<700).contains(x) && (30..<230).contains(y) { opaque += 1 }
            }
        }
        XCTAssertGreaterThan(open, 45_000)
        XCTAssertGreaterThan(partial, 2_000, "The turned hem is solid")
        XCTAssertLessThan(partial, 60_000, "The lining no longer blocks the light")
        XCTAssertEqual(opaque, 40_000, "The body of the skirt has a gap")
    }

    /// The earrings are in front of the loose lengths. From the nape the
    /// earrings must no longer show as two detached turquoise lines.
    func testEarSilkBlendsOnTheCorrectSideOfTheHair() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let renderer = try Character3DRenderer(device: device, asset: asset)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let focus = SIMD3<Float>(0, 1.466, 0) * CharacterPlacement.metresPerUnit
        let framing = Framing.portrait(width: 832, height: 352, metres: 0.109, distance: 1.3)
        func threads(_ name: String, lens: Float, facing: Float = 0, look: Float = 0) throws -> Int {
            let gaze = try XCTUnwrap(GazeSolver.solve(eye: .zero, facing: 0, target: [sin(look), 0, -cos(look)]))
            renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: gaze)
            renderer.modelMatrix = CharacterPlacement.model(at: .zero, facing: facing, metreCoordinates: true)
            let camera = focus + SIMD3(sin(lens), 0, -cos(lens)) * 1.3
            let pixels = try capture(renderer, device: device, eye: camera, target: focus, name: name, framing: framing)
            // The crop excludes the hairpin, waist drop and collar. Identify
            // saturated blue-green silk in the actual BGRA colour target.
            var count = 0
            for i in stride(from: 0, to: pixels.count, by: 4) {
                let red = Int(pixels[i + 2]), green = Int(pixels[i + 1]), blue = Int(pixels[i])
                if green > 45 && green - red > 12 && blue - red > 16 { count += 1 }
            }
            return count
        }
        XCTAssertGreaterThan(try threads("Facing", lens: 0), 1000)
        XCTAssertLessThan(try threads("Nape", lens: .pi), 32)
        XCTAssertLessThan(try threads("Turned", lens: 0, facing: .pi), 32)
        XCTAssertGreaterThan(try threads("LookingBack", lens: .pi, facing: .pi), 1000)
        // A whole-body turn and a tracked glance can put the camera on
        // opposite sides of the head at the same world-space eye position.
        let turned = -GazeSolver.yawLimit
        let sideRear = 2 * Float.pi / 3
        XCTAssertGreaterThan(try threads("EarInProfile", lens: sideRear), 500)
        XCTAssertLessThan(try threads("TurnedAway", lens: sideRear, look: turned), 32)
        XCTAssertGreaterThan(try threads("EarReturns", lens: .pi, look: turned), 500)
        XCTAssertGreaterThan(try threads("FrontAgain", lens: 0), 1000)
    }

    /// A wet lower lid picks up broken glints along a curved margin.
    /// Locate the moving margin from the depth-tested eye, independent of dye.
    func testRolledLowerLidHasNoContinuousBrightLine() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let renderer = try Character3DRenderer(device: device, asset: asset)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: .ahead)
        let scale = CharacterPlacement.metresPerUnit
        renderer.modelMatrix = CharacterPlacement.model(at: .zero, facing: 0, metreCoordinates: true)
        let target = scale * SIMD3<Float>(-0.033, 1.551, -0.09)
        let distance: Float = 1.6
        let eye = target + SIMD3<Float>(0, 0, -distance * scale)
        let framing = Framing.portrait(width: 800, height: 390, metres: 0.028, distance: distance)
        let mask = try capture(renderer, device: device, eye: eye, target: target, name: "TearFilm",
                               eyeMask: true, framing: framing)
        let colour = try capture(renderer, device: device, eye: eye, target: target, name: "Lid",
                                 framing: framing)
        let width = framing.width, height = framing.height
        var margin = [Int]()
        for x in 0..<width {
            if let y = (0..<height).last(where: { mask[4 * ($0 * width + x)] == 255 }) {
                margin.append(4 * (y * width + x))
            }
        }
        guard margin.count > 330 else { return XCTFail("The cornea is missing from the close-up") }
        // At 14 pixels/mm, compare the first 0.2 mm of skin with a band
        // half a millimetre below. Leave the canthi out of the measurement.
        var contrast = [Double]()
        let trim = margin.count / 7
        for edge in margin.dropFirst(trim).dropLast(trim) {
            guard edge + width * 4 * 8 + 2 < colour.count else { return XCTFail("Lid outside the crop") }
            func light(_ row: Int) -> Double {
                let i = edge + width * 4 * row
                return (Double(colour[i]) + Double(colour[i + 1]) + Double(colour[i + 2])) / 3
            }
            let rim = max(light(1), light(2), light(3))
            let cheek = (light(6) + light(7) + light(8)) / 3
            contrast.append(max(0, rim - cheek))
        }
        XCTAssertGreaterThan(contrast.count, 220)
        let rise = contrast.reduce(0, +) / Double(contrast.count)
        XCTAssertGreaterThan(rise, 4, "The wet margin lost its glints")
        XCTAssertLessThan(rise, 28, "The reflection forms an unbroken line along the eyelid")
    }
}
