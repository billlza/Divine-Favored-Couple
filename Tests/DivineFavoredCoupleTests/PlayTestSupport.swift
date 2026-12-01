import GameKernel
import simd
import XCTest

/// A square of ground that tilts along z: the simplest surface a motor can be watched on. A save keeps a place on it
/// as the placement itself.
struct TestField: RestorableSurface {
    /// The field reaches this far from the origin along x and z.
    var reach: Float = 1000
    /// Metres the ground rises for each metre travelled towards -z.
    var grade: Float = 0
    /// Whether a move may leave the field instead of stopping at its edge.
    var leaks = false
    /// What the field claims its ground height to be, where it should say something else.
    var claimedHeight: Float?

    func isWalkable(_ point: SIMD2<Float>) -> Bool {
        point.x.isFinite && point.y.isFinite && abs(point.x) <= reach && abs(point.y) <= reach
    }

    func groundHeight(at point: SIMD2<Float>) -> Float? {
        isWalkable(point) ? claimedHeight ?? -point.y * grade : nil
    }

    func resolveMove(from start: SIMD2<Float>, by displacement: SIMD2<Float>) -> SIMD2<Float> {
        guard isWalkable(start), displacement.x.isFinite, displacement.y.isFinite else { return start }
        let end = start + displacement
        return leaks ? end : simd_clamp(end, SIMD2(repeating: -reach), SIMD2(repeating: reach))
    }

    func placement(for checkpoint: SurfacePlacement) throws -> SurfacePlacement {
        let point = SIMD2(checkpoint.position.x, checkpoint.position.z)
        guard let floor = groundHeight(at: point), checkpoint.facing.isFinite else { throw MotorFault.outsideSurface }
        return SurfacePlacement(position: SIMD3(point.x, floor, point.y), facing: checkpoint.facing)
    }

    func checkpoint(for placement: SurfacePlacement) -> SurfacePlacement { placement }
}

/// The field has no walls: a lens has room over all of its ground.
extension TestField: LensGround {
    func lensGroundHeight(at point: SIMD2<Float>) -> Float? {
        groundHeight(at: point)
    }
}

let degrees = Float.pi / 180

/// The smallest turn that takes `from` to `to`, in -π...π.
func turn(from: Float, to: Float) -> Float {
    (to - from).remainder(dividingBy: 2 * .pi)
}

func XCTAssertClose(
    _ actual: SIMD3<Float>, _ expected: SIMD3<Float>, accuracy: Float = 1e-5,
    _ message: @autoclosure () -> String = "", file: StaticString = #filePath, line: UInt = #line
) {
    XCTAssertLessThanOrEqual(simd_reduce_max(simd_abs(actual - expected)), accuracy,
                             "\(actual) is not \(expected) \(message())", file: file, line: line)
}
