import GameKernel
import simd
import XCTest

final class CharacterMotorTests: XCTestCase {
    private let dt = CharacterMotor.stepSeconds
    private let field = TestField()
    /// World ground directions: the body starts facing -z.
    private let ahead = SIMD2<Float>(0, -1), behind = SIMD2<Float>(0, 1), right = SIMD2<Float>(1, 0)

    private func motor(at position: SIMD3<Float> = .zero, facing: Float = 0, limit: Gait = .sprint) throws -> CharacterMotor {
        try CharacterMotor(placement: SurfacePlacement(position: position, facing: facing), gaitLimit: limit)
    }

    /// A direction `angle` radians to the right of -z.
    private func heading(_ angle: Float) -> SIMD2<Float> {
        SIMD2(sin(angle), -cos(angle))
    }

    @discardableResult
    private func run(_ motor: inout CharacterMotor, _ command: CharacterMotor.Command, steps: Int,
                     on surface: TestField? = nil) throws -> CharacterMotor.Step {
        var last = try motor.step(command, on: surface ?? field)
        for _ in 1..<steps { last = try motor.step(command, on: surface ?? field) }
        return last
    }

    func testTheNumbersAreTheOnesTheTravellerIsTunedTo() {
        XCTAssertEqual(CharacterMotor.stepSeconds, 1 / 120)
        XCTAssertEqual(Gait.allCases.map(CharacterMotor.speed(of:)), [1.40, 3.30, 5.20])
        XCTAssertLessThan(Gait.walk, .jog)
        XCTAssertLessThan(Gait.jog, .sprint)
        XCTAssertEqual(CharacterMotor.acceleration, 11)
        XCTAssertEqual(CharacterMotor.sprintAcceleration, 6)
        XCTAssertEqual(CharacterMotor.braking, 14)
        XCTAssertEqual(CharacterMotor.standingTurnRate, 720 * degrees, accuracy: 1e-5)
        XCTAssertEqual(CharacterMotor.jogTurnRate, 540 * degrees, accuracy: 1e-5)
        XCTAssertEqual(CharacterMotor.sprintTurnRate, 300 * degrees, accuracy: 1e-5)
        XCTAssertEqual(CharacterMotor.reversalAngle, 135 * degrees, accuracy: 1e-6)
        XCTAssertEqual(CharacterMotor.reversalSpeed, 0.6)
        XCTAssertEqual(CharacterMotor.jogDeflection, 0.60)
        XCTAssertEqual(CharacterMotor.walkDeflection, 0.52)
        XCTAssertEqual(CharacterMotor.freeGrade, 0.10)
    }

    func testKeysJogUnlessAskedToWalkOrSprintAndTheLimitCapsThemAll() throws {
        var jogging = try motor()
        try run(&jogging, .init(move: ahead), steps: 240)
        XCTAssertEqual(jogging.speed, 3.30)
        XCTAssertEqual(jogging.gait, .jog)
        XCTAssertEqual(jogging.facing, 0)
        XCTAssertEqual(jogging.position.x, 0)
        XCTAssertLessThan(jogging.position.z, -5)

        var walking = try motor()
        try run(&walking, .init(move: ahead, walk: true), steps: 240)
        XCTAssertEqual(walking.speed, 1.40)
        XCTAssertEqual(walking.gait, .walk)

        var sprinting = try motor()
        try run(&sprinting, .init(move: ahead, sprint: true, walk: true), steps: 240)
        XCTAssertEqual(sprinting.speed, 5.20)
        XCTAssertEqual(sprinting.gait, .sprint)

        // Until faster clips exist the caller keeps the traveller to a walk.
        var limited = try motor(limit: .walk)
        XCTAssertEqual(limited.gaitLimit, .walk)
        for command in [CharacterMotor.Command(move: ahead), .init(move: ahead, sprint: true),
                        .init(move: ahead * 0.9, moveIsAnalog: true)] {
            let step = try run(&limited, command, steps: 240)
            XCTAssertEqual(limited.speed, 1.40)
            XCTAssertEqual(limited.gait, .walk)
            XCTAssertEqual(step.speed, 1.40, accuracy: 1e-4)
        }
        limited.gaitLimit = .jog
        try run(&limited, .init(move: ahead, sprint: true), steps: 240)
        XCTAssertEqual(limited.speed, 3.30)
        XCTAssertEqual(limited.gait, .jog)
    }

