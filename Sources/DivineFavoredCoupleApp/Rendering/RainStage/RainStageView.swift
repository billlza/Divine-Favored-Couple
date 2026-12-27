import AppKit
import SceneKit
import SwiftUI

enum RainStageDisplay: Equatable {
    case waiting
    case ready(Set<RainStageSet>)
    case failed(String)

    /// Changing the handset camera with both sets already resident must not
    /// restart a line of dialogue or the river performance.
    func isReady(for state: RainStagePlayer.State) -> Bool {
        guard case .ready(let resident) = self else { return false }
        return state.stages.allSatisfy(resident.contains)
    }
}

@MainActor final class StageInputView: SCNView {
    /// Keep display and inspection frames on the same renderer and sampling settings.
    static func gameView(frame: CGRect) -> StageInputView {
        let view = StageInputView(frame: frame, options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
        view.backgroundColor = .black
        view.preferredFramesPerSecond = 30
        view.antialiasingMode = .multisampling2X
        view.autoenablesDefaultLighting = false
        view.allowsCameraControl = false
        view.player = RainStagePlayer(view)
        return view
    }

    var player: RainStagePlayer?
    var choose: ((RentalAction) -> Void)?
    var beginHold: (() -> Void)?
    var endHold: (() -> Void)?
    var onError: ((String) -> Void)?
    private var start: CGPoint?
    private var previous: CGPoint = .zero
    private var dragging = false
    private var pending: RentalAction?
    private var touched: SCNHitTestResult?
    private var homeGesture = false

    private var requested: RainStagePlayer.State?
    private var presentation: Task<Void, Never>?

    /// Repeated SwiftUI updates can arrive before an import finishes. A stale
    /// request must never change the shot, enable its controls or start audio.
    func present(_ state: RainStagePlayer.State, readAhead: Bool,
                 pending: @escaping (RainStagePreparation) -> Void = { _ in },
                 report: @escaping (RainStageDisplay) -> Void) {
        guard let player, requested != state else { return }
        presentation?.cancel()
        if requested?.frame != state.frame || !state.active { clearGesture() }
        requested = state
        if state.stages.contains(where: { player.assets.sets[$0] == nil }) { player.suspend() }
        presentation = Task { @MainActor [weak self] in
            do {
                try await player.assets.prepare(state.stages, pending: pending)
                try Task.checkCancellation()
                guard let self, self.player === player else { return }
                try player.update(state)
                report(.ready(Set(player.assets.sets.keys)))
                if readAhead, let stage = state.upcoming { player.assets.preload(stage) }
            } catch {
                guard !Task.isCancelled, self?.player === player else { return }
                report(.failed(error.localizedDescription))
            }
        }
    }

    func close() {
        presentation?.cancel()
        presentation = nil
        requested = nil
        clearGesture()
        player?.close()
        player = nil
        choose = nil
        beginHold = nil
        endHold = nil
        onError = nil
    }

    private func clearGesture() {
        pending = nil
        touched = nil
        start = nil
        homeGesture = false
        dragging = false
    }

    override var acceptsFirstResponder: Bool { false }

    override func rightMouseDown(with event: NSEvent) {
        guard start == nil else { return }
        player?.toggleCloseup(at: convert(event.locationInWindow, from: nil))
    }

    override func mouseDown(with event: NSEvent) {
        let point = convert(event.locationInWindow, from: nil)
        start = point; previous = point; dragging = false
        touched = player?.controlHit(at: point)
        pending = touched.flatMap { player?.action(for: $0) }
        homeGesture = pending == .showHome
        if pending == .sendWarning { beginHold?() }
    }

    override func mouseDragged(with event: NSEvent) {
        guard let start else { return }
        let point = convert(event.locationInWindow, from: nil)
        if !dragging && hypot(point.x-start.x, point.y-start.y) > 3 {
            dragging = true
            if pending == .sendWarning { endHold?() }
            pending = nil
        }
        if dragging && !homeGesture { player?.orbit(dx: point.x-previous.x, dy: previous.y-point.y, scroll: 0) }
        previous = point
    }

    override func mouseUp(with event: NSEvent) {
        let end = convert(event.locationInWindow, from: nil)
        if homeGesture, dragging, let start, end.y-start.y > 24, abs(end.x-start.x) < end.y-start.y {
            choose?(.showHome)
        } else if pending == .sendWarning { endHold?() }
        else if !dragging, let touched, player?.toggleBalanceVisibility(at: touched) != true, let pending { choose?(pending) }
        clearGesture()
    }

    override func scrollWheel(with event: NSEvent) { player?.orbit(dx: 0, dy: 0, scroll: event.scrollingDeltaY) }
    override func magnify(with event: NSEvent) { player?.orbit(dx: 0, dy: 0, scroll: -event.magnification*48) }
}

private struct StageSurface: NSViewRepresentable {
    let state: RainStagePlayer.State
    let choose: (RentalAction) -> Void
    let beginHold, endHold: () -> Void
    let readAhead: Bool
    let pending: (RainStagePreparation) -> Void
    let report: (RainStageDisplay) -> Void

