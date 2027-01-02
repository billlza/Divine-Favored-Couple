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

    func testWristMirrorPreservesTheChartThroughTurningAndLifting() throws {
        func vertex(_ xy: SIMD2<Float>) -> WristMirror.Corner {
            let point = SIMD3(xy.x * 0.117, xy.y * 0.117, 0.00317 * (1 - simd_length_squared(xy)))
            return (point, SIMD2((1 + xy.x) * 0.5, (1 - xy.y) * 0.5))
        }
        var corners = [WristMirror.Corner]()
        for j in 0..<131 {
            let a = Float(j) * 2 * .pi / 131
            let b = Float(j+1) * 2 * .pi / 131
            corners += [vertex(.zero), vertex([cos(a), sin(a)]), vertex([cos(b), sin(b)])]
        }
        let mirror = try WristMirror(track: 3, corners: corners)
        for angle: Float in [0.0, 0.41, 1.53, 2.17] {
            var wrist = simd_float4x4(simd_quatf(angle: angle, axis: simd_normalize(SIMD3<Float>(1, -0.71, 0.31))))
            wrist.columns.3 = SIMD4(centre, 1)
            let pose = wrist
            func at(_ p: SIMD3<Float>) -> SIMD3<Float> {
                let point = pose * SIMD4(p, 1)
                return [point.x, point.y, point.z]
            }
            let view = try XCTUnwrap(mirror.view(from: at([0.31, 0.17, 0.83]), pose: pose))
            XCTAssertLessThan(simd_distance(view.eye, at([0.31, 0.17, -0.83])), 0.00002)
            XCTAssertNil(mirror.view(from: at([0.31, 0.17, -0.83]), pose: pose))
            for uv: SIMD2<Float> in [[0, 0], [0.79, 0.27], [-0.71, -0.39]] {
                let point = at([uv.x * 0.117, uv.y * 0.117, 0])
                let further = point + (point - view.eye) * 1.71
                let p = view.projection * SIMD4(further, 1)
                XCTAssertGreaterThan(p.z, 0)
                XCTAssertEqual(p.x/p.w, uv.x, accuracy: 0.0001)
                XCTAssertEqual(p.y/p.w, uv.y, accuracy: 0.0001)
            }
            let glass = view.projection * SIMD4(at([0, 0, 0.00317]), 1)
            XCTAssertLessThan(glass.z, 0)
        }
        XCTAssertThrowsError(try WristMirror(track: -1, corners: corners))
        XCTAssertThrowsError(try WristMirror(track: 3, corners: Array(corners.dropLast(3))))
        var inverted = corners
        inverted.swapAt(1, 2)
        XCTAssertThrowsError(try WristMirror(track: 3, corners: inverted))
        corners[0].position.z += 0.001
        XCTAssertThrowsError(try WristMirror(track: 3, corners: corners))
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