    func testItGathersSpeedAtElevenThenSixAndBrakesAtFourteen() throws {
        var body = try motor()
        var previous: Float = 0
        var stepsToJog = 0
        while body.speed < 3.30, stepsToJog < 40 {
            try body.step(.init(move: ahead, sprint: true), on: field)
            if body.speed < 3.30 { XCTAssertEqual(body.speed - previous, 11 * dt, accuracy: 1e-5) }
            previous = body.speed
            stepsToJog += 1
        }
        XCTAssertTrue((36...37).contains(stepsToJog), "\(stepsToJog) steps to 3.3 m/s at 11 m/s²")

        var stepsToSprint = 0
        while body.speed < 5.20, stepsToSprint < 42 {
            try body.step(.init(move: ahead, sprint: true), on: field)
            if body.speed < 5.20 { XCTAssertEqual(body.speed - previous, 6 * dt, accuracy: 1e-5) }
            previous = body.speed
            stepsToSprint += 1
        }
        XCTAssertTrue((37...39).contains(stepsToSprint), "\(stepsToSprint) steps from 3.3 to 5.2 m/s at 6 m/s²")

        // Letting go of sprint slows to a jog, letting go of everything brakes to a stop.
        try body.step(.init(move: ahead), on: field)
        XCTAssertEqual(body.speed, 5.20 - 14 * dt, accuracy: 1e-5)
        try run(&body, .init(move: ahead), steps: 30)
        XCTAssertEqual(body.speed, 3.30)

        previous = body.speed
        var stepsToRest = 0
        while body.speed > 0, stepsToRest < 32 {
            let step = try body.step(.init(), on: field)
            XCTAssertEqual(step.turnRate, 0)
            if body.speed > 0 { XCTAssertEqual(previous - body.speed, 14 * dt, accuracy: 1e-5) }
            previous = body.speed
            stepsToRest += 1
        }
        XCTAssertEqual(stepsToRest, 29, "3.3 m/s at 14 m/s² is 28.3 steps")
        let rest = body
        let still = try body.step(.init(), on: field)
        XCTAssertEqual(still, CharacterMotor.Step(distance: 0, speed: 0, turnRate: 0))
        XCTAssertEqual(body, rest)
    }

    func testTheStickBreaksIntoAJogAtSixTenthsAndWalksAgainBelowFiftyTwoHundredths() throws {
        var body = try motor()
        func push(_ deflection: Float) throws -> Gait {
            try body.step(.init(move: ahead * deflection, moveIsAnalog: true), on: field)
            return body.gait
        }
        XCTAssertEqual(try push(0.05), .walk)
        XCTAssertEqual(try push(0.55), .walk)
        XCTAssertEqual(try push(0.599), .walk)
        XCTAssertEqual(try push(0.60), .jog)
        XCTAssertEqual(try push(0.55), .jog, "between the thresholds the gait in use is kept")
        XCTAssertEqual(try push(0.52), .jog)
        XCTAssertEqual(try push(0.519), .walk)
        XCTAssertEqual(try push(0.55), .walk)
        XCTAssertEqual(try push(0.599), .walk)
        XCTAssertEqual(try push(1), .jog)
        XCTAssertEqual(try push(3), .jog, "anything beyond a full push is a full push")

        // Sprinting does not forget where the stick is.
        try body.step(.init(move: ahead * 0.55, moveIsAnalog: true, sprint: true), on: field)
        XCTAssertEqual(body.gait, .sprint)
        XCTAssertEqual(try push(0.55), .jog)
        try body.step(.init(move: ahead * 0.4, moveIsAnalog: true, sprint: true), on: field)
        XCTAssertEqual(try push(0.55), .walk)

        // A stick that came to rest starts from a walk again.
        XCTAssertEqual(try push(0.9), .jog)
        try body.step(.init(moveIsAnalog: true), on: field)
        XCTAssertEqual(try push(0.55), .walk)

        // The deflection picks the gait, not the speed within it.
        try run(&body, .init(move: ahead * 0.2, moveIsAnalog: true), steps: 240)
        XCTAssertEqual(body.speed, 1.40)
        try run(&body, .init(move: ahead * 0.7, moveIsAnalog: true), steps: 240)
        XCTAssertEqual(body.speed, 3.30)
        // The walk request belongs to keys; a stick says the same with its deflection.
        try run(&body, .init(move: ahead * 0.7, moveIsAnalog: true, walk: true), steps: 240)
        XCTAssertEqual(body.speed, 3.30)
    }

