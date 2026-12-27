import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class HandsetLensTests: XCTestCase {
    private let coords: [SIMD2<Float>] = [[0,1], [1,1], [1,0], [0,1], [1,0], [0,0]]
    private func make(_ chart: [SIMD2<Float>], _ points: [SIMD3<Float>]? = nil) throws -> HandsetLens {
        let mesh = points ?? chart.map { SIMD3<Float>((0.5-$0.x)*0.144, (0.5-$0.y)*0.081, 0) }
        return try HandsetLens(track: 0, positions: mesh, uv: chart)
    }

    func testFrontCameraRespectsRollTranslationAndBackFace() throws {
        let lens = try make(coords)
        let angle = simd_quatf(angle: .pi / 2, axis: [0,0,1])
        var joint = simd_float4x4(angle)
        joint.columns.3 = [3, 5, -8, 1]
        XCTAssertTrue(lens.facing(eye: [3, 5, -9], pose: joint))
        XCTAssertFalse(lens.facing(eye: [3, 5, -7], pose: joint))
        let view = try lens.view(pose: joint)
        XCTAssertLessThan(simd_distance(view.eye, [2.955, 5, -8.00097]), 0.000003)
        let centre = view.projection * SIMD4(view.eye + [0,0,-1], 1)
        XCTAssertEqual(centre.x, 0, accuracy: 0.00001)
        XCTAssertEqual(centre.y, 0, accuracy: 0.00001)
        let left = view.projection * SIMD4(view.eye + [-0.2,0,-1], 1)
        XCTAssertGreaterThan(left.y, 0.3)
        XCTAssertEqual(left.x, 0, accuracy: 0.00001)
    }

    func testRejectsDisconnectedCornersFoldedBezelAndInvalidWinding() throws {
        let rest = coords.map { SIMD3<Float>((0.5-$0.x)*0.144, (0.5-$0.y)*0.081, 0) }
        var mesh = rest
        mesh[3].z += 0.002
        XCTAssertThrowsError(try make(coords, mesh))
        mesh = rest
        mesh[1].z += 0.014
        XCTAssertThrowsError(try make(coords, mesh))
        XCTAssertThrowsError(try make(Array(coords.reversed())))
        XCTAssertThrowsError(try make(Array(coords.prefix(5))))
        XCTAssertThrowsError(try make(Array(coords.prefix(3)) + [coords[1],coords[2],coords[5]]))
        var chart = coords
        chart[1].x = .nan
        XCTAssertThrowsError(try make(chart))
        chart[1].x = 0.99
        XCTAssertThrowsError(try make(chart))
    }
}
