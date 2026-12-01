import AppKit
import Combine
import GameKernel
import MetalKit
import simd
import XCTest
@testable import DivineFavoredCoupleApp

/// A ticker that ticks only when a test says so.
@MainActor
final class StandInTicker: FrameTicker {
    var isPaused = false
    private(set) var invalidated = false
    private let tick: PlayHostController.Tick

    init(tick: @escaping PlayHostController.Tick) {
        self.tick = tick
    }

    func invalidate() {
        invalidated = true
    }

    /// One display refresh: `timestamp` is when the previous frame was shown, `target` when this one will be.
    func fire(_ timestamp: CFTimeInterval, target: CFTimeInterval, file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertFalse(isPaused, "a paused ticker does not tick", file: file, line: line)
        XCTAssertFalse(invalidated, "an invalidated ticker does not tick", file: file, line: line)
        tick(timestamp, target)
    }
}

/// A presenter that keeps what it was given and answers as a test says.
@MainActor
final class RecordingPresenter: FramePresenter {
    var outcome = PresentOutcome.drawn
    /// Runs each time the presenter is asked to get ready.
    var whenPrepared: () -> Void = {}
    /// Runs each time the presenter is given a frame.
    var whenPresented: () -> Void = {}
    private(set) var prepared: [MTKView] = []
    private(set) var frames: [WorldFrame] = []
    private(set) var timings: [FrameTiming] = []

    func prepare(_ view: MTKView) {
        prepared.append(view)
        whenPrepared()
    }

    func present(_ frame: WorldFrame, timing: FrameTiming, in view: MTKView) -> PresentOutcome {
        frames.append(frame)
        timings.append(timing)
        whenPresented()
        return outcome
    }
}

final class PlayHostControllerTests: XCTestCase {
    /// A host for a session in a stand-in window whose standing a test sets, with the tickers it made.
    @MainActor
    private final class Rig {
        let session: PlaySession
        let system = RecordingPointerSystem()
        let presenter = RecordingPresenter()
        let window = StandInWindow.offScreen()
        let view = MTKView(frame: NSRect(x: 0, y: 0, width: 320, height: 200), device: nil)
        var standing = HostFocus.playing
        var now: CFTimeInterval = 50
        private(set) var tickers: [StandInTicker] = []
        private(set) var asked: [NSWindow] = []
        private(set) lazy var host = PlayHostController(
            session: session, presenter: presenter,
            makeTicker: { [unowned self] _, tick in
                let ticker = StandInTicker(tick: tick)
                self.tickers.append(ticker)
                return ticker
            },
            standing: { [unowned self] window, changing in
                self.asked.append(window)
                var focus = self.standing
                focus.fullScreenTransition = changing
                return focus
            },
            clock: { [unowned self] in self.now })

        /// - Parameter pads: The controllers of the session the rig makes; a session handed in keeps its own.
        init(session: PlaySession? = nil, pads: SyntheticGamepads = SyntheticGamepads()) {
            self.session = session ?? makeSession(system: system, gamepads: pads)
            window.contentView?.addSubview(view)
        }

        var ticker: StandInTicker? { tickers.last }

        func announce(_ name: Notification.Name, from sender: NSWindow? = nil) {
            NotificationCenter.default.post(name: name, object: sender ?? window)
        }

        /// Counts what the session and its scene publish while `body` runs.
        func publishes(during body: () -> Void) -> Int {
            var count = 0
            let watches = [session.objectWillChange.sink { count += 1 },
                           session.renderState.objectWillChange.sink { count += 1 }]
            body()
            watches.forEach { $0.cancel() }
            return count
        }
    }

    // MARK: - Ticks

    /// Each tick runs exactly one frame. Its length is the time between the targets of two ticks; the first tick
    /// after attaching or resuming lasts one display refresh.
    @MainActor
    func testEachTickRunsOneFrameTimedByTheDisplaysTargets() throws {
        let rig = Rig()
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        ticker.fire(10.000, target: 10.016)
        // The second refresh came late; the display still shows it a sixtieth of a second after the first.
        ticker.fire(10.021, target: 10.032)
        ticker.fire(10.034, target: 10.048)
        XCTAssertEqual(rig.presenter.frames.map(\.ordinal), [1, 2, 3])
        XCTAssertEqual(rig.presenter.frames.map(\.interval), [10.016 - 10.000, 10.032 - 10.016, 10.048 - 10.032])
        XCTAssertEqual(rig.session.ambience.time, (10.016 - 10.000) + (10.032 - 10.016) + (10.048 - 10.032),
                       accuracy: 1e-12)
    }

