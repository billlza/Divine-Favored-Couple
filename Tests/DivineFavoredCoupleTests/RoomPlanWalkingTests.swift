import Foundation
import GameKernel
import simd
import XCTest

final class RoomPlanWalkingTests: XCTestCase {
    private typealias Doc = PlanDocument

    /// A 4 m square room with a 1 m block in its middle: world ground x 0...4 and z -4...0, the block at x 1.5...2.5
    /// and z -2.5...-1.5, and the south wall along z = 0.
    private func squareRoom() throws -> RoomPlan {
        try Doc.plan(Doc.room(
            boundary: Doc.rectangle(west: 0, south: 0, east: 4, north: 4),
            obstacles: [Doc.obstacle("block", Doc.rectangle(west: 1.5, south: 1.5, east: 2.5, north: 2.5))],
            spawns: [Doc.spawn("south", 2, 0.5)]))
    }

    /// A room whose corner at the origin is 71.6° sharp: world ground (0, 0), (4, 0), (4, -3), (1, -3).
    private func wedgeRoom() throws -> RoomPlan {
        try Doc.plan(Doc.room(boundary: [Doc.point(0, 0), Doc.point(4, 0), Doc.point(4, 3), Doc.point(1, 3)],
                              spawns: [Doc.spawn("east", 3, 1.5)]))
    }

    private func assertSameBits(_ actual: SIMD2<Float>, _ expected: SIMD2<Float>, _ message: String, line: UInt = #line) {
        XCTAssertEqual(actual.x.bitPattern, expected.x.bitPattern, message, line: line)
        XCTAssertEqual(actual.y.bitPattern, expected.y.bitPattern, message, line: line)
    }

    // MARK: - Walls and corners

    func testAMoveIntoAWallSlidesAlongIt() throws {
        let room = try squareRoom()
        // From 0.4 m off the south wall, a slanting step into it keeps only its part along the wall.
        let end = room.resolveMove(from: SIMD2(1.0, -0.4), by: SIMD2(0.5, 0.6))
        XCTAssertEqual(end.x, 1.5, accuracy: 1e-5)
        XCTAssertEqual(end.y, -0.25, accuracy: 1e-5)

        // Held against the wall step after step, the body runs along it at its radius and never sinks in.
        var point = SIMD2<Float>(1.0, -0.4)
        for step in 0..<40 {
            point = room.resolveMove(from: point, by: SIMD2(0.03, 0.02))
            XCTAssertLessThanOrEqual(point.y, -(0.25 - RoomPlan.contactTolerance), "step \(step)")
        }
        XCTAssertEqual(point.x, 1.0 + 40 * 0.03, accuracy: 1e-4)
        XCTAssertEqual(point.y, -0.25, accuracy: 1e-5)
    }

    func testABodyThatMeetsACornerGoesRoundIt() throws {
        let room = try squareRoom()
        let corner = SIMD2<Float>(1.5, -1.5), farCorner = SIMD2<Float>(2.5, -1.5)
        // Walking east a little to the south of the block's south face, the body catches its corner, is turned
        // aside onto the face, and runs along it. The corner never brings it to a stop.
        var point = SIMD2<Float>(1.0, -1.32)
        for step in 0..<50 {
            let next = room.resolveMove(from: point, by: SIMD2(0.02, 0))
            XCTAssertGreaterThan(next.x, point.x, "step \(step)")
            XCTAssertGreaterThanOrEqual(simd_distance(next, corner), 0.25 - RoomPlan.contactTolerance, "step \(step)")
            point = next
        }
        XCTAssertEqual(point.y, -1.25, accuracy: 1e-4, "riding along the face at the body radius")
        XCTAssertGreaterThan(point.x, 1.9)

        // Pressed against the face as it runs out, the body wraps round the far corner and carries on beside the block.
        var hugging = SIMD2<Float>(2.0, -1.25)
        var closest = Float.infinity
        for _ in 0..<60 {
            hugging = room.resolveMove(from: hugging, by: SIMD2(0.02, -0.01))
            closest = min(closest, simd_distance(hugging, farCorner))
        }
        XCTAssertEqual(closest, 0.25, accuracy: 0.001, "it kept to the corner as it went round")
        XCTAssertGreaterThan(hugging.x, farCorner.x)
        XCTAssertLessThan(hugging.y, farCorner.y, "it came down past the corner")
    }

