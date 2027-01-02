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

    func testTheForestLandingCanBeRetracedWithoutLosingEitherRider() throws {
        let route = try CangyunWalkRoute.load(.pingxiFlight)
        let flight = try XCTUnwrap(route.flight)
        XCTAssertTrue(flight.startsAirborne)
        XCTAssertEqual(flight.support(at: route.extent.lowerBound), 1)
        let lens = SIMD2<Float>(-2.68, 34)
        XCTAssertFalse(route.isWalkable(lens))
        XCTAssertNotNil(route.lensGroundHeight(at: lens))
        XCTAssertNil(route.lensGroundHeight(at: SIMD2(-2.68, -11)))
        let temple = try CangyunWalkRoute.load(.jiange)
        XCTAssertNil(temple.sharedFlight(for: .zero))
        XCTAssertFalse(try XCTUnwrap(temple.flight).startsAirborne)
        let sun = simd_normalize(SIMD3<Float>(1, 2, 1))
        for side: Float in [-1, 0, 1] {
            var previous: SIMD3<Float>?
            for sample in Array(-220...360) + Array((-220...360).reversed()) {
                let d = flight.landing + Float(sample) * 0.01
                let point = CangyunWalkPoint(x: 0.31 + side * 0.777, distance: d)
                let feet = try route.restore(.init(route: .pingxiFlight, point: point, facing: .pi))
                let pair = try XCTUnwrap(route.sharedFlight(for: feet))
                let figure = WorldFrame.Figure(position: feet, facing: .pi, ground: feet.y)
                let actor = try XCTUnwrap(JourneyActor(route: route, rider: figure, time: 0, sun: sun))
                XCTAssertTrue(actor.drives(.escort) && actor.drives(.flyingSword))
                XCTAssertFalse(actor.drives(.speaker))
                XCTAssertEqual(actor.opacity(for: .escort, track: nil), 1)
                XCTAssertEqual(actor.opacity(for: .flyingSword, track: nil), pair.bladeOpacity)
                XCTAssertEqual(actor.contact, SIMD4(pair.leader, 0.51))
                if let previous { XCTAssertLessThan(simd_distance(previous, pair.leader), 0.014) }
                previous = pair.leader
                XCTAssertEqual(feet.z - pair.leader.z, 1.08, accuracy: 0.00001)
                if d <= flight.landing {
                    XCTAssertEqual(feet.y, pair.leader.y)
                    XCTAssertEqual(feet.x, pair.leader.x)
                    XCTAssertEqual(pair.bladeOpacity, 1)
                } else {
                    let ground = try XCTUnwrap(route.height(at: .init(x: pair.leader.x, distance: -pair.leader.z)))
                    XCTAssertEqual(pair.leader.y, ground)
                    if d >= flight.landing + 1.3 { XCTAssertEqual(pair.bladeOpacity, 0) }
                }
            }
        }
    }

    func testWatchingTheCouncilKeepsQingranOnHerMarkAndWaitsForTheVisitor() throws {
        let route = try CangyunWalkRoute.load(.council)
        func stage(_ distance: Float, reduced: Bool = false) throws -> WorldStage {
            let settings = PlaySettings(autoRecentre: false, reduceMotion: reduced)
            let point = CangyunWalkPoint(x: 0.25, distance: distance)
            return try WorldStage(route: route, checkpoint: .init(route: route.id, point: point, facing: 0),
                                  clips: LegacyLocomotion.walkOnly(), settings: settings)
        }
        var first = try stage(4.57)
        let visitor = first.checkpoint
        let stand = try XCTUnwrap(first.character)
        XCTAssertEqual(stand.figure.position, ChapterCharacter.councilMark)
        XCTAssertEqual(first.drape.eyelids, 0)
        XCTAssertTrue(route.id.isObserver && route.id.hasIndependentHeroine)
        XCTAssertNotEqual(stand.figure.position, first.shown.traveller.position)
        let idle = InputFrame(context: .world)
        for _ in 0..<301 {
            _ = try first.advance(idle, frameSeconds: 1.0/30, directive: walking)
        }
        XCTAssertEqual(first.checkpoint, visitor)
        XCTAssertEqual(first.performance.age, 8.25)
        XCTAssertEqual(first.drape.eyelids, 1)
        XCTAssertNotEqual(first.character?.gaze, stand.gaze)
        XCTAssertEqual(first.character?.figure.position, stand.figure.position)

        var resumed = try stage(16.4)
        let place = resumed.checkpoint
        _ = try resumed.advance(idle, frameSeconds: 1.0/30, directive: walking)
        XCTAssertEqual(resumed.performance.age, 8.25)
        var lifted: Float = 0, peak: Float = 0
        var previous: Float = 1
        for _ in 0..<360 {
            _ = try resumed.advance(idle, frameSeconds: 1.0/30, directive: walking)
            let eyes = try XCTUnwrap(resumed.drape.eyelids)
            XCTAssertTrue((0...1).contains(eyes))
            XCTAssertLessThan(abs(eyes - previous), 0.54)
            previous = eyes
            lifted = max(lifted, resumed.drape.reach)
            let light = try XCTUnwrap(resumed.performance.phase(reduceMotion: false)?.impactLight)
            XCTAssertEqual(light.w, resumed.drape.awakening * 2.7, accuracy: 0.0001)
            XCTAssertEqual(resumed.performance.phase(reduceMotion: true)?.impactLight, .zero)
            peak = max(peak, light.w)
            XCTAssertEqual(resumed.character?.figure.position, stand.figure.position)
        }
        XCTAssertEqual(place, resumed.checkpoint)
        XCTAssertEqual(resumed.performance.age, 18.75)
        XCTAssertEqual(resumed.drape.eyelids, 0)
        XCTAssertGreaterThan(lifted, 0.6)
        XCTAssertGreaterThan(peak, 2.69)
        XCTAssertEqual(resumed.drape.awakening, 0)
        XCTAssertEqual(resumed.drape.reach, 0)
        var quiet = try stage(16.4, reduced: true)
        _ = try quiet.advance(idle, frameSeconds: 1.0/30, directive: walking)
        XCTAssertTrue(quiet.drape.still)
        XCTAssertEqual(quiet.drape.awakening, 0)
        XCTAssertEqual(quiet.drape.eyelids, 0)
        XCTAssertEqual(quiet.character?.gaze, resumed.character?.gaze)
    }

    func testMirrorTracksTheRingWithoutChangingTheVisitorsSavedWorld() throws {
        let route = try CangyunWalkRoute.load(.gateMirror)
        let start = CangyunWalkPoint(x: 0.061, distance: 12.947)
        var stage = try WorldStage(route: route, checkpoint: .init(route: .gateMirror, point: start, facing: 0),
                                   clips: LegacyLocomotion.walkOnly(), settings: .init())
        let opening = try XCTUnwrap(stage.character)
        XCTAssertTrue(route.id.isObserver)
        XCTAssertTrue(route.id.needsHeroine)
        XCTAssertFalse(route.id.hasIndependentHeroine)
        let checkpoint = stage.checkpoint
        let visitor = stage.shown.traveller
        XCTAssertNotEqual(visitor.position, opening.figure.position)
        var look = InputFrame(context: .world, device: .keyboardMouse)
        look.lookRadians.x = .pi / 2
        _ = try stage.advance(look, frameSeconds: 1.0 / 30, directive: walking)
        XCTAssertEqual(stage.character?.gaze, opening.gaze)
        for _ in 0..<74 {
            _ = try stage.advance(InputFrame(context: .world), frameSeconds: 1.0 / 30, directive: walking)
        }
        let inside = try XCTUnwrap(stage.character)
        let other = try XCTUnwrap(stage.performance.viewedRoom)
        XCTAssertEqual(stage.performance.age, other.age)
        XCTAssertNotEqual(stage.performance.phase(reduceMotion: false), other.phase(reduceMotion: false))
        XCTAssertNil(other.viewedRoom)
        XCTAssertEqual(inside.figure.position, opening.figure.position)
        XCTAssertGreaterThan(inside.figure.facing - opening.figure.facing, 0.4)
        XCTAssertGreaterThan(inside.gaze.total.x, 0.1)
        XCTAssertTrue(stage.shown.camera.atEyeLevel)
        XCTAssertEqual(stage.shown.traveller.position, visitor.position)
        XCTAssertEqual(stage.checkpoint.point, checkpoint.point)
        XCTAssertEqual(stage.checkpoint.route, .gateMirror)
        try roundTrip(stage, save: SaveState())
        var settings = stage.settings
        settings.reduceMotion = true
        stage.settings = settings
        let still = try XCTUnwrap(stage.character)
        for _ in 0..<40 { _ = try stage.advance(look, frameSeconds: 1.0 / 30, directive: walking) }
        XCTAssertEqual(stage.character?.figure, still.figure)
        XCTAssertEqual(stage.character?.gaze, still.gaze)
        XCTAssertLessThan(still.gaze.total.y, -0.1)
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

    func testAvenueTrafficKeepsItsPhaseOverMultipleCyclesWithoutMovingTheVisitor() throws {
        var cue = ChapterPerformance(route: .centuryAvenue)
        cue.advance(distance: -43, seconds: 1.0/60)
        let still = cue.phase(reduceMotion: true)
        cue.advance(distance: -43, seconds: 9.985)
        XCTAssertEqual(try XCTUnwrap(cue.age), 9.985, accuracy: 0.0001)
        cue.advance(distance: -43, seconds: 0.03)
        XCTAssertEqual(try XCTUnwrap(cue.age), 0.015, accuracy: 0.0001)
        cue.advance(distance: 12, seconds: 30.75)
        XCTAssertEqual(try XCTUnwrap(cue.age), 0.765, accuracy: 0.0001)
        XCTAssertEqual(cue.phase(reduceMotion: true), still)
        var story = ChapterPerformance(route: .nightCamp)
        story.advance(distance: 13.2, seconds: 0.1)
        story.advance(distance: 13.2, seconds: 34.07)
        XCTAssertEqual(story.age, 15.5)
    }

    func testTheTwoActsAtZhenwuJoinAtOneFrameAndSurviveABacktrack() throws {
        let plan = try XCTUnwrap(ChapterPerformance.cue(for: .zhenwuArray))
        let sections = try plan.intervals(fps: 24, sampleCount: 865)
        XCTAssertEqual(sections.map(\.frames), [0...432, 432...864])
        var visit = ChapterPerformance(route: .zhenwuArray)
        visit.advance(distance: -30, seconds: 1.0/24)
        XCTAssertNil(visit.age)
        for _ in 0..<840 { visit.advance(distance: 5.913, seconds: 1.0/24) }
        XCTAssertEqual(visit.age, 18)
        XCTAssertEqual(visit.phase(reduceMotion: true)?.originAndAge.w, 8.71)
        visit.advance(distance: 6.117, seconds: 1.0/24)
        XCTAssertEqual(try XCTUnwrap(visit.age), 18 + 1.0/24, accuracy: 0.0001)
        visit.advance(distance: 5.71, seconds: 1.0/24)
        XCTAssertEqual(try XCTUnwrap(visit.age), 18 + 2.0/24, accuracy: 0.0001)
        var restored = ChapterPerformance(route: .zhenwuArray)
        restored.advance(distance: 15.3, seconds: 1.0/24)
        XCTAssertEqual(restored.age, 18)
        XCTAssertEqual(restored.phase(reduceMotion: true)?.originAndAge.w, 36)
        for _ in 0..<457 { restored.advance(distance: 15.3, seconds: 1.0/24) }
        XCTAssertEqual(restored.age, 36)
    }

    func testTheRetreatHoldsForTheVisitorBeforeTheLotusOpens() throws {
        var cue = ChapterPerformance(route: .lotusSea)
        cue.advance(distance: -32, seconds: 0.016)
        XCTAssertNil(cue.age)
        cue.advance(distance: -24, seconds: 0.016)
        for _ in 0..<360 { cue.advance(distance: -22, seconds: 0.05) }
        XCTAssertEqual(cue.age, 2.375)
        XCTAssertEqual(cue.phase(reduceMotion: true)?.originAndAge.w, 2.25)
        cue.advance(distance: -4.71, seconds: 0.05)
        let opening = try XCTUnwrap(cue.age)
        XCTAssertGreaterThan(opening, 2.375)
        cue.advance(distance: -7, seconds: 0.05)
        XCTAssertGreaterThan(try XCTUnwrap(cue.age), opening)
        var restored = ChapterPerformance(route: .lotusSea)
        restored.advance(distance: 0, seconds: 0.05)
        XCTAssertEqual(restored.age, 2.375)
        XCTAssertEqual(restored.phase(reduceMotion: true)?.originAndAge.w, 10.5)
    }

    func testTheMistGateWaitsForThePlayerAndKeepsItsPlaceWhenTheyTurnBack() throws {
        var cue = ChapterPerformance(route: .lingxi)
        cue.advance(distance: -31, seconds: 0.02)
        for _ in 0..<600 { cue.advance(distance: -23, seconds: 0.05) }
        XCTAssertEqual(cue.age, 6)
        let still = try XCTUnwrap(cue.phase(reduceMotion: true))
        XCTAssertEqual(still.originAndAge.w, 4.16)
        cue.advance(distance: -14.84, seconds: 0.05)
        let resumed = try XCTUnwrap(cue.age)
        XCTAssertGreaterThan(resumed, 6)
        cue.advance(distance: -21, seconds: 0.05)
        XCTAssertGreaterThan(try XCTUnwrap(cue.age), resumed)
        var restored = ChapterPerformance(route: .lingxi)
        restored.advance(distance: -13.44, seconds: 0.05)
        XCTAssertEqual(restored.age, 6)
        XCTAssertEqual(restored.phase(reduceMotion: true)?.originAndAge.w, 12.5)
    }

    func testLastBoutWaitsForTheAisleAndFollowsTheDistanceWalkedOnTheSand() throws {
        let route = try CangyunWalkRoute.load(.arenaFinal)
        let start = CangyunWalkPoint(x: 0, distance: -5.63)
        let clips = try LegacyLocomotion.walkOnly()
        var stage = try WorldStage(route: route, checkpoint: .init(route: route.id, point: start, facing: 0),
                                   clips: clips, settings: .init())
        let idle = InputFrame(context: .world)
        let cue = try XCTUnwrap(ChapterPerformance.cue(for: .arenaFinal))
        let pause = try XCTUnwrap(cue.intermissions.first)
        let mark = try XCTUnwrap(stage.character).figure
        let visitor = stage.shown.traveller
        XCTAssertTrue(route.id.isObserver && route.id.hasIndependentHeroine)
        XCTAssertLessThan(mark.position.x, -19)
        for _ in 0..<171 { _ = try stage.advance(idle, frameSeconds: 1.0/30, directive: walking) }
        XCTAssertEqual(stage.performance.age, pause.seconds)
        XCTAssertEqual(stage.character?.figure, mark)
        XCTAssertEqual(stage.shown.traveller, visitor)
        var walk = idle
        walk.move = [0, 1]
        for _ in 0..<97 where -stage.shown.traveller.position.z < pause.resumeAt {
            _ = try stage.advance(walk, frameSeconds: 1.0/30, directive: walking)
        }
        XCTAssertGreaterThanOrEqual(-stage.shown.traveller.position.z, pause.resumeAt)
        let stop = stage.checkpoint
        let prior = stage.performance.age
        _ = try stage.advance(idle, frameSeconds: 1.0/60, directive: reading)
        XCTAssertEqual(stage.performance.age, prior)
        var previous = try XCTUnwrap(stage.character).traveller
        var planted = false
        var advancing = false
        var hit = false
        for _ in 0..<574 {
            _ = try stage.advance(idle, frameSeconds: 1.0/30, directive: walking)
            let hero = try XCTUnwrap(stage.character)
            let traveller = hero.traveller
            let step = traveller.position.x - previous.position.x
            XCTAssertGreaterThanOrEqual(step, 0)
            XCTAssertLessThan(step, 0.067)
            XCTAssertEqual(traveller.position.y, hero.ground)
            XCTAssertEqual(traveller.position.z, ChapterCharacter.finalMark.z)
            if traveller.travelWeight > 0.99 {
                advancing = true
                XCTAssertTrue(LocomotionClipSet.playbackRates.contains(traveller.cycle.rate))
                let turn = traveller.gaitPhase - previous.gaitPhase
                XCTAssertEqual((turn < 0 ? turn + 1 : turn) * traveller.cycle.stride, step, accuracy: 0.00002)
            }
            if stage.drape.strike > 0.98 {
                XCTAssertEqual(hero.figure.position, ChapterCharacter.finalMark)
                XCTAssertEqual(traveller.travelWeight, 0)
                hit = true
            }
            if hit && stage.drape.strike == 0 { planted = true }
            previous = traveller
        }
        XCTAssertTrue(advancing && hit && planted)
        XCTAssertEqual(stage.performance.age, cue.duration)
        XCTAssertEqual(stage.checkpoint.route, stop.route)
        XCTAssertLessThan(abs(stage.checkpoint.point.distance - stop.point.distance), 1)
        XCTAssertGreaterThan(simd_distance(stage.shown.traveller.position, previous.position), 12)
        try roundTrip(stage, save: SaveState())
    }

    func testEarlyBoutsHoldUntilTheNorthernStandAndDoNotRestartOnBacktracking() throws {
        var show = ChapterPerformance(route: .coliseum)
        let cue = try XCTUnwrap(ChapterPerformance.cue(for: .coliseum))
        let pause = try XCTUnwrap(cue.intermissions.first)
        XCTAssertNil(show.age)
        for _ in 0..<3_600 { show.advance(distance: 5.4, seconds: 1.0/30) }
        XCTAssertEqual(show.age, pause.seconds)
        XCTAssertEqual(show.phase(reduceMotion: true)?.originAndAge.w, pause.still)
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

    func testACloserLockedNoteCannotHideAnAvailableReplay() throws {
        let route = try CangyunWalkRoute.load(.fourPatients)
        let entry = CangyunWalkCheckpoint(route: route.id, point: .init(x: 1.071, distance: 26.117), facing: 0.713)
        var stage = try WorldStage(route: route, checkpoint: entry,
                                   clips: LegacyLocomotion.walkOnly(), settings: .init())
        XCTAssertNil(stage.guide.prompt)
        for i in 0...96 {
            _ = try stage.advance(InputFrame(context: .world), frameSeconds: 1.0 / 24, directive: walking)
            if i < 33 { XCTAssertNil(stage.guide.prompt) }
        }
        guard case .note(let note) = stage.guide.prompt else { return XCTFail("First bed is unreachable") }
        XCTAssertEqual(note.id.rawValue, "four_patients.first")
        // An earlier note stays readable until the focused note is revealed.
        var guide = try JourneyGuide(route: route)
        try guide.observe(stage.shown)
        guard case .note(let other) = guide.prompt else { return XCTFail("No competing bed in view") }
        XCTAssertEqual(other.id.rawValue, "four_patients.last")
        try guide.observe(stage.shown, allows: stage.performance.allows)
        XCTAssertEqual(guide.prompt, .note(note))
        try guide.observe(stage.shown)
        XCTAssertEqual(guide.prompt, .note(other))
        try guide.observe(stage.shown, allows: { _ in false })
        XCTAssertNil(guide.prompt)
        XCTAssertEqual(stage.checkpoint, entry)
    }

    func testReadingCannotFreezeTheHatMidairOrDescribeABladeBeforeItLeavesTheSheath() throws {
        let route = try CangyunWalkRoute.load(.qingyunDuel)
        let guide = try JourneyGuide(route: route)
        let sword = try XCTUnwrap(guide.notes.first { $0.id.rawValue == "qingyun_duel.blade" })
        let hat = try XCTUnwrap(guide.notes.first { $0.id.rawValue == "qingyun_duel.hat" })
        var event = ChapterPerformance(route: route.id)
        event.advance(distance: 8.376, seconds: 1.0 / 30)
        XCTAssertFalse(event.allows(sword) || event.allows(hat))
        event.advance(distance: 8.376, seconds: 2.125)
        XCTAssertTrue(event.allows(sword))
        XCTAssertFalse(event.allows(hat))
        event.advance(distance: 8.376, seconds: 1.125)
        XCTAssertTrue(event.allows(hat))
        event.advance(distance: -20, seconds: 1.0 / 30)
        XCTAssertFalse(event.allows(sword) || event.allows(hat))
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

    /// Moving at the route's normal pace must leave time to read the action
    /// label and press it. Measure the longest run, never a sum of flashes.
    func testLeadingHoofInspectionOpensOnTheFirstInputAfterImpact() throws {
        let route = try CangyunWalkRoute.load(.rainStag)
        let entry = CangyunWalkCheckpoint(route: .rainStag, point: .init(x: 0.14, distance: -35.031), facing: 1.571)
        for hz in [24, 30, 60, 120] {
            var stage = try WorldStage(route: route, checkpoint: entry, clips: LegacyLocomotion.walkOnly(),
                                       settings: .init())
            let idle = InputFrame(context: .world)
            _ = try stage.advance(idle, frameSeconds: 1 / Double(hz), directive: walking)
            XCTAssertEqual(stage.performance.age, 15)
            for _ in 0..<(hz * 23 / 2) {
                _ = try stage.advance(idle, frameSeconds: 1 / Double(hz), directive: walking)
                if case .note(let note) = stage.guide.prompt {
                    XCTAssertNotEqual(note.id.rawValue, "rain_stag.hoof")
                }
            }
            // Input sees the previously presented pose, including the landing.
            XCTAssertEqual(stage.performance.age, 26.5)
            _ = try stage.advance(idle, frameSeconds: 1 / Double(hz), directive: walking)
            guard case .note(let note) = stage.guide.prompt else { return XCTFail("Missing leading hoof") }
            XCTAssertEqual(note.id.rawValue, "rain_stag.hoof")
        }
    }

    func testRevealsStayReachableBeforeTheNextLandmarkTakesFocus() throws {
        let encounters: [(CangyunWalkRoute.ID, [(String, Float)])] = [
            (.returnedGift, [("breath", 2.63), ("consider", 6.771), ("porcelain", 11.531), ("farewell", 16.17)]),
            (.auction, [("cost", 2.371), ("decision", 11.271), ("bidder", 14.23)]),
            (.reversedRite, [("seal", 3.31), ("offer", 11.37), ("bow", 16.311)]),
            (.fourPatients, [("first", 1.375), ("last", 9.125), ("returning", 11.042), ("explain", 18.971)]),
            (.needleLight, [
                ("fold", 1.17), ("draw", 4.37), ("loop", 7.73), ("pause", 9.93),
                ("resume", 13.77), ("log", 16.83)
            ]),
            (.blackTide, [
                ("tide", 0.87), ("home", 2.731), ("kin", 4.71), ("king", 8.41),
                ("alone", 11.87), ("why", 14.71), ("silent", 17.71)
            ]),
            (.roofWatch, [
                ("earlier", 0.717), ("eye", 3.171), ("drink", 6.933), ("sect", 9.831),
                ("advance", 12.317), ("sweep", 15.47), ("returning", 17.971)
            ]),
            (.blackSaber, [
                ("scar", 0.713), ("look", 2.573), ("root", 4.43), ("edge", 6.213),
                ("rise", 9.113), ("invite", 12.213), ("response", 16.37)
            ]),
            (.scarredGate, [
                ("return", 0.713), ("pile", 2.91), ("scorch", 5.113), ("scar", 7.731),
                ("doubt", 9.917), ("sword", 12.731), ("gate", 15.171)
            ]),
            (.qingfengVisit, [
                ("welcome", 0.717), ("praise", 3.17), ("guests", 6.17), ("leave", 9.137),
                ("medicine", 12.917), ("gifts", 15.917)
            ]),
            (.unfamiliarJade, [
                ("look", 0.713), ("slips", 3.171), ("question", 5.713), ("closer", 7.931),
                ("breath", 9.417), ("hand", 11.713), ("second", 14.817)
            ]),
            (.nightDispatch, [
                ("ponder", 0.717), ("street", 2.913), ("pass", 4.917), ("wind", 6.737),
                ("signal", 8.117), ("listen", 11.217), ("sky", 14.71)
            ]),
            (.streetSupper, [
                ("talk", 0.61), ("priority", 2.317), ("handful", 4.317), ("tower", 7.173),
                ("strip", 9.313), ("take", 11.137), ("answer", 15.317)
            ]),
            (.quietMirror, [
                ("hear", 0.613), ("relief", 3.417), ("bank", 6.073), ("lift", 8.43),
                ("mirror", 10.317), ("wait", 14.71)
            ]),
            (.goldenFlame, [
                ("learn", 0.713), ("request", 4.31), ("urgent", 7.117), ("flame", 13.113),
                ("gold", 15.273), ("sight", 17.31), ("marvel", 18.617), ("years", 20.317)
            ]),
            (.blackSmoke, [
                ("steam", 0.617), ("stare", 2.131), ("smoke", 5.317), ("catch", 7.31),
                ("bend", 10.117), ("jest", 12.317), ("dregs", 14.71)
            ]),
            (.chorus, [
                ("sound", 0.53), ("turn", 1.731), ("press", 3.317), ("master", 5.917),
                ("tower", 8.73), ("who", 11.317), ("figure", 14.131)
            ]),
            (.elderWarning, [
                ("elder", 0.617), ("look", 2.917), ("ancestor", 5.31), ("tail", 7.31),
                ("soft", 9.713), ("scare", 13.137)
            ]),
            (.closedWeek, [
                ("week", 0.713), ("narrow", 3.131), ("barrier", 6.417), ("close", 9.71),
                ("grip", 11.173), ("decision", 13.117)
            ]),
            (.stitchedTurtle, [
                ("ask", 1.13), ("green", 3.713), ("lower", 5.731), ("reply", 6.913),
                ("shell", 9.71), ("agree", 12.137), ("red", 14.713), ("glance", 16.817)
            ]),
            (.unraisedHand, [
                ("wait", 0.537), ("pace", 2.37), ("tray", 4.717), ("door", 6.17),
                ("again", 8.37), ("tide", 10.17)
            ]),
            (.rainStag, [
                ("high", 0.771), ("land", 3.75), ("four", 4.625), ("hair", 6.917),
                ("shells", 9.831), ("junior", 15.113), ("choose", 17.13), ("turn", 18.73),
                ("master", 20.731), ("ready", 23.171), ("bow", 25.73), ("hoof", 26.5),
                ("stop", 28.217)
            ]),
            (.swordPraise, [
                ("pair", 1.73), ("sway", 4.813), ("explain", 7.117), ("wait", 10.313),
                ("ask", 13.731), ("still", 17.917)
            ]),
            (.greyOmen, [
                ("pause", 1.313), ("face", 4.13), ("omen", 5.717), ("eyes", 8.031),
                ("travellers", 11.937), ("come", 13.73), ("wang", 18.13), ("bow", 19.917),
                ("ask", 23.317), ("shake", 25.973), ("no", 28.137), ("hand", 30.173),
                ("rail", 31.63), ("expel", 33.73)
            ]),
            (.springWitness, [
                ("lean", 2.17), ("look", 7.1), ("quiet", 10.07), ("reply", 13.53)
            ]),
            (.twoSkies, [
                ("awe", 1.97), ("above", 3.37), ("stars", 7.17), ("cross", 11.47)
            ]),
            (.moonRescue, [
                ("lids", 2.713), ("moon", 4.37), ("silver", 7.13), ("palm", 11.97), ("laugh", 14.17)
            ]),
            (.heldAnswer, [
                ("ask", 1.17), ("lift", 4.83), ("reply", 7.73), ("news", 10.93), ("wait", 12.31),
                ("sigh", 15.87)
            ]),
            (.baitPlan, [
                ("boast", 1.31), ("pride", 3.73), ("bait", 6.37), ("rescue", 9.43), ("remember", 14.17),
                ("answer", 16.73)
            ]),
            (.bareScroll, [
                ("tablet", 1.17), ("surface", 4.13), ("first", 6.47), ("second", 10.317), ("light", 15.37)
            ]),
            (.soulLamp, [
                ("trial", 1.13), ("blade", 3.37), ("signal", 6.173), ("footsteps", 10.33), ("pair", 13.13),
                ("third", 16.73)
            ]),
            (.invertedPool, [
                ("floor", 1.117), ("waves", 3.137), ("fish", 5.713), ("back", 8.13), ("box", 10.31),
                ("voice", 12.413), ("again", 16.37)
            ]),
            (.partingBank, [
                ("vanish", 1.317), ("quiet", 4.913), ("earlier", 6.717), ("follow", 9.731), ("watch", 14.31)
            ]),
            (.riverPass, [
                ("sword", 1.317), ("draw", 2.731), ("level", 5.171), ("hair", 7.13), ("pass", 10.71),
                ("river", 14.13), ("horizon", 17.11)
            ]),
            (.returningFlame, [
                ("fist", 1.77), ("borrow", 5.37), ("answer", 7.137), ("fall", 9.25), ("crest", 11.131),
                ("wall", 12.471), ("sand", 14.17), ("report", 16.137)
            ]),
            (.mutedJade, [
                ("aside", 0.41), ("step", 3.37), ("seal", 8.73), ("slip", 10.37), ("ask", 11.13),
                ("sole", 12.371), ("call", 15.37), ("return", 17.31)
            ]),
            (.zhenwuArray, [
                ("order", 0.671), ("rank", 1.31), ("leave", 6.31), ("blade", 8.73), ("error", 10.21),
                ("recognise", 12.31), ("spent", 15.713), ("elders", 18.417), ("lotus", 20.73), ("seed", 23.37),
                ("first", 25.71), ("others", 27.31), ("roots", 29.31), ("fade", 33.713)
            ])
        ]
        var forward = InputFrame(context: .world)
        forward.move = [0, 1]
        forward.down = [.moveForward]
        for (id, actions) in encounters {
            let route = try CangyunWalkRoute.load(id)
            let names = actions.map { id.rawValue + "." + $0.0 }
            let reveal = Dictionary(uniqueKeysWithValues: zip(names, actions.map(\.1)))
            for fps in [24, 60] {
                var stage = try WorldStage(route: route, checkpoint: nil, clips: LegacyLocomotion.walkOnly(),
                                           settings: .init())
                // A long-range timed inspection can claim focus before a
                // nearby approach or return note ever appears. Check the
                // uninterrupted dwell of those ordinary prompts as well.
                let measured: [String] = switch id {
                case .elderWarning, .rainStag, .greyOmen: stage.guide.notes.map { $0.id.rawValue }
                default: names
                }
                var seen = [String]()
                var longest = [String: Int]()
                var previous: String?
                var frames = 0
                let until: Float = switch id {
                case .elderWarning: route.extent.upperBound - 0.021
                case .fourPatients: 49
                case .returnedGift, .auction, .reversedRite: 18
                default: 35
                }
                let limit = Int(ceil(until - route.spawn.distance)) + 90
                for _ in 0..<(fps * limit) {
                    let elapsed = stage.performance.age
                    let frame = try stage.advance(forward, frameSeconds: 1 / Double(fps), directive: walking)
                    if -frame.traveller.position.z > until { break }
                    guard case .note(let note) = stage.guide.prompt else {
                        previous = nil
                        continue
                    }
                    let key = note.id.rawValue
                    frames = previous == key ? frames + 1 : 1
                    previous = key
                    if longest[key] == nil, let earliest = reveal[key] {
                        seen.append(key)
                        XCTAssertGreaterThanOrEqual(try XCTUnwrap(elapsed), earliest, key)
                    }
                    longest[key] = max(longest[key] ?? 0, frames)
                }
                XCTAssertEqual(seen, names, "\(id) at \(fps) Hz")
                for name in measured {
                    XCTAssertGreaterThanOrEqual(longest[name] ?? 0, fps * 5 / 4, "\(name) at \(fps) Hz")
                }
            }
        }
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