    /// Each frame is presented with its budget, from the refresh it began on to the one it is to be shown on, and with
    /// how long the main thread worked on the frame presented before it: from its tick to the end of presenting it.
    /// The first frame after attaching or after the window was hidden has no frame before it.
    @MainActor
    func testEachFrameIsPresentedWithItsBudgetAndTheMainThreadsTimeForTheOneBefore() throws {
        let rig = Rig()
        // By the host's clock, the main thread works a 256th of a second getting each frame ready and another
        // presenting it.
        rig.presenter.whenPrepared = { [unowned rig] in rig.now += 1.0 / 256 }
        rig.presenter.whenPresented = { [unowned rig] in rig.now += 1.0 / 256 }
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        ticker.fire(10.000, target: 10.008)
        // A late refresh has less time left than it lasts.
        ticker.fire(10.010, target: 10.016)
        ticker.fire(10.016, target: 10.025)

        rig.standing.windowVisible = false
        rig.announce(NSWindow.didChangeOcclusionStateNotification)
        rig.standing.windowVisible = true
        rig.announce(NSWindow.didChangeOcclusionStateNotification)
        ticker.fire(20.000, target: 20.0125)
        ticker.fire(20.0125, target: 20.025)

        rig.host.detach()
        rig.host.attach(to: rig.view)
        try XCTUnwrap(rig.ticker).fire(30.000, target: 30.004)
        XCTAssertEqual(rig.presenter.timings, [
            FrameTiming(budget: 10.008 - 10.000, cpuSeconds: nil),
            FrameTiming(budget: 10.016 - 10.010, cpuSeconds: 2.0 / 256),
            FrameTiming(budget: 10.025 - 10.016, cpuSeconds: 2.0 / 256),
            FrameTiming(budget: 20.0125 - 20.000, cpuSeconds: nil),
            FrameTiming(budget: 20.025 - 20.0125, cpuSeconds: 2.0 / 256),
            FrameTiming(budget: 30.004 - 30.000, cpuSeconds: nil),
        ])
    }

    /// The display's ticks ask for 120 frames a second, and for no fewer than 60.
    @MainActor
    func testTheDisplaysTicksAskForUpToOneHundredAndTwentyFramesASecond() {
        let window = StandInWindow.offScreen()
        let view = MTKView(frame: NSRect(x: 0, y: 0, width: 320, height: 200), device: nil)
        window.contentView?.addSubview(view)
        let ticker = DisplayLinkTicker(view: view, tick: { _, _ in })
        XCTAssertEqual(ticker.frameRates.minimum, 60)
        XCTAssertEqual(ticker.frameRates.maximum, 120)
        XCTAssertEqual(ticker.frameRates.preferred, 120)
        ticker.invalidate()
    }

    /// Walking on the road publishes nothing, frame after frame: the interface is told only of what it shows, and only
    /// when that changes.
    @MainActor
    func testWalkingOnTheRoadPublishesNothingFrameAfterFrame() throws {
        let rig = Rig()
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        try rig.session.enterWorld(CangyunWalkRoute.load(.pingxi),
                                   scene: CangyunRuntimeScene.load(.pingxi, device: device), checkpoint: nil)
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        var timestamp = 10.0
        func refresh() {
            ticker.fire(timestamp, target: timestamp + 1.0 / 120)
            timestamp += 1.0 / 120
        }
        rig.session.hub.keyDown(Key.w)
        // The first frames on the road tell the interface where she is.
        for _ in 0..<4 { refresh() }
        let start = try XCTUnwrap(rig.session.visit).stage.simulation.motor.position
        let published = rig.publishes { for _ in 0..<120 { refresh() } }
        XCTAssertEqual(published, 0)
        XCTAssertEqual(rig.presenter.frames.count, 124)
        XCTAssertGreaterThan(simd_distance(try XCTUnwrap(rig.session.visit).stage.simulation.motor.position, start), 0.5,
                             "she walked")
    }

    /// What the render state takes in every frame, the wind, the character's breath, the camera's effects, the
    /// parallax layers and the fog's drift, is written without telling the interface; a render setting is told.
    @MainActor
    func testTheRenderStatesFrameByFrameValuesAreNotPublished() {
        let state = makeSession().renderState
        var published = 0
        let watch = state.objectWillChange.sink { published += 1 }
        state.windPhase += 0.5
        state.characterState.breathingOffset += 0.25
        state.cameraState.glowIntensityPermille += 100
        state.parallaxLayers = []
        state.fogNoiseOffset = Vec2(x: 3, y: 4)
        XCTAssertEqual(published, 0)
        state.fogState.densityPermille += 1
        XCTAssertEqual(published, 1, "a setting is published")
        watch.cancel()
    }

    /// A view moved to another display can find its next target before the latest one. That frame takes no time
    /// and loses nothing the player did, and the next one is timed from the latest target.
    @MainActor
    func testATargetBeforeTheLatestOneTakesNoTimeAndLosesNoInput() throws {
        let rig = Rig()
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        try rig.session.enterWorld(CangyunWalkRoute.load(.pingxi),
                                   scene: CangyunRuntimeScene.load(.pingxi, device: device), checkpoint: nil)
        rig.host.attach(to: rig.view)
        // The first report after the pointer is taken is the jump made by taking it.
        XCTAssertTrue(rig.session.hub.pointerMoved(by: .zero))
        let ticker = try XCTUnwrap(rig.ticker)
        ticker.fire(10.000, target: 10.016)
        ticker.fire(10.016, target: 10.032)
        let azimuth = try XCTUnwrap(rig.session.visit).stage.simulation.camera.azimuth
        XCTAssertTrue(rig.session.hub.pointerMoved(by: SIMD2(40, 0)))
        ticker.fire(10.020, target: 10.030)
        XCTAssertNotEqual(try XCTUnwrap(rig.session.visit).stage.simulation.camera.azimuth, azimuth,
                          "the look reached the camera in the frame it was made in")
        ticker.fire(10.032, target: 10.048)
        XCTAssertEqual(rig.presenter.frames.map(\.interval), [10.016 - 10.000, 10.032 - 10.016, 0, 10.048 - 10.032])
    }

