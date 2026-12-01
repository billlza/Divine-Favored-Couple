import GameKernel
import simd
import XCTest

final class SurfaceClearanceTests: XCTestCase {
    /// A boom as long as the rig's longest, with room for the lens at its end.
    private let longestBoom = OrbitCameraRig.armRange.upperBound + OrbitCameraRig.cameraRadius
    private let restingBoom = OrbitCameraRig.defaultArm + OrbitCameraRig.cameraRadius

    /// Calls made through this go through the protocol, the way the simulation makes them.
    private func clearance<Ground: LensGround>(_ ground: Ground, _ probe: CameraProbe) -> Float {
        ground.cameraClearance(probe)
    }

    /// Whether a lens at `point` has room over the ground and is at least 0.4 m above it.
    private func isClear<Ground: LensGround>(_ ground: Ground, _ point: SIMD3<Float>) -> Bool {
        guard let floor = ground.lensGroundHeight(at: SIMD2(point.x, point.z)) else { return false }
        return point.y >= floor + 0.4
    }

    /// Where a body standing at `distance` along the route is stopped by its right edge, found by halving.
    private func rightmostBody(on route: CangyunWalkRoute, at distance: Float) -> Float {
        var inside: Float = 0, outside: Float = 20
        for _ in 0..<60 {
            let middle = (inside + outside) / 2
            if route.contains(CangyunWalkPoint(x: middle, distance: distance)) { inside = middle } else { outside = middle }
        }
        return inside
    }

    /// The boom's origin above the soles at `point`, where the rig puts it.
    private func pivot(on route: CangyunWalkRoute, at point: CangyunWalkPoint) throws -> SIMD3<Float> {
        try route.restore(CangyunWalkCheckpoint(route: route.id, point: point, facing: 0))
            + SIMD3(0, OrbitCameraRig.pivotHeight, 0)
    }

    private func direction(azimuth: Float, elevation: Float) -> SIMD3<Float> {
        SIMD3(sin(azimuth) * cos(elevation), sin(elevation), cos(azimuth) * cos(elevation))
    }

