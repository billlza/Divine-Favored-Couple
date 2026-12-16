import Combine
import GameKernel
import MetalKit
import simd
import XCTest
@testable import DivineFavoredCoupleApp

/// The session as the play host drives it: one call per display frame, with the window's standing at that moment.
final class PlaySessionTests: XCTestCase {
    private let tick = 1.0 / 60

    @MainActor
    private func onTheRoad(_ session: PlaySession, at checkpoint: CangyunWalkCheckpoint? = nil) throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        try session.enterWorld(CangyunWalkRoute.load(.pingxi), scene: CangyunRuntimeScene.load(.pingxi, device: device),
                               checkpoint: checkpoint)
    }

    /// One display frame with the window standing as `focus`.
    @MainActor
    private func frame(_ session: PlaySession, focus: HostFocus = .playing) -> WorldFrame? {
        session.runFrame(interval: tick, focus: focus)
    }

    /// `count` display frames; returns what each drew.
    @MainActor @discardableResult
    private func run(_ session: PlaySession, _ count: Int, focus: HostFocus = .playing) -> [WorldFrame?] {
        (0..<count).map { _ in frame(session, focus: focus) }
    }

    @MainActor
    private func soles(_ session: PlaySession) throws -> SIMD3<Float> {
        try XCTUnwrap(session.visit).stage.simulation.motor.position
    }

    @MainActor
    private func facing(_ session: PlaySession) throws -> Float {
        try XCTUnwrap(session.visit).stage.simulation.motor.facing
    }

    @MainActor
    private func steps(_ session: PlaySession) throws -> Int {
        try XCTUnwrap(session.visit).stage.simulation.clock.stepCount
    }

    @MainActor
    private func camera(_ session: PlaySession) throws -> OrbitCameraRig {
        try XCTUnwrap(session.visit).stage.simulation.camera
    }

    /// `angle` between −π and π.
    private func wrapped(_ angle: Float) -> Float {
        angle.remainder(dividingBy: 2 * .pi)
    }

    /// Router targets that count every way out of the scene.
    @MainActor
    private func countingExits(_ session: PlaySession, _ count: @escaping () -> Void) async -> LegacyActionRouter.Targets {
        LegacyActionRouter.Targets(
            state: session.renderState, game: await makePlayableGame(for: self), allowsAtlas: { true },
            back: count, journey: count, interact: count, panel: { _ in count() }, advanceConversation: count)
    }

    // MARK: - The window

    /// Losing the window holds play (decision 1): keys and the pointer are let go of at once, and while the player's
    /// attention is elsewhere nothing moves and nothing is drawn. A system chord or a change to or from full screen
    /// keeps the player at the window and play goes on: the chord frees the pointer and the keys, the change every
    /// device (see the next test).
    @MainActor
    func testLosingTheWindowHoldsTheRoadAndLetsGoOfTheKeysAndThePointer() throws {
        for interruption in HostFocus.interruptions {
            let name = interruption.name
            let system = RecordingPointerSystem()
            let session = makeSession(system: system)
            try onTheRoad(session)
            XCTAssertNotNil(frame(session), name)
            XCTAssertTrue(session.hub.pointer.isCaptured, name)
            let spawn = try soles(session)
            session.hub.keyDown(Key.w)
            run(session, 30)
            let walked = try soles(session), stepped = try steps(session), time = session.ambience.time
            XCTAssertGreaterThan(simd_distance(walked, spawn), 0.3, name)

            let drawn = run(session, 5, focus: interruption.focus)
            XCTAssertFalse(session.hub.pointer.isCaptured, name)
            XCTAssertEqual(system.calls, [.capture, .release], name)
            if interruption.focus.attended {
                XCTAssertTrue(drawn.allSatisfy { $0 != nil }, name)
                XCTAssertEqual(session.ambience.time, time + 5 * tick, accuracy: 1e-9, name)
                XCTAssertGreaterThan(try steps(session), stepped, name)
            } else {
                XCTAssertTrue(drawn.allSatisfy { $0 == nil }, name)
                XCTAssertEqual(session.ambience.time, time, name)
                XCTAssertEqual(try soles(session), walked, name)
                XCTAssertEqual(try steps(session), stepped, name)
            }

            // Back again, the key that stayed down is not held: she comes to rest within her braking distance.
            run(session, 30)
            let rested = try soles(session)
            run(session, 30)
            XCTAssertEqual(try soles(session), rested, name)
            XCTAssertLessThan(simd_distance(rested, walked), 0.1, name)
            XCTAssertTrue(session.hub.pointer.isCaptured, name)
        }
    }

    /// A change to or from full screen keeps the player at the window, so the world goes on and is drawn. Nothing the
    /// keyboard, the mouse or the controller reports during it is input, not even of which device is in use, and what
    /// they held when it began has to be pressed again, or for a stick, come back to rest, once it is over.
    @MainActor
    func testAChangeOfScreenKeepsTheWorldGoingAndTakesNothingFromTheDevices() async throws {
        let pads = SyntheticGamepads()
        let system = RecordingPointerSystem()
        let session = makeSession(system: system, gamepads: pads)
        var exits = 0
        session.router.targets = await countingExits(session) { exits += 1 }
        try onTheRoad(session)
        run(session, 1)
        let spawn = try soles(session)
        let pad = NSObject()
        pads.hold(pad, [.east: 1], left: SIMD2(0, 1))
        run(session, 30)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        let walked = try soles(session), stepped = try steps(session), time = session.ambience.time
        XCTAssertGreaterThan(simd_distance(walked, spawn), 0.3)

        var changing = HostFocus.playing
        changing.fullScreenTransition = true
        var drawn = run(session, 1, focus: changing)
        XCTAssertEqual(system.calls, [.capture, .release])
        // A key, the mouse, the controller's pause and its stick still pushed, all during the change.
        session.hub.keyDown(Key.d)
        session.hub.pointerMoved(by: SIMD2(400, 0))
        session.hub.mouseDown(.left)
        session.hub.mouseUp(.left)
        pads.hold(pad, [.east: 1, .menu: 1], left: SIMD2(1, 1))
        drawn += run(session, 59, focus: changing)
        XCTAssertTrue(drawn.allSatisfy { $0 != nil }, "the world is drawn throughout")
        XCTAssertEqual(session.mode.host, .active)
        XCTAssertEqual(session.ambience.time, time + 60 * tick, accuracy: 1e-9)
        XCTAssertGreaterThan(try steps(session), stepped, "the road's simulation runs")
        let rested = try soles(session)
        run(session, 10, focus: changing)
        XCTAssertEqual(try soles(session), rested, "she came to rest: nothing the devices did walks her")
        XCTAssertLessThan(simd_distance(rested, walked), 0.1, "within her braking distance")
        XCTAssertEqual(exits, 0, "nor takes her out of the scene")
        XCTAssertEqual(session.hub.activeDevice, .gamepad, "what is no input changes no device")

        // Over: what was held through the change acts again only once pressed again, or for a stick, once at rest.
        run(session, 10)
        XCTAssertEqual(system.calls, [.capture, .release, .capture])
        XCTAssertEqual(try soles(session), rested)
        XCTAssertEqual(exits, 0)
        session.hub.keyUp(Key.d)
        pads.hold(pad, left: .zero)
        run(session, 1)
        pads.hold(pad, left: SIMD2(0, 1))
        run(session, 30)
        XCTAssertGreaterThan(simd_distance(try soles(session), rested), 0.3, "the stick walks her again once it has rested")
        pads.hold(pad, [.menu: 1], left: SIMD2(0, 1))
        run(session, 1)
        XCTAssertEqual(exits, 1, "the pause, pressed again, takes her out")
    }

    /// While play is held a new picture is drawn only when one is asked for, as after a resize, or when the road
    /// is entered or left.
    @MainActor
    func testWhilePlayIsHeldAPictureIsDrawnOnlyWhenOneIsAskedFor() throws {
        let session = makeSession()
        var away = HostFocus.playing
        away.applicationActive = false
        XCTAssertNotNil(frame(session, focus: away), "the first picture")
        XCTAssertNil(frame(session, focus: away))
        session.requestPresentation()
        let resized = try XCTUnwrap(frame(session, focus: away))
        XCTAssertEqual(resized.ambienceSeconds, 0)
        XCTAssertNil(frame(session, focus: away))

        try onTheRoad(session)
        let road = try XCTUnwrap(frame(session, focus: away))
        XCTAssertEqual(road.ambienceSeconds, 0)
        XCTAssertNotNil(road.scene)
        XCTAssertNil(frame(session, focus: away))
        XCTAssertNotNil(session.leaveWorld())
        XCTAssertNil(try XCTUnwrap(frame(session, focus: away)).scene)
        XCTAssertNil(frame(session, focus: away))
    }

    // MARK: - The host

    /// One host drives play at a time: the first to ask, until it is dismissed or gone. Dismissing a host that does
    /// not drive changes nothing.
    @MainActor
    func testOneHostDrivesPlayUntilItIsDismissedOrGone() {
        let session = makeSession()
        let first = NSObject(), second = NSObject()
        XCTAssertTrue(session.admits(first))
        XCTAssertTrue(session.admits(first), "asking again")
        XCTAssertFalse(session.admits(second))
        session.dismiss(second)
        XCTAssertFalse(session.admits(second), "only the host that drives is let go of")
        session.dismiss(first)
        XCTAssertTrue(session.admits(second))
        session.dismiss(second)
        do {
            let passing = NSObject()
            XCTAssertTrue(session.admits(passing))
        }
        XCTAssertTrue(session.admits(first), "a host that is gone drives nothing")
    }

    // MARK: - The controller

    /// A frame reads the controller once, after it has taken the window's standing and before it resolves the input:
    /// a press made in the frame in which the window has the player again counts, and acts in that very frame. Only
    /// frames read the controller.
    @MainActor
    func testEachFrameReadsTheControllerOnceAfterTheWindowAndBeforeTheInput() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var backs = 0
        session.router.targets = LegacyActionRouter.Targets(state: session.renderState, game: await makePlayableGame(for: self),
                                                            back: { backs += 1 })
        let pad = NSObject()
        var away = HostFocus.playing
        away.applicationActive = false
        pads.hold(pad, left: SIMD2(-1, 0))
        run(session, 2, focus: away)
        XCTAssertEqual(pads.reads, 2, "every frame reads it, attended or not")
        XCTAssertEqual(session.renderState.moveInput, .zero, "but it is nobody's while the player is away")
        XCTAssertEqual(session.hub.activeDevice, .keyboardMouse)

        pads.hold(pad, [.menu: 1], left: SIMD2(-1, 0))
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(pads.reads, 3)
        XCTAssertEqual(backs, 1, "the pause was read and taken in the frame in which the player came back")
        XCTAssertEqual(session.renderState.moveInput.x, -1, accuracy: 1e-5)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)

        session.synchroniseHost(away)
        session.synchroniseHost(.playing)
        session.requestPresentation()
        session.facts.page = .menu
        session.facts.page = nil
        XCTAssertEqual(pads.reads, 3, "the window, the interface and a request for a picture read nothing")
    }

    /// What the player is told while a lost controller has not been answered.
    private let askForController = "手柄已断开，请重新连接手柄"

    /// Router targets whose pause for a lost controller counts how often play was asked to pause, and opens the pause
    /// menu as the interface does unless `refusing` says it cannot yet.
    @MainActor
    private func pausing(_ session: PlaySession, _ pauses: @escaping () -> Void,
                         refusing: @escaping () -> Bool = { false }) async -> LegacyActionRouter.Targets {
        LegacyActionRouter.Targets(
            state: session.renderState, game: await makePlayableGame(for: self),
            pauseForLostController: { [unowned session] in
                pauses()
                if !refusing() { session.facts.page = .menu }
            })
    }

    /// The controller the player is walking with goes: the very frame that finds it gone pauses play, moving nothing,
    /// and the player is asked for it back for as long as they stay in the pause and the pages opened from it. Leaving
    /// the pause for play answers the request, and the keyboard takes over.
    @MainActor
    func testLosingTheControllerInUsePausesAtOnceAndAsksForItBackUntilThePauseIsLeft() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        try onTheRoad(session)
        run(session, 1)
        let pad = NSObject()
        pads.hold(pad, left: SIMD2(0, 1))
        run(session, 20)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        let walking = try soles(session), stepped = try steps(session)

        pads.disconnect(pad)
        XCTAssertNil(frame(session), "the frame that found the controller gone is paused already")
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(session.facts.page, .menu)
        XCTAssertEqual(try soles(session), walking, "and moved nothing")
        XCTAssertEqual(try steps(session), stepped)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(session.hud.notices, [askForController])

        XCTAssertTrue(run(session, 5).allSatisfy { $0 == nil })
        XCTAssertEqual(pauses, 1, "paused, play is not asked to pause again")
        session.facts.page = .panel(.settings)
        session.facts.page = .menu
        run(session, 1)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "a page opened from the pause answers nothing")
        XCTAssertEqual(session.hud.notices, [askForController])

        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss, "leaving the pause for play answers it")
        XCTAssertEqual(session.hud.notices, [askForController], "told by the next frame, not while the interface changes")
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(session.hud.notices, [])
        session.hub.keyDown(Key.w)
        run(session, 30)
        XCTAssertGreaterThan(simd_distance(try soles(session), walking), 0.3, "the keyboard walks her on")
        XCTAssertEqual(pauses, 1)
    }

    /// Using a controller again answers the request in the frame that reads it; a controller lying idle does not. A page
    /// in front when the controller goes holds play already, so nothing more pauses. A controller taken up in the very
    /// reading that finds the first one gone answers the loss at once.
    @MainActor
    func testUsingAControllerAgainAnswersTheRequestAndAnIdleOneDoesNot() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        session.facts.page = .journey
        let pad = NSObject(), idle = NSObject(), other = NSObject()
        pads.hold(pad, [.south: 1])
        run(session, 1)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)

        pads.detach(pad)
        pads.hold(idle)
        run(session, 4)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "a controller lying idle is no answer")
        XCTAssertEqual(session.hud.notices, [askForController])
        XCTAssertEqual(pauses, 0, "the page in front holds play already")

        pads.hold(other, [.south: 1])
        run(session, 1)
        XCTAssertNil(session.hub.controllerLoss)
        XCTAssertEqual(session.hud.notices, [])

        session.facts.page = nil
        pads.detach(other)
        pads.hold(pad, [.east: 1])
        XCTAssertNotNil(frame(session))
        XCTAssertNil(session.hub.controllerLoss, "the controller taken up as the other went answers it at once")
        XCTAssertEqual(session.hud.notices, [])
        XCTAssertEqual(pauses, 0)
        XCTAssertNil(session.facts.page)
    }

    /// A controller the player had put down for the keyboard is nothing to answer.
    @MainActor
    func testAControllerPutDownForTheKeyboardIsNothingToAnswer() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        let pad = NSObject()
        pads.hold(pad, [.west: 1])
        run(session, 1)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        session.hub.keyDown(Key.w)
        pads.disconnect(pad)
        run(session, 3)
        XCTAssertNil(session.hub.controllerLoss)
        XCTAssertEqual(session.hud.notices, [])
        XCTAssertEqual(pauses, 0)
        XCTAssertNil(session.facts.page)
    }

    /// Play pauses for a lost controller as soon as nothing is in front of it: closing a page other than the pause is
    /// no answer, and a pause the interface cannot open yet is asked for again by every frame until it opens.
    @MainActor
    func testAPauseForALostControllerIsAskedForUntilItOpens() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0, refusing = true
        session.router.targets = await pausing(session, { pauses += 1 }, refusing: { refusing })
        session.facts.page = .panel(.settings)
        let pad = NSObject()
        pads.hold(pad, [.south: 1])
        run(session, 1)
        pads.disconnect(pad)
        run(session, 2)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(pauses, 0)

        session.facts.page = nil
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "closing a page other than the pause answers nothing")
        XCTAssertTrue(run(session, 3).allSatisfy { $0 != nil }, "while the pause cannot open, the frames go on")
        XCTAssertEqual(pauses, 3, "and each of them asks for it")
        refusing = false
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 4)
        XCTAssertEqual(session.facts.page, .menu)
        run(session, 2)
        XCTAssertEqual(pauses, 4)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
    }

    /// A request answered by going back to play leaves nothing behind: when the next controller goes and the interface
    /// cannot open the pause yet, that request stands, and every frame asks for a pause of its own until one opens.
    @MainActor
    func testALossAnsweredByGoingBackToPlayLeavesNothingBehindForTheNext() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0, refusing = false
        session.router.targets = await pausing(session, { pauses += 1 }, refusing: { refusing })
        let pad = NSObject(), other = NSObject()
        pads.hold(pad, [.south: 1])
        run(session, 1)
        pads.disconnect(pad)
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 1)
        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss)

        refusing = true
        pads.hold(other, [.south: 1])
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        pads.disconnect(other)
        XCTAssertTrue(run(session, 2).allSatisfy { $0 != nil }, "while the pause cannot open, the frames go on")
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "the pause left for the first loss is not this one's")
        XCTAssertEqual(session.hud.notices, [askForController])
        XCTAssertEqual(pauses, 3, "and each frame asks for this one's")
        refusing = false
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 4)
        XCTAssertEqual(session.facts.page, .menu)
        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss)
    }

    /// Once the pause has been in front of the player, going back to play answers the request from whichever page they
    /// leave: the pause itself, or the atlas they travel from. A controller taken up while the pause is up answers the
    /// loss of the one before, and the pause put up for that loss is not the pause for the next one.
    @MainActor
    func testGoingBackToPlayFromAnyPageOnceThePauseWasUpAnswersTheRequest() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        let pad = NSObject()
        pads.hold(pad, [.south: 1])
        run(session, 1)
        pads.disconnect(pad)
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(session.facts.page, .menu)

        session.facts.page = .journey
        run(session, 2)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "the atlas opened from the pause answers nothing")
        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss, "travelling from it back to play answers the request")
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(session.hud.notices, [])
        XCTAssertEqual(pauses, 1)

        // The player pauses with a controller, which goes while the pause is up; a second one taken up answers that.
        session.facts.page = .menu
        let second = NSObject(), third = NSObject()
        pads.hold(second, [.south: 1])
        run(session, 1)
        pads.disconnect(second)
        run(session, 1)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        pads.hold(third, [.east: 1])
        run(session, 1)
        XCTAssertNil(session.hub.controllerLoss)

        // The third goes in a page opened from the pause: that pause was not this loss's, so play pauses when the page
        // closes.
        session.facts.page = .panel(.settings)
        pads.disconnect(third)
        run(session, 1)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        session.facts.page = nil
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "a pause put up for another loss answers nothing")
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 2)
        XCTAssertEqual(session.facts.page, .menu)
        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss)
    }

    /// With no game to play there is no play to pause: the request stands, and play pauses for it once there is a game.
    @MainActor
    func testWithNoGameToPlayALostControllerPausesNothingUntilThereIsOne() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(facts: PlayFacts(), gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        let pad = NSObject()
        pads.hold(pad, [.south: 1])
        run(session, 1)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        pads.disconnect(pad)
        run(session, 3)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(session.hud.notices, [askForController])
        XCTAssertEqual(pauses, 0)

        session.facts.canPlay = true
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(session.facts.page, .menu)
    }

    /// A pause already up when the controller goes is the pause for it: leaving it answers the request, and play is not
    /// paused again.
    @MainActor
    func testAPauseAlreadyUpWhenTheControllerGoesIsThePauseForIt() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        session.facts.page = .menu
        let pad = NSObject()
        pads.hold(pad, [.south: 1])
        run(session, 1)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        pads.disconnect(pad)
        run(session, 2)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(session.hud.notices, [askForController])
        XCTAssertEqual(pauses, 0, "the pause is up already")

        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss, "leaving the pause that was up when it went answers it")
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(pauses, 0, "play is not paused again")
        XCTAssertNil(session.facts.page)
        XCTAssertEqual(session.hud.notices, [])
    }

    /// Only a pause in front of the player while the request stands answers it: not one they left before the controller
    /// went, and not one they were taken from because the save could not be written and the game could no longer be
    /// played. Play pauses for the request again once there is play.
    @MainActor
    func testOnlyAPauseSeenWhileTheRequestStandsAnswersIt() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        let pad = NSObject()
        session.facts.page = .menu
        session.facts.page = .journey
        pads.hold(pad, [.south: 1])
        run(session, 1)
        pads.disconnect(pad)
        run(session, 1)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        session.facts.page = nil
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "a pause left before it went is not its pause")
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(session.facts.page, .menu)

        session.facts = PlayFacts()
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "leaving play for the save's recovery is no answer")
        run(session, 2)
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(session.hud.notices, [askForController])
        session.facts = PlayFacts(canPlay: true)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss(), "nor is coming back to play from it")
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 2, "play pauses for it again")
        XCTAssertEqual(session.facts.page, .menu)
        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss)
    }

    /// Play pauses for a lost controller only once the scene itself is in front: a story over it, or the street
    /// conversation, holds play already, and the request stands until it is gone.
    @MainActor
    func testAStoryOrAConversationInFrontHoldsThePauseUntilTheSceneIsInFront() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        let pad = NSObject(), other = NSObject()

        // In the arena, a choice the player may not put aside.
        session.facts.story = .choice(dismissable: false)
        pads.hold(pad, [.south: 1])
        run(session, 1)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        pads.disconnect(pad)
        run(session, 3)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(session.hud.notices, [askForController])
        XCTAssertEqual(pauses, 0, "the choice holds play already")
        session.facts.story = .none
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(session.facts.page, .menu)
        session.facts.page = nil
        XCTAssertNil(session.hub.controllerLoss)

        // On the road, the conversation at the gate.
        try onTheRoad(session)
        session.facts.page = .streetConversation
        pads.hold(other, [.south: 1])
        run(session, 1)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)
        pads.disconnect(other)
        XCTAssertTrue(run(session, 3).allSatisfy { $0 != nil }, "the world goes on around the conversation")
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(pauses, 1)
        session.facts.page = nil
        XCTAssertNil(frame(session))
        XCTAssertEqual(pauses, 2)
        XCTAssertEqual(session.facts.page, .menu)
    }

    /// While the player is away from the window play is held and no pause opens; the first frame they are back pauses
    /// for the lost controller before anything moves.
    @MainActor
    func testAControllerLostWhileThePlayerIsAwayPausesOnceTheyAreBack() async throws {
        let pads = SyntheticGamepads()
        let session = makeSession(gamepads: pads)
        var pauses = 0
        session.router.targets = await pausing(session) { pauses += 1 }
        try onTheRoad(session)
        let pad = NSObject()
        pads.hold(pad, left: SIMD2(0, 1))
        run(session, 20)
        XCTAssertEqual(session.hub.activeDevice, .gamepad)

        var away = HostFocus.playing
        away.applicationActive = false
        run(session, 1, focus: away)
        let held = try soles(session), stepped = try steps(session)
        pads.disconnect(pad)
        run(session, 3, focus: away)
        XCTAssertEqual(session.hub.controllerLoss, ControllerLoss())
        XCTAssertEqual(session.hud.notices, [askForController])
        XCTAssertEqual(pauses, 0, "nothing opens while the player is away")
        XCTAssertNil(session.facts.page)

        XCTAssertNil(frame(session), "the first frame back is paused already")
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(session.facts.page, .menu)
        XCTAssertEqual(try soles(session), held)
        XCTAssertEqual(try steps(session), stepped)
    }

    // MARK: - What is in front of the scene

    /// A panel or a story choice over the play holds it from the next frame on, while the world behind it keeps
    /// moving and is drawn.
    @MainActor
    func testBehindAPanelOrAChoiceThePlayHoldsWhileTheWorldGoesOn() throws {
        let session = makeSession()
        try onTheRoad(session)
        run(session, 1)
        session.hub.keyDown(Key.w)
        run(session, 20)
        session.facts.page = .panel(.settings)
        XCTAssertEqual(session.mode.overlay, .translucent)
        XCTAssertEqual(session.hub.context, .menu)
        XCTAssertFalse(session.hub.pointer.isCaptured)
        let position = try soles(session), stepped = try steps(session), time = session.ambience.time
        let drawn = try run(session, 12).map { try XCTUnwrap($0) }
        XCTAssertEqual(try soles(session), position)
        XCTAssertEqual(try steps(session), stepped)
        XCTAssertEqual(drawn.map(\.ambienceSeconds), Array(repeating: Float(tick), count: 12))
        XCTAssertEqual(session.ambience.time, time + 12 * tick, accuracy: 1e-9)
        XCTAssertEqual(drawn.map(\.figure.position), Array(repeating: position, count: 12))
        XCTAssertEqual(session.renderState.arenaPhase, .hidden)

        // A story choice over the arena does the same.
        let arena = makeSession()
        run(arena, 1)
        XCTAssertEqual(arena.renderState.arenaPhase, .live)
        arena.facts.story = .choice(dismissable: true)
        XCTAssertEqual(arena.renderState.arenaPhase, .held)
        let figure = arena.renderState.character3DPosition, wind = arena.renderState.windPhase
        let behind = try run(arena, 12).map { try XCTUnwrap($0) }
        XCTAssertEqual(behind.map(\.figure.position), Array(repeating: figure, count: 12))
        XCTAssertNotEqual(arena.renderState.windPhase, wind)
    }

    /// Pages that hide the world, the rental room and the title hold everything and draw nothing, even when a
    /// picture is asked for. The request is answered once the world shows again.
    @MainActor
    func testWhatHidesTheWorldHoldsItAndDrawsNothing() throws {
        let session = makeSession()
        try onTheRoad(session)
        run(session, 1)
        let hiding = [GamePage.menu, .journey, .keepsake, .rentalReplay].map { PlayFacts(canPlay: true, page: $0) }
            + [PlayFacts(canPlay: true, story: .rental(dismissable: true)), PlayFacts()]
        for facts in hiding {
            session.facts = facts
            XCTAssertEqual(session.mode.overlay, .opaque, "\(facts)")
            let time = session.ambience.time, position = try soles(session)
            session.requestPresentation()
            XCTAssertTrue(run(session, 5).allSatisfy { $0 == nil }, "\(facts)")
            XCTAssertEqual(session.ambience.time, time, "\(facts)")
            XCTAssertEqual(try soles(session), position, "\(facts)")
        }
        session.facts = PlayFacts(canPlay: true)
        var away = HostFocus.playing
        away.windowKey = false
        XCTAssertNotNil(frame(session, focus: away), "the picture asked for behind the page")
        XCTAssertNil(frame(session, focus: away))
        XCTAssertNotNil(frame(session))
    }

    /// The rental room takes the arena's place: its frames draw nothing and leave the arena's camera unmade, and its
    /// way out still reaches the interface.
    @MainActor
    func testTheRentalRoomDrawsNothingAndItsWayOutReachesTheInterface() async throws {
        let session = makeSession()
        var exits = 0
        session.router.targets = await countingExits(session) { exits += 1 }
        session.facts.story = .rental(dismissable: true)
        XCTAssertEqual(session.mode.scene, .room)
        XCTAssertEqual(session.renderState.arenaPhase, .held)
        XCTAssertTrue(session.hub.keyDown(Key.escape))
        XCTAssertNil(frame(session))
        XCTAssertEqual(exits, 1)
        XCTAssertNil(session.arena)
    }

    /// An exit taken during a frame changes the input at once; play holds from the next frame.
    @MainActor
    func testAnExitTakenDuringAFrameHoldsPlayFromTheNextOne() async throws {
        let session = makeSession()
        try onTheRoad(session)
        session.router.targets = LegacyActionRouter.Targets(
            state: session.renderState, game: await makePlayableGame(for: self),
            back: { [unowned session] in session.facts.page = .menu })
        run(session, 1)
        session.hub.keyDown(Key.w)
        run(session, 10)
        let before = try soles(session)
        session.hub.keyDown(Key.escape)
        XCTAssertNotNil(frame(session), "the frame that took the exit was already under way")
        XCTAssertNotEqual(try soles(session), before)
        XCTAssertEqual(session.facts.page, .menu)
        XCTAssertEqual(session.hub.context, .menu)
        XCTAssertFalse(session.hub.pointer.isCaptured)
        let held = try soles(session)
        XCTAssertNil(frame(session))
        XCTAssertEqual(try soles(session), held)
    }

    // MARK: - Time and numbers

    /// One clock runs the frames, the world's ambience and the picture: frames are counted from one, each lasts what
    /// the display measured, and a stall moves neither the ambience nor the weather. The arena is seen through its
    /// own lens out to a hundred metres, in its own light.
    @MainActor
    func testOneClockRunsTheFramesAndTheAmbienceAndAStallMovesNeither() throws {
        let session = makeSession()
        let state = session.renderState
        let light = RenderState.GodRayRenderState(enabled: true, lightPosition01: SIMD2(0.3, 0.1))
        state.godRayState = light
        let calm = state.windPhase
        let first = try XCTUnwrap(session.runFrame(interval: tick, focus: .playing))
        XCTAssertEqual(first.ordinal, 1)
        XCTAssertEqual(first.interval, tick)
        XCTAssertEqual(first.ambienceSeconds, Float(tick))
        XCTAssertEqual(first.ambienceTime, tick)
        XCTAssertGreaterThan(state.windPhase, calm)
        XCTAssertEqual(first.camera.fieldOfView, OrbitCameraRig.fieldOfView)
        XCTAssertEqual(first.projection, try CameraProjection(near: 0.1, far: 100))
        XCTAssertNil(first.scene)
        XCTAssertEqual(first.godRays, light)
        XCTAssertFalse(first.reduceMotion)
        XCTAssertEqual(first.figure, WorldFrame.Figure(position: state.character3DPosition, facing: state.character3DYawRadians,
                                                       ground: state.character3DGroundY))

        let blown = state.windPhase
        let second = try XCTUnwrap(session.runFrame(interval: 0.02, focus: .playing))
        XCTAssertEqual(second.ordinal, 2)
        XCTAssertEqual(second.interval, 0.02)
        XCTAssertEqual(second.ambienceSeconds, 0.02)
        XCTAssertEqual(second.ambienceTime, first.ambienceTime + 0.02)
        XCTAssertGreaterThan(state.windPhase, blown)

        let gusted = state.windPhase
        let stalled = try XCTUnwrap(session.runFrame(interval: 1, focus: .playing))
        XCTAssertEqual(stalled.ordinal, 3)
        XCTAssertEqual(stalled.interval, 1)
        XCTAssertEqual(stalled.ambienceSeconds, 0)
        XCTAssertEqual(stalled.ambienceTime, second.ambienceTime)
        XCTAssertEqual(state.windPhase, gusted)
    }

    /// Frame lengths that are not durations, and pointer travel or wheel turns that are not numbers, move nothing:
    /// the traveller, the simulation clock, the ambience and the camera stay exactly where they were.
    @MainActor
    func testWhatIsNotANumberMovesNothing() throws {
        let session = makeSession()
        try onTheRoad(session)
        run(session, 1)
        // The jump made by taking the pointer.
        session.hub.pointerMoved(by: .zero)
        session.hub.keyDown(Key.w)
        session.hub.keyDown(Key.d)
        let last = try XCTUnwrap(run(session, 20).last ?? nil)
        let position = try soles(session), stepped = try steps(session), time = session.ambience.time
        for interval in [Double.nan, -.infinity, .infinity, -tick] {
            let drawn = try XCTUnwrap(session.runFrame(interval: interval, focus: .playing), "\(interval)")
            XCTAssertEqual(try soles(session), position, "\(interval)")
            XCTAssertEqual(try steps(session), stepped, "\(interval)")
            XCTAssertEqual(session.ambience.time, time, "\(interval)")
            XCTAssertEqual(drawn.ambienceSeconds, 0, "\(interval)")
            XCTAssertEqual(drawn.figure, last.figure, "the picture stands")
            XCTAssertEqual(drawn.camera, last.camera, "the picture stands")
        }

        let camera = try XCTUnwrap(session.visit).stage.simulation.camera
        for _ in 0..<3 {
            session.hub.pointerMoved(by: SIMD2(.nan, .infinity))
            session.hub.pointerMoved(by: SIMD2(-.infinity, .nan))
            session.hub.scrolled(by: .nan)
            session.hub.scrolled(by: -.infinity)
            run(session, 1)
            let now = try XCTUnwrap(session.visit).stage.simulation.camera
            XCTAssertTrue(now.azimuth.isFinite)
            XCTAssertEqual(now.azimuth.bitPattern, camera.azimuth.bitPattern)
            XCTAssertEqual(now.elevation.bitPattern, camera.elevation.bitPattern)
            XCTAssertEqual(now.arm.bitPattern, camera.arm.bitPattern)
        }
        XCTAssertGreaterThan(try steps(session), stepped, "the keys still walk")
    }

    // MARK: - Keys

    /// The walking keys move her against the lens behind her: forward away from it, sideways across it, both at once
    /// diagonally. While she only walks, the sprint key changes nothing, however long it is held. None of it leaves
    /// the road.
    @MainActor
    func testTheWalkingKeysMoveHerAgainstTheLens() async throws {
        let session = makeSession()
        try onTheRoad(session)
        var exits = 0
        session.router.targets = await countingExits(session) { exits += 1 }
        run(session, 1)
        let lens = try camera(session).azimuth
        func assertFacing(_ x: Float, _ y: Float, _ message: String, line: UInt = #line) throws {
            XCTAssertEqual(wrapped(try facing(session) - (atan2(x, y) - lens)), 0, accuracy: 1e-4, message, line: line)
        }
        session.hub.keyDown(Key.w)
        run(session, 30)
        try assertFacing(0, 1, "straight away from the lens")
        session.hub.keyDown(Key.d)
        run(session, 30)
        try assertFacing(1, 1, "forward and to the right at once")
        session.hub.keyUp(Key.w)
        run(session, 30)
        try assertFacing(1, 0, "across the lens")
        session.hub.keyUp(Key.d)
        session.hub.keyDown(Key.down)
        session.hub.keyDown(Key.left)
        run(session, 60)
        try assertFacing(-1, -1, "back towards the lens and to the left")
        session.hub.keyUp(Key.down)
        session.hub.keyUp(Key.left)
        run(session, 30)
        let rested = try soles(session)
        run(session, 10)
        XCTAssertEqual(try soles(session), rested, "no key, no walking")
        XCTAssertEqual(try camera(session).azimuth, lens, "the keys never turn the lens")
        XCTAssertEqual(exits, 0)

        // While she only walks, holding the sprint key changes nothing, for as long as it is held.
        let walking = makeSession(), hurrying = makeSession()
        for road in [walking, hurrying] {
            try onTheRoad(road)
            run(road, 1)
            road.hub.keyDown(Key.w)
        }
        let spawn = try soles(walking)
        hurrying.hub.modifierChanged(Key.shift, .pressed)
        for _ in 0..<120 {
            run(walking, 1)
            run(hurrying, 1)
        }
        XCTAssertLessThan(try soles(walking).z, spawn.z - 1)
        XCTAssertEqual(try soles(hurrying), try soles(walking))
    }

    /// On the road, each way out reaches the interface through the session's frames: talking, the atlas, the
    /// settings and the menu.
    @MainActor
    func testTheRoadsWaysOutReachTheInterfaceThroughItsFrames() async throws {
        let session = makeSession()
        try onTheRoad(session)
        var taken: [String] = []
        session.router.targets = LegacyActionRouter.Targets(
            state: session.renderState, game: await makePlayableGame(for: self), allowsAtlas: { true },
            back: { taken.append("back") }, journey: { taken.append("journey") }, interact: { taken.append("interact") },
            panel: { taken.append($0 == .settings ? "settings" : "another panel") },
            advanceConversation: { taken.append("advance") })
        run(session, 1)
        XCTAssertEqual(session.renderState.arenaPhase, .hidden)
        for code in [Key.f, Key.m, Key.comma, Key.escape] {
            session.hub.keyDown(code)
            run(session, 1)
            session.hub.keyUp(code)
            run(session, 1)
        }
        XCTAssertEqual(taken, ["interact", "journey", "settings", "back"])
    }

    /// Behind a panel the road holds and hears only the way out: walking, the mouse, the wheel, the sprint key,
    /// talking, the atlas, the settings and the recentre key change nothing.
    @MainActor
    func testBehindAPanelTheRoadHearsOnlyTheWayOut() async throws {
        let session = makeSession()
        try onTheRoad(session)
        var backs = 0, others = 0
        session.router.targets = LegacyActionRouter.Targets(
            state: session.renderState, game: await makePlayableGame(for: self), allowsAtlas: { true },
            back: { backs += 1 }, journey: { others += 1 }, interact: { others += 1 }, panel: { _ in others += 1 },
            advanceConversation: { others += 1 })
        run(session, 1)
        session.hub.pointerMoved(by: .zero)
        session.facts.page = .panel(.settings)
        let position = try soles(session), lens = try camera(session)
        session.hub.keyDown(Key.w)
        session.hub.modifierChanged(Key.shift, .pressed)
        session.hub.pointerMoved(by: SIMD2(30, 30))
        session.hub.scrolled(by: 2)
        for code in [Key.f, Key.m, Key.comma, Key.q] { session.hub.keyDown(code) }
        run(session, 10)
        XCTAssertEqual(try soles(session), position)
        XCTAssertEqual(try camera(session).azimuth.bitPattern, lens.azimuth.bitPattern)
        XCTAssertEqual(try camera(session).elevation.bitPattern, lens.elevation.bitPattern)
        XCTAssertEqual(try camera(session).arm.bitPattern, lens.arm.bitPattern)
        XCTAssertEqual(try camera(session).pose, lens.pose)
        XCTAssertEqual(others, 0)
        XCTAssertEqual(backs, 0)
        session.hub.keyDown(Key.escape)
        run(session, 2)
        XCTAssertEqual(backs, 1)
        XCTAssertEqual(others, 0)
    }

    /// Either key of a movement pair walks, and a key pressed while a page was in front never does, with or without
    /// an explicit release.
    @MainActor
    func testEitherKeyOfAPairWalksAndNoKeyPressedInAPageEverDoes() throws {
        func road() throws -> PlaySession {
            let session = makeSession()
            try onTheRoad(session)
            run(session, 1)
            return session
        }
        // W down, Up down, W up: the arrow carries on what W started, straight away from the lens behind her.
        let aliases = try road(), plain = try road()
        let spawn = try soles(aliases)
        aliases.hub.keyDown(Key.w)
        aliases.hub.keyDown(Key.up)
        aliases.hub.keyUp(Key.w)
        plain.hub.keyDown(Key.w)
        run(aliases, 20)
        run(plain, 20)
        XCTAssertEqual(try soles(aliases), try soles(plain))
        let travel = try soles(aliases) - spawn
        XCTAssertLessThan(travel.z, -0.2)
        XCTAssertEqual(travel.x, 0, accuracy: 1e-6)

        // A page opens while the arrow is still down, and the arrow is pressed again in the page.
        for session in [aliases, plain] {
            session.hub.releaseAll()
            session.facts.page = .menu
        }
        aliases.hub.keyDown(Key.up)
        for session in [aliases, plain] {
            XCTAssertNil(frame(session))
            session.facts.page = nil
            session.hub.keyDown(Key.d)
            run(session, 30)
        }
        XCTAssertEqual(try soles(aliases), try soles(plain), "the arrow pressed in the page does not walk")
        XCTAssertEqual(try facing(aliases), .pi / 2, accuracy: 1e-4, "she walks to the right of the lens")

        // Without the explicit release the page's own context keeps the old press out as well.
        aliases.hub.keyUp(Key.d)
        aliases.hub.keyUp(Key.up)
        aliases.hub.keyDown(Key.w)
        run(aliases, 20)
        XCTAssertEqual(try facing(aliases), 0, accuracy: 1e-4)
        aliases.facts.page = .menu
        XCTAssertNil(frame(aliases))
        aliases.facts.page = nil
        run(aliases, 30)
        let rested = try soles(aliases)
        run(aliases, 20)
        XCTAssertEqual(try soles(aliases), rested, "held through a page, and silent until pressed again")
    }

    @MainActor
    func testLosingTheMainWindowLetsGoOfEveryKeyAndAPagesKeysNeverReachTheRoad() async throws {
        let session = makeSession()
        try onTheRoad(session)
        var backs = 0
        session.router.targets = LegacyActionRouter.Targets(state: session.renderState, game: await makePlayableGame(for: self),
                                                            back: { backs += 1 })
        run(session, 1)
        for code in [Key.w, Key.d, Key.up, Key.right] { session.hub.keyDown(code) }
        session.hub.modifierChanged(Key.shift, .pressed)
        run(session, 30)
        XCTAssertEqual(try facing(session), .pi / 4, accuracy: 1e-4, "both pairs walk, diagonally")

        var away = HostFocus.playing
        away.windowMain = false
        XCTAssertNil(frame(session, focus: away))
        let held = try soles(session)
        run(session, 30)
        let rested = try soles(session)
        run(session, 10)
        XCTAssertEqual(try soles(session), rested, "keys that stayed down while the window was away are not held")
        XCTAssertLessThan(simd_distance(rested, held), 0.1)

        // Up, Return and Escape in a page; the page closes with all three still down.
        session.facts.page = .menu
        for code in [Key.up, Key.enter, Key.escape] { session.hub.keyDown(code) }
        XCTAssertNil(frame(session))
        XCTAssertEqual(backs, 1)
        session.facts.page = nil
        run(session, 3)
        XCTAssertEqual(try soles(session), rested, "the arrow held from the page does not walk")
        XCTAssertEqual(backs, 1, "Escape held from the page does not pause the road")
    }

    // MARK: - The road's camera

    /// The mouse turns the view and tilts it, the wheel moves the camera in and out, and the recentre key or the
    /// middle button brings it round behind her again, at its resting tilt, leaving the distance the wheel chose.
    @MainActor
    func testTheMouseTurnsTheViewAndTheWheelMovesTheCamera() throws {
        let session = makeSession()
        try onTheRoad(session)
        run(session, 1)
        // The jump made by taking the pointer.
        session.hub.pointerMoved(by: .zero)
        let start = try camera(session)
        XCTAssertEqual(start.azimuth, wrapped(-(try facing(session))), "behind her")

        // To the right and away from the player: the view turns right and tilts up.
        session.hub.pointerMoved(by: SIMD2(40, 25))
        run(session, 1)
        XCTAssertEqual(try camera(session).azimuth, start.azimuth - 40 * 0.0035, accuracy: 1e-5)
        XCTAssertEqual(try camera(session).elevation, start.elevation - 25 * 0.0028, accuracy: 1e-6)
        run(session, 1)
        XCTAssertEqual(try camera(session).azimuth, start.azimuth - 40 * 0.0035, accuracy: 1e-5, "one movement, one turn")
        session.hub.pointerMoved(by: SIMD2(-10, -50))
        run(session, 1)
        XCTAssertEqual(try camera(session).azimuth, start.azimuth - 30 * 0.0035, accuracy: 1e-5)
        XCTAssertEqual(try camera(session).elevation, start.elevation + 25 * 0.0028, accuracy: 1e-6)

        // One notch towards the traveller, then two away.
        session.hub.scrolled(by: 1)
        run(session, 1)
        XCTAssertEqual(try camera(session).arm, start.arm * exp(-OrbitCameraRig.zoomPerNotch), accuracy: 1e-5)
        session.hub.scrolled(by: -2)
        run(session, 1)
        let reach = start.arm * exp(OrbitCameraRig.zoomPerNotch)
        XCTAssertEqual(try camera(session).arm, reach, accuracy: 1e-5)

        // Q brings the camera round behind her within the recentre time; so does the middle button.
        session.hub.keyDown(Key.q)
        run(session, 1)
        session.hub.keyUp(Key.q)
        run(session, Int((Double(OrbitCameraRig.recentreSeconds) / tick).rounded(.up)))
        XCTAssertEqual(try camera(session).azimuth, start.azimuth)
        XCTAssertEqual(try camera(session).elevation, OrbitCameraRig.defaultElevation)
        XCTAssertEqual(try camera(session).arm, reach, accuracy: 1e-5, "the distance stays where the wheel left it")
        session.hub.pointerMoved(by: SIMD2(8, 0))
        run(session, 1)
        XCTAssertEqual(try camera(session).azimuth, start.azimuth - 8 * 0.0035, accuracy: 1e-5)
        session.hub.mouseDown(.middle)
        run(session, 1)
        session.hub.mouseUp(.middle)
        run(session, Int((Double(OrbitCameraRig.recentreSeconds) / tick).rounded(.up)))
        XCTAssertEqual(try camera(session).azimuth, start.azimuth)
    }

    /// A frame with nothing new changes nothing on the road: she stands where she stood, no foot lands, the picture
    /// stays as it was, and nothing is published.
    @MainActor
    func testAFrameWithNothingNewChangesNothingOnTheRoad() throws {
        let footsteps = RecordingFootsteps()
        let session = makeSession(footsteps: footsteps)
        try onTheRoad(session)
        let first = try XCTUnwrap(frame(session))
        let stage = try XCTUnwrap(session.visit).stage
        var publishes = 0
        let watch = session.objectWillChange.sink { publishes += 1 }
        let drawn = try run(session, 30).map { try XCTUnwrap($0) }
        watch.cancel()
        let now = try XCTUnwrap(session.visit).stage
        XCTAssertEqual(now.simulation.motor.position, stage.simulation.motor.position)
        XCTAssertEqual(now.simulation.motor.facing.bitPattern, stage.simulation.motor.facing.bitPattern)
        XCTAssertEqual(now.simulation.camera.pose, stage.simulation.camera.pose)
        XCTAssertEqual(footsteps.heard, [])
        XCTAssertTrue(drawn.allSatisfy { $0.figure == first.figure && $0.camera == first.camera })
        XCTAssertEqual(publishes, 0)
    }

    // MARK: - The road

    /// Every foot that lands on the road is heard in the frame it lands in, once and in order, on the ground it lands
    /// on: the sink hears exactly what the simulation reports. Nothing is heard while the road is held.
    @MainActor
    func testEveryFootThatLandsOnTheRoadIsHeardInItsFrameOnItsGround() throws {
        let footsteps = RecordingFootsteps()
        let session = makeSession(footsteps: footsteps)
        let route = try CangyunWalkRoute.load(.pingxi)
        let gate = CangyunWalkPoint(x: -0.18, distance: route.townEntrance)
        try onTheRoad(session, at: CangyunWalkCheckpoint(route: .pingxi, point: route.move(from: gate, by: SIMD2(0, -1.5)),
                                                         facing: 0))
        run(session, 1)
        XCTAssertEqual(footsteps.heard, [])
        session.hub.keyDown(Key.w)
        var landed: [Footstep] = []
        for frame in 0..<180 {
            let before = footsteps.heard.count
            run(session, 1)
            let stage = try XCTUnwrap(session.visit).stage
            let heard = footsteps.heard[before...]
            XCTAssertEqual(heard.map(\.footstep), stage.shown.footsteps, "frame \(frame)")
            XCTAssertTrue(heard.allSatisfy { $0.ground == stage.ground }, "frame \(frame)")
            landed += stage.shown.footsteps
        }
        XCTAssertEqual(footsteps.heard.map(\.footstep), landed)
        XCTAssertGreaterThanOrEqual(landed.count, 5)
        XCTAssertEqual(landed.map(\.foot), landed.indices.map { $0.isMultiple(of: 2) ? .right : .left })
        XCTAssertTrue(landed.allSatisfy { $0.speed > 0 })
        XCTAssertEqual(footsteps.heard.first?.ground, .soil, "before the gate, the forest floor")
        XCTAssertEqual(footsteps.heard.last?.ground, .stone, "past it, the town's paving")

        // Held behind the pause with forward still down, she lands no foot; played again with forward pressed anew,
        // she walks on from the foot she stopped on and is heard, no foot twice: her feet go on taking turns.
        let heard = footsteps.heard
        session.facts.page = .menu
        run(session, 60)
        XCTAssertEqual(footsteps.heard, heard)
        session.facts.page = nil
        session.hub.keyUp(Key.w)
        session.hub.keyDown(Key.w)
        run(session, 60)
        XCTAssertGreaterThan(footsteps.heard.count, heard.count)
        let feet = footsteps.heard.map(\.footstep.foot)
        XCTAssertEqual(feet, feet.indices.map { $0.isMultiple(of: 2) ? .right : .left })

        // At a hundred and twenty frames a second, one step to a frame rather than two, every foot is heard in its frame
        // just the same.
        for frame in 0..<120 {
            let before = footsteps.heard.count
            _ = session.runFrame(interval: tick / 2, focus: .playing)
            let stage = try XCTUnwrap(session.visit).stage
            XCTAssertEqual(stage.shown.steps, 1, "frame \(frame)")
            XCTAssertEqual(footsteps.heard[before...].map(\.footstep), stage.shown.footsteps, "frame \(frame)")
        }
        let walked = footsteps.heard.map(\.footstep.foot)
        XCTAssertGreaterThan(walked.count, feet.count)
        XCTAssertEqual(walked, walked.indices.map { $0.isMultiple(of: 2) ? .right : .left })
    }

    /// A step is heard as its ground's recording, the forest floor's on soil and the paving's on stone, and both
    /// recordings ship with the game.
    @MainActor
    func testAStepOnEachGroundPlaysThatGroundsRecording() {
        XCTAssertEqual(AudioService.step(on: .soil), .soilStep)
        XCTAssertEqual(AudioService.step(on: .stone), .stoneStep)
        for (ground, recording) in [(Ground.soil, "walk_earth"), (.stone, "walk_stone")] {
            let recordings = AudioService.recordings(of: AudioService.step(on: ground))
            XCTAssertEqual(recordings.map(\.name), [recording], "\(ground)")
            XCTAssertEqual(recordings.map(\.ext), ["wav"], "\(ground)")
            XCTAssertNotNil(AppResources.bundle.url(forResource: recording, withExtension: "wav"), "\(ground)")
        }
    }

    /// The road shows her as the simulation has her: every frame her rig is posed from that frame's traveller and gaze
    /// at the ambience's time, standing at first, walking once she walks, and turned to look in a conversation.
    @MainActor
    func testTheRoadPosesHerRigFromEachFramesTravellerAndGaze() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        session.renderState.initialize3DCharacter(with: device)
        let player = try XCTUnwrap(session.renderState.character3DRenderer?.authoredRigPlayer)
        let reference = try CharacterRigPlayer(rig: player.rig, device: device)
        func posedAsShown() throws -> Bool {
            let shown = try XCTUnwrap(session.visit).stage.shown
            reference.show(time: session.ambience.time, traveller: shown.traveller, gaze: shown.gaze)
            return Data(bytes: player.buffer.contents(), count: player.buffer.length)
                == Data(bytes: reference.buffer.contents(), count: reference.buffer.length)
        }
        func shown() throws -> PlayFrame { try XCTUnwrap(session.visit).stage.shown }
        try onTheRoad(session)
        run(session, 1)
        XCTAssertEqual(try shown().traveller.travelWeight, 0)
        XCTAssertTrue(try posedAsShown(), "standing")

        session.hub.keyDown(Key.w)
        for frame in 0..<60 {
            run(session, 1)
            XCTAssertTrue(try posedAsShown(), "walking, frame \(frame)")
        }
        XCTAssertEqual(try shown().traveller.travelWeight, 1)
        session.hub.keyUp(Key.w)
        run(session, 60)
        XCTAssertEqual(try shown().traveller.travelWeight, 0)
        XCTAssertTrue(try posedAsShown(), "standing again")

        session.conversationGlance = SIMD2(0.3, 0.05)
        session.facts.page = .streetConversation
        XCTAssertEqual(session.hub.context, .dialogue)
        run(session, 60)
        XCTAssertEqual(try shown().gaze.total.x, 0.3, accuracy: 0.02, "she turns to her right to look")
        XCTAssertTrue(try posedAsShown(), "looking")
        session.facts.page = nil
        run(session, 120)
        XCTAssertEqual(try shown().gaze.total.x, 0, accuracy: 1e-3, "and back ahead once it is over")
        XCTAssertTrue(try posedAsShown(), "looking ahead again")
    }

    /// Nothing records that the conversation took place: the offer depends only on where the traveller stands,
    /// and it is withdrawn while the conversation runs.
    @MainActor
    func testTheGateConversationIsOfferedAgainEveryTimeItEnds() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let route = try CangyunWalkRoute.load(.pingxi)
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        let session = makeSession()
        session.renderState.initialize3DCharacter(with: device)
        try session.enterWorld(route, scene: scene, checkpoint: nil)
        run(session, 1)
        XCTAssertFalse(session.hud.canTalkAtGate, "the road outside the town")
        XCTAssertEqual(session.hud.location, "平西镇外树林")
        XCTAssertTrue(session.hud.onTheRoad)
        XCTAssertFalse(try XCTUnwrap(session.visit).stage.isInTown)

        let gate = CangyunWalkPoint(x: -0.18, distance: route.townEntrance)
        let inside = route.move(from: gate, by: SIMD2(0, 0.5))
        XCTAssertGreaterThan(inside.distance, route.townEntrance)
        try session.enterWorld(route, scene: scene, checkpoint: CangyunWalkCheckpoint(route: .pingxi, point: inside, facing: 0))
        run(session, 1)
        XCTAssertTrue(session.hud.canTalkAtGate)
        XCTAssertEqual(session.hud.location, "平西镇街口")
        XCTAssertTrue(try XCTUnwrap(session.visit).stage.isInTown)

        let position = try soles(session)
        for round in 1...3 {
            session.facts.page = .streetConversation
            XCTAssertEqual(session.hub.context, .dialogue)
            XCTAssertTrue(run(session, 30).allSatisfy { $0 != nil }, "the conversation is drawn")
            XCTAssertFalse(session.hud.canTalkAtGate, "during conversation \(round)")
            session.facts.page = nil
            run(session, 1)
            XCTAssertTrue(session.hud.canTalkAtGate, "after conversation \(round)")
        }
        XCTAssertEqual(try soles(session), position, "she stood where she was")
    }

    /// The arena waits, hidden, while the road is walked, and is found exactly as it was left.
    @MainActor
    func testTheRoadLeavesTheArenaExactlyAsItWas() async throws {
        struct Arena: Equatable {
            let position: SIMD3<Float>, facing: Float, ground: Float, grounded: Bool, steering: SIMD2<Float>
            let dummy: RenderState.CombatDummyState, beast: RenderState.CombatEnemyState, health: Int32
            let light: RenderState.GodRayRenderState, view: Float

            @MainActor init(_ state: RenderState) {
                position = state.character3DPosition
                facing = state.character3DYawRadians
                ground = state.character3DGroundY
                grounded = state.character3DIsGrounded
                steering = state.moveInput
                dummy = state.combatDummy
                beast = state.combatEnemy
                health = state.playerCombatHP
                light = state.godRayState
                view = state.arenaViewAzimuth
            }
        }
        let session = makeSession()
        let state = session.renderState
        session.router.targets = LegacyActionRouter.Targets(state: state, game: await makePlayableGame(for: self))
        state.godRayState.enabled = true
        run(session, 1)
        // Turn the arena's camera away from where it opened.
        session.hub.pointerMoved(by: .zero)
        session.hub.pointerMoved(by: SIMD2(30, 0))
        run(session, 1)
        let before = Arena(state), azimuth = try XCTUnwrap(session.arena).azimuth
        XCTAssertNotEqual(azimuth, .pi)

        try onTheRoad(session)
        XCTAssertEqual(state.arenaPhase, .hidden)
        let scene = try XCTUnwrap(session.scene)
        session.hub.keyDown(Key.w)
        session.hub.modifierChanged(Key.shift, .pressed)
        session.hub.pointerMoved(by: SIMD2(40, 10))
        session.hub.scrolled(by: 1)
        let drawn = try run(session, 120).map { try XCTUnwrap($0) }
        XCTAssertTrue(drawn.allSatisfy { !$0.godRays.enabled }, "the road's meshes carry their own light")
        XCTAssertTrue(drawn.allSatisfy { $0.projection == .outdoor })
        XCTAssertTrue(drawn.allSatisfy { $0.scene?.vertices === scene.vertices })
        for page in [GamePage.panel(.settings), .streetConversation, .menu] {
            session.facts.page = page
            run(session, 5)
            XCTAssertEqual(state.arenaPhase, .hidden, "\(page)")
        }
        session.facts.page = nil
        run(session, 5)
        XCTAssertEqual(Arena(state), before)

        XCTAssertNotNil(session.leaveWorld())
        XCTAssertNil(session.scene)
        XCTAssertEqual(state.arenaPhase, .live)
        XCTAssertEqual(Arena(state), before)
        let back = try XCTUnwrap(frame(session))
        XCTAssertNil(back.scene)
        XCTAssertTrue(back.godRays.enabled)
        XCTAssertEqual(back.projection, try CameraProjection(near: 0.1, far: 100))
        XCTAssertEqual(back.figure.position, before.position)
        XCTAssertEqual(session.arena?.azimuth, azimuth)
    }

    /// A scene pack that arrives while the road is shown changes neither the road's scene nor its light.
    @MainActor
    func testALatePackChangesNeitherTheRoadsSceneNorItsLight() async throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        try onTheRoad(session)
        let scene = try XCTUnwrap(session.scene)
        // The renderer owns the textures; the state only refers to them.
        let textures = TextureManager(device: device)
        defer { withExtendedLifetime(textures) {} }
        let load = try XCTUnwrap(session.renderState.loadScenePackIfAvailable(textureManager: textures))
        await load.value
        XCTAssertNil(session.renderState.lastPackReloadTime)
        let drawn = try XCTUnwrap(frame(session))
        XCTAssertTrue(drawn.scene?.vertices === scene.vertices)
        XCTAssertTrue(session.scene?.vertices === scene.vertices)
        XCTAssertFalse(drawn.godRays.enabled)
    }

    @MainActor
    func testTheRoadIsLeftWithWhereSheStoodAndEnteredThereAgain() throws {
        let session = makeSession()
        XCTAssertNil(session.walkCheckpoint)
        XCTAssertNil(session.leaveWorld(), "there is no road to leave")
        try onTheRoad(session)
        run(session, 1)
        session.hub.keyDown(Key.w)
        run(session, 30)
        let checkpoint = try XCTUnwrap(session.walkCheckpoint)
        let position = try soles(session)
        XCTAssertEqual(session.leaveWorld(), checkpoint)
        XCTAssertNil(session.visit)
        XCTAssertNil(session.walkCheckpoint)
        try onTheRoad(session, at: checkpoint)
        XCTAssertEqual(try soles(session), position)
        XCTAssertEqual(session.walkCheckpoint, checkpoint)
    }

    /// A place off the road is refused before anything changes: from the arena, and from the road.
    @MainActor
    func testAPlaceOffTheRoadIsRefusedAndChangesNothing() throws {
        let session = makeSession()
        run(session, 1)
        let offRoute = CangyunWalkCheckpoint(route: .pingxi, point: CangyunWalkPoint(x: 40, distance: 0), facing: 0)
        func assertRefused(line: UInt = #line) {
            XCTAssertThrowsError(try onTheRoad(session, at: offRoute), line: line) { error in
                guard case CangyunWalkRoute.RouteError.invalidCheckpoint(.pingxi)? = error as? CangyunWalkRoute.RouteError
                else { return XCTFail("\(error)", line: line) }
            }
        }
        assertRefused()
        XCTAssertFalse(session.onTheRoad)
        XCTAssertEqual(session.mode.scene, .arena)
        XCTAssertEqual(session.renderState.arenaPhase, .live)

        try onTheRoad(session)
        session.hub.keyDown(Key.w)
        run(session, 30)
        let checkpoint = try XCTUnwrap(session.walkCheckpoint)
        assertRefused()
        XCTAssertEqual(session.walkCheckpoint, checkpoint, "still where she stood")
        XCTAssertEqual(session.mode.scene, .world)
        XCTAssertEqual(session.renderState.arenaPhase, .hidden)
    }

    // MARK: - The arena

    @MainActor
    func testTheArenaOpensInFrontAndIsSteeredAgainstItsOwnCamera() async throws {
        let session = makeSession()
        let state = session.renderState
        session.router.targets = LegacyActionRouter.Targets(state: state, game: await makePlayableGame(for: self))
        let first = try XCTUnwrap(frame(session))
        XCTAssertEqual(state.arenaPhase, .live)
        XCTAssertNil(first.scene)
        XCTAssertEqual(first.projection, try CameraProjection(near: 0.1, far: 100))
        XCTAssertEqual(first.camera.fieldOfView, OrbitCameraRig.fieldOfView)
        XCTAssertEqual(session.arena?.azimuth, .pi)
        XCTAssertEqual(state.arenaViewAzimuth, .pi)
        XCTAssertLessThan(first.camera.eye.z, state.character3DPosition.z - 3, "in front of her")
        XCTAssertEqual(session.hud.location, "演武场")
        XCTAssertFalse(session.hud.onTheRoad)

        // The mouse turns the arena's camera; the wheel belongs to the road.
        session.hub.pointerMoved(by: .zero)
        session.hub.pointerMoved(by: SIMD2(20, 0))
        session.hub.scrolled(by: 3)
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(state.arenaViewAzimuth, .pi - 20 * 0.0035, accuracy: 1e-5)
        XCTAssertEqual(session.arena?.azimuth, state.arenaViewAzimuth)
        XCTAssertEqual(session.arena?.rig.arm, OrbitCameraRig.defaultArm)

        // W walks her straight away from that camera.
        let start = state.character3DPosition
        session.hub.keyDown(Key.w)
        run(session, 30)
        let travel = SIMD2(state.character3DPosition.x - start.x, state.character3DPosition.z - start.z)
        let away = SIMD2(-sin(state.arenaViewAzimuth), -cos(state.arenaViewAzimuth))
        XCTAssertGreaterThan(simd_dot(travel, away), 0.3)
        XCTAssertEqual(simd_length(travel - simd_dot(travel, away) * away), 0, accuracy: 1e-3)

        // Both keys of a diagonal steer at unit length, and steering or time that is not a number moves nothing.
        session.hub.keyDown(Key.d)
        run(session, 1)
        XCTAssertEqual(simd_length(state.moveInput), 1, accuracy: 1e-4)
        state.setMoveInput(SIMD2(1, 1))
        XCTAssertEqual(simd_length(state.moveInput), 1, accuracy: 1e-4)
        state.setMoveInput(SIMD2(.nan, 1))
        XCTAssertEqual(state.moveInput, .zero)
        let position = state.character3DPosition
        state.update(dt: .nan)
        state.update(dt: -.infinity)
        XCTAssertEqual(state.character3DPosition, position)
    }

    /// Losing the window holds the arena as a page does, and combat is refused until the player is back.
    @MainActor
    func testLosingTheWindowHoldsTheArenaUntilThePlayerIsBack() {
        let session = makeSession()
        let state = session.renderState
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(state.arenaPhase, .live)
        for interruption in HostFocus.interruptions where !interruption.focus.attended {
            run(session, 1, focus: interruption.focus)
            XCTAssertEqual(state.arenaPhase, .held, interruption.name)
            XCTAssertFalse(state.performAttack(), interruption.name)
            run(session, 1)
            XCTAssertEqual(state.arenaPhase, .live, interruption.name)
        }
        XCTAssertTrue(state.performAttack())
    }

    /// An arena whose traveller faces no direction when it first shows has no camera to make: nothing is drawn, the
    /// player is told why, and the way out still works. The camera is made, in front of her, once she faces a way
    /// again. What is wrong with the scene is told before what went wrong with the drawing.
    @MainActor
    func testAnArenaThatCannotMakeItsCameraSaysWhyAndStillLetsThePlayerOut() async throws {
        let session = makeSession()
        var exits = 0
        session.router.targets = await countingExits(session) { exits += 1 }
        let state = session.renderState
        let facing = state.character3DYawRadians
        state.character3DYawRadians = .infinity
        session.recordDraw(fault: .camera(.invalidLens))
        session.hub.keyDown(Key.escape)
        XCTAssertNil(frame(session))
        XCTAssertNil(session.arena)
        XCTAssertEqual(session.hud.fault, "镜头无法成像（nonFiniteSubject）")
        XCTAssertEqual(exits, 1)

        state.character3DYawRadians = facing
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(session.arena?.azimuth, .pi)
        XCTAssertEqual(session.hud.fault, "镜头无法成像（invalidLens）", "the drawing has not gone well since")
        session.recordDraw(fault: nil)
        XCTAssertNotNil(frame(session))
        XCTAssertNil(session.hud.fault)
    }

    // MARK: - The heads-up display

    /// Walking through the town gate changes where she is, and a picture that fails and draws again changes what the
    /// player is told; the frames in between, and the feet that land in them, change nothing the display shows.
    @MainActor
    func testTheHeadsUpDisplayIsPublishedOncePerFrameAtMostAndOnlyWhenItChanges() throws {
        let footsteps = RecordingFootsteps()
        let session = makeSession(footsteps: footsteps)
        let route = try CangyunWalkRoute.load(.pingxi)
        let gate = CangyunWalkPoint(x: -0.18, distance: route.townEntrance)
        try onTheRoad(session, at: CangyunWalkCheckpoint(route: .pingxi, point: route.move(from: gate, by: SIMD2(0, -0.5)),
                                                         facing: 0))
        run(session, 1)
        var publishes = 0
        let watch = session.objectWillChange.sink { publishes += 1 }
        session.hub.keyDown(Key.w)
        var shown = [session.hud]
        for frame in 1...120 {
            if frame.isMultiple(of: 40) { session.recordDraw(fault: frame.isMultiple(of: 80) ? nil : .camera(.invalidLens)) }
            run(session, 1)
            shown.append(session.hud)
        }
        watch.cancel()
        let changes = zip(shown, shown.dropFirst()).filter { $0 != $1 }.count
        XCTAssertEqual(changes, 4, "through the gate, then a failed picture told, cleared and told again")
        XCTAssertEqual(publishes, changes)
        XCTAssertEqual(shown.first?.location, "平西镇外树林")
        XCTAssertEqual(shown.last?.location, "平西镇街口")
        XCTAssertGreaterThanOrEqual(footsteps.heard.count, 2, "she walked")
    }

    @MainActor
    func testFaultsAreToldForAsLongAsTheyLast() throws {
        XCTAssertEqual(PlayHUD.fault(for: PlayFault.motor(.outsideSurface)), "当前落点缺少可行走地面")
        XCTAssertEqual(PlayHUD.fault(for: PlayFault.motor(.nonFiniteInput)), "行走指令无效（nonFiniteInput）")
        XCTAssertEqual(PlayHUD.fault(for: PlayFault.camera(.invalidClearance)), "镜头无法成像（invalidClearance）")
        XCTAssertEqual(PlayHUD.fault(for: PlayFault.mismatchedContext(input: .world, directive: .menu)),
                       "操作与当前场景不符（world / menu）")
        XCTAssertEqual(PlayHUD.fault(for: CameraFault.degenerateView), "镜头无法成像（degenerateView）")
        XCTAssertEqual(PlayHUD.fault(for: DrawFault.camera(.degenerateView)), "镜头无法成像（degenerateView）")
        XCTAssertEqual(PlayHUD.fault(for: DrawFault.renderTargets(width: 2560, height: 1600)),
                       "画面缓冲无法分配（2560×1600）")

        let session = makeSession()
        XCTAssertNotNil(frame(session))
        XCTAssertNil(session.hud.fault)
        session.recordDraw(fault: .camera(.invalidLens))
        XCTAssertNil(session.hud.fault, "told by the next frame, not while a picture is being drawn")
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(session.hud.fault, "镜头无法成像（invalidLens）")
        XCTAssertNotNil(frame(session))
        XCTAssertEqual(session.hud.fault, "镜头无法成像（invalidLens）", "until a picture is drawn")
        session.recordDraw(fault: nil)
        XCTAssertNotNil(frame(session))
        XCTAssertNil(session.hud.fault)

        // A traveller who faces no direction at all cannot be followed: nothing is drawn and the player is told why.
        let state = session.renderState
        let facing = state.character3DYawRadians
        state.character3DYawRadians = .infinity
        XCTAssertNil(frame(session))
        XCTAssertEqual(session.hud.fault, "镜头无法成像（nonFiniteSubject）")
        state.character3DYawRadians = facing
        XCTAssertNotNil(frame(session))
        XCTAssertNil(session.hud.fault)
    }

    /// The road names only what she can do there. With the bundled walking clip alone she walks whatever is held
    /// (`LegacyLocomotion`): the road takes Shift, which asks for a sprint there (`GameNavigationTests`), and it takes
    /// her no further, so neither the introduction nor the menu offers sprinting. Each names it as soon as her clips
    /// can show a sprint. Off the road there is no gait of hers to show, and the display is not the road's.
    @MainActor
    func testTheRoadOffersSprintingOnlyWhenHerClipsCanShowIt() throws {
        func walk(holdingShift: Bool) throws -> (distance: Float, hud: PlayHUD) {
            let session = makeSession()
            try onTheRoad(session)
            run(session, 1)
            let start = try soles(session)
            if holdingShift { XCTAssertTrue(session.hub.keyDown(Key.shift), "the road takes the key") }
            session.hub.keyDown(Key.w)
            run(session, 120)
            return (simd_distance(try soles(session), start), session.hud)
        }
        let plain = try walk(holdingShift: false), shifted = try walk(holdingShift: true)
        XCTAssertGreaterThan(plain.distance, 1, "she walked")
        XCTAssertEqual(shifted.distance, plain.distance, "Shift takes her no further")
        XCTAssertEqual(plain.hud.fastestGait, .walk)
        XCTAssertTrue(plain.hud.onTheRoad)
        XCTAssertFalse(plain.hud.roadIntroduction.contains("疾行"), plain.hud.roadIntroduction)
        XCTAssertFalse(plain.hud.roadMenu.contains { $0.contains("疾行") }, "\(plain.hud.roadMenu)")

        let leaving = makeSession()
        run(leaving, 1)
        XCTAssertNil(leaving.hud.fastestGait, "she has not set out")
        XCTAssertFalse(leaving.hud.onTheRoad)
        try onTheRoad(leaving)
        run(leaving, 1)
        XCTAssertEqual(leaving.hud.fastestGait, .walk)
        XCTAssertNotNil(leaving.leaveWorld())
        run(leaving, 1)
        XCTAssertNil(leaving.hud.fastestGait, "she has left the road")
        XCTAssertFalse(leaving.hud.onTheRoad)

        for gait in Gait.allCases {
            var shown = PlayHUD()
            shown.fastestGait = gait
            XCTAssertTrue(shown.onTheRoad, "\(gait)")
            let offered = gait == .sprint
            XCTAssertEqual(shown.roadIntroduction.contains("⇧  疾行"), offered, "\(gait)")
            XCTAssertEqual(shown.roadMenu.first, offered ? "WASD 移动 · Shift 疾行" : "WASD 移动", "\(gait)")
        }
    }

    @MainActor
    func testThePlayerIsToldWhatIsWrongForAsLongAsItLasts() {
        XCTAssertEqual(PlaySession.notices(preferences: nil, pointer: nil, controller: nil), [])
        let unusable = PlaySession.notices(preferences: .invalid(.notJSON), pointer: nil, controller: nil)
        XCTAssertEqual(unusable.count, 1)
        XCTAssertTrue(unusable[0].hasPrefix("操作设置无法使用，已按默认按键运行，原文件未作改动（"), unusable[0])
        XCTAssertTrue(unusable[0].contains("notJSON"), unusable[0])

        for step in PointerFailure.Step.allCases {
            let told = PlaySession.notices(preferences: nil, pointer: PointerFailure(step: step, code: 1001), controller: nil)
            let trouble = step == .attach || step == .show
                ? "鼠标指针没能交还系统，指针可能暂时看不见" : "系统没有交出鼠标指针，暂时不能用鼠标转动视角"
            XCTAssertEqual(told, ["\(trouble)（\(step.rawValue) 1001）"])
        }
        let both = PlaySession.notices(preferences: .notAFile, pointer: PointerFailure(step: .hide, code: 1000), controller: nil)
        XCTAssertEqual(both.count, 2)
        XCTAssertTrue(both[0].hasPrefix("操作设置无法使用"), both[0])
        XCTAssertTrue(both[1].hasPrefix("系统没有交出鼠标指针"), both[1])
        XCTAssertEqual(PlaySession.notices(preferences: nil, pointer: nil, controller: ControllerLoss()), [askForController])
        let all = PlaySession.notices(preferences: .notAFile, pointer: PointerFailure(step: .hide, code: 1000),
                                      controller: ControllerLoss())
        XCTAssertEqual(all, both + [askForController], "the controller is told last")

        // A pointer the system would not hand over is told by the next frame, for as long as it is refused.
        let system = RecordingPointerSystem()
        system.captureRefusal = PointerFailure(step: .hide, code: 1000)
        let session = makeSession(system: system)
        XCTAssertEqual(session.hud.notices, [])
        run(session, 2)
        XCTAssertEqual(session.hud.notices, ["系统没有交出鼠标指针，暂时不能用鼠标转动视角（hide 1000）"])
        session.facts.page = .menu
        run(session, 1)
        XCTAssertEqual(session.hud.notices, [], "a page does not want the pointer")
    }

    @MainActor
    func testPreferencesAreReadOnceAndADamagedFileIsReportedAndKept() throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        addTeardownBlock { try FileManager.default.removeItem(at: folder) }
        let store = PlayPreferencesStore.beside(folder.appendingPathComponent("save.json"))

        var preferences = PlayPreferences.defaults
        preferences.bindings = try preferences.bindings.rebinding(.openAtlas, slot: 0, to: .key(.keyG), onConflict: .reject)
        preferences.accessibility = try AccessibilitySettings(reduceCameraMotion: .on)
        try store.save(preferences)
        let session = makeSession()
        try onTheRoad(session)
        XCTAssertFalse(try XCTUnwrap(frame(session)).reduceMotion)
        session.loadPreferences(from: store)
        XCTAssertEqual(session.hub.preferences, preferences)
        XCTAssertTrue(try XCTUnwrap(session.visit).stage.settings.reduceMotion, "the road takes the player's choice at once")
        XCTAssertTrue(try XCTUnwrap(frame(session)).reduceMotion)
        XCTAssertEqual(session.hud.notices, [])
        try store.save(.defaults)
        session.loadPreferences(from: store)
        XCTAssertEqual(session.hub.preferences, preferences, "read once per run")

        let bytes = Data("{ not json".utf8)
        try bytes.write(to: store.url)
        let fallback = makeSession()
        fallback.loadPreferences(from: store)
        XCTAssertEqual(fallback.hub.preferences, .defaults)
        XCTAssertEqual(fallback.hud.notices, [], "said by the next frame, not in the middle of an interface update")
        run(fallback, 1)
        XCTAssertEqual(fallback.hud.notices.count, 1)
        XCTAssertTrue(fallback.hud.notices[0].hasPrefix("操作设置无法使用，已按默认按键运行，原文件未作改动"), fallback.hud.notices[0])
        XCTAssertEqual(try Data(contentsOf: store.url), bytes)
        run(fallback, 3)
        XCTAssertEqual(fallback.hud.notices.count, 1, "the notice stays for as long as the game runs")
    }

    /// The system's wish for less motion reaches the road and the picture where the player's preference defers to it.
    @MainActor
    func testTheSystemsMotionPreferenceReachesTheRoadWhereThePlayerDefersToIt() throws {
        let session = makeSession()
        try onTheRoad(session)
        XCTAssertFalse(try XCTUnwrap(frame(session)).reduceMotion)
        session.systemReducesMotion = true
        XCTAssertTrue(try XCTUnwrap(session.visit).stage.settings.reduceMotion)
        XCTAssertTrue(try XCTUnwrap(frame(session)).reduceMotion)
        XCTAssertNotNil(session.leaveWorld())
        XCTAssertTrue(try XCTUnwrap(frame(session)).reduceMotion, "the arena's picture as well")

        // Asked for before the road is entered, it is the road's from the start.
        try onTheRoad(session)
        XCTAssertTrue(try XCTUnwrap(session.visit).stage.settings.reduceMotion)
    }
}
