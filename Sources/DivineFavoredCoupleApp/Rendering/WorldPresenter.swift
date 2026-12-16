import GameKernel
import MetalKit
import QuartzCore
import SwiftUI
import Synchronization

/// The places the GPU has for frames. A frame takes a place before anything is sent and gives it back when the GPU
/// is done with it, or at once when nothing was sent, so that the main thread never waits for the GPU.
final class FrameBudget: Sendable {
    /// Frames the GPU may work on at once.
    let limit: Int
    private let taken = Atomic<Int>(0)

    init(limit: Int = 2) {
        precondition(limit > 0, "a budget needs a place for at least one frame")
        self.limit = limit
    }

    /// Frames the GPU is working on now.
    var framesInFlight: Int { taken.load(ordering: .acquiring) }

    /// Takes a place for one more frame; false when every place is taken.
    func reserve() -> Bool {
        var current = taken.load(ordering: .relaxed)
        while current < limit {
            let (exchanged, found) = taken.compareExchange(
                expected: current, desired: current + 1, ordering: .acquiringAndReleasing)
            if exchanged { return true }
            current = found
        }
        return false
    }

    /// Gives back the place of a frame. Safe on any thread, as the GPU's completion handlers need.
    func release() {
        let before = taken.subtract(1, ordering: .acquiringAndReleasing).oldValue
        precondition(before > 0, "a place was given back that was never taken")
    }
}

/// The latest GPU time the GPU's completion handlers left for the main thread. A time not taken yet gives way to a
/// newer one, which tells better how long frames take now.
final class GPUTimeMailbox: Sendable {
    // Bit 63: a time is waiting. Bit 62: the GPU gave a duration. Bits 32–39: the steps below the whole drawable the
    // frame was drawn at, all ones for a scale the settings fixed. Bits 0–31: the duration as a Float.
    private let slot = Atomic<UInt64>(0)
    private static let waiting: UInt64 = 1 << 63
    private static let timed: UInt64 = 1 << 62
    private static let fixedScale: UInt64 = 0xFF

    /// Leaves `time` for the main thread. Safe on any thread, as the GPU's completion handlers need.
    func post(_ time: ResolutionGovernor.GPUTime) {
        var word = Self.waiting | (time.step.map { UInt64($0.below) } ?? Self.fixedScale) << 32
        if let seconds = time.seconds {
            word |= Self.timed | UInt64(Float(seconds).bitPattern)
        }
        slot.store(word, ordering: .releasing)
    }

    /// The latest time left, which is taken; nil when none was left since the latest was taken.
    func take() -> ResolutionGovernor.GPUTime? {
        let word = slot.exchange(0, ordering: .acquiring)
        guard word & Self.waiting != 0 else { return nil }
        let code = (word >> 32) & 0xFF
        let step: ResolutionGovernor.Step?
        if code == Self.fixedScale {
            step = nil
        } else {
            guard let posted = ResolutionGovernor.Step(below: Int(code)) else {
                preconditionFailure("only the governor's steps are left in the mailbox")
            }
            step = posted
        }
        let seconds = word & Self.timed != 0 ? Double(Float(bitPattern: UInt32(truncatingIfNeeded: word))) : nil
        return ResolutionGovernor.GPUTime(step: step, seconds: seconds)
    }
}

/// What a renderer sent the GPU of a frame.
enum FrameSubmission: Equatable {
    /// Nothing: there was no command buffer to encode it into. The renderer's `completed` never runs.
    case notCommitted
    /// A command buffer holding the frame. `completed` runs exactly once, when the GPU is done with it.
    case committed
    /// A command buffer holding what was encoded of the frame before `fault` broke it off; it reached no drawable.
    /// `completed` runs exactly once, when the GPU is done with it, as for any committed buffer.
    case brokenOff(DrawFault)
}

/// Draws world frames into a view's drawables.
@MainActor
protocol WorldRendering: AnyObject {
    /// Encodes `frame` for a drawable `outputSize` pixels large, drawn at `scale` of its width and height and brought
    /// up to its size, takes the drawable from `takeDrawable` once, after everything before it is encoded, and
    /// presents it.
    ///
    /// - Parameters:
    ///   - scale: From 0.60 to 1.00.
    ///   - completed: Runs on a thread of Metal's when the GPU has finished with what was committed, with how long
    ///     it worked on it; or with nil when it reported an error instead, or when the frame reached no drawable,
    ///     whose work is not a whole frame's.
    /// - Returns: What was sent to the GPU. A fault met once a command buffer exists is returned with it, never thrown,
    ///   since that buffer is committed all the same and its `completed` is still to run.
    /// - Throws: Before anything is encoded, and without taking a drawable, when the frame's lens cannot make a
    ///   picture, when what the frame shows cannot be prepared, or when the targets for the drawable's size cannot be
    ///   made.
    func render(_ frame: WorldFrame, renderState: RenderState, outputSize: CGSize, scale: Float,
                takeDrawable: () -> CAMetalDrawable?,
                completed: @escaping @Sendable (_ gpuSeconds: Double?) -> Void) throws(DrawFault) -> FrameSubmission
}