    func testABodyDrivenIntoASharpCornerSettlesAgainstBothWalls() throws {
        let room = try wedgeRoom()
        let radius = room.bodyRadius
        // The one place where the body touches both walls: on the corner's bisector, a body radius from each.
        let deepest = SIMD2<Float>(radius / tan(atan2(3, 1) / 2), -radius)
        // Each round of pushes between these walls leaves about a tenth of the overlap it found (cos² 71.6°), so the
        // four rounds settle the last piece of a leap, up to half a body radius deep, within a tenth of a millimetre,
        // and a walker's step of 2 cm within a fiftieth.
        for start in [SIMD2<Float>(3, -0.25), SIMD2(3.5, -1.5), SIMD2(2.5, -2.5), SIMD2(1.2, -0.9), SIMD2(0.9, -0.3)] {
            XCTAssertTrue(room.isWalkable(start), "\(start)")
            let towards = simd_normalize(-start)
            let leap = room.resolveMove(from: start, by: towards * (simd_length(start) + 1))
            XCTAssertLessThan(simd_distance(leap, deepest), 0.0001, "one move from \(start) ended at \(leap)")
            var point = start
            for _ in 0..<300 { point = room.resolveMove(from: point, by: towards * 0.02) }
            XCTAssertLessThan(simd_distance(point, deepest), 0.00002, "steps from \(start) ended at \(point)")
            XCTAssertTrue(room.isWalkable(point))
        }
    }

    /// In a corner too sharp for the pushes to settle, a step that cannot end standing is not taken: the body stops
    /// within a step of the deepest place and never overlaps either wall.
    func testACornerTooSharpStopsTheBodyShortButNeverLetsItIn() throws {
        for degrees: Float in [15, 30, 45] {
            let angle = degrees * .pi / 180
            let room = try Doc.plan(Doc.room(
                boundary: [Doc.point(0, 0), Doc.point(12, 0), Doc.point(12, 3), Doc.point(Double(3 / tan(angle)), 3)],
                spawns: [Doc.spawn("inside", 11.5, 1.5)]))
            let radius = room.bodyRadius
            let deepest = SIMD2<Float>(radius / tan(angle / 2), -radius)
            /// Metres from the wall along the ground's x axis and from the slanted wall through the corner.
            func clearance(_ point: SIMD2<Float>) -> Float {
                min(abs(point.y), abs(point.x * sin(angle) + point.y * cos(angle)))
            }
            // Measured here in other arithmetic than the plan's, so allowed a hundredth of a millimetre of rounding.
            let least = radius - RoomPlan.contactTolerance - 0.00001
            for turn: Float in [-0.3, 0, 0.3] {
                let bisector = angle / 2 * (1 + turn)
                let start = 3 * SIMD2(cos(bisector), -sin(bisector))
                XCTAssertTrue(room.isWalkable(start), "\(degrees)°, \(start)")
                let towards = simd_normalize(-start)
                let leap = room.resolveMove(from: start, by: towards * 4)
                XCTAssertGreaterThanOrEqual(clearance(leap), least, "\(degrees)°: a leap from \(start) ended at \(leap)")
                var point = start
                for step in 0..<400 {
                    point = room.resolveMove(from: point, by: towards * 0.02)
                    XCTAssertGreaterThanOrEqual(clearance(point), least, "\(degrees)°, step \(step) at \(point)")
                }
                XCTAssertLessThan(simd_distance(point, deepest), 0.02, "\(degrees)°: steps from \(start) ended at \(point)")
            }
        }
    }

    // MARK: - Broken input

