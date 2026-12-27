import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp
@testable import GameKernel

extension CharacterNativeRuntimeTests {
    /// The temple can look continuous in profile yet open onto the background
    /// just behind the cheek. Inspect the overlap from both rear quarters.
    func testTempleRootsStayCoveredThroughTheRearTurn() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let renderer = try Character3DRenderer(device: device, asset: asset)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let unit = CharacterPlacement.metresPerUnit
        renderer.modelMatrix = CharacterPlacement.model(at: .zero, facing: 0, metreCoordinates: true)
        renderer.update(time: 0, seconds: 0, traveller: stage.shown.traveller, gaze: .ahead)

        // Match the head turntable. A saturated clear colour distinguishes
        // a hole through the silhouette from light reflected off a fibre.
        let view = Framing.portrait(width: 648, height: 720, metres: 0.392, distance: 1.6)
        let target = SIMD3<Float>(0, 1.559, -0.006) * unit
        for yaw in [126, 138, 222, 234] {
            let angle = Float(yaw) * .pi / 180
            let eye = target + (1.6 * unit) * SIMD3<Float>(sin(angle), 0, -cos(angle))
            let pixels = try capture(renderer, device: device, eye: eye, target: target,
                                     name: "TempleReturn\(yaw)", framing: view,
                                     background: MTLClearColorMake(0, 1, 0, 1))
            func count(_ columns: Range<Int>, _ rows: Range<Int>, where matches: (Int, Int, Int) -> Bool) -> Int {
                var result = 0
                for y in rows {
                    for column in columns {
                        let x = yaw > 180 ? column : view.width - 1 - column
                        let i = (y * view.width + x) * 4
                        if matches(Int(pixels[i + 2]), Int(pixels[i + 1]), Int(pixels[i])) { result += 1 }
                    }
                }
                return result
            }
            func skin(_ red: Int, _ green: Int, _ blue: Int) -> Bool {
                red > 64 && red - blue > 18 && red > green
            }
            let roots = count(142..<167, 257..<302, where: skin)
            let through = count(142..<167, 257..<302) { red, green, blue in green - max(red, blue) > 120 }
            let ear = count(179..<206, 369..<414, where: skin)
            XCTAssertGreaterThan(ear, 800, "The ear must remain visible at \(yaw)°")
            XCTAssertLessThan(roots, 8, "Exposed scalp under the sweep at \(yaw)°")
            XCTAssertLessThan(through, 48, "Background visible between the fringe and sidelock at \(yaw)°")
        }
    }
}