extension MetalRenderer: WorldRendering {}

/// Draws the frames the play host hands it into the game's view, never more than the GPU has room for, at the scale
/// the GPU's times call for.
@MainActor
final class WorldPresenter: NSObject, MTKViewDelegate, FramePresenter {
    typealias MakeRenderer = @MainActor (_ view: MTKView, _ device: any MTLDevice, _ renderState: RenderState)
        -> any WorldRendering

    private let renderState: RenderState
    private let budget: FrameBudget
    private let gpuTimes = GPUTimeMailbox()
    private let makeRenderer: MakeRenderer
    private let resized: @MainActor () -> Void
    private var renderer: (any WorldRendering)?
    /// Chooses the scale frames are drawn at, while the render settings leave it to the GPU's times.
    private(set) var governor = ResolutionGovernor()
    /// The frame `present` is drawing and its timing, while the view asks for it to be drawn.
    private var pending: (frame: WorldFrame, timing: FrameTiming)?
    private var outcome: PresentOutcome?

    /// - Parameter resized: Told whenever the drawable changes size, since what is shown has to be drawn again.
    init(renderState: RenderState, budget: FrameBudget = FrameBudget(),
         makeRenderer: @escaping MakeRenderer = WorldPresenter.metalRenderer,
         resized: @escaping @MainActor () -> Void) {
        self.renderState = renderState
        self.budget = budget
        self.makeRenderer = makeRenderer
        self.resized = resized
    }

    /// The game's renderer for `view`, with the arena's and the character's resources loaded into `renderState`.
    static func metalRenderer(for view: MTKView, device: any MTLDevice, renderState: RenderState) -> any WorldRendering {
        let renderer = MetalRenderer(device: device, pixelFormat: view.colorPixelFormat,
                                     depthPixelFormat: view.depthStencilPixelFormat, sampleCount: view.sampleCount)
        renderState.initializeParallaxTextures(with: renderer.textures)
        renderState.loadScenePackIfAvailable(textureManager: renderer.textures)
        renderState.initialize3DCharacter(with: device)
        renderState.initializeCangyunScene(with: device)
        return renderer
    }

    /// Makes the renderer that draws into `view`, with the view's device and in its formats, which loads what it
    /// draws into the render state. Until then, and for a view without a device, nothing is drawn.
    func prepare(_ view: MTKView) {
        guard renderer == nil, let device = view.device else { return }
        renderer = makeRenderer(view, device, renderState)
    }

    func present(_ frame: WorldFrame, timing: FrameTiming, in view: MTKView) -> PresentOutcome {
        precondition(view.delegate === self, "a presenter draws only the views it is the delegate of")
        pending = (frame, timing)
        defer {
            pending = nil
            outcome = nil
        }
        // The view draws at once, calling `draw(in:)`, and lets go of its drawable when that returns.
        view.draw()
        return outcome ?? .deferred
    }

    /// Draws `frame` for a drawable `size` pixels large, which `takeDrawable` gives once everything before it is
    /// encoded. The governor sets the scale from `timing` and the latest GPU time; while the render settings turn
    /// dynamic resolution off, their own scale is drawn at and the governor starts over.
    func draw(_ frame: WorldFrame, timing: FrameTiming, size: CGSize, takeDrawable: () -> CAMetalDrawable?)
        -> PresentOutcome {
        guard let renderer, budget.reserve() else { return .deferred }
        let latest = gpuTimes.take()
        let step: ResolutionGovernor.Step?
        if renderState.dynamicResolutionEnabled {
            governor.observe(gpu: latest, cpuSeconds: timing.cpuSeconds, budget: timing.budget)
            step = governor.step
        } else {
            governor.startOver()
            step = nil
        }
        let scale = step?.scale ?? renderState.fixedRenderScale
        if WindowConfig.showPerformanceOverlay {
            let monitor = PerformanceMonitor.shared
            monitor.recordFrame()
            if let seconds = latest?.usableSeconds { monitor.recordGPUTime(seconds: seconds) }
            monitor.showResolution(scale: scale, unusableGPUTimes: governor.unusableGPUTimes,
                                   unusableBudgets: governor.unusableBudgets)
        }
        var drawable: CAMetalDrawable?
        let submission: FrameSubmission
        do {
            submission = try renderer.render(
                frame, renderState: renderState, outputSize: size, scale: scale,
                takeDrawable: {
                    drawable = takeDrawable()
                    return drawable
                },
                completed: { [budget, gpuTimes] seconds in
                    // The time is left before the place is given back, so that the frame the place goes to finds it.
                    gpuTimes.post(ResolutionGovernor.GPUTime(step: step, seconds: seconds))
                    budget.release()
                })
        } catch {
            // Nothing was sent, so nothing will give the place back but this.
            budget.release()
            return .failed(error)
        }
        switch submission {
        case .notCommitted:
            budget.release()
            return .deferred
        case .committed:
            return drawable == nil ? .deferred : .drawn
        case .brokenOff(let fault):
            // What was sent keeps its place until the GPU is done with it, and gives it back then.
            return .failed(fault)
        }
    }

