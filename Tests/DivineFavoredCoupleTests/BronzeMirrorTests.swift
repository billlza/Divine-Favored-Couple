import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class BronzeMirrorTests: XCTestCase {
    private let centre = SIMD3<Float>(3.533, 13.68, -30.683)

    func testReflectionUsesTheActualDiskAndClipsEverythingBehindItsBack() throws {
        let radius: Float = 0.391
        let mirror = try BronzeMirror(aperture: SIMD4(centre, radius + WalkVertexLayout.aperturePadding))
        let offsets: [SIMD3<Float>] = [[0, 0, 1.2], [-1.04, 0.216, 1.7], [1.318, -0.367, 3.93]]
        for delta in offsets {
            // Mirror the actual Float eye supplied by the game. Adding
            // the offset to the station has already rounded its depth.
            let eye = centre + delta
            let view = try XCTUnwrap(mirror.view(from: eye))
            XCTAssertEqual(view.eye, SIMD3(eye.x, eye.y, 2 * centre.z - eye.z))
            XCTAssertLessThanOrEqual(abs(view.eye.z - (centre.z - delta.z)), view.eye.z.ulp)
            for sample: SIMD2<Float> in [[0, 0], [1, 0], [0, 1], [-0.371, 0.49], [0.071, -0.861]] {
                let surface = centre + SIMD3(sample.x, sample.y, 0) * radius
                let ray = surface - view.eye
                for distance: Float in [1.05, 2.31, 14.57] {
                    let point = view.eye + ray * distance
                    let p = view.projection * SIMD4(point, 1)
                    XCTAssertGreaterThan(p.w, 0)
                    XCTAssertGreaterThan(p.z, 0)
                    XCTAssertLessThan(p.z, p.w)
                    XCTAssertEqual(p.x / p.w, sample.x, accuracy: 0.0001)
                    XCTAssertEqual(p.y / p.w, sample.y, accuracy: 0.0001)
                }
                let behind = view.projection * SIMD4(surface - [0, 0, 0.01], 1)
                XCTAssertLessThan(behind.z, 0)
            }
        }
    }

    func testStationaryLampsMoveAcrossTheMirrorAsThePlayerTurns() throws {
        let mirror = try BronzeMirror(aperture: SIMD4(centre, 0.392))
        let lamp = centre + [0, 0.153, 2.141]
        let offsets: [Float] = [-0.39, 0, 0.39]
        let x: [Float] = try offsets.map { u in
            let view = try XCTUnwrap(mirror.view(from: centre + [u, 0, 1.173]))
            let p = view.projection * SIMD4(lamp, 1)
            return p.x / p.w
        }
        XCTAssertLessThan(x[0], -0.5)
        XCTAssertEqual(x[1], 0, accuracy: 0.0001)
        XCTAssertGreaterThan(x[2], 0.5)
        XCTAssertEqual(x[0], -x[2], accuracy: 0.0001)
    }

    func testGrazingViewsAndInvalidMirrorsDoNotOpenACapturePass() throws {
        let mirror = try BronzeMirror(aperture: SIMD4(centre, 0.392))
        for d: Float in [-1, 0, 0.004, .nan, .infinity] {
            XCTAssertNil(mirror.view(from: centre + [0, 0, d]))
        }
        for radius: Float in [-1, 0, 0.21, 0.59, .nan, .infinity] {
            XCTAssertThrowsError(try BronzeMirror(aperture: SIMD4(centre, radius)))
        }
    }
}
