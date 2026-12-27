import GameKernel
import XCTest
import simd
@testable import DivineFavoredCoupleApp

final class WalkVisibilityTests: XCTestCase {
    func testGrazingTheFrustumAndCrossingMetalDepthLimits() throws {
        let view = WalkFrustum(matrix_identity_float4x4)
        for axis in [0, 1] {
            for sign: Float in [-1, 1] {
                var sphere: SIMD4<Float> = [0, 0, 0.5, 0.125]
                sphere[axis] = sign * 1.125
                XCTAssertTrue(view.intersects(sphere))
                sphere[axis] = sign * 1.128
                XCTAssertFalse(view.intersects(sphere))
            }
        }
        XCTAssertTrue(view.intersects([0, 0, -0.25, 0.25]))
        XCTAssertFalse(view.intersects([0, 0, -0.26, 0.25]))
        XCTAssertTrue(view.intersects([0, 0, 1.25, 0.25]))
        XCTAssertFalse(view.intersects([0, 0, 1.26, 0.25]))
        let camera = CameraPose(eye: [5, 7, 8], target: [4, 7, 8], fieldOfView: 66)
        let perspective = try CameraProjection(near: 0.3, far: 80).matrix(fieldOfView: 66, aspect: 1.6)
        let lens = try WalkFrustum(perspective * camera.viewMatrix())
        XCTAssertTrue(lens.intersects([-74, 7, 8, 2]))
        XCTAssertFalse(lens.intersects([-78, 7, 8, 2]))
        XCTAssertFalse(lens.intersects([6, 7, 8, 0.2]))
    }

    func testLongRiverBeyondTheFarPlaneDoesNotRequestAReflection() {
        let frustum = WalkFrustum(matrix_identity_float4x4)
        var river = WalkBounds()
        river.include([-70, 0.17, 1.01])
        river.include([70, 0.32, 16])
        XCTAssertFalse(frustum.intersects(river))
        river.include([70, 0.17, 0.97])
        XCTAssertTrue(frustum.intersects(river))
    }

    func testEveryTransformedCornerAndWindExtremeStaysInItsGroup() throws {
        var box = WalkBounds()
        box.include([-1, 0, -2])
        box.include([2, 5, 1])
        var matrices: [simd_float4x4] = []
        for i in 0..<113 {
            var m = simd_float4x4(simd_quatf(angle: Float(i) * 0.7, axis: [0, 1, 0]))
            m.columns.0 *= i.isMultiple(of: 2) ? -1.5 : 0.4
            m.columns.1 *= 1.4
            m.columns.2.x += 0.7
            m.columns.3 = SIMD4(Float((i * 59) % 113), 4, -Float(i), 1)
            matrices.append(m)
        }
        let groups = try WalkGrove.partition(&matrices, bounds: box, wind: 1)
        XCTAssertEqual(groups.flatMap(\.range), Array(matrices.indices))
        XCTAssertEqual(Set(matrices.map { $0.columns.3.z }).count, matrices.count)
        for group in groups {
            let b = group.sphere
            let centre = SIMD3(b.x, b.y, b.z)
            for m in matrices[group.range] {
                for corner in 0..<8 {
                    let p: SIMD4<Float> = [corner & 1 == 0 ? -1 : 2, corner & 2 == 0 ? 0 : 5, corner & 4 == 0 ? -2 : 1, 1]
                    let point = m * p
                    let delta = SIMD3(point.x, point.y, point.z) - centre
                    XCTAssertLessThanOrEqual(simd_length(delta) + 1.37 * hypot(0.028, 0.044), b.w)
                }
            }
        }
        var invalid = matrix_identity_float4x4
        invalid.columns.1.y = .infinity
        XCTAssertThrowsError(try box.sphere(placement: invalid, wind: 1))
        XCTAssertThrowsError(try box.sphere(placement: matrix_identity_float4x4, wind: .nan))
    }

    func testOnlyAdjacentVisibleGroupsFormADrawRange() {
        let lens = WalkFrustum(matrix_identity_float4x4)
        let groups = [false, true, true, false, true, false, false, true].enumerated().map { i, visible in
            WalkGrove(range: (3 * i)..<(3 * i + 3), sphere: [0, 0, visible ? 0.5 : -2, 0.1])
        }
        var ranges: [Range<Int>] = []
        lens.visible(groups) { ranges.append($0) }
        XCTAssertEqual(ranges, [3..<9, 12..<15, 21..<24])
    }
}