    func makeNSView(context: Context) -> StageInputView {
        StageInputView.gameView(frame: .zero)
    }

    func updateNSView(_ view: StageInputView, context: Context) {
        view.choose = choose; view.beginHold = beginHold; view.endHold = endHold
        view.onError = { report(.failed($0)) }
        view.present(state, readAhead: readAhead, pending: pending, report: report)
    }

    static func dismantleNSView(_ view: StageInputView, coordinator: ()) {
        view.close()
    }
}

/// A chapter and a static backdrop share the same rendering path. Only
/// the live chapter has a next scene, interactive choices and a sound cue.
struct RainStageSurface: View {
    let state: RainStagePlayer.State
    @Binding var display: RainStageDisplay
    @State private var preparation: RainStagePreparation?
    var backdrop = false
    var readAhead = false
    var choose: (RentalAction) -> Void = { _ in }
    var beginHold: () -> Void = {}
    var endHold: () -> Void = {}

    var body: some View {
        if case .failed(let error) = display {
            SceneLoadFailure(reason: error) {
                // A failed import remains in the old player's job table.
                // Reinsert the surface with a new player and a clean table.
                display = .waiting
            }
        } else {
            let ready = display.isReady(for: state)
            StageSurface(state: state, choose: choose, beginHold: beginHold, endHold: endHold,
                         readAhead: readAhead, pending: { preparation = $0 }, report: {
                             preparation = nil
                             display = $0
                         })
                .allowsHitTesting(ready)
                .accessibilityHidden(!ready)
                .accessibilityLabel("三维场景，拖动环视，滚轮拉近")
                .accessibilityHint("右键近看，拖动调整取景，再按右键返回")
                .overlay {
                    ZStack {
                        if !ready {
                            RainSceneProgress(stage: state.liveScreen ?? state.frame.set,
                                              preparation: preparation, backdrop: backdrop,
                                              cold: display == .waiting)
                                .id(state.stages)
                                .transition(.asymmetric(insertion: .identity, removal: .opacity))
                        }
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .allowsHitTesting(false)
                    .animation(Folio.motion(state.reducedMotion), value: ready)
                }
        }
    }
}

private struct RainSceneProgress: View {
    let stage: RainStageSet
    let preparation: RainStagePreparation?
    let backdrop, cold: Bool
    @State private var visible = false

    var body: some View {
        ZStack {
            if cold || visible {
                JourneyLoadingView(stage: stage, preparation: preparation, backdrop: backdrop)
            }
        }
        .task {
            // The old shot remains visible while a read-ahead job catches up.
            // Never delay a fresh window or a completed import.
            guard !cold else { return }
            do { try await Task.sleep(for: .milliseconds(150)) }
            catch { return }
            visible = true
        }
    }
}

struct RainStageView: View {
    let moment: RentalMoment
    @Environment(\.accessibilityReduceMotion) private var reduced
    @State private var display = RainStageDisplay.waiting

    var body: some View {
        RainStageSurface(state: .init(moment: moment, active: true, inspecting: false,
                                     handset: false, clay: false, reducedMotion: reduced), display: $display, backdrop: true)
    }
}
