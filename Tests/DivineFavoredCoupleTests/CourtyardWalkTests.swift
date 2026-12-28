import XCTest
@testable import GameKernel

final class CourtyardWalkTests: XCTestCase {
    typealias Point = CangyunWalkPoint
    private typealias Zone = [String: Float]
    private let front: Zone = ["left": -5, "right": -2, "near": 3, "far": 8]
    private let back: Zone = ["left": 1, "right": 5, "near": 16, "far": 21]

    private func route(_ obstacles: [Zone], version: Int = 4, start: Float = 0,
                       grade: Float = 0, labelBoundary: Bool = false) throws -> CangyunWalkRoute {
        let labels: [[String: Any]] = [0, 12, 24].map { d in
            // The final station is the wall. A district has to start
            // somewhere reachable by the centre of the body.
            var row: [String: Any] = ["distance": d, "left": -8, "right": 8, "height": 3 + grade * Float(d)]
            if d < 24 || labelBoundary { row["district"] = "庭院" }
            return row
        }
        let data = try JSONSerialization.data(withJSONObject: [
            "version": version, "id": "spring_witness", "islands": obstacles, "stations": labels,
            "spawn": ["x": -3, "distance": start + 1], "pavingStartsAt": 1
        ])
        return try CangyunWalkRoute.decode(.springWitness, data: data)
    }

    func testEveryFaceStopsLargeDisplacementsAndAllowsItsTangent() throws {
        let map = try route([front, back])
        for item in [front, back] {
            let l = try XCTUnwrap(item["left"]) - CangyunWalkRoute.bodyRadius
            let r = try XCTUnwrap(item["right"]) + CangyunWalkRoute.bodyRadius
            let a = try XCTUnwrap(item["near"]) - CangyunWalkRoute.bodyRadius
            let b = try XCTUnwrap(item["far"]) + CangyunWalkRoute.bodyRadius
            let x = (l + r) / 2, d = (a + b) / 2
            let left = Point(x: l - 1, distance: d)
            let right = Point(x: r + 1, distance: d)
            XCTAssertEqual(map.move(from: left, by: [20, 0]), Point(x: l, distance: d))
            XCTAssertEqual(map.move(from: right, by: [-20, 0]), Point(x: r, distance: d))
            XCTAssertEqual(map.move(from: Point(x: x, distance: a-1), by: [0, 40]).distance, a)
            XCTAssertEqual(map.move(from: Point(x: x, distance: b+1), by: [0, -40]).distance, b)
            XCTAssertEqual(map.move(from: Point(x: l, distance: a), by: [0, b-a+1]).distance, b+1, accuracy: 0.0001)
            XCTAssertNil(map.height(at: Point(x: x, distance: d)))
            XCTAssertNil(map.lensGroundHeight(at: [x, -d]))
            let margin = Point(x: l + 0.05, distance: d)
            XCTAssertFalse(map.contains(margin))
            XCTAssertEqual(map.lensGroundHeight(at: [margin.x, -d]), 3)
            XCTAssertThrowsError(try map.restore(.init(route: .springWitness, point: margin, facing: 0)))
        }
    }

    func testEitherSideRejoinsAndRestoresWithoutJumping() throws {
        let map = try route([front, back])
        for x: Float in [-6.5, 0, 6.5] {
            let origin = Point(x: x, distance: 1)
            let end = map.move(from: origin, by: [0, 22])
            XCTAssertEqual(end, Point(x: x, distance: 23))
            let home = map.move(from: end, by: [0, -22])
            XCTAssertEqual(home, origin)
            let middle = map.move(from: origin, by: [0, 11])
            XCTAssertEqual(map.move(from: middle, by: [-x, 0]), Point(x: 0, distance: 12))
            let step = CangyunWalkCheckpoint(route: .springWitness, point: middle, facing: 0.47)
            XCTAssertEqual(map.checkpoint(for: try map.placement(for: step)), step)
        }
        // The first slide sidesteps the nearer island. The next span
        // must resolve from that result, even in a single long input.
        let p = map.move(from: .init(x: -6.5, distance: 1), by: [6, 22])
        XCTAssertTrue(map.contains(p))
        XCTAssertLessThan(p.x, -2)
    }

    func testInvalidOrAmbiguousCourtyardsFailBeforePlacement() throws {
        XCTAssertThrowsError(try route([front, back], labelBoundary: true))
        XCTAssertThrowsError(try route([front], version: 3))
        XCTAssertThrowsError(try route([]))
        XCTAssertThrowsError(try route([front, front]))
        XCTAssertThrowsError(try route([back, front]))
        XCTAssertThrowsError(try route([front], start: 4))
        XCTAssertThrowsError(try route([front], grade: 0.1))
        for (key, value) in [("left", Float(-7.1)), ("right", -4.98), ("near", 1), ("far", 12)] {
            var blocked = front
            blocked[key] = value
            XCTAssertThrowsError(try route([blocked]), key)
        }
    }
}
