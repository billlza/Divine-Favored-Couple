import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class JourneyShadowDetailTests: XCTestCase {
    func testCloseShotsKeepTheirWorldGridThroughTinyCameraMotion() throws {
        var wide = ShadowUniforms()
        let radius: Float = 59
        wide.strength = 1
        wide.texelSize = .init(repeating: 1 / Float(JourneyActor.resolution))
        wide.lightViewProjectionMatrix = simd_float4x4(rows: [
            SIMD4(1/radius, 0, 0, -0.42), SIMD4(0, 1/radius, 0, 0.37),
            SIMD4(0, 0, 1/(7*radius), 0.51), SIMD4(0, 0, 0, 1)
        ])
        func lens(_ x: Float) -> CameraPose {
            CameraPose(eye: [x, 0, 0], target: [x, 0, -1], fieldOfView: 35)
        }
        XCTAssertNil(JourneyShadowDetail.local(wide: wide, radius: 9, camera: lens(0)))
        let step = JourneyShadowDetail.spacing
        let centre = try XCTUnwrap(JourneyShadowDetail.local(wide: wide, radius: radius, camera: lens(0)))
        let small = try XCTUnwrap(JourneyShadowDetail.local(wide: wide, radius: radius, camera: lens(step * 0.36)))
        let next = try XCTUnwrap(JourneyShadowDetail.local(wide: wide, radius: radius, camera: lens(step * 0.72)))
        XCTAssertTrue(simd_equal(centre.lightViewProjectionMatrix, small.lightViewProjectionMatrix))
        XCTAssertEqual(centre.lightViewProjectionMatrix.transpose[2], wide.lightViewProjectionMatrix.transpose[2])
        XCTAssertEqual(next.lightViewProjectionMatrix.columns.3.x, -2 * next.texelSize.x, accuracy: 1e-6)
        XCTAssertGreaterThan(centre.bias, 0)
        XCTAssertLessThan(centre.bias, wide.bias)
        XCTAssertLessThan(step, 0.012)
        let point = SIMD4<Float>(step, 0, -8, 1)
        XCTAssertEqual((next.lightViewProjectionMatrix * point).x, 0, accuracy: 1e-6)
    }
}