    func testEveryProbeAtTheGateAndAgainstBothWallsStaysOverTheRoadAndClearOfItsGround() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let gate = CangyunWalkPoint(x: -0.18, distance: 13.201722)
        let positions = [gate, route.move(from: gate, by: SIMD2(100, -100)), route.move(from: gate, by: SIMD2(-100, 100))]
        let elevations = [OrbitCameraRig.defaultElevation, OrbitCameraRig.elevationRange.lowerBound]
        var shortened = 0, whole = 0
        for position in positions {
            let origin = try pivot(on: route, at: position)
            for step in 0..<32 {
                for elevation in elevations {
                    for reach in [restingBoom, longestBoom] {
                        let way = direction(azimuth: Float(step) * .pi / 16, elevation: elevation)
                        let free = clearance(route, CameraProbe(origin: origin, direction: way, reach: reach))
                        let label = "at \(position), angle \(step), elevation \(elevation), reach \(reach): \(free)"
                        XCTAssertTrue(free.isFinite, label)
                        XCTAssertGreaterThanOrEqual(free, 0, label)
                        XCTAssertLessThanOrEqual(free, reach, label)
                        // The last sample is the free distance itself, reached as the probe reaches it.
                        let blocked = (0...400).first { !isClear(route, origin + way * ($0 == 400 ? free : free * Float($0) / 400)) }
                        XCTAssertNil(blocked, "sample \(blocked ?? 0) of 400 is blocked \(label)")
                        if free < reach {
                            shortened += 1
                            XCTAssertFalse(isClear(route, origin + way * (free + 0.001)), "shortened more than needed \(label)")
                        } else {
                            whole += 1
                        }
                    }
                }
            }
        }
        XCTAssertGreaterThan(shortened, 100, "the probes have to meet the walls and the ground to mean anything")
        XCTAssertGreaterThan(whole, 20)
    }

    func testAProbeWithNothingInItsWayGetsItsWholeReach() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let gate = try pivot(on: route, at: CangyunWalkPoint(x: -0.18, distance: 13.201722))
        XCTAssertEqual(clearance(route, CameraProbe(origin: gate, direction: SIMD3(0, 1, 0), reach: restingBoom)), restingBoom)

        let field = TestField(reach: 10)
        let centre = SIMD3<Float>(0, OrbitCameraRig.pivotHeight, 0)
        for step in 0..<32 {
            let azimuth = Float(step) * .pi / 16
            for elevation in [0, OrbitCameraRig.defaultElevation, OrbitCameraRig.elevationRange.upperBound] {
                let probe = CameraProbe(origin: centre, direction: direction(azimuth: azimuth, elevation: elevation),
                                        reach: longestBoom)
                XCTAssertEqual(clearance(field, probe), longestBoom, "angle \(step), elevation \(elevation)")
            }
        }
    }

    func testTheLensStopsAtTheEdgeOfTheGroundAndFourTenthsOfAMetreAboveIt() throws {
        let field = TestField(reach: 10)
        // Level, towards the edge of the field one metre away.
        XCTAssertEqual(clearance(field, CameraProbe(origin: SIMD3(9, 1.38, 0), direction: SIMD3(1, 0, 0), reach: 3.6)),
                       1, accuracy: 1e-5)
        // Down at the ground: the probe falls 0.8 m per metre and has 0.98 m to fall.
        XCTAssertEqual(clearance(field, CameraProbe(origin: SIMD3(0, 1.38, 0), direction: SIMD3(0.6, -0.8, 0), reach: 3.6)),
                       0.98 / 0.8, accuracy: 1e-5)
        // Level, towards ground that rises 0.4 m per metre.
        let slope = TestField(reach: 10, grade: 0.4)
        XCTAssertEqual(clearance(slope, CameraProbe(origin: SIMD3(0, 1.38, 0), direction: SIMD3(0, 0, -1), reach: 3.6)),
                       0.98 / 0.4, accuracy: 1e-5)
        // A lens that starts too low or off the ground has no room at all.
        XCTAssertEqual(clearance(field, CameraProbe(origin: SIMD3(0, 0.39, 0), direction: SIMD3(0, 1, 0), reach: 3.6)), 0)
        XCTAssertEqual(clearance(field, CameraProbe(origin: SIMD3(11, 1.38, 0), direction: SIMD3(-1, 0, 0), reach: 3.6)), 0)
    }

    func testProbesThatAreNotNumbersOrNotACameraBoomFindNoRoom() {
        let field = TestField()
        let origin = SIMD3<Float>(0, 1.38, 0), level = SIMD3<Float>(0, 0, 1)
        var probes: [CameraProbe] = []
        for bad in [Float.nan, .infinity, -.infinity] {
            for axis in 0..<3 {
                var brokenOrigin = origin, brokenDirection = level
                brokenOrigin[axis] = bad
                brokenDirection[axis] = bad
                probes.append(CameraProbe(origin: brokenOrigin, direction: level, reach: 3.6))
                probes.append(CameraProbe(origin: origin, direction: brokenDirection, reach: 3.6))
            }
            probes.append(CameraProbe(origin: origin, direction: level, reach: bad))
        }
        probes.append(CameraProbe(origin: origin, direction: level, reach: -1))
        probes.append(CameraProbe(origin: origin, direction: level, reach: 0))
        probes.append(CameraProbe(origin: origin, direction: level, reach: SurfaceClearance.longestProbe * 2))
        probes.append(CameraProbe(origin: origin, direction: level, reach: .greatestFiniteMagnitude))
        for probe in probes {
            XCTAssertEqual(clearance(field, probe), 0, "\(probe)")
        }
        XCTAssertEqual(clearance(field, CameraProbe(origin: origin, direction: level, reach: SurfaceClearance.longestProbe)),
                       SurfaceClearance.longestProbe)
    }

    /// The behaviour that changes with the new rig: the route starts 3.6 m behind the spawn, and a lens keeps
    /// 0.2 m from that end, so 3.4 m of road lie behind her for it. The resting boom runs back at a share of
    /// 0.98693 of its length, so it finds 3.4 / 0.98693 = 3.4450 m free and pulls in to keep the lens 0.2 m short.
    func testAtTheSpawnTheBoomPullsInBeforeTheEndOfTheRoute() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let soles = try route.restore(CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0))
        let subject = OrbitCameraRig.Subject(position: soles, facing: 0)
        var rig = try OrbitCameraRig(subject: subject)
        let resting = simd_distance(soles + SIMD3(0, OrbitCameraRig.pivotHeight, 0), rig.pose.eye)
        let pose = try rig.update(following: subject, seconds: 0, conditions: OrbitCameraRig.Conditions(),
                                  clearance: route.cameraClearance)
        let origin = soles + SIMD3(0, OrbitCameraRig.pivotHeight, 0)
        XCTAssertEqual(resting, 3.4115, accuracy: 0.0001)
        XCTAssertEqual(simd_distance(origin, pose.eye), 3.2450, accuracy: 0.0005)
        XCTAssertTrue(isClear(route, pose.eye))
        XCTAssertGreaterThan(pose.eye.z, soles.z, "still behind her")
    }

    /// A lens keeps its own 0.2 m from the road's edges, not the body's 0.34 m, so a traveller standing against
    /// either wall still has room for the boom over her right shoulder; before, a probe from a pivot on the
    /// body's edge found no room at all and the lens was pulled into her.
    func testAgainstEitherWallTheBoomOverHerShoulderStillHasRoom() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        // Along the road the ends are square: a lens comes 0.14 m nearer each end than a body does.
        let x = route.spawn.x
        XCTAssertFalse(route.contains(CangyunWalkPoint(x: x, distance: -7.66 - 0.001)))
        XCTAssertTrue(route.contains(CangyunWalkPoint(x: x, distance: -7.66)))
        XCTAssertNil(route.lensGroundHeight(at: SIMD2(x, 7.8 + 0.001)))
        XCTAssertEqual(try XCTUnwrap(route.lensGroundHeight(at: SIMD2(x, 7.8))), 0.08 - 0.06 * 0.2 / 5, accuracy: 1e-6)

        // At 34 m the right wall closes in by 0.07625 m for every metre back, and the shipped route's steepest
        // edge (0.38 m over 2.5 m) widens every side clearance by hypot(1, 0.152).
        let distance: Float = 34
        let slant = hypot(1, Float(0.38) / 2.5)
        let against = rightmostBody(on: route, at: distance)
        XCTAssertEqual(against, 4.73 + 0.61 * 6 / 8 - CangyunWalkRoute.bodyRadius * slant, accuracy: 1e-5)
        let pivot = try pivot(on: route, at: CangyunWalkPoint(x: against, distance: distance))
        // The resting boom of a traveller facing along the road: back, 8° up and 0.28 m out to her right.
        let boom = SIMD3(OrbitCameraRig.shoulderOffset, OrbitCameraRig.defaultArm * sin(OrbitCameraRig.defaultElevation),
                         OrbitCameraRig.defaultArm * cos(OrbitCameraRig.defaultElevation))
        let way = simd_normalize(boom)
        // The lens has (0.34 - 0.2) × slant of room beside her, used up at 0.28 / 3.4115 across and 0.07625 × 0.98693
        // inwards per metre of boom.
        let room = (CangyunWalkRoute.bodyRadius - OrbitCameraRig.cameraRadius) * slant
        let closing = way.x + 0.61 / 8 * way.z
        let free = clearance(route, CameraProbe(origin: pivot, direction: way, reach: restingBoom))
        XCTAssertEqual(free, room / closing, accuracy: 1e-4)
        // Against the left wall the same boom leaves the wall behind and has its whole reach.
        let left = CangyunWalkPoint(x: route.move(from: CangyunWalkPoint(x: against, distance: distance), by: SIMD2(-100, 0)).x,
                                    distance: distance)
        XCTAssertFalse(route.contains(CangyunWalkPoint(x: left.x - 0.001, distance: distance)))
        XCTAssertEqual(clearance(route, CameraProbe(origin: try self.pivot(on: route, at: left), direction: way,
                                                   reach: restingBoom)), restingBoom)
    }
}