    /// The presenter gets ready on each tick before the frame runs, so in time for the first one, and not when the
    /// host is attached, which happens while the interface is laid out.
    @MainActor
    func testThePresenterGetsReadyOnEachTickBeforeTheFrameRuns() throws {
        let rig = Rig()
        var ready: [Double] = []
        rig.presenter.whenPrepared = { [unowned rig] in ready.append(rig.session.ambience.time) }
        rig.host.attach(to: rig.view)
        XCTAssertTrue(rig.presenter.prepared.isEmpty, "attaching gets nothing ready")
        let ticker = try XCTUnwrap(rig.ticker)
        ticker.fire(1.000, target: 1.016)
        ticker.fire(1.016, target: 1.032)
        XCTAssertEqual(rig.presenter.frames.count, 2)
        XCTAssertEqual(ready.count, 2)
        XCTAssertEqual(ready.first, 0, "before the first frame ran")
        XCTAssertEqual(ready.last ?? .nan, 1.016 - 1.000, accuracy: 1e-12, "before the second one ran")
        XCTAssertTrue(rig.presenter.prepared.allSatisfy { $0 === rig.view })
    }

    /// Hidden or in the Dock, the window is let go of at once, from the announcement itself, and the ticks stop.
    /// When it shows again the ticks resume, and the first one lasts one display refresh.
    @MainActor
    func testHiddenOrInTheDockTheTicksStopAndEverythingIsLetGoOfAtOnce() async throws {
        let game = await makePlayableGame(for: self)
        for (away, back, change) in [
            (NSWindow.didChangeOcclusionStateNotification, NSWindow.didChangeOcclusionStateNotification,
             { (focus: inout HostFocus, away: Bool) in focus.windowVisible = !away }),
            (NSWindow.didMiniaturizeNotification, NSWindow.didDeminiaturizeNotification,
             { (focus: inout HostFocus, away: Bool) in focus.windowMiniaturised = away }),
        ] {
            let rig = Rig()
            rig.session.router.targets = LegacyActionRouter.Targets(state: rig.session.renderState, game: game)
            rig.host.attach(to: rig.view)
            let ticker = try XCTUnwrap(rig.ticker)
            XCTAssertEqual(rig.system.calls, [.capture], away.rawValue)
            rig.session.hub.keyDown(Key.d)
            ticker.fire(20.000, target: 20.016)
            ticker.fire(20.016, target: 20.032)
            XCTAssertEqual(rig.session.renderState.moveInput, SIMD2(1, 0), away.rawValue)

            change(&rig.standing, true)
            let published = rig.publishes { rig.announce(away) }
            XCTAssertEqual(rig.system.calls, [.capture, .release], "\(away.rawValue): let go of at once")
            XCTAssertTrue(ticker.isPaused, away.rawValue)
            XCTAssertEqual(published, 0, "\(away.rawValue): an announcement publishes nothing; play holds from the next frame")

            change(&rig.standing, false)
            rig.announce(back)
            XCTAssertFalse(ticker.isPaused, back.rawValue)
            XCTAssertEqual(rig.system.calls, [.capture, .release, .capture], back.rawValue)
            // Back after a long while: no catching up, and the key held before is not held any more.
            ticker.fire(95.000, target: 95.016)
            XCTAssertEqual(try XCTUnwrap(rig.presenter.frames.last).interval, 95.016 - 95.000, back.rawValue)
            XCTAssertEqual(rig.session.renderState.moveInput, .zero, back.rawValue)
        }
    }

    /// Another window taking the keyboard, or a sheet, holds play but leaves the ticks running.
    @MainActor
    func testLosingTheKeyboardOrASheetHoldsPlayWhileTheTicksGoOn() throws {
        let rig = Rig()
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        ticker.fire(1.000, target: 1.016)
        XCTAssertEqual(rig.presenter.frames.count, 1)
        for (lost, back, change) in [
            (NSWindow.didResignKeyNotification, NSWindow.didBecomeKeyNotification,
             { (focus: inout HostFocus, away: Bool) in focus.windowKey = !away }),
            (NSWindow.didResignMainNotification, NSWindow.didBecomeMainNotification,
             { (focus: inout HostFocus, away: Bool) in focus.windowMain = !away }),
            (NSWindow.willBeginSheetNotification, NSWindow.didEndSheetNotification,
             { (focus: inout HostFocus, away: Bool) in focus.sheetAttached = away }),
        ] {
            let drawn = rig.presenter.frames.count, time = rig.session.ambience.time
            change(&rig.standing, true)
            rig.announce(lost)
            XCTAssertFalse(rig.session.hub.pointer.isCaptured, lost.rawValue)
            XCTAssertFalse(ticker.isPaused, lost.rawValue)
            ticker.fire(2.000, target: 2.016)
            ticker.fire(2.016, target: 2.032)
            XCTAssertEqual(rig.presenter.frames.count, drawn, "\(lost.rawValue): nothing is drawn")
            XCTAssertEqual(rig.session.ambience.time, time, "\(lost.rawValue): the world holds")
            change(&rig.standing, false)
            rig.announce(back)
            XCTAssertTrue(rig.session.hub.pointer.isCaptured, back.rawValue)
            ticker.fire(2.032, target: 2.048)
            XCTAssertEqual(rig.presenter.frames.count, drawn + 1, back.rawValue)
        }
    }

