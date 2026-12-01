import GameKernel
import simd
import XCTest

final class WalkableSurfaceTests: XCTestCase {
    /// Calls made through these go through the protocol, not through the route's own methods.
    private func resolve<Surface: WalkableSurface>(_ surface: Surface, from start: SIMD2<Float>, by step: SIMD2<Float>) -> SIMD2<Float> {
        surface.resolveMove(from: start, by: step)
    }

    private func probe<Surface: WalkableSurface>(_ surface: Surface, _ point: SIMD2<Float>) -> (inside: Bool, height: Float?) {
        (surface.isWalkable(point), surface.groundHeight(at: point))
    }

    private func roundTrip<Surface: RestorableSurface>(_ surface: Surface, _ placement: SurfacePlacement) throws -> SurfacePlacement {
        try surface.placement(for: surface.checkpoint(for: placement))
    }

    func testTenThousandRandomMovesMatchTheRouteBitForBit() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        var random = SeededRNG(seed: 0xC0FF_EE11)
        func uniform(_ range: ClosedRange<Float>) -> Float {
            range.lowerBound + Float(random.nextDouble()) * (range.upperBound - range.lowerBound)
        }
        var point = route.spawn
        var slides = 0, outside = 0
        for step in 0..<10_000 {
            // Mostly a walker's steps, sometimes a leap that meets a wall or an end of the route,
            // and now and then a start that is not on the route at all.
            let reach: Float = step % 9 == 0 ? 60 : 0.35
            let delta = SIMD2(uniform(-reach...reach), uniform(-reach...reach))
            let start = step % 97 == 0 ? CangyunWalkPoint(x: uniform(-40...40), distance: uniform(-60...90)) : point

            let expected = route.move(from: start, by: delta)
            let actual = resolve(route, from: SIMD2(start.x, -start.distance), by: SIMD2(delta.x, -delta.y))
            XCTAssertEqual(actual.x.bitPattern, expected.x.bitPattern, "step \(step) from \(start) by \(delta)")
            XCTAssertEqual(actual.y.bitPattern, (-expected.distance).bitPattern, "step \(step) from \(start) by \(delta)")

            let (inside, height) = probe(route, actual)
            XCTAssertEqual(inside, route.contains(expected), "step \(step)")
            XCTAssertEqual(height, route.height(at: expected), "step \(step)")

            if expected.x != start.x + delta.x || expected.distance != start.distance + delta.y { slides += 1 }
            if route.contains(start) { point = expected } else { outside += 1 }
        }
        XCTAssertTrue(route.contains(point))
        XCTAssertGreaterThan(slides, 500, "the walk has to meet the walls for the comparison to mean anything")
        XCTAssertGreaterThan(outside, 50)
    }

    func testPointsOffTheRouteAndBrokenMovesAreReportedTheWayTheRouteReportsThem() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let spawn = SIMD2(route.spawn.x, -route.spawn.distance)
        XCTAssertTrue(probe(route, spawn).inside)
        XCTAssertEqual(probe(route, spawn).height, route.height(at: route.spawn))
        for point in [SIMD2<Float>(100, 0), SIMD2(0, -99), SIMD2(.nan, 0), SIMD2(0, .infinity)] {
            XCTAssertFalse(probe(route, point).inside, "\(point)")
            XCTAssertNil(probe(route, point).height, "\(point)")
            XCTAssertEqual(resolve(route, from: point, by: SIMD2(0.1, 0.1)).x.bitPattern, point.x.bitPattern)
            XCTAssertEqual(resolve(route, from: point, by: SIMD2(0.1, 0.1)).y.bitPattern, point.y.bitPattern)
        }
        for delta in [SIMD2<Float>(.nan, 0), SIMD2(0, .infinity), SIMD2(-.infinity, .nan)] {
            XCTAssertEqual(resolve(route, from: spawn, by: delta), spawn, "\(delta)")
        }
        // The world's -z is the direction the route counts its distance in.
        let ahead = resolve(route, from: spawn, by: SIMD2(0, -1))
        XCTAssertEqual(ahead, SIMD2(route.spawn.x, -(route.spawn.distance + 1)))
    }

    func testAPlacementSurvivesTheSavedFormAndABadCheckpointIsRefused() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let point = route.move(from: route.spawn, by: SIMD2(1, 12))
        let floor = try XCTUnwrap(route.height(at: point))
        let placement = SurfacePlacement(position: SIMD3(point.x, floor, -point.distance), facing: 1.2)
        XCTAssertEqual(route.checkpoint(for: placement), CangyunWalkCheckpoint(route: .pingxi, point: point, facing: 1.2))
        XCTAssertEqual(try roundTrip(route, placement), placement)
        XCTAssertEqual(try route.placement(for: CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0)).position,
                       try route.restore(CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0)))

        // The height a save cannot know is taken from the ground, not from the placement.
        let floating = SurfacePlacement(position: placement.position + SIMD3(0, 5, 0), facing: -0.4)
        XCTAssertEqual(try roundTrip(route, floating), SurfacePlacement(position: placement.position, facing: -0.4))

        for broken in [SurfacePlacement(position: SIMD3(100, 0, 0), facing: 0),
                       SurfacePlacement(position: SIMD3(.nan, 0, 0), facing: 0),
                       SurfacePlacement(position: placement.position, facing: .infinity),
                       SurfacePlacement(position: placement.position, facing: 7)] {
            XCTAssertThrowsError(try roundTrip(route, broken), "\(broken)") { error in
                guard case CangyunWalkRoute.RouteError.invalidCheckpoint(.pingxi) = error else {
                    return XCTFail("unexpected error \(error)")
                }
            }
        }
    }
}