    func testTheBodyTurnsNoFasterThanItsPaceAllows() throws {
        XCTAssertEqual(CharacterMotor.turnRate(at: 0), CharacterMotor.standingTurnRate)
        XCTAssertEqual(CharacterMotor.turnRate(at: -3), CharacterMotor.standingTurnRate)
        XCTAssertEqual(CharacterMotor.turnRate(at: 1.65), 630 * degrees, accuracy: 1e-5)
        XCTAssertEqual(CharacterMotor.turnRate(at: 3.30), 540 * degrees, accuracy: 1e-6)
        XCTAssertEqual(CharacterMotor.turnRate(at: 4.25), 420 * degrees, accuracy: 1e-5)
        XCTAssertEqual(CharacterMotor.turnRate(at: 5.20), 300 * degrees, accuracy: 1e-6)
        XCTAssertEqual(CharacterMotor.turnRate(at: 9), CharacterMotor.sprintTurnRate)

        // From a standstill: six degrees in the first step.
        var standing = try motor()
        let first = try standing.step(.init(move: right), on: field)
        XCTAssertEqual(standing.facing, 6 * degrees, accuracy: 1e-6)
        XCTAssertEqual(first.turnRate, 720 * degrees, accuracy: 1e-4)

        // At a jog: four and a half degrees a step, and the turn ends exactly on the new heading.
        var jogging = try motor()
        try run(&jogging, .init(move: ahead), steps: 120)
        for step in 1...20 {
            let turned = try jogging.step(.init(move: right), on: field)
            XCTAssertEqual(jogging.facing, Float(step) * 4.5 * degrees, accuracy: 2e-5, "step \(step)")
            XCTAssertEqual(turned.turnRate, 540 * degrees, accuracy: 1e-3)
            XCTAssertEqual(jogging.speed, 3.30)
        }
        let settled = try jogging.step(.init(move: right), on: field)
        XCTAssertEqual(settled.turnRate, 0, accuracy: 1e-3)
        XCTAssertEqual(jogging.facing, 90 * degrees, accuracy: 1e-5)

        // At a sprint: two and a half degrees a step, to the left as readily as to the right.
        var sprinting = try motor()
        try run(&sprinting, .init(move: ahead, sprint: true), steps: 120)
        for step in 1...10 {
            let turned = try sprinting.step(.init(move: -right, sprint: true), on: field)
            XCTAssertEqual(sprinting.facing, -Float(step) * 2.5 * degrees, accuracy: 2e-5, "step \(step)")
            XCTAssertEqual(turned.turnRate, -300 * degrees, accuracy: 1e-3)
        }

        // Whatever is asked, a step never turns further than the rate at the pace it started with.
        var random = SeededRNG(seed: 77)
        var body = try motor()
        for _ in 0..<4000 {
            let angle = Float(random.nextDouble()) * 2 * .pi
            let before = body
            let command = CharacterMotor.Command(move: heading(angle), sprint: random.nextDouble() < 0.3,
                                                 walk: random.nextDouble() < 0.3)
            for _ in 0..<Int(random.nextUInt64(upperBound: 12)) + 1 { try body.step(command, on: field) }
            XCTAssertTrue((-Float.pi...Float.pi).contains(body.facing))
            XCTAssertTrue(body.speed >= 0 && body.speed <= 5.20)
            var probe = before
            let step = try probe.step(command, on: field)
            XCTAssertLessThanOrEqual(abs(step.turnRate), CharacterMotor.turnRate(at: before.speed) + 1e-3)
            XCTAssertEqual(turn(from: before.facing, to: probe.facing), step.turnRate * dt, accuracy: 1e-5)
        }
    }