    func testBrokenMovesAndStartsOffTheFloorLeaveTheBodyWhereItIs() throws {
        let room = try squareRoom()
        let start = SIMD2<Float>(1.0, -0.6)
        for delta in [SIMD2<Float>(.nan, 0), SIMD2(0, .infinity), SIMD2(-.infinity, .nan), SIMD2(.nan, .nan)] {
            assertSameBits(room.resolveMove(from: start, by: delta), start, "\(delta)")
        }
        // Beyond the east wall, in the block, too near the south wall, and not a place at all.
        for off in [SIMD2<Float>(5, -1), SIMD2(2, -2), SIMD2(1, -0.1), SIMD2(.nan, -1), SIMD2(1, .infinity)] {
            XCTAssertFalse(room.isWalkable(off), "\(off)")
            XCTAssertNil(room.groundHeight(at: off), "\(off)")
            assertSameBits(room.resolveMove(from: off, by: SIMD2(0.1, 0.1)), off, "\(off)")
        }
        assertSameBits(room.resolveMove(from: start, by: .zero), start, "no move")
    }

    func testLeapsOfAnyLengthStopAtTheWalls() throws {
        let room = try squareRoom()
        let start = SIMD2<Float>(1.0, -0.6)
        let east = room.resolveMove(from: start, by: SIMD2(100, 0))
        XCTAssertEqual(east.x, 3.75, accuracy: 1e-4)
        XCTAssertEqual(east.y, -0.6, accuracy: 1e-5)
        // A displacement too long to measure in Floats still has a direction, and the walls stop it.
        let far = room.resolveMove(from: start, by: SIMD2(1e30, 0))
        XCTAssertEqual(far.x, 3.75, accuracy: 1e-4)
        XCTAssertEqual(far.y, -0.6, accuracy: 1e-5)
        let corner = room.resolveMove(from: start, by: SIMD2(.greatestFiniteMagnitude, .greatestFiniteMagnitude))
        XCTAssertEqual(corner.x, 3.75, accuracy: 1e-4)
        XCTAssertEqual(corner.y, -0.25, accuracy: 1e-4)
        // Straight at the block, the body stops against it instead of passing through.
        let blocked = room.resolveMove(from: SIMD2(2, -0.5), by: SIMD2(0, -10))
        XCTAssertEqual(blocked.x, 2, accuracy: 1e-5)
        XCTAssertEqual(blocked.y, -1.25, accuracy: 1e-4)
    }

    /// A partition 2 cm thick across the room, and the thinnest body a plan allows: a leap stops against it, and so
    /// does a push from as deep in its side as a finished move may be. Were a piece of a move as long as the body
    /// radius, such a push could land the centre just inside the partition, and a near face pushed before the far one
    /// would put the body through. The order the faces are pushed in follows the outline, so the partition is written
    /// from each of its corners, wound either way round.
    func testAWallThinnerThanAStepStillStopsAMove() throws {
        let partition = Doc.rectangle(west: 2.99, south: 0, east: 3.01, north: 4)
        let outlines = partition.indices.flatMap { first in
            let turned = Array(partition[first...] + partition[..<first])
            return [("counter-clockwise from corner \(first)", turned), ("clockwise from corner \(first)", Array(turned.reversed()))]
        }
        XCTAssertEqual(outlines.count, 8)
        for (wound, outline) in outlines {
            let room = try Doc.plan(Doc.room(
                boundary: Doc.rectangle(west: 0, south: 0, east: 6, north: 4),
                obstacles: [Doc.obstacle("partition", outline)], spawns: [Doc.spawn("west", 1, 2)], bodyRadius: 0.15))
            let start = SIMD2<Float>(1, -2)
            for leap in [SIMD2<Float>(10, 0), SIMD2(10, -0.5), SIMD2(RoomPlan.longestMove, 3), SIMD2(1e30, 1e29)] {
                let end = room.resolveMove(from: start, by: leap)
                XCTAssertEqual(end.x, 2.99 - 0.15, accuracy: 1e-4, "\(wound): \(leap)")
                XCTAssertTrue(room.isWalkable(end), "\(wound): \(leap)")
            }
            for band in stride(from: Float(0), through: 0.00045, by: 0.00005) {
                let pressed = SIMD2<Float>(2.99 - 0.15 + band, -2)
                XCTAssertTrue(room.isWalkable(pressed), "\(wound): \(band)")
                for push in stride(from: Float(0.13), through: 0.31, by: 0.0025) {
                    let end = room.resolveMove(from: pressed, by: SIMD2(push, 0))
                    XCTAssertLessThan(end.x, 2.99, "\(wound): from \(pressed.x) pushed by \(push) the body came out at \(end.x)")
                }
            }
        }
    }

