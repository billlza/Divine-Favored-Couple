import Combine
import GameKernel
import MetalFX
import MetalKit
import SwiftUI
import XCTest
@testable import DivineFavoredCoupleApp

/// A renderer that keeps what it was asked to draw, answers as a test says, and finishes when a test says so.
@MainActor
private final class StandInRenderer: WorldRendering {
    enum Answer {
        /// Commits a command buffer, having taken a drawable or not.
        case commit(takingDrawable: Bool)
        /// Has nowhere to draw yet and commits nothing.
        case nothingCommitted
        case fault(DrawFault)
        /// Commits what it encoded before a pass it needed could not be made, without a drawable.
        case brokenOff(DrawFault)
    }

    var answer = Answer.commit(takingDrawable: true)
    private(set) var asked: [(ordinal: Int, size: CGSize, scale: Float)] = []
    private(set) var taken: [CAMetalDrawable?] = []
    /// What the GPU still has to finish, oldest first.
    private(set) var unfinished: [@Sendable (Double?) -> Void] = []

    func render(_ frame: WorldFrame, renderState: RenderState, outputSize: CGSize, scale: Float,
                takeDrawable: () -> CAMetalDrawable?,
                completed: @escaping @Sendable (_ gpuSeconds: Double?) -> Void) throws(DrawFault) -> FrameSubmission {
        asked.append((frame.ordinal, outputSize, scale))
        switch answer {
        case .fault(let fault):
            throw fault
        case .nothingCommitted:
            return .notCommitted
        case .commit(let takingDrawable):
            if takingDrawable { taken.append(takeDrawable()) }
            unfinished.append(completed)
            return .committed
        case .brokenOff(let fault):
            unfinished.append(completed)
            return .brokenOff(fault)
        }
    }

    /// The GPU finishes the oldest frame it has, having worked on it for `gpuSeconds`, or with an error for nil.
    func finishOldest(gpuSeconds: Double? = 0.004) {
        takeOldest()(gpuSeconds)
    }

    /// What the GPU calls when it finishes the oldest frame, for a test to call on a thread of its choosing.
    func takeOldest() -> @Sendable (Double?) -> Void {
        unfinished.removeFirst()
    }
}

final class WorldPresenterTests: XCTestCase {
    private let size = CGSize(width: 64, height: 48)
    /// A sixtieth of a second to draw in, a fraction of it taken by the main thread.
    private let timing = FrameTiming(budget: 1.0 / 60, cpuSeconds: 0.002)

    @MainActor
    private func makeFrame(_ session: PlaySession) throws -> WorldFrame {
        try XCTUnwrap(session.runFrame(interval: 1.0 / 60, focus: .playing))
    }

    /// A drawable of `size` pixels, or of the tests' size, from a layer that is on no screen; one a test can read
    /// back when it is `readable`.
    @MainActor
    private func makeDrawable(_ device: any MTLDevice, size: CGSize? = nil, readable: Bool = false) throws
        -> CAMetalDrawable {
        let layer = CAMetalLayer()
        layer.device = device
        layer.pixelFormat = .bgra8Unorm
        layer.framebufferOnly = !readable
        layer.drawableSize = size ?? self.size
        return try XCTUnwrap(layer.nextDrawable())
    }

    /// A presenter whose renderer is `renderer`, prepared for a view with a device.
    @MainActor
    private func makePresenter(_ renderer: StandInRenderer, session: PlaySession, budget: FrameBudget = FrameBudget())
        throws -> WorldPresenter {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let presenter = WorldPresenter(renderState: session.renderState, budget: budget,
                                       makeRenderer: { _, _, _ in renderer }, resized: {})
        presenter.prepare(MTKView(frame: NSRect(origin: .zero, size: size), device: device))
        return presenter
    }

    // MARK: - Frames in flight

    /// The GPU works on two frames at most. A frame that finds both places taken is not drawn, and the main thread
    /// never waits for the GPU; a place comes free when the GPU finishes a frame, on whatever thread it says so.
    @MainActor
    func testTwoFramesAtMostAreInFlightAndAFrameWithoutRoomIsNotDrawn() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        let renderer = StandInRenderer()
        let budget = FrameBudget()
        let presenter = try makePresenter(renderer, session: session, budget: budget)
        let drawables = try (0..<3).map { _ in try makeDrawable(device) }
        var outcomes: [PresentOutcome] = []
        for drawable in drawables {
            outcomes.append(presenter.draw(try makeFrame(session), timing: timing, size: size,
                                           takeDrawable: { drawable }))
        }
        XCTAssertEqual(outcomes, [.drawn, .drawn, .deferred])
        XCTAssertEqual(renderer.asked.map { $0.ordinal }, [1, 2], "the third frame never reached the renderer")
        XCTAssertEqual(budget.framesInFlight, 2)