    /// What the window allows is read when it is attached, whenever it announces a change, and before every frame,
    /// so that a change nobody announced is seen one frame later at the latest. Another window's changes are not
    /// its own.
    @MainActor
    func testTheWindowsStandingDecidesWhoHoldsThePointer() throws {
        let rig = Rig()
        let other = StandInWindow.offScreen()
        var expected: [RecordingPointerSystem.Call] = []
        func assertCalls(_ next: RecordingPointerSystem.Call?, _ message: String, line: UInt = #line) {
            if let next { expected.append(next) }
            XCTAssertEqual(rig.system.calls, expected, message, line: line)
        }

        assertCalls(nil, "without a window nothing is held")
        rig.host.attach(to: rig.view)
        assertCalls(.capture, "attached")
        XCTAssertTrue(rig.session.windowPointer.window === rig.window)
        rig.host.attach(to: rig.view)
        assertCalls(nil, "attached to the window it already has")
        XCTAssertEqual(rig.tickers.count, 1, "one ticker for one window")
        let ticker = try XCTUnwrap(rig.ticker)

        for (lost, back) in [(NSWindow.didResignKeyNotification, NSWindow.didBecomeKeyNotification),
                             (NSWindow.didResignMainNotification, NSWindow.didBecomeMainNotification),
                             (NSWindow.willBeginSheetNotification, NSWindow.didEndSheetNotification)] {
            rig.standing.windowKey = false
            rig.announce(lost, from: other)
            assertCalls(nil, "\(lost.rawValue) of another window")
            rig.announce(lost)
            assertCalls(.release, lost.rawValue)
            rig.standing.windowKey = true
            rig.announce(back)
            assertCalls(.capture, back.rawValue)
        }

        // A change that nobody announces is seen by the next frame.
        rig.standing.applicationActive = false
        ticker.fire(5.000, target: 5.016)
        assertCalls(.release, "the application went to the background")
        rig.standing.applicationActive = true
        ticker.fire(5.016, target: 5.032)
        assertCalls(.capture, "and came back")

        // Going to full screen and back: the pointer is free from the announcement until the end...
        for (begins, ends) in [(NSWindow.willEnterFullScreenNotification, NSWindow.didEnterFullScreenNotification),
                               (NSWindow.willExitFullScreenNotification, NSWindow.didExitFullScreenNotification)] {
            rig.announce(begins)
            assertCalls(.release, begins.rawValue)
            rig.now += 0.5
            ticker.fire(6.000, target: 6.016)
            assertCalls(nil, "still changing")
            XCTAssertEqual(rig.session.mode.host, .active, "a change of screen keeps the player's attention")
            rig.announce(ends)
            assertCalls(.capture, ends.rawValue)
        }
        // ...or for two seconds when the end is never announced.
        rig.announce(NSWindow.willEnterFullScreenNotification)
        assertCalls(.release, "a change that fails")
        rig.now += 1.9
        ticker.fire(7.000, target: 7.016)
        assertCalls(nil, "1.9 seconds later")
        rig.now += 0.2
        ticker.fire(7.016, target: 7.032)
        assertCalls(.capture, "2.1 seconds later")
        XCTAssertFalse(rig.asked.isEmpty)
        XCTAssertTrue(rig.asked.allSatisfy { $0 === rig.window })

        rig.host.detach()
        assertCalls(.release, "detached")
        XCTAssertTrue(ticker.invalidated)
        XCTAssertNil(rig.session.windowPointer.window)
        rig.announce(NSWindow.didBecomeKeyNotification)
        assertCalls(nil, "nothing is watched or held without a window")

        // Attached in another window, it listens to that one and no longer to the first.
        other.contentView?.addSubview(rig.view)
        rig.host.attach(to: rig.view)
        assertCalls(.capture, "attached elsewhere")
        XCTAssertTrue(rig.session.windowPointer.window === other)
        rig.standing.windowKey = false
        rig.announce(NSWindow.didResignKeyNotification)
        assertCalls(nil, "the first window is not watched any more")
        rig.announce(NSWindow.didResignKeyNotification, from: other)
        assertCalls(.release, "the second one is")
        XCTAssertTrue(rig.asked.last === other)

        // A change to full screen that was under way in a window it leaves does not travel with it.
        rig.standing.windowKey = true
        rig.announce(NSWindow.didBecomeKeyNotification, from: other)
        assertCalls(.capture, "the second window has the keyboard again")
        rig.announce(NSWindow.willEnterFullScreenNotification, from: other)
        assertCalls(.release, "and starts to change")
        rig.host.detach()
        assertCalls(nil, "nothing left to give back")
        rig.window.contentView?.addSubview(rig.view)
        rig.host.attach(to: rig.view)
        assertCalls(.capture, "the first window is not changing")
        rig.host.detach()
        assertCalls(.release, "detached for good")
    }

    func testAFullScreenChangeCountsUntilItEndsOrForTwoSeconds() {
        var change = FullScreenTransition()
        XCTAssertFalse(change.isRunning(at: 5))
        change.begin(at: 5)
        XCTAssertTrue(change.isRunning(at: 5))
        XCTAssertTrue(change.isRunning(at: 6.99))
        XCTAssertFalse(change.isRunning(at: 7), "a change that failed never says that it ended")
        change.begin(at: 8)
        XCTAssertTrue(change.isRunning(at: 8.5))
        change.end()
        XCTAssertFalse(change.isRunning(at: 8.5))
    }

    // MARK: - Frames and the scene

