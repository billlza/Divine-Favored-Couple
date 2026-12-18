import AppKit
import Combine
import GameKernel
import MetalKit
import QuartzCore

/// A change to or from full screen as the window announces it. A change that fails announces nothing
/// further, so none counts for longer than `longest`.
struct FullScreenTransition {
    static let longest: CFTimeInterval = 2

    private var began: CFTimeInterval?

    mutating func begin(at now: CFTimeInterval) { began = now }
    mutating func end() { began = nil }

    func isRunning(at now: CFTimeInterval) -> Bool {
        began.map { now - $0 < Self.longest } ?? false
    }
}

/// Calls its tick once per display refresh until it is invalidated.
@MainActor
protocol FrameTicker: AnyObject {
    /// While paused, no ticks come.
    var isPaused: Bool { get set }
    /// Stops the ticks for good.
    func invalidate()
}

/// Why a frame could not be drawn.
enum DrawFault: Error, Equatable {
    /// The frame's lens cannot make a picture.
    case camera(CameraFault)
    /// The GPU could not make the targets for a drawable this many pixels large.
    case renderTargets(width: Int, height: Int)
    case scenery(String)
}

/// What became of a frame handed to a presenter.
enum PresentOutcome: Equatable {
    /// It is on its way to the screen.
    case drawn
    /// It was not drawn: there was nothing to draw it with or into yet, or the GPU still had too much to do.
    /// A new picture is wanted.
    case deferred
    case failed(DrawFault)
}

/// How long a frame has to be drawn in, and how long the main thread took over the one before it.
struct FrameTiming: Equatable {
    /// From the display refresh the frame began on to the one it is to be shown on, in seconds: the display link's
    /// target timestamp less its timestamp.
    var budget: CFTimeInterval
    /// How long the main thread worked on the previous frame it presented, from its tick to the end of its
    /// presenting; nil for the first frame after attaching or resuming.
    var cpuSeconds: CFTimeInterval?
}

/// Draws the frames the play host hands it into its view.
@MainActor
protocol FramePresenter: AnyObject {
    /// Gets ready to draw into `view`. The host asks on each of its ticks before it runs the frame, so that what the
    /// presenter loads is in place for the first frame, and never while the interface is laid out. Asking again
    /// changes nothing.
    func prepare(_ view: MTKView)
    func present(_ frame: WorldFrame, timing: FrameTiming, in view: MTKView) -> PresentOutcome
}

/// Runs the game's frames on the refresh of the display a view is on, for as long as the view is in a window.
///
/// The host owns the frame ticks, the watch on the window and the keyboard-and-mouse source. Each tick runs one
/// frame of the session, timed by the display, and hands what the frame returns to the presenter. A session is driven
/// by one host at a time: another host it does not admit runs nothing and touches nothing until the first has left.
@MainActor
final class PlayHostController {
    /// One display refresh: when the previous frame was shown, and when the coming one will be.
    typealias Tick = @MainActor (_ timestamp: CFTimeInterval, _ targetTimestamp: CFTimeInterval) -> Void
    typealias MakeTicker = @MainActor (_ view: MTKView, _ tick: @escaping Tick) -> any FrameTicker
    /// What a window allows at this moment, given whether it is changing to or from full screen.
    typealias Standing = @MainActor (_ window: NSWindow, _ changingScreens: Bool) -> HostFocus

    /// Announcements after which the window's standing is read again. An application that goes to the background
    /// takes the keyboard from its window, which says so here.
    private static let standingChanges = [
        NSWindow.didBecomeKeyNotification, NSWindow.didResignKeyNotification, NSWindow.didBecomeMainNotification,
        NSWindow.didResignMainNotification, NSWindow.didMiniaturizeNotification, NSWindow.didDeminiaturizeNotification,
        NSWindow.willBeginSheetNotification, NSWindow.didEndSheetNotification,
        NSWindow.didChangeOcclusionStateNotification,
    ]
    private static let transitionStarts = [NSWindow.willEnterFullScreenNotification, NSWindow.willExitFullScreenNotification]
    private static let transitionEnds = [NSWindow.didEnterFullScreenNotification, NSWindow.didExitFullScreenNotification]

    private let session: PlaySession
    private let presenter: any FramePresenter
    private let source: KeyboardMouseSource
    private let makeTicker: MakeTicker
    private let standing: Standing
    private let clock: @MainActor () -> CFTimeInterval
    private weak var view: MTKView?
    private weak var window: NSWindow?
    private var ticker: (any FrameTicker)?
    private var observers: [AnyCancellable] = []
    private var transition = FullScreenTransition()
    /// When the latest frame was due to be shown; nil before the first tick and after the ticks were paused.
    private var previousTarget: CFTimeInterval?
    /// How long the main thread worked on the latest frame presented; nil when none was since the ticks began.
    private var previousCPUSeconds: CFTimeInterval?
    /// Whether the session admitted this host to drive play.
    private var driving = false

    init(session: PlaySession, presenter: any FramePresenter,
         makeTicker: @escaping MakeTicker = { view, tick in DisplayLinkTicker(view: view, tick: tick) },
         standing: @escaping Standing = { window, changing in
             HostFocus(window: window, application: .shared, modifiers: NSEvent.modifierFlags,
                       fullScreenTransition: changing)
         },
         clock: @escaping @MainActor () -> CFTimeInterval = CACurrentMediaTime) {
        self.session = session
        self.presenter = presenter
        self.makeTicker = makeTicker
        self.standing = standing
        self.clock = clock
        source = KeyboardMouseSource(hub: session.hub)
    }