    /// The narrowest doorway a plan may have still lets the body through: pushed against one side, it fits against
    /// the other.
    func testABodyWalksThroughTheNarrowestDoorwayAPlanAccepts() throws {
        let room = try Doc.plan(Doc.splitRoom(gap: 1.7501...2.2499))
        var point = SIMD2<Float>(1, -2)
        for step in 0..<250 {
            point = room.resolveMove(from: point, by: SIMD2(0.02, 0))
            XCTAssertTrue(room.isWalkable(point), "step \(step) at \(point)")
        }
        XCTAssertGreaterThan(point.x, 5.5, "it came through the doorway")
    }

    // MARK: - The rented room

    func testAHundredThousandRandomStepsNeverLeaveTheFloorOrSinkIntoFurniture() throws {
        let plan = try Doc.plan(Doc.rental)
        let radius = plan.bodyRadius
        var random = SeededRNG(seed: 0x00C0_FFEE_D00D_F00D)
        func uniform(_ range: ClosedRange<Float>) -> Float {
            range.lowerBound + Float(random.nextDouble()) * (range.upperBound - range.lowerBound)
        }
        var point = try plan.spawn(named: try contentName("standing")).position
        // Measured below in other arithmetic than the plan's, so allowed a hundredth of a millimetre of rounding.
        let least = radius - RoomPlan.contactTolerance - 0.00001
        /// Square cells a tenth of a metre across over the room, numbered row by row.
        let low = plan.boundary.dropFirst().reduce(plan.boundary[0]) { simd_min($0, $1) }
        let high = plan.boundary.dropFirst().reduce(plan.boundary[0]) { simd_max($0, $1) }
        let cellSize: Float = 0.1
        let columns = Int(((high.x - low.x) / cellSize).rounded(.up)), rows = Int(((high.y - low.y) / cellSize).rounded(.up))
        func cell(of point: SIMD2<Float>) -> Int {
            let place = SIMD2<Int>(simd_clamp((point - low) / cellSize, .zero, SIMD2(Float(columns - 1), Float(rows - 1))))
            return place.y * columns + place.x
        }
        var visited = Set<Int>()
        // Moves that go where they were sent, moves turned aside by a wall or furniture, and moves the body could not
        // make at all; and starts off the floor, which have to leave the body where it is.
        var free = 0, slid = 0, refused = 0, offTheFloor = 0
        for step in 0..<100_000 {
            // Mostly a walker's steps, sometimes a leap across the room, and now and then a start anywhere at all.
            let reach: Float = step % 50 == 0 ? 3 : 0.12
            let delta = SIMD2(uniform(-reach...reach), uniform(-reach...reach))
            if step % 97 == 0 {
                let anywhere = SIMD2(uniform(-3...3), uniform(-2...3))
                if !plan.isWalkable(anywhere) {
                    let end = plan.resolveMove(from: anywhere, by: delta)
                    guard end.x.bitPattern == anywhere.x.bitPattern, end.y.bitPattern == anywhere.y.bitPattern else {
                        return XCTFail("step \(step): a start off the floor at \(anywhere) moved to \(end)")
                    }
                    offTheFloor += 1
                    continue
                }
            }
            let end = plan.resolveMove(from: point, by: delta)
            guard plan.isWalkable(end) else { return XCTFail("step \(step): \(point) by \(delta) left the floor at \(end)") }
            // Measured here, not by the plan: the wall it is nearest to and the furniture it is closest to.
            guard winds(plan.boundary, around: end), distance(from: end, toSidesOf: plan.boundary) >= least else {
                return XCTFail("step \(step): \(point) by \(delta) went into a wall at \(end)")
            }
            for obstacle in plan.obstacles {
                guard !winds(obstacle.outline, around: end), distance(from: end, toSidesOf: obstacle.outline) >= least else {
                    return XCTFail("step \(step): \(point) by \(delta) sank into the \(obstacle.name) at \(end)")
                }
            }
            // A move split into pieces may land a rounding error away from where it was sent; a hundredth of a
            // millimetre is far less than any wall turns a body aside.
            if end == point {
                refused += 1
            } else if simd_distance(end, point + delta) <= 0.00001 {
                free += 1
            } else {
                slid += 1
            }
            visited.insert(cell(of: end))
            point = end
        }
        let tally = "\(free) free, \(slid) slid, \(refused) refused"
        XCTAssertGreaterThan(free, 30_000, "the walk has to cross open floor: \(tally)")
        XCTAssertGreaterThan(slid, 10_000, "the walk has to meet walls and furniture for this to mean anything: \(tally)")
        XCTAssertGreaterThan(offTheFloor, 500)
        // The walk went over the room: it ended a move in most cells whose middle a body fits on.
        var walkable = Set<Int>()
        for row in 0..<rows {
            for column in 0..<columns {
                let middle = low + (SIMD2(Float(column), Float(row)) + 0.5) * cellSize
                if plan.isWalkable(middle) { walkable.insert(cell(of: middle)) }
            }
        }
        let covered = Double(walkable.intersection(visited).count) / Double(walkable.count)
        XCTAssertGreaterThanOrEqual(covered, 0.9, "of \(walkable.count) cells a body fits in, \(tally)")
    }