    /// A tick carries what the hub heard since the previous one into the scene, and its exits out of it.
    @MainActor
    func testATickCarriesWhatTheHubHeardIntoTheScene() async throws {
        let rig = Rig()
        var backs = 0
        rig.session.router.targets = LegacyActionRouter.Targets(state: rig.session.renderState,
                                                                game: await makePlayableGame(for: self),
                                                                back: { backs += 1 })
        XCTAssertFalse(rig.session.hub.pointer.isCaptured, "no window, no pointer")
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        XCTAssertEqual(rig.session.hub.context, .arena)
        rig.session.hub.keyDown(Key.a)
        ticker.fire(3.000, target: 3.016)
        XCTAssertEqual(rig.session.renderState.moveInput, SIMD2(-1, 0))
        rig.session.hub.keyUp(Key.a)
        rig.session.hub.keyDown(Key.escape)
        ticker.fire(3.016, target: 3.032)
        XCTAssertEqual(rig.session.renderState.moveInput, .zero)
        XCTAssertEqual(backs, 1)

        // In a page the hub passes on what the router does not take, and the pointer is the page's.
        rig.session.facts.page = .menu
        XCTAssertFalse(rig.session.hub.keyDown(Key.enter))
        XCTAssertTrue(rig.session.hub.keyDown(Key.escape))
        XCTAssertFalse(rig.session.hub.pointer.isCaptured)
        XCTAssertEqual(rig.session.hud.notices, [])
    }

    /// Each tick takes the window's standing, then reads the controller once, then runs the frame: a press made as the
    /// window comes back counts in that very frame, even when nobody announced the window's return. Nothing but a tick
    /// reads the controller.
    @MainActor
    func testEachTickReadsTheControllerOnceBetweenTheWindowAndTheScene() async throws {
        let game = await makePlayableGame(for: self)
        let pads = SyntheticGamepads()
        let rig = Rig(pads: pads)
        let state = rig.session.renderState
        var backs = 0
        rig.session.router.targets = LegacyActionRouter.Targets(state: state, game: game, back: { backs += 1 })
        let pad = NSObject()

        pads.hold(pad, [.menu: 1], left: SIMD2(1, 0))
        XCTAssertEqual(pads.reads, 0, "without a window the controller is not read at all")
        rig.standing.windowKey = false
        rig.host.attach(to: rig.view)
        XCTAssertEqual(pads.reads, 0, "attaching reads the window, not the controller")
        let ticker = try XCTUnwrap(rig.ticker)
        ticker.fire(1.000, target: 1.016)
        XCTAssertEqual(state.moveInput, .zero, "nor is it the game's while another window has the keyboard")
        XCTAssertEqual(backs, 0)
        pads.hold(pad, left: SIMD2(1, 0))
        ticker.fire(1.016, target: 1.032)

        rig.standing.windowKey = true
        pads.hold(pad, [.menu: 1], left: SIMD2(1, 0))
        ticker.fire(1.032, target: 1.048)
        XCTAssertEqual(pads.reads, 3, "one reading per tick")
        XCTAssertEqual(backs, 1, "the pad's menu button pauses, in the frame that read it")
        XCTAssertEqual(state.moveInput.x, 1, accuracy: 1e-5)
        XCTAssertEqual(state.moveInput.y, 0, accuracy: 1e-5)
        XCTAssertEqual(rig.session.hub.activeDevice, .gamepad)

        rig.announce(NSWindow.didResignKeyNotification)
        rig.announce(NSWindow.didBecomeKeyNotification)
        XCTAssertEqual(pads.reads, 3, "the window's announcements read the window only")

        pads.disconnect(pad)
        ticker.fire(1.048, target: 1.064)
        XCTAssertEqual(state.moveInput, .zero)
        XCTAssertEqual(rig.session.hub.controllerLoss, ControllerLoss())

        // A host the session refuses reads nothing either.
        let refused = Rig(session: rig.session)
        refused.host.attach(to: refused.view)
        try XCTUnwrap(refused.ticker).fire(2.000, target: 2.016)
        XCTAssertEqual(pads.reads, 4)
        rig.host.detach()
        refused.host.detach()
    }

    /// While the window is hidden no tick runs, so nothing reads the controller. One in use that goes and comes back
    /// as itself in that while has gone all the same: once the window shows, play pauses and asks for it, and the
    /// controller answers as soon as it is used.
    @MainActor
    func testAControllerThatGoesAndComesBackWhileTheWindowIsHiddenAnswersOnceItIsUsed() async throws {
        let game = await makePlayableGame(for: self)
        let pads = SyntheticGamepads()
        let rig = Rig(pads: pads)
        var pauses = 0
        rig.session.router.targets = LegacyActionRouter.Targets(
            state: rig.session.renderState, game: game,
            pauseForLostController: { [unowned rig] in
                pauses += 1
                rig.session.facts.page = .menu
            })
        let pad = NSObject()
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        pads.hold(pad, [.west: 1])
        ticker.fire(1.000, target: 1.016)
        pads.hold(pad)
        ticker.fire(1.016, target: 1.032)
        XCTAssertEqual(rig.session.hub.activeDevice, .gamepad)

        rig.standing.windowVisible = false
        rig.announce(NSWindow.didChangeOcclusionStateNotification)
        XCTAssertTrue(ticker.isPaused)
        let reads = pads.reads
        pads.disconnect(pad)
        pads.reconnect(pad)
        rig.standing.windowVisible = true
        rig.announce(NSWindow.didChangeOcclusionStateNotification)
        XCTAssertFalse(ticker.isPaused)
        XCTAssertEqual(pads.reads, reads, "nothing read the controller while the window was hidden")

        ticker.fire(9.000, target: 9.016)
        XCTAssertEqual(rig.session.hub.controllerLoss, ControllerLoss(), "it went while it was in use")
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(rig.session.hud.notices, ["手柄已断开，请重新连接手柄"])

        pads.hold(pad, [.south: 1])
        ticker.fire(9.016, target: 9.032)
        XCTAssertNil(rig.session.hub.controllerLoss, "the controller, used again, answers the request")
        XCTAssertEqual(rig.session.hub.activeDevice, .gamepad)
        XCTAssertEqual(rig.session.hud.notices, [])
        XCTAssertEqual(pauses, 1)
        rig.host.detach()
    }

