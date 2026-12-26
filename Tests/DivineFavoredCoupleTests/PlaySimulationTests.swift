import GameKernel
import simd
import XCTest

final class PlaySimulationTests: XCTestCase {
    private typealias Road = PlaySimulation<CangyunWalkRoute>
    private typealias Field = PlaySimulation<TestField>
    private let step = FixedStepClock.stepSeconds
    private let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
    private let talking = PlayModeMachine(scene: .world, activity: .conversation, overlay: .none, host: .active).directive
    private let paused = PlayModeMachine(scene: .world, activity: .roaming, overlay: .translucent, host: .active).directive
    private let unattended = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .inactive).directive
    private let watching = PlayModeMachine(scene: .world, activity: .cinematic, overlay: .none, host: .active).directive
    private let indoors = PlayModeMachine(scene: .room, activity: .roaming, overlay: .none, host: .active).directive
    private let sparring = PlayModeMachine(scene: .arena, activity: .roaming, overlay: .none, host: .active).directive
    /// Nothing is in the camera's way.
    private let open: (CameraProbe) -> Float = { $0.reach }
    private let forwards = SIMD2<Float>(0, 1)

    private func input(
        _ context: InputContext = .world, move: SIMD2<Float> = .zero, analog: Bool = false, down: ActionSet = [],
        pressed: ActionSet = [], look: SIMD2<Float> = .zero, zoom: Float = 0, device: InputDeviceClass = .keyboardMouse
    ) -> InputFrame {
        var frame = InputFrame(context: context, device: device)
        frame.move = move
        frame.moveIsAnalog = analog
        frame.down = down
        frame.pressed = pressed
        frame.lookRadians = look
        frame.zoom = zoom
        return frame
    }

    private func road(clips: LocomotionClipSet = .authored, settings: PlaySettings = PlaySettings()) throws -> Road {
        let route = try CangyunWalkRoute.load(.pingxi)
        let spawn = try route.placement(for: CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0))
        return try Road(surface: route, placement: spawn, clips: clips, settings: settings)
    }

    private func field(_ surface: TestField = TestField(), settings: PlaySettings = PlaySettings()) throws -> Field {
        try Field(surface: surface, placement: SurfacePlacement(position: .zero, facing: 0), clips: .authored, settings: settings)
    }

    /// Runs `frames` frames of one step each with the same input and returns the last one.
    @discardableResult
    private func run<Surface: WalkableSurface>(
        _ play: inout PlaySimulation<Surface>, _ frame: InputFrame, frames: Int, directive: PlayDirective? = nil
    ) throws -> PlayFrame {
        var last = try play.advance(frame, frameSeconds: step, directive: directive ?? roaming, clearance: open)
        for _ in 1..<frames { last = try play.advance(frame, frameSeconds: step, directive: directive ?? roaming, clearance: open) }
        return last
    }

    // MARK: - The road

    func testTheTravellerWalksTheRoadOnItsGroundAndPastTheTownGate() throws {
        // With only the walking clip she walks, whatever is held.
        var play = try road(clips: try LocomotionClipSet([.walk]))
        let route = play.surface
        XCTAssertEqual(play.motor.gaitLimit, .walk)
        XCTAssertEqual(play.motor.position, try route.restore(CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0)))
        var footsteps = 0
        var atFormerEnd: Int?
        for frame in 0..<4800 {
            let shown = try play.advance(input(move: forwards, down: [.moveForward, .sprint]), frameSeconds: step,
                                         directive: roaming, clearance: open)
            XCTAssertEqual(shown.steps, 1)
            let point = CangyunWalkPoint(x: play.motor.position.x, distance: -play.motor.position.z)
            XCTAssertTrue(route.contains(point), "frame \(frame) at \(point)")
            XCTAssertEqual(play.motor.position.y, try XCTUnwrap(route.height(at: point)), accuracy: 0.001)
            XCTAssertLessThanOrEqual(play.motor.speed, 1.40)
            footsteps += shown.footsteps.count
            if atFormerEnd == nil, point.distance >= 36 - CangyunWalkRoute.bodyRadius {
                atFormerEnd = footsteps
            }
        }
        XCTAssertEqual(play.clock.stepCount, 4800)
        XCTAssertEqual(play.motor.gait, .walk)
        XCTAssertGreaterThan(-play.motor.position.z, route.townEntrance)
        // The first forty metres still take the same number of strides.
        XCTAssertTrue((55...70).contains(try XCTUnwrap(atFormerEnd)))
        XCTAssertEqual(-play.motor.position.z, 51.5, accuracy: 0.2)
        // Forty seconds now cover nearly 56 metres at 1.34 m a cycle.
        XCTAssertTrue((82...85).contains(footsteps), "\(footsteps) footsteps")
    }

    func testTheSameFramesAlwaysProduceTheSamePlayBitForBit() throws {
        var first = try road(), second = try road()
        var random = SeededRNG(seed: 0x5EED_0002), glances = SeededRNG(seed: 0x5EED_0003)
        var move = forwards, analog = false, sprint = false
        var steps = 0, footsteps = 0, travelled: Float = 0
        var turnedAway = false
        var last = first.motor.position
        for frame in 0..<6000 {
            if frame % 45 == 0 {
                // Mostly onwards, with a wander to either side, the odd turn back and the odd pause.
                let angle = Float(random.nextDouble() - 0.5) * (random.nextDouble() < 0.2 ? 2 * .pi : 1.4)
                analog = random.nextDouble() < 0.5
                let push: Float = analog ? Float(random.nextDouble()) : 1
                move = random.nextDouble() < 0.1 ? .zero : SIMD2(sin(angle), cos(angle)) * push
                sprint = random.nextDouble() < 0.3
                // She is directed to look somewhere, at times further round than a neck goes.
                let glance = SIMD2(Float(glances.nextDouble() - 0.5) * 3, Float(glances.nextDouble() - 0.5))
                first.glance = glance
                second.glance = glance
            }
            var pressed: ActionSet = []
            if random.nextDouble() < 0.01 { pressed.insert(.cameraRecentre) }
            if random.nextDouble() < 0.004 { pressed.insert(.walkToggle) }
            let look = SIMD2(Float(random.nextDouble() - 0.5) * 0.01, Float(random.nextDouble() - 0.5) * 0.004)
            // Every so often a conversation, a slow frame or a stall.
            let conversing = frame % 1500 > 1350
            let roll = random.nextDouble()
            let seconds = roll < 0.4 ? 1.0 / 120 : roll < 0.7 ? 1.0 / 60 : roll < 0.9 ? 1.0 / 144 : roll < 0.99 ? 1.0 / 20 : 0.4
            let frameInput = conversing
                ? input(.dialogue, device: analog ? .gamepad : .keyboardMouse)
                : input(move: move, analog: analog, down: sprint ? [.sprint] : [], pressed: pressed, look: look,
                        zoom: frame % 400 == 0 ? 0.5 : 0, device: analog ? .gamepad : .keyboardMouse)
            let directive = conversing ? talking : roaming
            let a = try first.advance(frameInput, frameSeconds: seconds, directive: directive, clearance: open)
            let b = try second.advance(frameInput, frameSeconds: seconds, directive: directive, clearance: open)
            XCTAssertEqual(a, b, "frame \(frame)")
            XCTAssertLessThanOrEqual(a.steps, FixedStepClock.maximumStepsPerFrame)
            steps += a.steps
            footsteps += a.footsteps.count
            travelled += simd_distance(first.motor.position, last)
            last = first.motor.position

            let point = CangyunWalkPoint(x: last.x, distance: -last.z)
            XCTAssertTrue(first.surface.contains(point), "frame \(frame) at \(point)")
            XCTAssertEqual(last.y, try XCTUnwrap(first.surface.height(at: point)), accuracy: 0.001)
            XCTAssertTrue((0..<1).contains(a.traveller.gaitPhase))
            XCTAssertTrue((0...1).contains(a.traveller.travelWeight))
            XCTAssertLessThanOrEqual(abs(a.gaze.total.x), GazeSolver.yawLimit * 1.0001, "frame \(frame)")
            XCTAssertLessThanOrEqual(abs(a.gaze.total.y), GazeSolver.pitchLimit * 1.0001, "frame \(frame)")
            turnedAway = turnedAway || abs(a.gaze.total.x) > 0.5
        }
        XCTAssertTrue(turnedAway, "she was directed to look aside along the way")
        XCTAssertEqual(first.motor, second.motor)
        XCTAssertEqual(first.animator, second.animator)
        XCTAssertEqual(first.camera, second.camera)
        XCTAssertEqual(first.clock, second.clock)
        XCTAssertEqual(first.clock.stepCount, steps)
        XCTAssertGreaterThan(steps, 6000)
        XCTAssertGreaterThan(first.clock.droppedSeconds, 0, "some of those frames were too slow to catch up on")
        XCTAssertGreaterThan(travelled, 60)
        XCTAssertGreaterThan(footsteps, 30)
    }

    func testTheWalkDoesNotDependOnTheFrameRate() throws {
        var sixty = try road(), oneTwenty = try road(), single = try road()
        let held = input(move: SIMD2(0.6, 0.8), down: [.sprint])
        var heardAtSixty: [Footstep] = [], heardAtOneTwenty: [Footstep] = []
        for _ in 0..<300 {
            heardAtSixty += try sixty.advance(held, frameSeconds: 2 * step, directive: roaming, clearance: open).footsteps
        }
        for _ in 0..<600 { heardAtOneTwenty += try run(&oneTwenty, held, frames: 1).footsteps }
        XCTAssertEqual(sixty.clock.stepCount, 600)
        XCTAssertEqual(sixty.motor, oneTwenty.motor)
        XCTAssertEqual(sixty.animator, oneTwenty.animator)
        XCTAssertEqual(heardAtSixty, heardAtOneTwenty, "a frame of two steps reports the feet of both")
        XCTAssertGreaterThan(heardAtSixty.count, 8)

        // A display in between runs no step in some frames and two in others, and still ends up in the same place.
        var frames = 0
        while single.clock.stepCount < 600, frames < 1000 {
            _ = try single.advance(held, frameSeconds: 1.0 / 144, directive: roaming, clearance: open)
            frames += 1
        }
        XCTAssertEqual(single.motor, oneTwenty.motor)
        XCTAssertTrue((719...721).contains(frames), "\(frames) frames at 144 Hz for five seconds")
        XCTAssertEqual(single.clock.droppedSeconds, 0)
    }

    // MARK: - Input

    func testMovementIsReadAgainstTheCamera() throws {
        // The camera starts behind her at +z: forwards is -z, right is +x.
        var onwards = try field()
        try run(&onwards, input(move: forwards), frames: 120)
        XCTAssertLessThan(onwards.motor.position.z, -1.5)
        XCTAssertEqual(onwards.motor.position.x, 0, accuracy: 1e-5)
        XCTAssertEqual(onwards.motor.facing, 0, accuracy: 1e-6)

        var sideways = try field()
        try run(&sideways, input(move: SIMD2(1, 0)), frames: 120)
        XCTAssertGreaterThan(sideways.motor.position.x, 1.5)
        XCTAssertEqual(sideways.motor.facing, 90 * degrees, accuracy: 1e-5)

        // With the view turned a quarter to the right, forwards is the world's +x.
        var turned = try field()
        _ = try turned.advance(input(look: SIMD2(90 * degrees, 0), zoom: 2), frameSeconds: step, directive: roaming, clearance: open)
        XCTAssertEqual(turned.camera.azimuth, -90 * degrees, accuracy: 1e-6)
        XCTAssertEqual(turned.camera.arm, 3.4 * exp(-0.24), accuracy: 1e-5, "and two notches of zoom bring the camera closer")
        try run(&turned, input(move: forwards), frames: 120)
        XCTAssertGreaterThan(turned.motor.position.x, 1.5)
        XCTAssertEqual(turned.motor.facing, 90 * degrees, accuracy: 1e-5)
        try run(&turned, input(move: SIMD2(-1, 0)), frames: 120)
        XCTAssertEqual(turned.motor.facing, 0, accuracy: 1e-5, "left of that view is the world's -z")
    }

    func testWhereControlLiesElsewhereSheStandsAndHerCameraIsLeftAlone() throws {
        for (context, elsewhere) in [(InputContext.room, indoors), (.arena, sparring), (.cinematic, watching)] {
            XCTAssertEqual(elsewhere.inputContext, context)
            XCTAssertTrue(elsewhere.simulationRuns)
            var play = try field()
            try run(&play, input(move: forwards, down: [.sprint]), frames: 120)
            _ = try play.advance(input(look: SIMD2(0.4, 0.1), zoom: 1), frameSeconds: step, directive: roaming, clearance: open)
            let held = (play.camera.azimuth, play.camera.elevation, play.camera.arm)
            let stray = input(context, move: SIMD2(1, 0), down: [.sprint], pressed: [.cameraRecentre, .walkToggle, .sprint],
                              look: SIMD2(0.7, -0.3), zoom: -3)
            _ = try play.advance(stray, frameSeconds: step, directive: elsewhere, clearance: open)
            let stood = play.motor.position
            XCTAssertEqual(play.motor.speed, 0, "\(context)")
            let shown = try run(&play, stray, frames: 120, directive: elsewhere)
            XCTAssertEqual(play.motor.position, stood, "\(context)")
            XCTAssertEqual(shown.footsteps, [])
            XCTAssertEqual(play.camera.azimuth.bitPattern, held.0.bitPattern, "\(context)")
            XCTAssertEqual(play.camera.elevation.bitPattern, held.1.bitPattern, "\(context)")
            XCTAssertEqual(play.camera.arm.bitPattern, held.2.bitPattern, "\(context)")
            XCTAssertEqual(shown.camera.fieldOfView, 50, accuracy: 1e-2, "the follow camera keeps the picture")
            // Back in her own scene the keys still jog: the walk toggle pressed elsewhere was not hers.
            try run(&play, input(move: forwards), frames: 240)
            XCTAssertEqual(play.motor.speed, 3.30, "\(context)")
        }
    }

    func testInputReadInAnotherContextThanTheDirectivesIsAFault() throws {
        var play = try field()
        try run(&play, input(move: forwards), frames: 30)
        _ = try play.advance(input(look: SIMD2(0.5, 0)), frameSeconds: step, directive: roaming, clearance: open)
        let before = (play.motor, play.animator, play.camera, play.clock)
        let mismatches: [(InputFrame, PlayDirective, PlayFault)] = [
            (input(.menu, move: forwards, pressed: [.cameraRecentre], look: SIMD2(0.3, 0.1), zoom: 2), roaming,
             .mismatchedContext(input: .menu, directive: .world)),
            (input(.dialogue, pressed: [.cameraRecentre]), roaming, .mismatchedContext(input: .dialogue, directive: .world)),
            (input(move: forwards, pressed: [.cameraRecentre], look: SIMD2(0.3, 0.1)), talking,
             .mismatchedContext(input: .world, directive: .dialogue)),
            (input(.room, move: forwards), sparring, .mismatchedContext(input: .room, directive: .arena)),
        ]
        for (frame, directive, fault) in mismatches {
            XCTAssertThrowsError(try play.advance(frame, frameSeconds: step, directive: directive, clearance: open)) {
                XCTAssertEqual($0 as? PlayFault, fault)
            }
            XCTAssertEqual(play.motor, before.0)
            XCTAssertEqual(play.animator, before.1)
            XCTAssertEqual(play.camera, before.2)
            XCTAssertEqual(play.clock, before.3)
        }
        // Nothing of those frames was kept: the recentre they pressed never happens.
        try run(&play, input(), frames: 60)
        XCTAssertEqual(play.camera.azimuth.bitPattern, before.2.azimuth.bitPattern)
        XCTAssertEqual(play.clock.stepCount, before.3.stepCount + 60)

        // A held simulation reads no input at all, so there is nothing to disagree about.
        XCTAssertEqual(try play.advance(input(move: forwards), frameSeconds: step, directive: paused, clearance: open).steps, 0)
        XCTAssertEqual(try play.advance(input(.dialogue), frameSeconds: step, directive: unattended, clearance: open).steps, 0)
    }

    func testADiagonalOnTheKeysIsAJogNotAFasterOne() throws {
        var interpreter = InputInterpreter(bindings: .defaults, look: .defaults)
        var raw = RawInput()
        raw.append(RawButtonEvent(source: .key(.keyW), isDown: true, context: .world))
        raw.append(RawButtonEvent(source: .key(.keyD), isDown: true, context: .world))
        var play = try field()
        var frame = interpreter.interpret(raw, context: .world, frameDelta: Float(step))
        XCTAssertEqual(simd_length(frame.move), 1, accuracy: 1e-4)
        XCTAssertFalse(frame.moveIsAnalog)
        var before = play.motor.position
        for _ in 0..<240 {
            before = play.motor.position
            _ = try play.advance(frame, frameSeconds: step, directive: roaming, clearance: open)
            frame = interpreter.interpret(RawInput(), context: .world, frameDelta: Float(step))
        }
        XCTAssertEqual(play.motor.speed, 3.30)
        XCTAssertEqual(play.motor.gait, .jog)
        XCTAssertEqual(simd_distance(play.motor.position, before), 3.30 / 120, accuracy: 1e-5)
        XCTAssertEqual(play.motor.facing, 45 * degrees, accuracy: 1e-4)
    }

    func testSprintIsHeldOrSwitchedAndTheWalkToggleBelongsToTheKeys() throws {
        // Held: as long as the button is down.
        var held = try field()
        let fromRest = held.motor.position
        let sprinted = try run(&held, input(move: forwards, down: [.sprint]), frames: 120)
        XCTAssertEqual(held.motor.gait, .sprint)
        XCTAssertEqual(held.motor.speed, 5.20)
        XCTAssertGreaterThan(sprinted.camera.fieldOfView, 50.5, "the lens widens with the sprint")
        let sprintDistance = simd_distance(held.motor.position, fromRest)
        var jogging = try field()
        var jogSteps = 0, sprintSteps = 0
        for _ in 0..<120 {
            jogSteps += try run(&jogging, input(move: forwards), frames: 1).footsteps.count
        }
        XCTAssertGreaterThan(sprintDistance, simd_distance(jogging.motor.position, fromRest))
        var again = try field()
        for _ in 0..<120 {
            sprintSteps += try run(&again, input(move: forwards, down: [.sprint]), frames: 1).footsteps.count
        }
        XCTAssertGreaterThanOrEqual(sprintSteps, 2)
        XCTAssertGreaterThanOrEqual(jogSteps, 2)
        try run(&held, input(move: forwards), frames: 120)
        XCTAssertEqual(held.motor.speed, 3.30)

        // Switched: one press starts it, the next ends it, and so does coming to a stop.
        var switched = try field(settings: PlaySettings(sprintMode: .toggle))
        try run(&switched, input(move: forwards, down: [.sprint], pressed: [.sprint]), frames: 1)
        try run(&switched, input(move: forwards), frames: 240)
        XCTAssertEqual(switched.motor.speed, 5.20)
        try run(&switched, input(move: forwards, down: [.sprint]), frames: 60)
        XCTAssertEqual(switched.motor.speed, 5.20, "holding the button is not pressing it again")
        try run(&switched, input(move: forwards, pressed: [.sprint]), frames: 1)
        try run(&switched, input(move: forwards), frames: 240)
        XCTAssertEqual(switched.motor.speed, 3.30)
        try run(&switched, input(move: forwards, pressed: [.sprint]), frames: 1)
        try run(&switched, input(), frames: 60)
        try run(&switched, input(move: forwards), frames: 240)
        XCTAssertEqual(switched.motor.speed, 3.30)
        try run(&switched, input(pressed: [.sprint]), frames: 1)
        try run(&switched, input(move: forwards), frames: 240)
        XCTAssertEqual(switched.motor.speed, 3.30, "a press while standing does not arm a sprint")

        // A conversation ends a sprint that was switched on, even with the key held when control comes back.
        var talker = try field(settings: PlaySettings(sprintMode: .toggle))
        try run(&talker, input(move: forwards, pressed: [.sprint]), frames: 1)
        try run(&talker, input(move: forwards), frames: 120)
        XCTAssertEqual(talker.motor.gait, .sprint)
        try run(&talker, input(.dialogue), frames: 30, directive: talking)
        try run(&talker, input(move: forwards), frames: 240)
        XCTAssertEqual(talker.motor.speed, 3.30)

        // The walk toggle turns the keys' jog into a walk until it is pressed again; a stick says it with its deflection.
        var walker = try field()
        try run(&walker, input(move: forwards, pressed: [.walkToggle]), frames: 1)
        try run(&walker, input(move: forwards), frames: 240)
        XCTAssertEqual(walker.motor.speed, 1.40)
        try run(&walker, input(move: forwards, analog: true), frames: 240)
        XCTAssertEqual(walker.motor.speed, 3.30)
        try run(&walker, input(move: forwards * 0.3, analog: true), frames: 240)
        XCTAssertEqual(walker.motor.speed, 1.40)
        try run(&walker, input(move: forwards, pressed: [.walkToggle]), frames: 1)
        try run(&walker, input(move: forwards), frames: 240)
        XCTAssertEqual(walker.motor.speed, 3.30)
    }

    func testTheRecentreButtonAndAQuietGamepadBringTheCameraBehindHer() throws {
        var play = try field()
        _ = try play.advance(input(look: SIMD2(1, 0)), frameSeconds: step, directive: roaming, clearance: open)
        XCTAssertEqual(play.camera.azimuth, -1, accuracy: 1e-6)
        try run(&play, input(pressed: [.cameraRecentre]), frames: 1)
        try run(&play, input(), frames: 45)
        XCTAssertEqual(play.camera.azimuth, 0, "she still faces -z, and the camera is behind her again")

        // Running across the picture with a gamepad: after a while the camera comes round by itself.
        func across(_ device: InputDeviceClass, settings: PlaySettings = PlaySettings()) throws -> Field {
            var play = try field(settings: settings)
            try run(&play, input(move: SIMD2(1, 0), analog: device == .gamepad, device: device), frames: 360)
            return play
        }
        let pad = try across(.gamepad)
        XCTAssertGreaterThan(abs(pad.camera.azimuth), 0.3)
        XCTAssertEqual(try across(.keyboardMouse).camera.azimuth, 0)
        XCTAssertEqual(try across(.gamepad, settings: PlaySettings(autoRecentre: false)).camera.azimuth, 0)
        XCTAssertEqual(try across(.gamepad, settings: PlaySettings(reduceMotion: true)).camera.azimuth, 0)
    }

    // MARK: - Conversations and overlays

    func testAConversationHoldsTheTravellerAndGivesTheCameraBackUntouched() throws {
        var play = try road()
        try run(&play, input(move: forwards, down: [.sprint]), frames: 240)
        XCTAssertEqual(play.motor.speed, 5.20)
        _ = try play.advance(input(look: SIMD2(0.3, -0.05), zoom: -1), frameSeconds: step, directive: roaming, clearance: open)
        let stood = play.motor.position
        let held = (play.camera.azimuth, play.camera.elevation, play.camera.arm)
        let facing = play.motor.facing

        var shown = try play.advance(input(.dialogue), frameSeconds: step, directive: talking, clearance: open)
        let blend = CharacterMotor.stepSeconds / LocomotionAnimator.blendSeconds
        let stride = shown.traveller.gaitPhase
        for frame in 0..<200 {
            XCTAssertEqual(play.motor.position.x.bitPattern, stood.x.bitPattern, "frame \(frame)")
            XCTAssertEqual(play.motor.position.y.bitPattern, stood.y.bitPattern, "frame \(frame)")
            XCTAssertEqual(play.motor.position.z.bitPattern, stood.z.bitPattern, "frame \(frame)")
            XCTAssertEqual(shown.traveller.position, stood)
            XCTAssertEqual(play.motor.speed, 0)
            XCTAssertEqual(shown.footsteps, [])
            // She comes to stand where she stopped, mid-stride, over a fifth of a second: her stride gives way by an
            // equal part at each step, never at once. The picture is one step behind the simulation, so the first frame
            // still shows her stride whole.
            XCTAssertEqual(shown.traveller.gaitPhase, stride, "frame \(frame)")
            XCTAssertEqual(shown.traveller.travelWeight, max(0, 1 - Float(frame) * blend), accuracy: 1e-5, "frame \(frame)")
            if frame > 24 { XCTAssertEqual(shown.traveller.travelWeight, 0, "frame \(frame)") }
            // Held keys and a stray look change nothing while she talks.
            shown = try play.advance(input(.dialogue, move: forwards, down: [.sprint], look: SIMD2(0.2, 0.2), zoom: 2),
                                     frameSeconds: step, directive: talking, clearance: open)
        }
        let lens = OrbitShot.dialogue.pose(around: stood, facing: facing)
        XCTAssertClose(shown.camera.eye, lens.eye, accuracy: 1e-3)
        XCTAssertEqual(simd_distance(shown.camera.eye, shown.camera.target), 1.27, accuracy: 0.035)
        XCTAssertEqual(shown.camera.fieldOfView, 45, accuracy: 1e-3)

        // Afterwards the camera is where the player left it, and she walks on from where she stood.
        shown = try run(&play, input(), frames: 240)
        XCTAssertEqual(play.camera.azimuth.bitPattern, held.0.bitPattern)
        XCTAssertEqual(play.camera.elevation.bitPattern, held.1.bitPattern)
        XCTAssertEqual(play.camera.arm.bitPattern, held.2.bitPattern)
        XCTAssertEqual(play.motor.position, stood)
        XCTAssertEqual(shown.camera.fieldOfView, 50, accuracy: 1e-3)
        XCTAssertEqual(simd_distance(shown.camera.eye, shown.camera.target), held.2, accuracy: 1e-3)
        try run(&play, input(move: forwards), frames: 120)
        XCTAssertGreaterThan(simd_distance(play.motor.position, stood), 2)
    }

    func testAnOverlayOrALostWindowHoldsThePlayAndNothingIsOwedAfterwards() throws {
        for held in [paused, unattended] {
            var play = try road()
            try run(&play, input(move: forwards), frames: 120)
            _ = try play.advance(input(look: SIMD2(0.5, 0)), frameSeconds: step / 4, directive: roaming, clearance: open)
            // A press made just before the hold never reached a step.
            _ = try play.advance(input(move: forwards, pressed: [.cameraRecentre]), frameSeconds: step / 4, directive: roaming,
                                 clearance: open)
            let before = (play.motor, play.animator, play.camera, play.clock.stepCount)

            for _ in 0..<50 {
                // The camera is not even asked for its clearance.
                let frame = try play.advance(input(.menu, move: forwards, down: [.sprint]), frameSeconds: 0.2, directive: held) { _ in .nan }
                XCTAssertEqual(frame.steps, 0)
                XCTAssertEqual(frame.footsteps, [])
                XCTAssertEqual(frame.traveller.position, before.0.position)
                XCTAssertEqual(frame.camera, before.2.pose)
            }
            XCTAssertEqual(play.motor, before.0)
            XCTAssertEqual(play.animator, before.1)
            XCTAssertEqual(play.camera, before.2)
            XCTAssertEqual(play.clock.stepCount, before.3)
            XCTAssertEqual(play.clock.droppedSeconds, 0)

            // The ten seconds are not caught up on, the half step that was pending before them is not owed either,
            // and what was pressed before them is forgotten.
            let resumed = try play.advance(input(move: forwards), frameSeconds: step / 2, directive: roaming, clearance: open)
            XCTAssertEqual(resumed.steps, 0)
            XCTAssertEqual(resumed.traveller.position, play.motor.position, "she is drawn where she stands, not a step back")
            XCTAssertEqual(try play.advance(input(move: forwards), frameSeconds: step / 2, directive: roaming, clearance: open).steps, 1)
            try run(&play, input(move: forwards), frames: 60)
            XCTAssertEqual(play.camera.azimuth, before.2.azimuth, "the recentre pressed before the hold does not happen after it")
            XCTAssertEqual(play.clock.stepCount, before.3 + 61)
        }
    }

    // MARK: - Gaze

    /// Directed to look somewhere, she turns towards it a little at each step, her chest, neck and head each taking
    /// their share, and comes to rest no further round than a neck goes.
    func testHerGazeTurnsTowardsWhereSheIsDirectedAtEachStepAsFarAsANeckGoes() throws {
        XCTAssertEqual(GazeSolver.response, 6)
        var play = try field()
        XCTAssertEqual(play.glance, .zero)
        XCTAssertEqual(try run(&play, input(), frames: 1).gaze, .ahead, "nowhere to look but ahead")

        let wanted = SIMD2<Float>(30 * degrees, 10 * degrees)
        play.glance = wanted
        // A step behind the simulation, the picture shows the first step of the turn one frame later.
        XCTAssertEqual(try run(&play, input(), frames: 1).gaze, .ahead)
        let first = try run(&play, input(), frames: 1).gaze
        let eased = 1 - exp(-GazeSolver.response * CharacterMotor.stepSeconds)
        XCTAssertEqual(first.total.x, wanted.x * eased, accuracy: 1e-6)
        XCTAssertEqual(first.total.y, wanted.y * eased, accuracy: 1e-6)
        var previous = first.total
        for _ in 0..<238 {
            let gaze = try run(&play, input(), frames: 1).gaze
            // It turns on towards the glance until the rest of the way is too small to tell apart, and never past it.
            XCTAssertGreaterThanOrEqual(gaze.total.x, previous.x)
            if wanted.x - previous.x > 1e-5 { XCTAssertGreaterThan(gaze.total.x, previous.x, "it turns on towards the glance") }
            XCTAssertLessThan(gaze.total.x, wanted.x, "and never past it")
            previous = gaze.total
        }
        let settled = try run(&play, input(), frames: 240).gaze
        XCTAssertEqual(settled.total.x, wanted.x, accuracy: 1e-4)
        XCTAssertEqual(settled.total.y, wanted.y, accuracy: 1e-4)
        XCTAssertEqual(settled.chest.x, 0.15 * settled.total.x, accuracy: 1e-6)
        XCTAssertEqual(settled.neck.x, 0.30 * settled.total.x, accuracy: 1e-6)
        XCTAssertEqual(settled.head.x, 0.55 * settled.total.x, accuracy: 1e-6)
        XCTAssertEqual(settled.chest.y, 0.15 * settled.total.y, accuracy: 1e-6)
        XCTAssertEqual(settled.neck.y, 0.30 * settled.total.y, accuracy: 1e-6)
        XCTAssertEqual(settled.head.y, 0.55 * settled.total.y, accuracy: 1e-6)

        // Further round or up than a neck goes, she turns as far as it does; then back to straight ahead.
        play.glance = SIMD2(100 * degrees, -80 * degrees)
        let limit = try run(&play, input(), frames: 600).gaze
        XCTAssertEqual(limit.total.x, GazeSolver.yawLimit, accuracy: 1e-4)
        XCTAssertEqual(limit.total.y, -GazeSolver.pitchLimit, accuracy: 1e-4)
        play.glance = .zero
        let ahead = try run(&play, input(), frames: 900).gaze
        XCTAssertEqual(ahead.total.x, 0, accuracy: 1e-5)
        XCTAssertEqual(ahead.total.y, 0, accuracy: 1e-5)

        // A direction a whole turn round is the same one, and she turns to it the short way: just to her left, and just
        // past straight behind her to the right is round to her left as far as a neck goes.
        play.glance = SIMD2(2 * .pi - 0.1, 0)
        XCTAssertEqual(try run(&play, input(), frames: 900).gaze.total.x, -0.1, accuracy: 1e-4)
        play.glance = SIMD2(.pi + 0.1, 0)
        XCTAssertEqual(try run(&play, input(), frames: 900).gaze.total.x, -GazeSolver.yawLimit, accuracy: 1e-4)
        play.glance = SIMD2(-6 * .pi + 0.2, 0)
        XCTAssertEqual(try run(&play, input(), frames: 900).gaze.total.x, 0.2, accuracy: 1e-4)

        // She looks while she talks; walking is not needed for it.
        var talker = try field()
        talker.glance = SIMD2(-20 * degrees, 0)
        let aside = try run(&talker, input(.dialogue), frames: 240, directive: talking).gaze
        XCTAssertEqual(aside.total.x, -20 * degrees, accuracy: 1e-3)
        XCTAssertEqual(talker.motor.position, .zero)
    }

    /// The gaze is turned at the simulation's steps, so it does not depend on how often the picture is taken, and
    /// between two steps it is drawn between them.
    func testTheGazeTurnsAtTheStepsWhateverTheFrameRate() throws {
        var sixty = try field(), oneTwenty = try field()
        sixty.glance = SIMD2(0.6, -0.2)
        oneTwenty.glance = SIMD2(0.6, -0.2)
        var atSixty = try sixty.advance(input(), frameSeconds: 2 * step, directive: roaming, clearance: open)
        for _ in 1..<15 { atSixty = try sixty.advance(input(), frameSeconds: 2 * step, directive: roaming, clearance: open) }
        let atOneTwenty = try run(&oneTwenty, input(), frames: 30)
        XCTAssertEqual(atSixty.gaze, atOneTwenty.gaze, "a frame of two steps turns her as far as two frames of one")
        // Shown a step behind, 29 of the 30 steps have turned her.
        XCTAssertEqual(atSixty.gaze.total.x, 0.6 * (1 - exp(-GazeSolver.response * CharacterMotor.stepSeconds * 29)),
                       accuracy: 1e-4)
        XCTAssertLessThan(atSixty.gaze.total.x, 0.5, "still turning")

        // Half a step on, the picture shows the gaze half way between the step before and the step after.
        var halfway = oneTwenty
        let early = try run(&oneTwenty, input(), frames: 1).gaze
        let late = try run(&oneTwenty, input(), frames: 1).gaze
        XCTAssertGreaterThan(late.total.x - early.total.x, 1e-3)
        _ = try run(&halfway, input(), frames: 1)
        let between = try halfway.advance(input(), frameSeconds: step / 2, directive: roaming, clearance: open)
        XCTAssertEqual(between.steps, 0)
        XCTAssertEqual(between.gaze.total.x, (early.total.x + late.total.x) / 2, accuracy: 1e-6)
        XCTAssertEqual(between.gaze.total.y, (early.total.y + late.total.y) / 2, accuracy: 1e-6)
    }

    /// A frame whose length is not a duration did not happen: the picture stands as it was drawn, her gaze half way
    /// between two steps with it.
    func testAFrameThatDidNotHappenKeepsTheGazeAsItWasDrawn() throws {
        var play = try field()
        play.glance = SIMD2(0.5, 0.1)
        try run(&play, input(), frames: 20)
        let between = try play.advance(input(), frameSeconds: step / 2, directive: roaming, clearance: open)
        XCTAssertEqual(between.steps, 0)
        XCTAssertGreaterThan(between.gaze.total.x, 0.1)
        let latest = try run(&play, input(), frames: 1).gaze
        XCTAssertNotEqual(latest, between.gaze, "the gaze turns on between frames, so the drawn one is not the latest")
        var halfway = try field()
        halfway.glance = SIMD2(0.5, 0.1)
        try run(&halfway, input(), frames: 20)
        let drawn = try halfway.advance(input(), frameSeconds: step / 2, directive: roaming, clearance: open)
        for seconds in [Double.nan, -.infinity, .infinity, -0.01] {
            let frame = try halfway.advance(input(), frameSeconds: seconds, directive: roaming, clearance: open)
            XCTAssertEqual(frame.steps, 0, "\(seconds)")
            XCTAssertEqual(frame.gaze, drawn.gaze, "\(seconds)")
        }
    }

    /// A direction that is not made of numbers is not followed, and a held simulation does not turn her either.
    func testAGlanceThatIsNotANumberOrAHeldSimulationLeavesTheGazeWhereItWas() throws {
        var play = try field()
        play.glance = SIMD2(0.4, 0.1)
        try run(&play, input(), frames: 30)
        for glance in [SIMD2<Float>(.nan, 0), SIMD2(0, .infinity), SIMD2(-.infinity, .nan)] {
            play.glance = glance
            // The picture catches up with the step taken before the direction went astray, and stays there.
            let stopped = try run(&play, input(), frames: 1).gaze
            XCTAssertGreaterThan(stopped.total.x, 0.1, "\(glance)")
            for _ in 0..<30 {
                let gaze = try run(&play, input(), frames: 1).gaze
                XCTAssertEqual(gaze.total.x.bitPattern, stopped.total.x.bitPattern, "\(glance)")
                XCTAssertEqual(gaze.total.y.bitPattern, stopped.total.y.bitPattern, "\(glance)")
                XCTAssertEqual(gaze, stopped, "\(glance)")
            }
        }
        // Held, she looks where she looked, however long and wherever she is directed meanwhile.
        play.glance = SIMD2(-0.5, 0)
        let looked = try play.advance(input(.menu), frameSeconds: step, directive: paused, clearance: open).gaze
        XCTAssertGreaterThan(looked.total.x, 0.1)
        for held in [paused, unattended] {
            for _ in 0..<60 {
                let frame = try play.advance(input(.menu), frameSeconds: step, directive: held, clearance: open)
                XCTAssertEqual(frame.gaze, looked)
            }
        }
        // Played again, she turns towards the new direction.
        let resumed = try run(&play, input(), frames: 120).gaze
        XCTAssertLessThan(resumed.total.x, 0)
    }

    // MARK: - Drawing between steps

    func testAFrameBetweenTwoStepsDrawsTheTravellerBetweenThem() throws {
        var play = try field()
        let held = input(move: forwards)
        let half = step / 2
        let first = try play.advance(held, frameSeconds: half, directive: roaming, clearance: open)
        XCTAssertEqual(first.steps, 0)
        XCTAssertEqual(first.traveller.position, .zero)
        let second = try play.advance(held, frameSeconds: half, directive: roaming, clearance: open)
        XCTAssertEqual(second.steps, 1)
        XCTAssertEqual(second.traveller.position, .zero, "exactly on a step the step before it is drawn")
        let stepped = play.motor.position
        XCTAssertLessThan(stepped.z, 0)
        let third = try play.advance(held, frameSeconds: half, directive: roaming, clearance: open)
        XCTAssertEqual(third.steps, 0)
        XCTAssertClose(third.traveller.position, stepped * 0.5, accuracy: 1e-8)
        let fourth = try play.advance(held, frameSeconds: half, directive: roaming, clearance: open)
        XCTAssertEqual(fourth.steps, 1)
        XCTAssertEqual(fourth.traveller.position, stepped)

        // The gait phase is drawn forwards through the end of the cycle, never back across it: halfway between two
        // steps it is halfway along the way forwards from the one to the other, wherever the cycle ends on that way.
        XCTAssertEqual(try play.advance(held, frameSeconds: half, directive: roaming, clearance: open).steps, 0)
        var wraps = 0, drawnPastTheEnd = 0
        for _ in 0..<2000 {
            let before = play.animator.phase
            let stepping = try play.advance(held, frameSeconds: half, directive: roaming, clearance: open)
            let between = try play.advance(held, frameSeconds: half, directive: roaming, clearance: open)
            guard stepping.steps == 1, between.steps == 0, play.animator.phase < before else { continue }
            wraps += 1
            let halfway = before + (play.animator.phase + 1 - before) / 2
            if halfway >= 1 { drawnPastTheEnd += 1 }
            XCTAssertEqual(between.traveller.gaitPhase, halfway < 1 ? halfway : halfway - 1, accuracy: 1e-6,
                           "halfway from \(before) to \(play.animator.phase)")
        }
        XCTAssertGreaterThan(wraps, 5)
        XCTAssertGreaterThan(drawnPastTheEnd, 0, "some frames are drawn past the end of a cycle")

        // After a stall nothing is drawn in between: the traveller is where the simulation has her,
        // and the camera has not been carried on through the time that was lost.
        let last = try play.advance(held, frameSeconds: step, directive: roaming, clearance: open)
        let stall = try play.advance(held, frameSeconds: 2, directive: roaming, clearance: open)
        XCTAssertEqual(stall.steps, 0)
        XCTAssertEqual(stall.traveller.position, play.motor.position)
        XCTAssertClose(stall.camera.eye, last.camera.eye, accuracy: 1e-4)
        XCTAssertClose(stall.camera.target, last.camera.target, accuracy: 1e-4)

        // Her facing is drawn the short way across the seam at ±180 degrees.
        var seam = try Field(surface: TestField(), placement: SurfacePlacement(position: .zero, facing: 179 * degrees),
                             clips: .authored)
        let across = input(move: SIMD2(sin(2 * degrees), cos(2 * degrees)))
        _ = try seam.advance(across, frameSeconds: step, directive: roaming, clearance: open)
        XCTAssertEqual(seam.motor.facing, -179 * degrees, accuracy: 1e-4)
        let midway = try seam.advance(across, frameSeconds: half, directive: roaming, clearance: open)
        XCTAssertEqual(midway.steps, 0)
        XCTAssertEqual(abs(midway.traveller.facing), .pi, accuracy: 1e-4)
    }

    func testTheCameraFollowsTheTravellerAsSheIsDrawn() throws {
        // A camera of its own, shown nothing but the pictures, ends up exactly where the simulation's camera is.
        var play = try field()
        var twin = try OrbitCameraRig(subject: .init(position: .zero, facing: 0))
        var between = 0
        for frame in 0..<480 {
            let seconds = frame % 3 == 0 ? step * 0.5 : step * 0.75
            let held = input(move: SIMD2(0.4, 1), down: frame > 240 ? [.sprint] : [])
            let shown = try play.advance(held, frameSeconds: seconds, directive: roaming, clearance: open)
            let subject = OrbitCameraRig.Subject(
                position: shown.traveller.position, facing: shown.traveller.facing, isMoving: play.motor.speed > 0,
                isSprinting: play.motor.speed > 3.30)
            let pose = try twin.update(following: subject, seconds: Float(seconds), conditions: .init(), clearance: open)
            XCTAssertEqual(pose, shown.camera, "frame \(frame)")
            if shown.traveller.position != play.motor.position { between += 1 }
        }
        XCTAssertEqual(twin, play.camera)
        XCTAssertGreaterThan(between, 400, "most of those pictures lay between two steps")
    }

    // MARK: - Broken input and faults

    func testFrameTimesAndLooksThatAreNotNumbersChangeNothing() throws {
        var play = try road()
        try run(&play, input(move: SIMD2(0.3, 1), down: [.sprint]), frames: 90)
        // Half a step on, so that the picture lies between two steps.
        let shown = try play.advance(input(move: SIMD2(0.3, 1), down: [.sprint]), frameSeconds: step / 2, directive: roaming,
                                     clearance: open)
        XCTAssertEqual(shown.steps, 0)
        XCTAssertNotEqual(shown.traveller.position, play.motor.position)
        let before = (play.motor, play.animator, play.camera, play.clock)
        for seconds in [Double.nan, -.infinity, .infinity, -0.01] {
            // A frame like that did not happen: nothing is read from it, not what is held, not a look, not a press.
            let frame = try play.advance(
                input(move: forwards, down: [.sprint], pressed: [.cameraRecentre, .walkToggle], look: SIMD2(0.3, 0.1), zoom: 2),
                frameSeconds: seconds, directive: roaming, clearance: open)
            XCTAssertEqual(frame, shown, "the picture stands, \(seconds)")
            XCTAssertEqual(frame.steps, 0, "\(seconds)")
            XCTAssertEqual(play.motor.position.x.bitPattern, before.0.position.x.bitPattern)
            XCTAssertEqual(play.motor.position.y.bitPattern, before.0.position.y.bitPattern)
            XCTAssertEqual(play.motor.position.z.bitPattern, before.0.position.z.bitPattern)
            XCTAssertEqual(play.motor, before.0, "\(seconds)")
            XCTAssertEqual(play.animator, before.1, "\(seconds)")
            XCTAssertEqual(play.camera, before.2, "\(seconds)")
            XCTAssertEqual(play.clock, before.3, "\(seconds)")
        }
        for look in [SIMD2<Float>(.infinity, 0), SIMD2(0, -.infinity), SIMD2(.nan, .nan)] {
            _ = try play.advance(input(look: look, zoom: .nan), frameSeconds: 0, directive: roaming, clearance: open)
            XCTAssertTrue(play.camera.azimuth.isFinite)
            XCTAssertEqual(play.camera.azimuth.bitPattern, before.2.azimuth.bitPattern, "\(look)")
            XCTAssertEqual(play.camera.elevation.bitPattern, before.2.elevation.bitPattern, "\(look)")
            XCTAssertEqual(play.camera.arm.bitPattern, before.2.arm.bitPattern, "\(look)")
        }
        // The presses of the frames that did not happen never reach a step: the keys still jog and the camera stays.
        try run(&play, input(move: SIMD2(0.3, 1)), frames: 240)
        XCTAssertEqual(play.motor.speed, 3.30)
        XCTAssertEqual(play.camera.azimuth.bitPattern, before.2.azimuth.bitPattern)
    }

    func testFaultsAreReportedAndTheFrameThatMetOneIsUndone() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        for (placement, fault) in [
            (SurfacePlacement(position: SIMD3(100, 0, 0), facing: 0), PlayFault.motor(.outsideSurface)),
            (SurfacePlacement(position: SIMD3(.nan, 0, 0), facing: 0), .motor(.outsideSurface)),
            (SurfacePlacement(position: SIMD3(route.spawn.x, 0, -route.spawn.distance), facing: .nan), .motor(.nonFiniteInput)),
        ] {
            XCTAssertThrowsError(try Road(surface: route, placement: placement, clips: .authored)) {
                XCTAssertEqual($0 as? PlayFault, fault)
            }
        }

        // A start above or below the road is put on its ground.
        let spawn = try route.placement(for: CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0))
        let floating = SurfacePlacement(position: spawn.position + SIMD3(0, 5, 0), facing: 0)
        XCTAssertEqual(try Road(surface: route, placement: floating, clips: .authored).motor.position, spawn.position)

        // Ground that claims a height which is no height does not carry her at the start either.
        XCTAssertThrowsError(try Field(surface: TestField(claimedHeight: .nan), placement: SurfacePlacement(position: .zero, facing: 0),
                                       clips: .authored)) { XCTAssertEqual($0 as? PlayFault, .motor(.outsideSurface)) }

        // A clearance that is no distance: the whole frame is refused, steps included.
        var play = try road()
        try run(&play, input(move: forwards), frames: 60)
        let before = (play.motor, play.animator, play.camera, play.clock)
        for broken: Float in [.nan, -1] {
            XCTAssertThrowsError(try play.advance(input(move: forwards, look: SIMD2(0.2, 0)), frameSeconds: 4 * step, directive: roaming) { _ in broken }) {
                XCTAssertEqual($0 as? PlayFault, .camera(.invalidClearance))
            }
            XCTAssertEqual(play.motor, before.0)
            XCTAssertEqual(play.animator, before.1)
            XCTAssertEqual(play.camera, before.2)
            XCTAssertEqual(play.clock, before.3)
        }
        XCTAssertEqual(try play.advance(input(move: forwards), frameSeconds: 4 * step, directive: roaming, clearance: open).steps, 4)

        // Ground that ends under her feet: the frame in which she would leave it is refused, every time it is tried.
        var edge = try field(TestField(reach: 0.5, leaks: true))
        var frames = 0
        var fault: PlayFault?
        while fault == nil, frames < 200 {
            let held = (edge.motor, edge.clock)
            do {
                _ = try edge.advance(input(move: forwards), frameSeconds: 2 * step, directive: roaming, clearance: open)
                frames += 1
            } catch {
                fault = error
                XCTAssertEqual(edge.motor, held.0)
                XCTAssertEqual(edge.clock, held.1, "the step that ran before the fault in the same frame is undone as well")
            }
        }
        XCTAssertEqual(fault, .motor(.outsideSurface))
        XCTAssertGreaterThan(frames, 10)
        XCTAssertLessThanOrEqual(abs(edge.motor.position.z), 0.5)
        XCTAssertThrowsError(try edge.advance(input(move: forwards), frameSeconds: 2 * step, directive: roaming, clearance: open))
    }

    // MARK: - Settings and saves

    func testThePreferencesDecideSprintRecentreAndReducedMotion() throws {
        let stored = try AccessibilitySettings(sprintMode: .toggle, reduceCameraMotion: .system, autoRecentre: false)
        XCTAssertEqual(PlaySettings(accessibility: stored, systemReducesMotion: true),
                       PlaySettings(sprintMode: .toggle, autoRecentre: false, reduceMotion: true))
        XCTAssertEqual(PlaySettings(accessibility: stored, systemReducesMotion: false).reduceMotion, false)
        let on = try AccessibilitySettings(reduceCameraMotion: .on), off = try AccessibilitySettings(reduceCameraMotion: .off)
        XCTAssertTrue(PlaySettings(accessibility: on, systemReducesMotion: false).reduceMotion)
        XCTAssertFalse(PlaySettings(accessibility: off, systemReducesMotion: true).reduceMotion)
        XCTAssertEqual(PlaySettings(accessibility: .defaults, systemReducesMotion: false), PlaySettings())

        // Sprinting through a turn: the body leans and the lens widens, unless motion is reduced.
        func sprintThroughATurn(_ settings: PlaySettings) throws -> (lean: Float, lens: Float) {
            var play = try field(settings: settings)
            try run(&play, input(move: forwards, down: [.sprint]), frames: 150)
            var lean: Float = 0, lens: Float = 0
            for _ in 0..<40 {
                let frame = try run(&play, input(move: SIMD2(1, 0), down: [.sprint]), frames: 1)
                lean = max(lean, abs(frame.traveller.lean))
                lens = max(lens, frame.camera.fieldOfView)
            }
            return (lean, lens)
        }
        let lively = try sprintThroughATurn(PlaySettings())
        XCTAssertGreaterThan(lively.lean, 0.05)
        XCTAssertGreaterThan(lively.lens, 53)
        let reduced = try sprintThroughATurn(PlaySettings(reduceMotion: true))
        XCTAssertEqual(reduced.lean, 0)
        XCTAssertEqual(reduced.lens, 50)

        // And a conversation is cut to, not blended into. The option can be changed while playing.
        var play = try field()
        play.settings.reduceMotion = true
        let cut = try play.advance(input(.dialogue), frameSeconds: step, directive: talking, clearance: open)
        XCTAssertClose(cut.camera.eye, OrbitShot.dialogue.pose(around: .zero, facing: 0).eye)
        XCTAssertEqual(cut.camera.fieldOfView, 45)
    }

    func testTheSavedPlaceBringsTheTravellerBackToWhereSheStood() throws {
        var play = try road()
        try run(&play, input(move: SIMD2(0.4, 1), down: [.sprint]), frames: 400)
        try run(&play, input(move: SIMD2(-1, 0.2)), frames: 30)
        let saved = play.checkpoint
        XCTAssertEqual(saved.route, .pingxi)
        XCTAssertEqual(saved.point, CangyunWalkPoint(x: play.motor.position.x, distance: -play.motor.position.z))
        XCTAssertEqual(saved.facing, play.motor.facing)

        let stored = try JSONDecoder().decode(CangyunWalkCheckpoint.self, from: JSONEncoder().encode(saved))
        XCTAssertEqual(stored, saved)
        let again = try Road(surface: play.surface, placement: try play.surface.placement(for: stored), clips: .authored)
        XCTAssertEqual(again.motor.position.x.bitPattern, play.motor.position.x.bitPattern)
        XCTAssertEqual(again.motor.position.y.bitPattern, play.motor.position.y.bitPattern)
        XCTAssertEqual(again.motor.position.z.bitPattern, play.motor.position.z.bitPattern)
        XCTAssertEqual(again.motor.facing, play.motor.facing)
        XCTAssertEqual(again.motor.speed, 0, "she comes back standing")
        XCTAssertEqual(turn(from: again.camera.azimuth, to: -play.motor.facing), 0, accuracy: 1e-6, "with the camera behind her")
        XCTAssertEqual(again.clock.stepCount, 0)
    }
}