    // MARK: - MTKViewDelegate

    func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) {
        resized()
    }

    /// Draws the frame being presented. A draw the view makes by itself has no frame to show and draws nothing.
    func draw(in view: MTKView) {
        guard let pending else { return }
        outcome = draw(pending.frame, timing: pending.timing, size: view.drawableSize,
                       takeDrawable: { view.currentDrawable })
    }
}

/// The game's view: a Metal view drawn only when its host presents a frame, whose drawable covers it in the pixels of
/// the window it is in.
final class WorldView: MTKView {
    /// Runs the game's frames in whichever window the view is in.
    var host: PlayHostController? {
        didSet {
            guard host !== oldValue else { return }
            oldValue?.detach()
            if window != nil { host?.attach(to: self) }
        }
    }

    override init(frame frameRect: CGRect, device: (any MTLDevice)?) {
        super.init(frame: frameRect, device: device)
        configure()
    }

    required init(coder: NSCoder) {
        super.init(coder: coder)
        configure()
    }

    private func configure() {
        // Drawn explicitly, frame by frame, by the play host.
        isPaused = true
        enableSetNeedsDisplay = false
        // Sized here to the window's pixels, rather than by the view itself at whatever scale its layer has.
        autoResizeDrawable = false
        colorPixelFormat = .bgra8Unorm
        depthStencilPixelFormat = .depth32Float
        sampleCount = 1
        clearColor = MTLClearColor(red: 0.05, green: 0.05, blue: 0.1, alpha: 1.0)
        layer?.magnificationFilter = .linear
        layer?.minificationFilter = .linear
    }

    override func viewDidMoveToWindow() {
        super.viewDidMoveToWindow()
        fitDrawable()
        if window != nil { host?.attach(to: self) } else { host?.detach() }
    }

    override func viewDidChangeBackingProperties() {
        super.viewDidChangeBackingProperties()
        fitDrawable()
    }

    override func setFrameSize(_ newSize: NSSize) {
        super.setFrameSize(newSize)
        fitDrawable()
    }

    /// Covers the view with the window's pixels. A change of size tells the delegate, which asks for a new picture.
    private func fitDrawable() {
        guard let window else { return }
        let scale = window.backingScaleFactor
        layer?.contentsScale = scale
        let size = CGSize(width: max(1, (bounds.width * scale).rounded()), height: max(1, (bounds.height * scale).rounded()))
        if drawableSize != size { drawableSize = size }
    }
}

/// Shows the session's world: a `WorldView` drawn by a `WorldPresenter` on the ticks of a `PlayHostController`.
struct WorldViewRepresentable: NSViewRepresentable {
    let session: PlaySession

    func makeCoordinator() -> WorldPresenter {
        WorldPresenter(renderState: session.renderState,
                       resized: { [weak session = session] in session?.requestPresentation() })
    }

    /// Makes the view and its host. What the renderer loads is published, which the interface may not do while it
    /// is laid out, so the renderer is made by the host's first tick.
    func makeNSView(context: Context) -> WorldView {
        let view = WorldView(frame: .zero, device: MTLCreateSystemDefaultDevice())
        view.delegate = context.coordinator
        view.host = PlayHostController(session: session, presenter: context.coordinator)
        return view
    }

    func updateNSView(_ view: WorldView, context: Context) {
        // The session and the presenter stay the view's for as long as it exists; the host draws each frame.
    }

    static func dismantleNSView(_ view: WorldView, coordinator: WorldPresenter) {
        view.host = nil
    }
}