    func testAReversalAtAJogBrakesToSixTenthsBeforeItTurns() throws {
        var body = try motor()
        try run(&body, .init(move: ahead), steps: 120)
        XCTAssertEqual(body.speed, 3.30)
        let turningPoint = body.position.z

        var previous = body.speed
        var braking = 0
        while body.speed > 0.6, braking < 30 {
            let step = try body.step(.init(move: behind), on: field)
            XCTAssertEqual(body.facing.bitPattern, Float(0).bitPattern, "the body keeps its heading while it brakes")
            XCTAssertEqual(step.turnRate, 0)
            if body.speed > 0.6 { XCTAssertEqual(previous - body.speed, 14 * dt, accuracy: 1e-5) }
            previous = body.speed
            braking += 1
        }
        XCTAssertEqual(braking, 24, "3.3 to 0.6 m/s at 14 m/s² is 23.1 steps")
        XCTAssertEqual(body.speed, 0.6)
        XCTAssertLessThan(body.position.z, turningPoint - 0.3, "it carries on forwards while braking")

        // Then it turns round on the spot, and only gathers speed again once it is most of the way.
        var slowest = body.speed
        var pivoting = 0
        while abs(turn(from: body.facing, to: .pi)) > CharacterMotor.reversalAngle, pivoting < 12 {
            let step = try body.step(.init(move: behind), on: field)
            XCTAssertNotEqual(step.turnRate, 0)
            XCTAssertEqual(body.speed, 0.6)
            pivoting += 1
        }
        XCTAssertEqual(pivoting, 8, "45 degrees at the 687 degrees per second of 0.6 m/s")
        for _ in 0..<240 {
            try body.step(.init(move: behind), on: field)
            slowest = min(slowest, body.speed)
        }
        XCTAssertEqual(slowest, 0.6, "the reversal never drops below its turning pace")
        XCTAssertEqual(abs(body.facing), .pi, accuracy: 1e-4)
        XCTAssertEqual(body.speed, 3.30)
        XCTAssertGreaterThan(body.position.z, turningPoint)
    }

    func testOnlySharpTurnsAboveWalkingPaceAreReversals() throws {
        // At a walk the body simply turns round.
        var walking = try motor()
        try run(&walking, .init(move: ahead, walk: true), steps: 120)
        let step = try walking.step(.init(move: behind, walk: true), on: field)
        XCTAssertNotEqual(step.turnRate, 0)
        XCTAssertEqual(walking.speed, 1.40)

        // At a jog, 134 degrees is a turn and 136 degrees is a reversal, to either side.
        for side: Float in [1, -1] {
            var turning = try motor()
            try run(&turning, .init(move: ahead), steps: 120)
            let turned = try turning.step(.init(move: heading(side * 134 * degrees)), on: field)
            XCTAssertEqual(turned.turnRate, side * 540 * degrees, accuracy: 1e-3)
            XCTAssertEqual(turning.speed, 3.30)

            var reversing = try motor()
            try run(&reversing, .init(move: ahead), steps: 120)
            let braked = try reversing.step(.init(move: heading(side * 136 * degrees)), on: field)
            XCTAssertEqual(braked.turnRate, 0)
            XCTAssertEqual(reversing.facing, 0)
            XCTAssertEqual(reversing.speed, 3.30 - 14 * dt, accuracy: 1e-5)

            // Changing one's mind half way ends the reversal: the body turns and speeds up again.
            let resumed = try reversing.step(.init(move: heading(side * 90 * degrees)), on: field)
            XCTAssertNotEqual(resumed.turnRate, 0)
            XCTAssertGreaterThan(reversing.speed, 3.30 - 14 * dt)
        }

        // Letting go during a reversal is an ordinary stop.
        var released = try motor()
        try run(&released, .init(move: ahead, sprint: true), steps: 120)
        try run(&released, .init(move: behind, sprint: true), steps: 5)
        try run(&released, .init(), steps: 60)
        XCTAssertEqual(released.speed, 0)
        XCTAssertEqual(released.facing, 0)
    }

    func testADiagonalIsNoFasterThanAStraightLine() throws {
        var straight = try motor(), diagonal = try motor(facing: 45 * degrees), overlong = try motor(facing: 45 * degrees)
        let unit = simd_normalize(SIMD2<Float>(1, -1))
        var last = (try straight.step(.init(move: ahead), on: field), try diagonal.step(.init(move: unit), on: field),
                    try overlong.step(.init(move: SIMD2(1, -1)), on: field))
        for _ in 0..<239 {
            last = (try straight.step(.init(move: ahead), on: field), try diagonal.step(.init(move: unit), on: field),
                    try overlong.step(.init(move: SIMD2(1, -1)), on: field))
        }
        XCTAssertEqual(straight.speed, 3.30)
        XCTAssertEqual(diagonal.speed, 3.30)
        XCTAssertEqual(overlong.speed, 3.30)
        XCTAssertEqual(last.0.distance, 3.30 * dt, accuracy: 1e-5)
        XCTAssertEqual(last.1.distance, 3.30 * dt, accuracy: 1e-5)
        XCTAssertEqual(last.2.distance, 3.30 * dt, accuracy: 1e-5)
        XCTAssertEqual(diagonal.facing, 45 * degrees, accuracy: 1e-5)
        XCTAssertEqual(overlong, diagonal)
        XCTAssertEqual(diagonal.position.x, -diagonal.position.z, accuracy: 1e-3)
    }