    /// Runs frames for `view` in the window it is in. A view outside any window has nothing to run frames for, so
    /// attaching it detaches the host.
    func attach(to view: MTKView) {
        guard let window = view.window else {
            detach()
            return
        }
        guard view !== self.view || window !== self.window else { return }
        detach()
        self.view = view
        self.window = window
        ticker = makeTicker(view) { [weak self] timestamp, targetTimestamp in
            self?.tick(timestamp: timestamp, targetTimestamp: targetTimestamp)
        }
        watch(window)
        synchronise()
    }

    /// Stops the ticks and the watch on the window, and lets go of the keys, the pointer and the session.
    func detach() {
        ticker?.invalidate()
        ticker = nil
        observers.removeAll()
        transition.end()
        previousTarget = nil
        previousCPUSeconds = nil
        if driving {
            driving = false
            source.detach()
            session.synchroniseHost(HostFocus())
            session.windowPointer.window = nil
            session.dismiss(self)
        }
        view = nil
        window = nil
    }

    /// One display refresh: runs one frame `targetTimestamp − previous target` seconds long, or one refresh long
    /// after attaching or resuming, and presents what it returns with the refresh's budget.
    private func tick(timestamp: CFTimeInterval, targetTimestamp: CFTimeInterval) {
        let began = clock()
        // A host that takes over now, in a window that is hidden or in the Dock, has just stopped its ticks there.
        guard let view, let window, claim(), ticker?.isPaused == false else { return }
        presenter.prepare(view)
        let focus = standing(window, transition.isRunning(at: clock()))
        // A view moved to another display can find its next target before the latest one. No time has passed for
        // what is shown then, and the latest target stays the mark the next frame is timed from.
        let since = previousTarget ?? timestamp
        let interval = max(0, targetTimestamp - since)
        previousTarget = max(since, targetTimestamp)
        // A zero-sized drawable still consumes the input frame while
        // presentation is deferred. Use the square rehearsal gate then.
        let size = view.drawableSize
        let aspect = size.width > 0 && size.height > 0 ? Float(size.width / size.height) : 1
        guard let frame = session.runFrame(interval: interval, focus: focus, aspect: aspect) else { return }
        let timing = FrameTiming(budget: targetTimestamp - timestamp, cpuSeconds: previousCPUSeconds)
        switch presenter.present(frame, timing: timing, in: view) {
        case .drawn: session.recordDraw(fault: nil)
        case .deferred: session.requestPresentation()
        case .failed(let fault): session.recordDraw(fault: fault)
        }
        previousCPUSeconds = clock() - began
    }

    /// Takes over play when the session admits this host, and hands it the window's standing at once; whether it
    /// drives play.
    private func claim() -> Bool {
        if driving { return true }
        guard let window, session.admits(self) else { return false }
        driving = true
        session.windowPointer.window = window
        source.attach(to: window)
        applyStanding(of: window)
        return true
    }

    /// Hands the window's standing to the session at once, taking over play first when the session admits this host.
    private func synchronise() {
        guard let window else { return }
        if driving {
            applyStanding(of: window)
        } else {
            _ = claim()
        }
    }

    /// Reads what `window` allows and hands it to the session. Hidden or in the Dock, the window shows nothing, so
    /// the ticks stop until it is back; the first tick after that lasts one refresh.
    private func applyStanding(of window: NSWindow) {
        let focus = standing(window, transition.isRunning(at: clock()))
        session.synchroniseHost(focus)
        let shown = focus.windowVisible && !focus.windowMiniaturised
        ticker?.isPaused = !shown
        if !shown {
            previousTarget = nil
            previousCPUSeconds = nil
        }
    }

    private func watch(_ window: NSWindow) {
        func on(_ names: [Notification.Name], _ change: @escaping (PlayHostController) -> Void) {
            for name in names {
                observers.append(NotificationCenter.default.publisher(for: name, object: window).sink { [weak self] _ in
                    guard let self else { return }
                    change(self)
                    self.synchronise()
                })
            }
        }
        on(Self.standingChanges) { _ in }
        on(Self.transitionStarts) { $0.transition.begin(at: $0.clock()) }
        on(Self.transitionEnds) { $0.transition.end() }
    }
}

/// Ticks on the refresh of the display a view is on, following the view from screen to screen, as often as 120 times
/// a second and no less than 60.
@MainActor
final class DisplayLinkTicker: FrameTicker {
    /// The refresh rates the ticks ask the display for.
    static let frameRates = CAFrameRateRange(minimum: 60, maximum: 120, preferred: 120)

    /// The display link's target. A link keeps its target until it is invalidated, so the target keeps nothing but
    /// the tick.
    @MainActor
    private final class Relay: NSObject {
        private let tick: PlayHostController.Tick

        init(tick: @escaping PlayHostController.Tick) {
            self.tick = tick
        }

        @objc func step(_ link: CADisplayLink) {
            tick(link.timestamp, link.targetTimestamp)
        }
    }

    private let link: CADisplayLink

    init(view: NSView, tick: @escaping PlayHostController.Tick) {
        link = view.displayLink(target: Relay(tick: tick), selector: #selector(Relay.step(_:)))
        link.preferredFrameRateRange = Self.frameRates
        // Common modes keep the ticks coming during live resizing and while a menu is tracked.
        link.add(to: .main, forMode: .common)
    }

    /// The refresh rates the display link asks for.
    var frameRates: CAFrameRateRange { link.preferredFrameRateRange }

    var isPaused: Bool {
        get { link.isPaused }
        set { link.isPaused = newValue }
    }

    func invalidate() {
        link.invalidate()
    }
}