    /// A button pressed while the window is hidden, when no tick reads the controller, and still held when the window
    /// shows was never the game's: it acts only once let go of and pressed again.
    @MainActor
    func testAButtonPressedWhileTheWindowIsHiddenIsNotTheGamesWhenItShows() async throws {
        let game = await makePlayableGame(for: self)
        let pads = SyntheticGamepads()
        let rig = Rig(pads: pads)
        var backs = 0
        rig.session.router.targets = LegacyActionRouter.Targets(state: rig.session.renderState, game: game,
                                                                back: { backs += 1 })
        let pad = NSObject()
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        pads.hold(pad)
        ticker.fire(1.000, target: 1.016)

        rig.standing.windowVisible = false
        rig.announce(NSWindow.didChangeOcclusionStateNotification)
        XCTAssertTrue(ticker.isPaused)
        pads.hold(pad, [.menu: 1])
        rig.standing.windowVisible = true
        rig.announce(NSWindow.didChangeOcclusionStateNotification)
        ticker.fire(9.000, target: 9.016)
        ticker.fire(9.016, target: 9.032)
        XCTAssertEqual(backs, 0, "pressed while the window was hidden")
        pads.hold(pad)
        ticker.fire(9.032, target: 9.048)
        pads.hold(pad, [.menu: 1])
        ticker.fire(9.048, target: 9.064)
        XCTAssertEqual(backs, 1, "let go of and pressed again, it acts")
        rig.host.detach()
    }

    /// The controller outlasts the host that read it. When another host takes over, a button held all along is not
    /// pressed anew, and a controller that went while no host drove play is a loss from the next host's first tick.
    @MainActor
    func testTheControllerOutlastsTheHostThatReadIt() async throws {
        let game = await makePlayableGame(for: self)
        let pads = SyntheticGamepads()
        let first = Rig(pads: pads)
        var backs = 0, pauses = 0
        first.session.router.targets = LegacyActionRouter.Targets(
            state: first.session.renderState, game: game, back: { backs += 1 }, pauseForLostController: { pauses += 1 })
        let pad = NSObject()
        first.host.attach(to: first.view)
        pads.hold(pad, [.menu: 1])
        try XCTUnwrap(first.ticker).fire(1.000, target: 1.016)
        XCTAssertEqual(backs, 1)
        XCTAssertEqual(first.session.hub.activeDevice, .gamepad)

        first.host.detach()
        let second = Rig(session: first.session)
        second.host.attach(to: second.view)
        try XCTUnwrap(second.ticker).fire(2.000, target: 2.016)
        XCTAssertEqual(backs, 1, "held through the change of host, it is not pressed again")
        XCTAssertEqual(first.session.hub.activeDevice, .gamepad)

        second.host.detach()
        pads.disconnect(pad)
        let third = Rig(session: first.session)
        third.host.attach(to: third.view)
        try XCTUnwrap(third.ticker).fire(3.000, target: 3.016)
        XCTAssertEqual(first.session.hub.controllerLoss, ControllerLoss(), "it went while no host drove play")
        XCTAssertEqual(pauses, 1)
        XCTAssertEqual(first.session.hud.notices, ["手柄已断开，请重新连接手柄"])
        third.host.detach()
    }

    /// Without ticks nothing runs: frames come from the display only, and stop when the host is detached.
    @MainActor
    func testFramesRunOnlyOnTheDisplaysTicksAndStopWhenDetached() async throws {
        let rig = Rig()
        rig.session.router.targets = LegacyActionRouter.Targets(state: rig.session.renderState,
                                                                game: await makePlayableGame(for: self))
        rig.session.hub.keyDown(Key.a)
        try await Task.sleep(for: .milliseconds(120))
        XCTAssertEqual(rig.session.renderState.moveInput, .zero, "nothing runs before there is a window")
        XCTAssertTrue(rig.tickers.isEmpty)

        rig.host.attach(to: rig.view)
        XCTAssertTrue(rig.window.acceptsMouseMovedEvents)
        try await Task.sleep(for: .milliseconds(120))
        XCTAssertEqual(rig.session.renderState.moveInput, .zero, "and nothing runs between ticks")
        let ticker = try XCTUnwrap(rig.ticker)
        ticker.fire(4.000, target: 4.016)
        XCTAssertEqual(rig.session.renderState.moveInput, SIMD2(-1, 0))

        let published = rig.publishes { rig.host.detach() }
        XCTAssertEqual(published, 0, "taken out of the interface while it updates, the host publishes nothing")
        XCTAssertTrue(ticker.invalidated)
        XCTAssertFalse(rig.window.acceptsMouseMovedEvents)
        XCTAssertFalse(rig.session.hub.pointer.isCaptured)
        rig.session.hub.keyUp(Key.a)
        rig.session.hub.keyDown(Key.d)
        try await Task.sleep(for: .milliseconds(120))
        XCTAssertEqual(rig.session.renderState.moveInput, SIMD2(-1, 0), "detached, nothing runs any more")
    }

