import GameKernel
import simd
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class ChapterTraversalTests: XCTestCase {
    private let walking = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
    private let reading = PlayModeMachine(scene: .world, activity: .roaming, overlay: .translucent, host: .active).directive

    private func checkLens(_ frame: PlayFrame, in route: CangyunWalkRoute) throws {
        let eye = frame.camera.eye
        let lateral = SIMD2(eye.x, eye.z)
        let y = try XCTUnwrap(route.lensGroundHeight(at: lateral), "\(route.id) \(eye)")
        guard eye.y - y >= SurfaceClearance.groundMargin - 0.00001 else {
            XCTFail("Camera below ground clearance in \(route.id) at \(eye), ground \(y)")
            return
        }
        if let ceiling = route.lensCeiling(at: lateral) {
            XCTAssertLessThan(eye.y, ceiling, "\(route.id) \(eye)")
        }
        if route.id.isObserver { XCTAssertTrue(frame.camera.atEyeLevel, route.id.rawValue) }
        _ = try frame.camera.viewMatrix()
    }

    private func roundTrip(_ stage: WorldStage, save: SaveState) throws {
        var state = save
        state.walkCheckpoint = stage.checkpoint
        let bytes = try JSONEncoder().encode(state)
        let decoded = try JSONDecoder().decode(SaveState.self, from: bytes)
        XCTAssertEqual(decoded.schemaVersion, 7)
        XCTAssertEqual(decoded.interactions, state.interactions)
        XCTAssertEqual(decoded.walkCheckpoint, stage.checkpoint)
        var restored = try WorldStage(route: stage.route, checkpoint: decoded.walkCheckpoint,
                                      clips: LegacyLocomotion.walkOnly(), settings: .init())
        XCTAssertLessThan(simd_distance(restored.simulation.motor.position, stage.simulation.motor.position), 0.0001)
        XCTAssertEqual(restored.location, stage.location)
        for step in 0..<16 {
            var turn = InputFrame(context: .world)
            turn.lookRadians = SIMD2(.pi / 8, step % 4 < 2 ? 0.34 : -0.34)
            turn.zoom = step < 8 ? 1 : -1
            let frame = try restored.advance(turn, frameSeconds: 1.0/30, directive: walking)
            try checkLens(frame, in: stage.route)
            XCTAssertEqual(restored.checkpoint.point, stage.checkpoint.point)
        }
    }

    func testWatchingTheStormNeverSubstitutesAnAirborneActorForTheSavedVisitor() throws {
        let route = try CangyunWalkRoute.load(.gale)
        let start = CangyunWalkPoint(x: 0, distance: -5)
        var stage = try WorldStage(route: route, checkpoint: .init(route: .gale, point: start, facing: 0),
                                   clips: LegacyLocomotion.walkOnly(), settings: .init())
        let visitor = stage.shown.traveller
        let opening = try XCTUnwrap(stage.character)
        XCTAssertTrue(route.id.isObserver)
        XCTAssertTrue(route.id.needsHeroine)
        XCTAssertNotEqual(visitor.position, opening.figure.position)
        var airborne = false
        var strike = false
        var advance = InputFrame(context: .world)
        advance.move = [0, 1]
        for index in 0..<288 {
            let frame = try stage.advance(advance, frameSeconds: 1.0/30, directive: walking)
            let performer = try XCTUnwrap(stage.character)
            XCTAssertTrue(frame.camera.atEyeLevel)
            XCTAssertEqual(performer.traveller.travelWeight, 0)
            XCTAssertGreaterThanOrEqual(performer.figure.position.y, performer.ground - 0.0001)
            if performer.figure.position.y - performer.ground > 2.2 {
                airborne = true
                XCTAssertGreaterThan(simd_distance(frame.traveller.position, visitor.position), 3)
            }
            if let stroke = performer.motion {
                strike = true
                XCTAssertEqual(stroke.form, .breakingWaves)
                XCTAssertEqual(stroke.origin, performer.figure.position)
                if index % 12 == 0 {
                    try roundTrip(stage, save: SaveState())
                }
            }
        }
        XCTAssertTrue(airborne)
        XCTAssertTrue(strike)
        XCTAssertNil(stage.character?.motion)
        var settings = stage.settings
        settings.reduceMotion = true
        stage.settings = settings
        let still = stage.character?.figure
        _ = try stage.advance(advance, frameSeconds: 1.0/30, directive: walking)
        XCTAssertEqual(stage.character?.figure, still)
        XCTAssertNil(stage.character?.motion)
    }

    func testFarewellGlanceLeavesTheCameraAndCheckpointToThePlayer() throws {
        let route = try CangyunWalkRoute.load(.farewell)
        let checkpoint = CangyunWalkCheckpoint(route: route.id, point: .init(x: -0.6, distance: -25.1), facing: 0)
        func place(_ reduced: Bool) throws -> WorldStage {
            try WorldStage(route: route, checkpoint: checkpoint, clips: LegacyLocomotion.walkOnly(),
                           settings: .init(autoRecentre: false, reduceMotion: reduced))
        }
        var visiting = try place(false)
        var control = try place(true)
        var manual = visiting
        manual.glance = [0.31, 0.17]
        let rest = InputFrame(context: .world)
        for _ in 0..<48 {
            let look = try visiting.advance(rest, frameSeconds: 1.0/60, directive: walking)
            let still = try control.advance(rest, frameSeconds: 1.0/60, directive: walking)
            _ = try manual.advance(rest, frameSeconds: 1.0/60, directive: walking)
            XCTAssertEqual(look.traveller.position, still.traveller.position)
            XCTAssertEqual(look.camera.eye, still.camera.eye)
            XCTAssertEqual(visiting.glance, .zero)
            XCTAssertEqual(still.gaze, .ahead)
        }
        XCTAssertLessThan(visiting.shown.gaze.total.x, -0.65)
        XCTAssertLessThan(visiting.shown.gaze.total.y, -0.05)
        XCTAssertGreaterThan(manual.shown.gaze.total.x, 0.27)
        XCTAssertEqual(visiting.checkpoint, checkpoint)
        var advance = rest
        advance.move = [0, 1]
        for _ in 0..<146 {
            _ = try visiting.advance(advance, frameSeconds: 1.0/30, directive: walking)
        }
        XCTAssertGreaterThan(-visiting.shown.traveller.position.z, -20)
        XCTAssertLessThan(simd_length(visiting.shown.gaze.total), 0.014)
    }

    func testEarlyBoutsHoldUntilTheNorthernStandAndDoNotRestartOnBacktracking() throws {
        var show = ChapterPerformance(route: .coliseum)
        let cue = try XCTUnwrap(ChapterPerformance.cue(for: .coliseum))
        let pause = try XCTUnwrap(cue.intermission)
        XCTAssertNil(show.age)
        for _ in 0..<3_600 { show.advance(distance: 5.4, seconds: 1.0/30) }
        XCTAssertEqual(show.age, pause.seconds)
        XCTAssertEqual(show.phase(reduceMotion: true)?.originAndAge.w, pause.firstStill)
        show.advance(distance: pause.resumeAt, seconds: 0.25)
        show.advance(distance: 5, seconds: 0.25)
        XCTAssertEqual(show.age, pause.seconds + 0.5)
        XCTAssertEqual(show.phase(reduceMotion: true)?.originAndAge.w, cue.duration)
        show.advance(distance: 20, seconds: 12)
        XCTAssertEqual(show.age, cue.duration)
        show.advance(distance: -20, seconds: 0.1)
        XCTAssertNil(show.age)
        show.advance(distance: 17, seconds: 0.1)
        XCTAssertEqual(show.age, pause.seconds)
    }

    func testSlopingWallCannotIncreaseMotorSpeed() throws {
        let route = try CangyunWalkRoute.load(.zhongzhou)
        let start = CangyunWalkPoint(x: 0.9815, distance: 4.337479)
        let placement = try route.placement(for: .init(route: route.id, point: start, facing: 0))
        var motor = try CharacterMotor(placement: placement, gaitLimit: .walk)
        for _ in 0..<270 {
            let step = try motor.step(.init(move: [0, -1]), on: route)
            XCTAssertLessThanOrEqual(step.speed, motor.speed + 0.0003)
        }
        XCTAssertLessThan(motor.position.x, -1)
        XCTAssertGreaterThan(-motor.position.z, 6)
    }

    /// No positional teleports between the first and last step. Walk with the
    /// same motor, camera, checkpoint, prompt and clips as the game host.
    func testChapterWalksReachEveryPromptAndContinueInSourceOrder() throws {
        let stops = CangyunJourney.stops
        var save = SaveState()
        var allNotes = Set<ContentID>()
        var districts = 0
        var forward = InputFrame(context: .world)
        forward.move = [0, 1]
        forward.down = [.moveForward]
        for (index, stop) in stops.enumerated() {
            let route = try CangyunWalkRoute.load(stop.walkingRoute)
            var stage = try WorldStage(route: route, checkpoint: nil, clips: LegacyLocomotion.walkOnly(),
                                       settings: .init())
            let notes = Set(stage.guide.notes.map(\.id))
            XCTAssertTrue(allNotes.isDisjoint(with: notes))
            allNotes.formUnion(notes)
            if route.id != .pingxi { XCTAssertGreaterThanOrEqual(notes.count, 3, stop.id) }
            var encountered = Set<ContentID>()
            var previousLocation = ""
            var reported = Set<String>()
            var previous = stage.simulation.motor.position
            var riding = 0
            let limit = Int((route.extent.upperBound - route.spawn.distance) * 38) + 180
            for _ in 0..<limit {
                let frame = try stage.advance(forward, frameSeconds: 1.0/30, directive: walking)
                try checkLens(frame, in: route)
                let position = stage.simulation.motor.position
                guard simd_distance(previous, position) < 0.064 else {
                    return XCTFail("Jump in \(stop.id) from \(previous) to \(position)")
                }
                previous = position
                if previousLocation != stage.location {
                    try roundTrip(stage, save: save)
                    reported.insert(stage.location)
                    previousLocation = stage.location
                    districts += 1
                }
                if case .note(let note) = stage.guide.prompt, encountered.insert(note.id).inserted {
                    XCTAssertFalse(note.isRead(in: save.interactions))
                    note.remember(in: &save.interactions)
                    let once = save.interactions
                    note.remember(in: &save.interactions)
                    XCTAssertEqual(once, save.interactions)
                    XCTAssertTrue(note.isRead(in: save.interactions))
                    XCTAssertTrue(save.interactions.usedInteractions.isEmpty)
                    let point = stage.checkpoint
                    let elapsed = stage.performance.age
                    _ = try stage.advance(InputFrame(context: reading.inputContext),
                                          frameSeconds: 1.0/20, directive: reading)
                    XCTAssertEqual(point, stage.checkpoint)
                    XCTAssertEqual(stage.performance.age, elapsed)
                    XCTAssertEqual(stage.guide.prompt, .note(note))
                }
                if let flight = route.flight, flight.support(at: -frame.traveller.position.z) == 1 {
                    riding += 1
                    XCTAssertTrue(frame.footsteps.isEmpty)
                    XCTAssertEqual(frame.traveller.travelWeight, 0)
                    let deck = try XCTUnwrap(route.swordPosition(for: frame.traveller.position))
                    XCTAssertLessThan(simd_distance(deck, frame.traveller.position), 0.004)
                }
                if -position.z >= route.extent.upperBound - 0.02 { break }
            }
            let missing = Set(route.districts).subtracting(reported)
            XCTAssertTrue(missing.isEmpty, "Unreachable districts in \(stop.id): \(missing)")
            XCTAssertEqual(riding > 0, route.flight != nil)
            XCTAssertEqual(-previous.z, route.extent.upperBound, accuracy: 0.021, stop.id)
            XCTAssertEqual(encountered, notes, "Missed \(notes.subtracting(encountered)) in \(stop.id)")
            if index + 1 < stops.count {
                XCTAssertEqual(stage.guide.prompt, .onward(stops[index + 1]), stop.id)
            } else {
                XCTAssertNil(stage.guide.successor)
                XCTAssertFalse(stage.guide.prompt == .onward(stops[0]))
            }
            try roundTrip(stage, save: save)
            print("Journey \(stop.id) · \(encountered.count)/\(notes.count) · \(stage.location)")
        }
        XCTAssertEqual(save.interactions.seenScenes, allNotes)
        XCTAssertGreaterThanOrEqual(districts, 80)
        print("Traversed \(stops.count) routes, \(districts) districts and \(allNotes.count) discoveries")
    }
}