        // The GPU says it is done on a thread of its own.
        let done = expectation(description: "the GPU finished a frame")
        let finished = renderer.takeOldest()
        DispatchQueue.global().async {
            finished(0.004)
            done.fulfill()
        }
        wait(for: [done], timeout: 5)
        XCTAssertEqual(budget.framesInFlight, 1)
        XCTAssertEqual(presenter.draw(try makeFrame(session), timing: timing, size: size,
                                      takeDrawable: { drawables[2] }), .drawn)
        XCTAssertEqual(renderer.asked.map { $0.ordinal }, [1, 2, 4])
        XCTAssertEqual(budget.framesInFlight, 2)
        renderer.finishOldest()
        renderer.finishOldest()
        XCTAssertEqual(budget.framesInFlight, 0)
    }

    /// A place is given back at once when nothing was sent to the GPU, whether there was nowhere to draw, the lens
    /// could not make a picture or the targets could not be made. A frame sent without a drawable keeps its place
    /// until the GPU is done, and is not on the screen.
    @MainActor
    func testAPlaceIsGivenBackAtOnceWhenNothingWasSent() throws {
        let session = makeSession()
        let renderer = StandInRenderer()
        let budget = FrameBudget()
        let presenter = try makePresenter(renderer, session: session, budget: budget)
        func draw() throws -> PresentOutcome {
            presenter.draw(try makeFrame(session), timing: timing, size: size, takeDrawable: { nil })
        }

        renderer.answer = .nothingCommitted
        XCTAssertEqual(try draw(), .deferred)
        XCTAssertEqual(budget.framesInFlight, 0)

        renderer.answer = .fault(.camera(.degenerateView))
        XCTAssertEqual(try draw(), .failed(.camera(.degenerateView)))
        XCTAssertEqual(budget.framesInFlight, 0)
        renderer.answer = .fault(.renderTargets(width: 64, height: 48))
        XCTAssertEqual(try draw(), .failed(.renderTargets(width: 64, height: 48)))
        XCTAssertEqual(budget.framesInFlight, 0)

        renderer.answer = .commit(takingDrawable: true)
        XCTAssertEqual(try draw(), .deferred, "no drawable came, so nothing new is on the screen")
        XCTAssertEqual(budget.framesInFlight, 1)
        renderer.finishOldest()
        XCTAssertEqual(budget.framesInFlight, 0)

        renderer.answer = .commit(takingDrawable: false)
        XCTAssertEqual(try draw(), .deferred)
        XCTAssertEqual(budget.framesInFlight, 1)
        renderer.finishOldest()
        XCTAssertEqual(budget.framesInFlight, 0)
        XCTAssertEqual(renderer.asked.count, 5)
    }

    /// A frame broken off after its command buffer was made, when a pass it needs cannot be, is reported as failed;
    /// what was sent keeps its place until the GPU is done with it and gives it back then, once. Giving it back at
    /// once as well would give one place back twice when the GPU finished.
    @MainActor
    func testAFrameBrokenOffAfterItWasSentKeepsItsPlaceUntilTheGPUIsDone() throws {
        let session = makeSession()
        let renderer = StandInRenderer()
        let budget = FrameBudget()
        let presenter = try makePresenter(renderer, session: session, budget: budget)
        let fault = DrawFault.scenery("白鹿之形无法绘制")
        renderer.answer = .brokenOff(fault)
        XCTAssertEqual(presenter.draw(try makeFrame(session), timing: timing, size: size, takeDrawable: { nil }),
                       .failed(fault))
        XCTAssertEqual(budget.framesInFlight, 1, "the GPU still holds what was sent")
        // The GPU says it is done on a thread of its own, and the place comes free.
        let done = expectation(description: "the GPU finished the broken frame")
        let finished = renderer.takeOldest()
        DispatchQueue.global().async {
            finished(nil)
            done.fulfill()
        }
        wait(for: [done], timeout: 5)
        XCTAssertEqual(budget.framesInFlight, 0)
        renderer.answer = .commit(takingDrawable: false)
        XCTAssertEqual(presenter.draw(try makeFrame(session), timing: timing, size: size, takeDrawable: { nil }),
                       .deferred, "the next frame finds its place")
        renderer.finishOldest()
        XCTAssertEqual(budget.framesInFlight, 0)
    }

    @MainActor
    func testTheBudgetCountsPlacesUpToItsLimit() {
        let budget = FrameBudget(limit: 3)
        XCTAssertEqual(FrameBudget().limit, 2)
        XCTAssertEqual((0..<4).map { _ in budget.reserve() }, [true, true, true, false])
        XCTAssertEqual(budget.framesInFlight, 3)
        budget.release()
        XCTAssertEqual(budget.framesInFlight, 2)
        XCTAssertTrue(budget.reserve())
        XCTAssertFalse(budget.reserve())
        for _ in 0..<3 { budget.release() }
        XCTAssertEqual(budget.framesInFlight, 0)
    }

    // MARK: - The scale frames are drawn at

    /// While dynamic resolution is on, each frame is drawn at the governor's step, and each frame's GPU time reaches
    /// the governor tagged with the step that frame was drawn at, with the host's timing: a GPU over its budget steps
    /// the scale down and keeps it going down, and a cheap GPU steps it back up only while the main thread has room.
    @MainActor
    func testFramesAreDrawnAtTheStepTheirGPUTimesCallFor() throws {
        let session = makeSession()
        session.renderState.dynamicResolutionEnabled = true
        let renderer = StandInRenderer()
        renderer.answer = .commit(takingDrawable: false)
        let presenter = try makePresenter(renderer, session: session)
        // A budget a binary fraction long counts down the quarter of a second each change holds for exactly.
        let budget = 1.0 / 128
        func frames(_ count: Int, gpu: Double, cpu: Double) throws {
            for _ in 0..<count {
                _ = presenter.draw(try makeFrame(session), timing: FrameTiming(budget: budget, cpuSeconds: cpu),
                                   size: size, takeDrawable: { nil })
                renderer.finishOldest(gpuSeconds: gpu)
            }
        }
        func scales() -> [Float] {
            renderer.asked.map(\.scale)
        }
        let step = { (below: Int) in try XCTUnwrap(ResolutionGovernor.Step(below: below)).scale }

        // Nine times make the median, so the tenth frame is the first drawn a step down; each change then holds for
        // 32 frames of budget, and only the times of frames drawn at the new step count.
        try frames(42, gpu: budget, cpu: budget / 2)
        XCTAssertEqual(scales(), Array(repeating: 1, count: 9) + Array(repeating: try step(1), count: 32) + [try step(2)])

        // Cheap for the GPU, but the main thread takes more than 90% of the budget: no step up.
        try frames(40, gpu: budget / 2, cpu: budget * 0.95)
        XCTAssertEqual(Set(scales().suffix(40)), [try step(2)])
        // With room on the main thread again, the step goes up once most of its nine latest times say so.
        try frames(5, gpu: budget / 2, cpu: budget / 2)
        XCTAssertEqual(scales().suffix(5), Array(repeating: try step(2), count: 4) + [try step(1)])
        XCTAssertEqual(presenter.governor.unusableGPUTimes, 0)
        XCTAssertEqual(presenter.governor.unusableBudgets, 0)
    }

    /// A frame the GPU reports an error for, or a time that is no duration, holds the step and is counted, as is a
    /// budget no display gives; none of them is ever taken for a cheap frame. The performance overlay shows the
    /// counts and the scale.
    @MainActor
    func testATimeThatIsNoDurationHoldsTheStepAndIsCounted() throws {
        let overlaid = WindowConfig.showPerformanceOverlay
        WindowConfig.showPerformanceOverlay = true
        let monitor = PerformanceMonitor.shared
        defer {
            WindowConfig.showPerformanceOverlay = overlaid
            monitor.showResolution(scale: 1, unusableGPUTimes: 0, unusableBudgets: 0)
        }
        let session = makeSession()
        session.renderState.dynamicResolutionEnabled = true
        let renderer = StandInRenderer()
        renderer.answer = .commit(takingDrawable: false)
        let presenter = try makePresenter(renderer, session: session)
        let budget = 1.0 / 128
        func frames(_ count: Int, gpu: Double?, budget frameBudget: Double = budget) throws {
            for _ in 0..<count {
                _ = presenter.draw(try makeFrame(session),
                                   timing: FrameTiming(budget: frameBudget, cpuSeconds: budget / 2),
                                   size: size, takeDrawable: { nil })
                renderer.finishOldest(gpuSeconds: gpu)
            }
        }
        // A step down, then steady between the thresholds: a cheap frame would step it up, a dear one down.
        try frames(10, gpu: budget)
        try frames(32, gpu: budget * 0.8)
        let held = presenter.governor.step
        XCTAssertEqual(held, ResolutionGovernor.Step(below: 1))
        for gpu in [nil, 0, -budget, .nan, .infinity] as [Double?] {
            try frames(20, gpu: gpu)
        }
        // The next frame takes in the last of them.
        try frames(1, gpu: budget * 0.8)
        XCTAssertEqual(presenter.governor.step, held, "nothing that is no duration counts as cheap or dear")
        XCTAssertEqual(presenter.governor.unusableGPUTimes, 100)
        for frameBudget in [0, 1, .nan, -budget] {
            try frames(1, gpu: budget * 0.8, budget: frameBudget)
        }
        XCTAssertEqual(presenter.governor.unusableBudgets, 4)
        XCTAssertEqual(presenter.governor.unusableGPUTimes, 100)
        XCTAssertEqual(Set(renderer.asked.suffix(105).map(\.scale)), [held.scale])
        XCTAssertEqual([monitor.unusableGPUTimes, monitor.unusableBudgets, monitor.internalScalePercent], [100, 4, 95])
    }

    /// While the render settings turn dynamic resolution off, frames are drawn at the settings' own scale, kept to
    /// 0.60–1.00, and the governor starts over: back on, it begins from the whole picture and what it measures then.
    @MainActor
    func testWithDynamicResolutionOffTheSettingsScaleIsDrawnAndTheGovernorStartsOver() throws {
        let session = makeSession()
        let state = session.renderState
        state.dynamicResolutionEnabled = true
        let renderer = StandInRenderer()
        renderer.answer = .commit(takingDrawable: false)
        let presenter = try makePresenter(renderer, session: session)
        let budget = 1.0 / 128
        func frames(_ count: Int, gpu: Double) throws {
            for _ in 0..<count {
                _ = presenter.draw(try makeFrame(session), timing: FrameTiming(budget: budget, cpuSeconds: budget / 2),
                                   size: size, takeDrawable: { nil })
                renderer.finishOldest(gpuSeconds: gpu)
            }
        }
        try frames(10, gpu: budget)
        XCTAssertEqual(presenter.governor.step, ResolutionGovernor.Step(below: 1))

        state.dynamicResolutionEnabled = false
        state.renderScalePermille = 700
        try frames(2, gpu: budget)
        state.renderScalePermille = 400
        try frames(1, gpu: budget)
        state.renderScalePermille = 1000
        try frames(1, gpu: budget)
        state.renderScalePermille = 1500
        try frames(1, gpu: budget)
        XCTAssertEqual(renderer.asked.suffix(5).map(\.scale), [0.7, 0.7, ResolutionGovernor.Step.coarsest.scale, 1, 1])
        XCTAssertEqual(presenter.governor.step, .full)

        // The frames drawn at the settings' scale say nothing of the governor's steps.
        state.dynamicResolutionEnabled = true
        try frames(9, gpu: budget)
        XCTAssertEqual(Set(renderer.asked.suffix(9).map(\.scale)), [1])
        try frames(1, gpu: budget)
        XCTAssertEqual(renderer.asked.last?.scale, try XCTUnwrap(ResolutionGovernor.Step(below: 1)).scale)
    }

    /// The mailbox hands the main thread the latest GPU time posted since it last looked, with the step it was
    /// measured at, from whatever thread it was posted on.
    func testTheMailboxHandsOnTheLatestTimeOnce() throws {
        let mailbox = GPUTimeMailbox()
        XCTAssertNil(mailbox.take())
        let coarsest = ResolutionGovernor.GPUTime(step: .coarsest, seconds: 0.006)
        for time in [ResolutionGovernor.GPUTime(step: .full, seconds: 0.0125), coarsest,
                     ResolutionGovernor.GPUTime(step: ResolutionGovernor.Step(below: 3), seconds: nil),
                     ResolutionGovernor.GPUTime(step: nil, seconds: 0.001),
                     ResolutionGovernor.GPUTime(step: nil, seconds: nil)] {
            mailbox.post(time)
            let taken = try XCTUnwrap(mailbox.take())
            XCTAssertEqual(taken.step, time.step)
            XCTAssertEqual(taken.seconds.map { Float($0) }, time.seconds.map { Float($0) })
            XCTAssertNil(mailbox.take(), "taken once")
        }
        mailbox.post(ResolutionGovernor.GPUTime(step: .full, seconds: 0.02))
        mailbox.post(coarsest)
        XCTAssertEqual(mailbox.take()?.step, .coarsest, "a newer time takes the place of one not taken")

        let posted = expectation(description: "posted from another thread")
        DispatchQueue.global().async {
            mailbox.post(coarsest)
            posted.fulfill()
        }
        wait(for: [posted], timeout: 5)
        XCTAssertEqual(mailbox.take()?.step, .coarsest)
    }

    /// The scale shown on the performance overlay is published only when it changes.
    @MainActor
    func testTheScaleShownIsPublishedOnlyWhenItChanges() {
        let monitor = PerformanceMonitor.shared
        monitor.showResolution(scale: 0.85, unusableGPUTimes: 2, unusableBudgets: 1)
        var published = 0
        let watch = monitor.objectWillChange.sink { published += 1 }
        monitor.showResolution(scale: 0.85, unusableGPUTimes: 2, unusableBudgets: 1)
        XCTAssertEqual(published, 0)
        monitor.showResolution(scale: 0.8, unusableGPUTimes: 2, unusableBudgets: 1)
        XCTAssertEqual(published, 1)
        XCTAssertEqual(monitor.internalScalePercent, 80)
        monitor.showResolution(scale: 0.8, unusableGPUTimes: 3, unusableBudgets: 1)
        XCTAssertEqual(published, 2)
        XCTAssertEqual(monitor.unusableGPUTimes, 3)
        monitor.showResolution(scale: 0.8, unusableGPUTimes: 3, unusableBudgets: 2)
        XCTAssertEqual(published, 3)
        XCTAssertEqual(monitor.unusableBudgets, 2)
        watch.cancel()
        monitor.showResolution(scale: 1, unusableGPUTimes: 0, unusableBudgets: 0)
    }

    // MARK: - The view

    /// The renderer is made once, for the first view with a device the presenter is prepared for, in that view's
    /// formats. Until there is a renderer, a frame is not drawn. Every change of the drawable's size asks for a new
    /// picture.
    @MainActor
    func testTheRendererIsMadeOnceForAViewWithADeviceAndEveryResizeAsksForAPicture() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        let renderer = StandInRenderer()
        var made: [MTLPixelFormat] = [], resizes = 0
        let presenter = WorldPresenter(renderState: session.renderState,
                                       makeRenderer: { view, _, state in
                                           XCTAssertTrue(state === session.renderState)
                                           made.append(view.colorPixelFormat)
                                           return renderer
                                       },
                                       resized: { resizes += 1 })
        XCTAssertEqual(presenter.draw(try makeFrame(session), timing: timing, size: size, takeDrawable: { nil }),
                       .deferred, "nothing to draw with yet")
        // A view without a device has nothing to draw with either.
        presenter.prepare(MTKView(frame: .zero, device: nil))
        XCTAssertEqual(presenter.draw(try makeFrame(session), timing: timing, size: size, takeDrawable: { nil }),
                       .deferred)
        XCTAssertEqual(made, [])
        XCTAssertTrue(renderer.asked.isEmpty)

        let view = WorldView(frame: NSRect(origin: .zero, size: size), device: device)
        presenter.prepare(view)
        presenter.prepare(view)
        XCTAssertEqual(made, [.bgra8Unorm])
        let drawable = try makeDrawable(device)
        XCTAssertEqual(presenter.draw(try makeFrame(session), timing: timing, size: size, takeDrawable: { drawable }),
                       .drawn)
        renderer.finishOldest()

        XCTAssertEqual(resizes, 0)
        presenter.mtkView(view, drawableSizeWillChange: CGSize(width: 32, height: 24))
        presenter.mtkView(MTKView(frame: .zero, device: nil), drawableSizeWillChange: size)
        XCTAssertEqual(resizes, 2)
        XCTAssertEqual(made, [.bgra8Unorm])
    }

    /// Presenting draws through the view, with the frame it was given and the view's drawable size. A draw the view
    /// makes by itself, with no frame to show, draws nothing.
    @MainActor
    func testPresentingDrawsTheFrameItWasGivenIntoTheView() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        let renderer = StandInRenderer()
        let presenter = WorldPresenter(renderState: session.renderState, makeRenderer: { _, _, _ in renderer },
                                       resized: {})
        let view = WorldView(frame: NSRect(origin: .zero, size: size), device: device)
        view.delegate = presenter
        presenter.prepare(view)
        let window = StandInWindow.offScreen()
        window.contentView?.addSubview(view)
        XCTAssertEqual(view.drawableSize, CGSize(width: size.width * window.backingScaleFactor,
                                                 height: size.height * window.backingScaleFactor))

        let frame = try makeFrame(session)
        XCTAssertEqual(presenter.present(frame, timing: timing, in: view), .drawn)
        XCTAssertEqual(renderer.asked.map { $0.ordinal }, [frame.ordinal])
        XCTAssertEqual(renderer.asked.map { $0.size }, [view.drawableSize])
        let drawable = try XCTUnwrap(renderer.taken.first ?? nil, "the view's own drawable")
        XCTAssertEqual(CGSize(width: drawable.texture.width, height: drawable.texture.height), view.drawableSize)

        view.draw()
        XCTAssertEqual(renderer.asked.count, 1, "nothing to show, nothing drawn")
        renderer.finishOldest()
    }

    /// The interface makes and lays out the game's view without loading or publishing anything, since it may not be
    /// told of changes while it is laid out: the renderer is made by the host's first tick.
    @MainActor
    func testTheInterfaceMakesTheGamesViewWithoutLoadingOrPublishingAnything() throws {
        let session = makeSession()
        var published = 0
        let watches = [session.objectWillChange.sink { published += 1 },
                       session.renderState.objectWillChange.sink { published += 1 }]
        let window = StandInWindow.offScreen()
        let hosting = NSHostingView(rootView: WorldViewRepresentable(session: session))
        hosting.frame = NSRect(origin: .zero, size: size)
        window.contentView?.addSubview(hosting)
        hosting.layoutSubtreeIfNeeded()

        func worldView(in view: NSView) -> WorldView? {
            view as? WorldView ?? view.subviews.lazy.compactMap(worldView(in:)).first
        }
        let view = try XCTUnwrap(worldView(in: hosting))
        XCTAssertNotNil(view.host)
        XCTAssertTrue(view.window === window)
        XCTAssertNil(session.renderState.character3DRenderer)
        XCTAssertEqual(published, 0)
        hosting.removeFromSuperview()
        watches.forEach { $0.cancel() }
    }

    // MARK: - The renderer

    /// The game's renderer commits every frame it starts, says how long the GPU took over it once the GPU is done,
    /// and takes the drawable once. A lens that cannot make a picture is refused before anything is sent.
    @MainActor
    func testTheRendererCommitsWhatItStartsAndRefusesALensThatCannotMakeAPicture() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        let view = WorldView(frame: NSRect(origin: .zero, size: size), device: device)
        let renderer = WorldPresenter.metalRenderer(for: view, device: device, renderState: session.renderState)
        let frame = try makeFrame(session)

        let finished = expectation(description: "the GPU is done with the frame")
        let told = GPUTimeMailbox()
        let drawable = try makeDrawable(device)
        var taken = 0
        let submission = try renderer.render(frame, renderState: session.renderState, outputSize: size, scale: 1,
                                            takeDrawable: {
                                                taken += 1
                                                return drawable
                                            },
                                            completed: { seconds in
                                                told.post(ResolutionGovernor.GPUTime(step: .full, seconds: seconds))
                                                finished.fulfill()
                                            })
        XCTAssertEqual(submission, .committed)
        XCTAssertEqual(taken, 1)
        wait(for: [finished], timeout: 10)
        XCTAssertGreaterThan(try XCTUnwrap(told.take()?.usableSeconds, "the GPU's time for the frame"), 0)

        let broken = WorldFrame(
            ordinal: frame.ordinal + 1, interval: frame.interval, ambienceSeconds: frame.ambienceSeconds,
            ambienceTime: frame.ambienceTime, figure: frame.figure,
            camera: CameraPose(eye: frame.camera.target, target: frame.camera.target, fieldOfView: frame.camera.fieldOfView),
            projection: frame.projection, scene: nil, godRays: frame.godRays, reduceMotion: false)
        let never = expectation(description: "nothing was sent")
        never.isInverted = true
        XCTAssertThrowsError(try renderer.render(broken, renderState: session.renderState, outputSize: size, scale: 1,
                                                 takeDrawable: {
                                                     taken += 1
                                                     return nil
                                                 },
                                                 completed: { _ in never.fulfill() })) { error in
            XCTAssertEqual(error as? DrawFault, .camera(.degenerateView))
        }
        XCTAssertEqual(taken, 1, "no drawable is taken for a frame that is refused")
        wait(for: [never], timeout: 0.5)
    }


    /// A frame that reaches no drawable has no time to tell: what the GPU did of it is not a whole frame's work, so it
    /// is never taken for a cheap frame.
    @MainActor
    func testAFrameThatReachesNoDrawableTellsNoTime() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        // A renderer made on its own has loaded no textures for the parallax layers, and this test draws none.
        session.renderState.parallaxLayers = []
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let finished = expectation(description: "the GPU is done with the frame")
        let told = GPUTimeMailbox()
        var taken = 0
        XCTAssertEqual(try renderer.render(try makeFrame(session), renderState: session.renderState,
                                           outputSize: size, scale: 1,
                                           takeDrawable: {
                                               taken += 1
                                               return nil
                                           },
                                           completed: { seconds in
                                               told.post(ResolutionGovernor.GPUTime(step: .full, seconds: seconds))
                                               finished.fulfill()
                                           }), .committed)
        wait(for: [finished], timeout: 10)
        XCTAssertEqual(taken, 1, "the drawable was asked for")
        XCTAssertNil(try XCTUnwrap(told.take(), "the GPU said it was done").seconds)
    }

    /// Once a command buffer exists it is committed whatever its encoding meets, and says once that the GPU is done
    /// with it: a fault met while encoding comes back with the buffer rather than thrown, and only a buffer holding a
    /// whole frame, drawn into a drawable, tells the GPU's time.
    @MainActor
    func testABufferIsCommittedWhateverItsEncodingMeets() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let fault = DrawFault.scenery("a pass the cast needs")
        for (encoded, expected, timed) in [
            (Result<Bool, DrawFault>.failure(fault), FrameSubmission.brokenOff(fault), false),
            (.success(true), .committed, true),
            (.success(false), .committed, false),
        ] {
            let buffer = try XCTUnwrap(queue.makeCommandBuffer())
            let done = expectation(description: "the GPU is done with the buffer encoded as \(encoded)")
            let told = GPUTimeMailbox()
            let submission = MetalRenderer.submit(
                buffer,
                completed: { seconds in
                    told.post(ResolutionGovernor.GPUTime(step: .full, seconds: seconds))
                    done.fulfill()
                },
                encode: { () throws(DrawFault) -> Bool in try encoded.get() })
            XCTAssertEqual(submission, expected)
            wait(for: [done], timeout: 10)
            XCTAssertEqual(buffer.status, .completed, "\(expected): committed, and finished by the GPU")
            let seconds = try XCTUnwrap(told.take(), "\(expected): the GPU said it was done").seconds
            XCTAssertEqual(seconds != nil, timed, "\(expected): its time is told only for a whole frame")
        }
    }

    /// Draws `frame` with `renderer` for a drawable `size` large at `scale`, and waits until the GPU is done with it.
    @MainActor
    private func draw(_ frame: WorldFrame, with renderer: MetalRenderer, state: RenderState, size: CGSize,
                      scale: Float, readable: Bool = false) throws -> CAMetalDrawable {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let drawable = try makeDrawable(device, size: size, readable: readable)
        let done = expectation(description: "drawn at \(scale)")
        XCTAssertEqual(try renderer.render(frame, renderState: state, outputSize: size, scale: scale,
                                           takeDrawable: { drawable }, completed: { _ in done.fulfill() }), .committed)
        wait(for: [done], timeout: 10)
        return drawable
    }

    /// `frame` with its eye and its target moved `nudge` metres along x, and with `rays` for god rays when given.
    @MainActor
    private func moved(_ frame: WorldFrame, by nudge: Float, rays: RenderState.GodRayRenderState? = nil) -> WorldFrame {
        let offset = SIMD3<Float>(nudge, 0, 0)
        return WorldFrame(
            ordinal: frame.ordinal, interval: frame.interval, ambienceSeconds: frame.ambienceSeconds,
            ambienceTime: frame.ambienceTime, figure: frame.figure,
            camera: CameraPose(eye: frame.camera.eye + offset, target: frame.camera.target + offset,
                               fieldOfView: frame.camera.fieldOfView),
            projection: frame.projection, scene: frame.scene, godRays: rays ?? frame.godRays,
            reduceMotion: frame.reduceMotion)
    }

    /// The bytes of `region` of `texture`, all of it when none is given, row after row, once the GPU is done with it.
    @MainActor
    private func bytes(of texture: MTLTexture, in region: MTLRegion? = nil, queue: MTLCommandQueue) throws -> [UInt8] {
        let region = region ?? MTLRegionMake2D(0, 0, texture.width, texture.height)
        let formats: [MTLPixelFormat: Int] = [.rgba16Float: 8, .bgra8Unorm: 4, .depth32Float: 4]
        let pixel = try XCTUnwrap(formats[texture.pixelFormat], "a format the tests read back")
        let row = region.size.width * pixel, length = row * region.size.height
        let buffer = try XCTUnwrap(queue.device.makeBuffer(length: length, options: .storageModeShared))
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let blit = try XCTUnwrap(command.makeBlitCommandEncoder())
        blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: region.origin, sourceSize: region.size,
                  to: buffer, destinationOffset: 0, destinationBytesPerRow: row, destinationBytesPerImage: length)
        blit.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed)
        return [UInt8](UnsafeRawBufferPointer(start: buffer.contents(), count: length))
    }

    /// The bytes of the bands four texels wide that begin `gap` texels beyond the top left `area` of `texture`: right
    /// of it, down past the band below it, and below it.
    @MainActor
    private func bands(of texture: MTLTexture, beyond area: MetalRenderer.ContentArea, gap: Int,
                       queue: MTLCommandQueue) throws -> [UInt8] {
        let reach = 4, right = area.width + gap, below = area.height + gap
        precondition(right + reach <= texture.width && below + reach <= texture.height, "the bands lie inside the texture")
        return try bytes(of: texture, in: MTLRegionMake2D(right, 0, reach, below + reach), queue: queue)
            + bytes(of: texture, in: MTLRegionMake2D(0, below, right, reach), queue: queue)
    }

    /// The depths in `texture`, a 32-bit float depth texture, along the right and the bottom edges of its top left
    /// `area`.
    @MainActor
    private func edgeDepths(of texture: MTLTexture, in area: MetalRenderer.ContentArea, queue: MTLCommandQueue) throws
        -> (right: [Float], bottom: [Float]) {
        func depths(_ region: MTLRegion) throws -> [Float] {
            let raw = try bytes(of: texture, in: region, queue: queue)
            return stride(from: 0, to: raw.count, by: 4).map { offset in
                raw.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: offset, as: Float.self) }
            }
        }
        return (try depths(MTLRegionMake2D(area.width - 1, 0, 1, area.height)),
                try depths(MTLRegionMake2D(0, area.height - 1, area.width, 1)))
    }

    /// How many bytes two pictures of the same size differ in.
    private func differing(_ a: [UInt8], _ b: [UInt8], file: StaticString = #filePath, line: UInt = #line) -> Int {
        XCTAssertEqual(a.count, b.count, "pictures of the same size", file: file, line: line)
        return zip(a, b).filter { $0 != $1 }.count
    }

    /// The targets are made once for a drawable's size, whatever scale its frames are drawn at, and anew only when
    /// the drawable changes size: a frame at a smaller scale is drawn into part of them. The spatial scaler is made
    /// with them on a device that has MetalFX.
    @MainActor
    func testTheTargetsAreMadeOncePerDrawableSizeWhateverTheScale() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let session = makeSession()
        // A renderer made on its own has loaded no textures for the parallax layers, and this test draws none.
        session.renderState.parallaxLayers = []
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let frame = try makeFrame(session)
        func textures(_ targets: MetalRenderer.RenderTargets) -> [ObjectIdentifier] {
            [targets.sceneColor, targets.sceneDepth, targets.stagDepth, targets.stagCover, targets.fog,
             targets.ambientOcclusion, targets.godRays,
             targets.bloomComposite, targets.finalComposite, targets.taaHistory, targets.taaOutput, targets.antialiased,
             targets.occlusion, targets.bloomExtract, targets.bloomBlurA, targets.bloomBlurB, targets.upscaled,
             targets.shadowMap].map { ObjectIdentifier($0) }
        }
        XCTAssertNil(renderer.targets)
        _ = try draw(frame, with: renderer, state: session.renderState, size: size, scale: 1)
        let made = try XCTUnwrap(renderer.targets)
        XCTAssertEqual([made.width, made.height, made.sceneColor.width, made.sceneColor.height,
                        made.upscaled.width, made.upscaled.height], [64, 48, 64, 48, 64, 48])
        XCTAssertEqual([made.bloomBlurB.width, made.bloomBlurB.height, made.occlusion.width, made.occlusion.height],
                       [32, 24, 32, 24])
        // The White Stag's depth and cover, as large as the frame, in the formats the sword's pipelines draw them in.
        XCTAssertEqual([made.stagDepth.width, made.stagDepth.height, made.stagCover.width, made.stagCover.height],
                       [64, 48, 64, 48])
        XCTAssertEqual([made.stagDepth.pixelFormat, made.stagCover.pixelFormat],
                       [made.sceneDepth.pixelFormat, SwordArtRenderer.coverFormat])
        XCTAssertEqual(made.spatialScaler != nil, MTLFXSpatialScalerDescriptor.supportsDevice(device))
        for scale: Float in [0.6, 0.85, 0.6, 1] {
            _ = try draw(frame, with: renderer, state: session.renderState, size: size, scale: scale)
            XCTAssertEqual(textures(try XCTUnwrap(renderer.targets)), textures(made), "\(scale)")
        }

        let larger = CGSize(width: 80, height: 60)
        _ = try draw(frame, with: renderer, state: session.renderState, size: larger, scale: 0.6)
        let remade = try XCTUnwrap(renderer.targets)
        XCTAssertEqual([remade.width, remade.height, remade.bloomBlurB.width, remade.bloomBlurB.height], [80, 60, 40, 30])
        XCTAssertTrue(Set(textures(remade)).isDisjoint(with: textures(made)), "every target made anew")
    }

    /// Fills everything of `texture` beyond its top left `area` with what `clear` clears a texture of its kind to,
    /// leaving the area as it is.
    @MainActor
    private func fill(_ texture: MTLTexture, beyond area: MetalRenderer.ContentArea, queue: MTLCommandQueue,
                      clear: (MTLRenderPassDescriptor, MTLTexture) -> Void) throws {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: texture.pixelFormat, width: texture.width, height: texture.height, mipmapped: false)
        descriptor.usage = [.renderTarget]
        descriptor.storageMode = .private
        let filled = try XCTUnwrap(queue.device.makeTexture(descriptor: descriptor))
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let pass = MTLRenderPassDescriptor()
        clear(pass, filled)
        try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass)).endEncoding()
        let blit = try XCTUnwrap(command.makeBlitCommandEncoder())
        func copy(x: Int, y: Int, width: Int, height: Int) {
            guard width > 0, height > 0 else { return }
            let origin = MTLOrigin(x: x, y: y, z: 0)
            blit.copy(from: filled, sourceSlice: 0, sourceLevel: 0, sourceOrigin: origin,
                      sourceSize: MTLSize(width: width, height: height, depth: 1), to: texture, destinationSlice: 0,
                      destinationLevel: 0, destinationOrigin: origin)
        }
        // Right of the area, from top to bottom, and below it.
        copy(x: area.width, y: 0, width: texture.width - area.width, height: texture.height)
        copy(x: 0, y: area.height, width: area.width, height: texture.height - area.height)
        blit.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed)
    }

    /// The arena's session, and one on the road, each with the frame it shows first. The road's scene is made for the
    /// renderer's own targets, as the game makes it. The parallax layers are left out: a renderer made on its own has
    /// loaded no textures for them, and their particles move on with every frame drawn.
    @MainActor
    private func arenaAndRoad() throws -> [(place: String, session: PlaySession, shown: WorldFrame)] {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let arena = makeSession(), road = makeSession()
        let targets = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: .bgra8Unorm)
        try road.enterWorld(CangyunWalkRoute.load(.pingxi),
                            scene: CangyunRuntimeScene.load(.pingxi, device: device, colorFormat: targets),
                            checkpoint: nil)
        return try [("arena", arena), ("road", road)].map { place, session in
            session.renderState.parallaxLayers = []
            let shown = try makeFrame(session)
            XCTAssertEqual(shown.scene != nil, place == "road", "the road has its own scene, the arena none")
            return (place, session, shown)
        }
    }

    /// A frame drawn at 0.60 of its drawable reads nothing of its targets beyond its own part of them: whatever lies
    /// there, the picture comes out the same to the last bit, out to the drawable's edges, through every pass, the
    /// half-sized ones and the history included, in the arena and on the road, with the god rays on and off.
    ///
    /// At 213 × 213 the frame's part, 128 × 128, and its half, 64 × 64, end where the GPU's tiles do, so the passes
    /// leave what lies beyond them as it was, as the test checks: a tap past the part's edges would find it. Only the
    /// spatial scaler's input has the part's edge copied out past it, since the scaler reads a little beyond the part,
    /// and what lies beyond that copy is left as well. The rays march towards a light in the far corner, the scene
    /// reaches the part's right and bottom edges, where ambient occlusion and TAA look at their neighbours, and what
    /// lies beyond differs in every channel. At 101 × 67 the part ends between texels, and passes may store whole tiles
    /// over what lies just beyond it: there only taps that reach further would find it.
    @MainActor
    func testAFrameDrawnInPartOfItsTargetsReadsNothingBeyondThatPart() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let sizes = [(CGSize(width: 213, height: 213), MetalRenderer.ContentArea(width: 128, height: 128), true),
                     (CGSize(width: 101, height: 67), MetalRenderer.ContentArea(width: 61, height: 40), false)]
        for (place, session, shown) in try arenaAndRoad() {
            let state = session.renderState
            state.taaEnabled = true
            state.cameraState.glowIntensityPermille = 1000
            for (size, content, edgesOnTiles) in sizes {
                for raysEnabled in [true, false] {
                    let label = "\(place), \(Int(size.width)) × \(Int(size.height)), god rays \(raysEnabled)"
                    var rays = shown.godRays
                    rays.enabled = raysEnabled
                    rays.lightPosition01 = SIMD2<Float>(1, 1)
                    let still = moved(shown, by: 0, rays: rays)
                    // The camera moves a little for the frame compared, so the history differs from what is drawn.
                    let aside = moved(shown, by: 0.05, rays: rays)
                    let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
                    /// The second of two frames at 0.60, after a frame at another scale started the history again,
                    /// with everything beyond the frame's part of the targets filled with `color` and `depth`.
                    func picture(beyondFilledWith color: MTLClearColor, depth: Double) throws -> [UInt8] {
                        _ = try draw(still, with: renderer, state: state, size: size, scale: 0.65)
                        let before = try bytes(of: draw(still, with: renderer, state: state, size: size, scale: 0.6,
                                                        readable: true).texture, queue: queue)
                        let targets = try XCTUnwrap(renderer.targets)
                        let parts = [targets.sceneColor, targets.fog, targets.ambientOcclusion, targets.godRays,
                                     targets.bloomComposite, targets.finalComposite, targets.taaHistory,
                                     targets.taaOutput, targets.antialiased].map { ($0, content) }
                            + [targets.occlusion, targets.bloomExtract, targets.bloomBlurA, targets.bloomBlurB]
                            .map { ($0, content.half) }
                        // The whole drawable is brought up into the upscaled target, so nothing of it is left as filled.
                        for (texture, area) in parts + [(targets.upscaled, content)] {
                            try fill(texture, beyond: area, queue: queue) { pass, filled in
                                pass.colorAttachments[0].texture = filled
                                pass.colorAttachments[0].loadAction = .clear
                                pass.colorAttachments[0].storeAction = .store
                                pass.colorAttachments[0].clearColor = color
                            }
                        }
                        try fill(targets.sceneDepth, beyond: content, queue: queue) { pass, filled in
                            pass.depthAttachment.texture = filled
                            pass.depthAttachment.loadAction = .clear
                            pass.depthAttachment.storeAction = .store
                            pass.depthAttachment.clearDepth = depth
                        }
                        // The scaler's input has the part's edge copied out past it, for the scaler to read there.
                        let beyond = (parts + [(targets.sceneDepth, content)]).map { texture, area in
                            (texture, area, texture === targets.antialiased && targets.spatialScaler != nil
                                ? MetalRenderer.scalerMargin : 0)
                        }
                        func leftBeyond() throws -> [[UInt8]] {
                            try beyond.map { try bands(of: $0.0, beyond: $0.1, gap: $0.2, queue: queue) }
                        }
                        let left = edgesOnTiles ? try leftBeyond() : []

                        let shownAside = try bytes(of: draw(aside, with: renderer, state: state, size: size, scale: 0.6,
                                                            readable: true).texture, queue: queue)
                        XCTAssertGreaterThan(differing(shownAside, before), 0, "the world moved with the eye: \(label)")
                        // The scene reaches the right and bottom edges of the frame's part, where ambient occlusion
                        // and TAA look past them unless held to the part.
                        let edges = try edgeDepths(of: targets.sceneDepth, in: content, queue: queue)
                        XCTAssertTrue(edges.right.contains { $0 < 0.9999 }, "something along the right edge: \(label)")
                        XCTAssertTrue(edges.bottom.contains { $0 < 0.9999 }, "something along the bottom edge: \(label)")
                        if edgesOnTiles {
                            let after = try leftBeyond()
                            XCTAssertEqual(zip(after, left).filter { $0 != $1 }.count, 0,
                                           "what lies beyond the frame's part was left as it was: \(label)")
                        }
                        return shownAside
                    }
                    let dark = try picture(beyondFilledWith: MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0), depth: 0)
                    let bright = try picture(beyondFilledWith: MTLClearColor(red: 60, green: 40, blue: 60, alpha: 1),
                                             depth: 1)
                    XCTAssertEqual(dark.count, Int(size.width) * Int(size.height) * 4)
                    XCTAssertEqual(differing(dark, bright), 0, label)
                }
            }
        }
    }

    /// A frame drawn at 0.60 of its drawable shows the whole picture a frame drawn at the drawable's size shows, only
    /// softer, in the arena and on the road: it fills its part of the targets, through a lens made for that part's
    /// shape.
    @MainActor
    func testAFrameDrawnAtASmallerScaleShowsTheWholePicture() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let size = CGSize(width: 101, height: 67)
        /// How far apart two pictures are on average, in the colour channels, from 0 to 1.
        func difference(_ a: [UInt8], _ b: [UInt8]) -> Double {
            let channels = stride(from: 0, to: a.count, by: 4).flatMap { [$0, $0 + 1, $0 + 2] }
            return channels.reduce(0) { $0 + abs(Double(a[$1]) - Double(b[$1])) } / Double(channels.count * 255)
        }
        /// The picture in blocks eight pixels square, each block's colour channels averaged, from 0 to 1.
        func blocks(_ picture: [UInt8]) -> [Double] {
            let width = Int(size.width), height = Int(size.height)
            return stride(from: 0, to: height - 7, by: 8).flatMap { top in
                stride(from: 0, to: width - 7, by: 8).flatMap { left in
                    (0..<3).map { channel in
                        var sum = 0.0
                        for y in top..<(top + 8) {
                            for x in left..<(left + 8) { sum += Double(picture[(y * width + x) * 4 + channel]) }
                        }
                        return sum / (64 * 255)
                    }
                }
            }
        }
        for (place, session, frame) in try arenaAndRoad() {
            let state = session.renderState
            // The effects whose reach is set in pixels, ambient occlusion, bloom and god rays, reach further across a
            // smaller picture, so they are off.
            state.ssaoEnabled = false
            state.bloomPP.enabled = false
            var rays = frame.godRays
            rays.enabled = false
            let shown = moved(frame, by: 0, rays: rays)
            let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
            func picture(at scale: Float) throws -> [UInt8] {
                try bytes(of: draw(shown, with: renderer, state: state, size: size, scale: scale, readable: true).texture,
                          queue: queue)
            }
            let whole = try picture(at: 1), part = try picture(at: 0.6)
            XCTAssertGreaterThan(difference(whole, part), 0, "drawn at 0.60, the picture is softer: \(place)")
            // Block by block it is the same picture: it comes well within this bound, and a cropped one goes past it.
            let coarse = zip(blocks(whole), blocks(part)).map { abs($0 - $1) }
            let mean = coarse.reduce(0, +) / Double(coarse.count)
            XCTAssertLessThan(mean, 0.02, "\(place): blocks \(mean) apart on average")
        }
    }

    /// The arena's session for the tests of the history, with TAA on and without parallax layers, whose particles
    /// would move on between the pictures compared, and the frame it shows first.
    @MainActor
    private func historyScene() throws -> (session: PlaySession, shown: WorldFrame) {
        let session = makeSession()
        session.renderState.parallaxLayers = []
        session.renderState.taaEnabled = true
        return (session, try makeFrame(session))
    }

    /// TAA takes in the history the frame before left at the same scale, and starts it again at a change of scale: a
    /// frame drawn at a scale other than the one before it comes out as the first frame ever drawn at that scale did.
    @MainActor
    func testAChangeOfScaleStartsTheHistoryAgain() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let (session, shown) = try historyScene()
        let size = CGSize(width: 101, height: 67)
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let fresh = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        func picture(_ frame: WorldFrame, at scale: Float, with renderer: MetalRenderer) throws -> [UInt8] {
            try bytes(of: draw(frame, with: renderer, state: session.renderState, size: size, scale: scale,
                               readable: true).texture, queue: queue)
        }
        let first = try picture(shown, at: 0.8, with: renderer)
        // At the same scale the frame before is taken in: with the eye moved, the picture is not the one a renderer
        // without a history draws.
        let aside = moved(shown, by: 0.05)
        XCTAssertGreaterThan(differing(try picture(aside, at: 0.8, with: renderer),
                                       try picture(aside, at: 0.8, with: fresh)), 0)
        _ = try picture(shown, at: 0.6, with: renderer)
        XCTAssertEqual(differing(try picture(shown, at: 0.8, with: renderer), first), 0)
    }

    /// The history is kept only while TAA is on: the frame that turns it on finds none, and comes out as the first
    /// frame ever drawn with it on did.
    @MainActor
    func testTurningTAAOnStartsWithoutAHistory() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let (session, shown) = try historyScene()
        let state = session.renderState
        let size = CGSize(width: 101, height: 67)
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let fresh = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        func picture(_ frame: WorldFrame, with renderer: MetalRenderer) throws -> [UInt8] {
            try bytes(of: draw(frame, with: renderer, state: state, size: size, scale: 0.8, readable: true).texture,
                      queue: queue)
        }
        state.taaEnabled = false
        _ = try picture(shown, with: renderer)
        state.taaEnabled = true
        let aside = moved(shown, by: 0.05)
        XCTAssertEqual(differing(try picture(aside, with: renderer), try picture(aside, with: fresh)), 0)
    }

    /// A drawable of another size starts the history again, even when the frame's part of the new targets is as large
    /// as it was of the old ones.
    @MainActor
    func testANewDrawableSizeStartsTheHistoryAgain() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let (session, shown) = try historyScene()
        // At 0.60, drawables 101 and 102 pixels wide both have parts 61 pixels wide.
        let old = CGSize(width: 101, height: 67), new = CGSize(width: 102, height: 67)
        XCTAssertEqual((Float(old.width) * 0.6).rounded(), (Float(new.width) * 0.6).rounded())
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let fresh = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        func picture(_ frame: WorldFrame, with renderer: MetalRenderer, size: CGSize) throws -> [UInt8] {
            try bytes(of: draw(frame, with: renderer, state: session.renderState, size: size, scale: 0.6,
                               readable: true).texture, queue: queue)
        }
        _ = try picture(shown, with: renderer, size: old)
        let aside = moved(shown, by: 0.05)
        XCTAssertEqual(differing(try picture(aside, with: renderer, size: new), try picture(aside, with: fresh, size: new)), 0)
    }
}