    func testLeavingTheSurfaceIsAFaultAndNeverASilentStop() throws {
        // An edge the surface holds the body at is not a fault: the body stays on it.
        let yard = TestField(reach: 2)
        var body = try motor()
        let atEdge = try run(&body, .init(move: ahead), steps: 600, on: yard)
        XCTAssertEqual(body.position.z, -2)
        XCTAssertEqual(atEdge.distance, 0)
        XCTAssertEqual(atEdge.speed, 0)
        XCTAssertEqual(body.speed, 3.30, "the pace is what the body holds, the step says what the ground allowed")

        // A body that is not on the surface cannot be stepped, and says so every time.
        var lost = try motor(at: SIMD3(9, 0, 0))
        let before = lost
        for command in [CharacterMotor.Command(), .init(move: ahead), .init(move: behind, sprint: true)] {
            XCTAssertThrowsError(try lost.step(command, on: yard)) { XCTAssertEqual($0 as? MotorFault, .outsideSurface) }
            XCTAssertEqual(lost, before)
        }

        // A surface that lets a move end off its ground: the step that would leave is refused whole.
        let ledge = TestField(reach: 0.5, leaks: true)
        var walker = try motor()
        var steps = 0
        var fault: MotorFault?
        while fault == nil, steps < 200 {
            let held = walker
            do {
                try walker.step(.init(move: ahead), on: ledge)
                steps += 1
            } catch {
                fault = error
                XCTAssertEqual(walker, held, "a refused step changes nothing")
            }
        }
        XCTAssertEqual(fault, .outsideSurface)
        XCTAssertGreaterThan(steps, 20)
        XCTAssertLessThanOrEqual(abs(walker.position.z), 0.5)
        XCTAssertThrowsError(try walker.step(.init(move: ahead), on: ledge))

        // Ground that answers with something that is not a height does not carry her either.
        for claimed: Float in [.nan, .infinity, -.infinity] {
            var floating = try motor()
            let start = floating
            XCTAssertThrowsError(try floating.step(.init(move: ahead), on: TestField(claimedHeight: claimed)), "\(claimed)") {
                XCTAssertEqual($0 as? MotorFault, .outsideSurface)
            }
            XCTAssertEqual(floating, start)
        }

        // The same on the road the traveller really walks.
        let route = try CangyunWalkRoute.load(.pingxi)
        var offRoad = try motor(at: SIMD3(100, 0, 0))
        XCTAssertThrowsError(try offRoad.step(.init(move: ahead), on: route)) {
            XCTAssertEqual($0 as? MotorFault, .outsideSurface)
        }
    }

    func testValuesThatAreNotNumbersAreRefusedAndLeaveTheBodyAsItWas() throws {
        for placement in [SurfacePlacement(position: SIMD3(.nan, 0, 0), facing: 0),
                          SurfacePlacement(position: SIMD3(0, .infinity, 0), facing: 0),
                          SurfacePlacement(position: SIMD3(0, 0, -.infinity), facing: 0),
                          SurfacePlacement(position: .zero, facing: .nan)] {
            XCTAssertThrowsError(try CharacterMotor(placement: placement)) {
                XCTAssertEqual($0 as? MotorFault, .nonFiniteInput)
            }
        }
        XCTAssertEqual(abs(try motor(facing: 3 * .pi).facing), .pi, accuracy: 1e-6)

        var body = try motor()
        try run(&body, .init(move: heading(0.4), sprint: true), steps: 50)
        let before = body
        for move in [SIMD2<Float>(.nan, 0), SIMD2(0, -.infinity), SIMD2(.infinity, .nan)] {
            XCTAssertThrowsError(try body.step(.init(move: move), on: field)) {
                XCTAssertEqual($0 as? MotorFault, .nonFiniteInput)
            }
            XCTAssertEqual(body, before)
            XCTAssertEqual(body.position.x.bitPattern, before.position.x.bitPattern)
            XCTAssertEqual(body.position.z.bitPattern, before.position.z.bitPattern)
            XCTAssertEqual(body.facing.bitPattern, before.facing.bitPattern)
            XCTAssertEqual(body.speed.bitPattern, before.speed.bitPattern)
        }
    }