    /// What became of a presented frame is told to the session: a lens fault is shown from the next frame until a
    /// frame is drawn again, and a frame the GPU had no room for is drawn again on the next tick.
    @MainActor
    func testWhatBecomesOfAPresentedFrameIsToldToTheSession() throws {
        let rig = Rig()
        rig.host.attach(to: rig.view)
        let ticker = try XCTUnwrap(rig.ticker)
        rig.presenter.outcome = .failed(.camera(.invalidLens))
        ticker.fire(1.000, target: 1.016)
        XCTAssertNil(rig.session.hud.fault, "told by the next frame")
        rig.presenter.outcome = .failed(.renderTargets(width: 640, height: 400))
        ticker.fire(1.016, target: 1.032)
        XCTAssertEqual(rig.session.hud.fault, "镜头无法成像（invalidLens）")
        rig.presenter.outcome = .drawn
        ticker.fire(1.032, target: 1.048)
        XCTAssertEqual(rig.session.hud.fault, "画面缓冲无法分配（640×400）")
        ticker.fire(1.048, target: 1.064)
        XCTAssertNil(rig.session.hud.fault, "the frame before was drawn")

        // Held while another window has the keyboard, a frame that found the GPU busy is drawn again on the next
        // tick, and only then.
        rig.standing.windowKey = false
        rig.session.requestPresentation()
        let drawn = rig.presenter.frames.count
        rig.presenter.outcome = .deferred
        ticker.fire(1.064, target: 1.080)
        rig.presenter.outcome = .drawn
        ticker.fire(1.080, target: 1.096)
        ticker.fire(1.096, target: 1.112)
        XCTAssertEqual(rig.presenter.frames.count, drawn + 2)
    }

    // MARK: - One host

    /// A session is driven by one host at a time. A second one does nothing to it until the first has left.
    @MainActor
    func testASecondHostIsRefusedUntilTheFirstLeaves() throws {
        let first = Rig()
        let second = Rig(session: first.session)
        first.host.attach(to: first.view)
        second.host.attach(to: second.view)
        XCTAssertTrue(first.session.windowPointer.window === first.window)
        XCTAssertEqual(first.system.calls, [.capture])
        XCTAssertFalse(second.window.acceptsMouseMovedEvents, "the refused host listens to nothing")
        let firstTicker = try XCTUnwrap(first.ticker), secondTicker = try XCTUnwrap(second.ticker)

        secondTicker.fire(1.000, target: 1.016)
        secondTicker.fire(1.016, target: 1.032)
        XCTAssertTrue(second.presenter.frames.isEmpty, "the second host runs no frames")
        firstTicker.fire(1.000, target: 1.016)
        XCTAssertEqual(first.presenter.frames.map(\.ordinal), [1])
        second.standing.windowKey = false
        second.announce(NSWindow.didResignKeyNotification)
        XCTAssertTrue(first.session.hub.pointer.isCaptured, "the second host's window says nothing about play")
        second.host.detach()
        XCTAssertTrue(first.session.hub.pointer.isCaptured, "a refused host has nothing to give back")
        XCTAssertTrue(first.session.windowPointer.window === first.window)
        XCTAssertEqual(first.system.calls, [.capture])

        second.standing.windowKey = true
        second.host.attach(to: second.view)
        first.host.detach()
        XCTAssertFalse(first.session.hub.pointer.isCaptured)
        // The first one gone, the second takes over with its next tick.
        try XCTUnwrap(second.ticker).fire(2.000, target: 2.016)
        XCTAssertEqual(second.presenter.frames.map(\.ordinal), [2])
        XCTAssertTrue(first.session.windowPointer.window === second.window)
        XCTAssertTrue(second.window.acceptsMouseMovedEvents)
        XCTAssertEqual(first.system.calls, [.capture, .release, .capture])
    }

    /// A host that takes over once the first has left reads its own window first: hidden there, it stops its ticks
    /// and holds and runs nothing until the window shows.
    @MainActor
    func testAHostThatTakesOverInAHiddenWindowRunsNothingUntilItShows() throws {
        let first = Rig()
        let second = Rig(session: first.session)
        first.host.attach(to: first.view)
        second.standing.windowVisible = false
        second.host.attach(to: second.view)
        first.host.detach()
        XCTAssertEqual(first.system.calls, [.capture, .release])

        let ticker = try XCTUnwrap(second.ticker)
        ticker.fire(1.000, target: 1.016)
        XCTAssertTrue(ticker.isPaused, "it took over and found its window hidden")
        XCTAssertTrue(second.presenter.prepared.isEmpty)
        XCTAssertTrue(second.presenter.frames.isEmpty)
        XCTAssertTrue(first.session.windowPointer.window === second.window)
        XCTAssertEqual(first.system.calls, [.capture, .release], "a hidden window holds no pointer")

        second.standing.windowVisible = true
        second.announce(NSWindow.didChangeOcclusionStateNotification)
        XCTAssertFalse(ticker.isPaused)
        XCTAssertEqual(first.system.calls, [.capture, .release, .capture])
        ticker.fire(5.000, target: 5.016)
        XCTAssertEqual(second.presenter.frames.map(\.interval), [5.016 - 5.000])
    }

    // MARK: - The view