    /// A character motor walks the room the way it walks any surface, and is stopped by the furniture.
    func testAMotorWalksTheRoomAndStopsAtTheChair() throws {
        let plan = try Doc.plan(Doc.rental)
        let standing = try plan.spawn(named: try contentName("standing"))
        var motor = try CharacterMotor(placement: standing.placement, gaitLimit: .walk)
        // Facing the window, a walk forward runs into the back of the chair.
        for _ in 0..<240 { try motor.step(CharacterMotor.Command(move: SIMD2(0, -1)), on: plan) }
        let chair = try XCTUnwrap(plan.obstacles.first { $0.name.rawValue == "chair" })
        XCTAssertEqual(motor.position.x, 0.19, accuracy: 1e-4)
        XCTAssertEqual(motor.position.z, chair.outline[0].y + plan.bodyRadius, accuracy: 1e-3)
        XCTAssertEqual(motor.position.y, 0)
    }
}

// MARK: - Measurements made without the plan

/// Metres from `point` to the nearest side of `outline`.
private func distance(from point: SIMD2<Float>, toSidesOf outline: [SIMD2<Float>]) -> Float {
    var nearest = Float.infinity
    for (index, start) in outline.enumerated() {
        let end = outline[(index + 1) % outline.count]
        let along = end - start
        let share = max(0, min(1, simd_dot(point - start, along) / simd_length_squared(along)))
        nearest = min(nearest, simd_distance(start + share * along, point))
    }
    return nearest
}

/// Whether `outline` winds round `point`: the angles it sweeps seen from the point add up to a whole turn.
private func winds(_ outline: [SIMD2<Float>], around point: SIMD2<Float>) -> Bool {
    var swept: Float = 0
    for (index, start) in outline.enumerated() {
        let a = start - point, b = outline[(index + 1) % outline.count] - point
        swept += atan2(a.x * b.y - a.y * b.x, simd_dot(a, b))
    }
    return abs(swept) > .pi
}