    func testClimbsUpToTenPercentCostNothingAndSteeperOnesShortenTheStep() throws {
        func walk(grade: Float, towards direction: SIMD2<Float>) throws -> (step: CharacterMotor.Step, body: CharacterMotor) {
            var body = try motor()
            let slope = TestField(grade: grade)
            let step = try run(&body, .init(move: direction, walk: true), steps: 240, on: slope)
            XCTAssertEqual(body.position.y, -body.position.z * grade, accuracy: 1e-4, "the soles stay on the ground")
            XCTAssertEqual(body.speed, 1.40)
            return (step, body)
        }
        let flat = try walk(grade: 0, towards: ahead).step
        XCTAssertEqual(flat.distance, 1.40 * dt, accuracy: 1e-6)
        XCTAssertEqual(flat.speed, 1.40, accuracy: 1e-4)

        for gentle: Float in [0.05, 0.09] {
            XCTAssertEqual(try walk(grade: gentle, towards: ahead).step.distance, flat.distance, accuracy: 1e-6, "\(gentle)")
        }
        // 30% is 20 points beyond the free grade: the step is divided by 1 + 2.5 × 0.2.
        let steep = try walk(grade: 0.30, towards: ahead)
        XCTAssertEqual(steep.step.distance, flat.distance / 1.5, accuracy: 1e-5)
        XCTAssertEqual(steep.step.speed, 1.40 / 1.5, accuracy: 1e-3)
        XCTAssertGreaterThan(steep.body.position.y, 0.5)
        let steeper = try walk(grade: 0.42, towards: ahead).step
        XCTAssertEqual(steeper.distance, flat.distance / 1.8, accuracy: 1e-5)

        // Going down costs nothing, and neither does crossing the slope.
        XCTAssertEqual(try walk(grade: 0.30, towards: behind).step.distance, flat.distance, accuracy: 1e-6)
        XCTAssertEqual(try walk(grade: -0.30, towards: ahead).step.distance, flat.distance, accuracy: 1e-6)
        XCTAssertEqual(try walk(grade: 0.30, towards: right).step.distance, flat.distance, accuracy: 1e-6)
    }

    func testHaltStopsTheBodyWhereItStands() throws {
        var body = try motor()
        try run(&body, .init(move: heading(1), moveIsAnalog: true, sprint: true), steps: 90)
        let placement = body.placement
        body.halt()
        XCTAssertEqual(body.speed, 0)
        XCTAssertEqual(body.placement, placement)
        XCTAssertEqual(try body.step(.init(), on: field), CharacterMotor.Step(distance: 0, speed: 0, turnRate: 0))
        // The stick starts from a walk again and nothing is left of a reversal.
        try body.step(.init(move: heading(1) * 0.55, moveIsAnalog: true), on: field)
        XCTAssertEqual(body.gait, .walk)
    }

    func testTheSameCommandsAlwaysProduceTheSameWalkOnTheRealRoad() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let spawn = try route.placement(for: CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0))
        var first = try CharacterMotor(placement: spawn), second = try CharacterMotor(placement: spawn)
        var random = SeededRNG(seed: 0xB0D1)
        var command = CharacterMotor.Command()
        var travelled: Float = 0
        for step in 0..<6000 {
            if step % 40 == 0 {
                // Mostly along the road, with a wander to either side and the odd turn back or pause.
                let angle = Float(random.nextDouble() - 0.5) * (random.nextDouble() < 0.15 ? 2 * .pi : 1.6)
                let analog = random.nextDouble() < 0.5
                command = .init(move: random.nextDouble() < 0.1 ? .zero : heading(angle) * (analog ? Float(random.nextDouble()) : 1),
                                moveIsAnalog: analog, sprint: random.nextDouble() < 0.3, walk: random.nextDouble() < 0.3)
            }
            let a = try first.step(command, on: route), b = try second.step(command, on: route)
            XCTAssertEqual(a, b)
            XCTAssertEqual(first, second)
            let point = CangyunWalkPoint(x: first.position.x, distance: -first.position.z)
            XCTAssertTrue(route.contains(point), "step \(step) at \(point)")
            XCTAssertEqual(first.position.y, try XCTUnwrap(route.height(at: point)), accuracy: 0.001)
            XCTAssertLessThanOrEqual(a.distance, 5.20 * dt + 1e-5)
            travelled += a.distance
        }
        XCTAssertGreaterThan(travelled, 60)
        XCTAssertGreaterThan(-first.position.z, route.spawn.distance + 5)
    }
}