    /// The game's view is drawn only when its host presents a frame, tells its host which window it is in, and sizes
    /// its drawable to that window's pixels.
    @MainActor
    func testTheWorldViewAttachesItsHostToTheWindowItIsIn() throws {
        let system = RecordingPointerSystem()
        let session = makeSession(system: system)
        var tickers: [StandInTicker] = []
        func host(for session: PlaySession) -> PlayHostController {
            PlayHostController(session: session, presenter: RecordingPresenter(),
                               makeTicker: { _, tick in
                                   let ticker = StandInTicker(tick: tick)
                                   tickers.append(ticker)
                                   return ticker
                               },
                               standing: { _, _ in .playing })
        }
        let view = WorldView(frame: NSRect(x: 0, y: 0, width: 320, height: 200), device: nil)
        XCTAssertTrue(view.isPaused, "drawn only when its host presents a frame")
        XCTAssertFalse(view.enableSetNeedsDisplay)
        XCTAssertFalse(view.autoResizeDrawable)
        view.host = host(for: session)
        XCTAssertEqual(system.calls, [], "not in a window yet")
        XCTAssertTrue(tickers.isEmpty)

        let window = StandInWindow.offScreen(), second = StandInWindow.offScreen()
        var published = 0
        let watches = [session.objectWillChange.sink { published += 1 },
                       session.renderState.objectWillChange.sink { published += 1 }]
        window.contentView?.addSubview(view)
        XCTAssertEqual(system.calls, [.capture])
        XCTAssertEqual(tickers.count, 1)
        XCTAssertTrue(window.acceptsMouseMovedEvents)
        XCTAssertTrue(session.windowPointer.window === window)
        let scale = window.backingScaleFactor
        XCTAssertEqual(view.layer?.contentsScale, scale)
        XCTAssertEqual(view.drawableSize, CGSize(width: 320 * scale, height: 200 * scale))

        second.contentView?.addSubview(view)
        XCTAssertEqual(system.calls, [.capture, .release, .capture], "moved to another window")
        XCTAssertEqual(tickers.count, 2)
        XCTAssertTrue(tickers[0].invalidated)
        XCTAssertFalse(window.acceptsMouseMovedEvents)
        XCTAssertTrue(second.acceptsMouseMovedEvents)
        XCTAssertTrue(session.windowPointer.window === second)
        view.setFrameSize(NSSize(width: 400, height: 300))
        XCTAssertEqual(view.drawableSize,
                       CGSize(width: 400 * second.backingScaleFactor, height: 300 * second.backingScaleFactor))

        view.removeFromSuperview()
        XCTAssertEqual(system.calls, [.capture, .release, .capture, .release], "taken out of its window")
        XCTAssertTrue(tickers[1].invalidated)
        XCTAssertFalse(second.acceptsMouseMovedEvents)
        XCTAssertNil(session.windowPointer.window)
        watches.forEach { $0.cancel() }
        XCTAssertEqual(published, 0, "moving between windows publishes nothing")

        // A host handed to a view that already sits in a window starts there at once; the one it replaces leaves.
        window.contentView?.addSubview(view)
        XCTAssertEqual(system.calls.count, 5)
        let others = RecordingPointerSystem()
        let replacement = host(for: makeSession(system: others))
        view.host = replacement
        XCTAssertEqual(system.calls, [.capture, .release, .capture, .release, .capture, .release])
        XCTAssertEqual(others.calls, [.capture])
        view.host = replacement
        XCTAssertEqual(others.calls, [.capture], "the same host again changes nothing")
        view.host = nil
        XCTAssertEqual(others.calls, [.capture, .release])
        XCTAssertFalse(window.acceptsMouseMovedEvents)
        XCTAssertEqual(tickers.count, 4)
        XCTAssertTrue(tickers.allSatisfy(\.invalidated))
    }

    /// Whatever ticks a host keeps its tick for as long as it runs, as a display link keeps its target; the host is
    /// not kept by it. A host that is gone drives nothing, and the session takes the next one.
    @MainActor
    func testTheTicksDoNotKeepTheirHostAlive() throws {
        let session = makeSession(system: RecordingPointerSystem())
        let window = StandInWindow.offScreen()
        let view = MTKView(frame: NSRect(x: 0, y: 0, width: 320, height: 200), device: nil)
        window.contentView?.addSubview(view)
        var tickers: [StandInTicker] = []
        func host(_ presenter: RecordingPresenter) -> PlayHostController {
            PlayHostController(session: session, presenter: presenter,
                               makeTicker: { _, tick in
                                   let ticker = StandInTicker(tick: tick)
                                   tickers.append(ticker)
                                   return ticker
                               },
                               standing: { _, _ in .playing })
        }
        let first = RecordingPresenter()
        weak var released: PlayHostController?
        do {
            let gone = host(first)
            gone.attach(to: view)
            released = gone
        }
        XCTAssertNil(released, "kept by nothing but its owner")
        try XCTUnwrap(tickers.first).fire(1.000, target: 1.016)
        XCTAssertTrue(first.frames.isEmpty, "a tick for a host that is gone does nothing")

        let next = RecordingPresenter()
        let successor = host(next)
        successor.attach(to: view)
        try XCTUnwrap(tickers.last).fire(2.000, target: 2.016)
        XCTAssertEqual(next.frames.map(\.ordinal), [1], "the session takes the next host")
        successor.detach()
    }

    /// The display's own ticks can be paused and stopped.
    @MainActor
    func testTheDisplaysTicksCanBePausedAndStopped() {
        let window = StandInWindow.offScreen()
        let view = MTKView(frame: NSRect(x: 0, y: 0, width: 320, height: 200), device: nil)
        window.contentView?.addSubview(view)
        let ticker = DisplayLinkTicker(view: view, tick: { _, _ in })
        XCTAssertFalse(ticker.isPaused)
        ticker.isPaused = true
        XCTAssertTrue(ticker.isPaused)
        ticker.isPaused = false
        XCTAssertFalse(ticker.isPaused)
        ticker.invalidate()
    }
}
