import AppKit
import SceneKit
import SwiftUI

@MainActor final class StageInputView: SCNView {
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

    override var acceptsFirstResponder: Bool { false }

    override func mouseDown(with event: NSEvent) {
        let point = convert(event.locationInWindow, from: nil)
        start = point; previous = point; dragging = false
        touched = hitTest(point, options: [.searchMode: SCNHitTestSearchMode.closest.rawValue]).first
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
        pending = nil; touched = nil; start = nil; homeGesture = false
    }

    override func scrollWheel(with event: NSEvent) { player?.orbit(dx: 0, dy: 0, scroll: event.scrollingDeltaY) }
    override func magnify(with event: NSEvent) { player?.orbit(dx: 0, dy: 0, scroll: -event.magnification*48) }
}

private struct StageSurface: NSViewRepresentable {
    let state: RainStagePlayer.State
    let choose: (RentalAction) -> Void
    let beginHold, endHold: () -> Void
    let failed: (String) -> Void

    func makeNSView(context: Context) -> StageInputView {
        let view = StageInputView(frame: .zero, options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
        view.backgroundColor = .black
        view.preferredFramesPerSecond = 30
        view.antialiasingMode = .multisampling2X
        view.autoenablesDefaultLighting = false
        view.allowsCameraControl = false
        view.player = RainStagePlayer(view)
        return view
    }

    func updateNSView(_ view: StageInputView, context: Context) {
        view.choose = choose; view.beginHold = beginHold; view.endHold = endHold
        view.onError = failed
        do { try view.player?.update(state) }
        catch { DispatchQueue.main.async { failed(error.localizedDescription) } }
    }

    static func dismantleNSView(_ view: StageInputView, coordinator: ()) {
        view.player?.close(); view.player = nil
    }
}

struct RainStageView: View {
    let moment: RentalMoment
    var active = true
    var inspecting = false
    var handset = false
    var clay = false
    var flute = false
    var choose: (RentalAction) -> Void = { _ in }
    var beginHold: () -> Void = {}
    var endHold: () -> Void = {}
    @Environment(\.accessibilityReduceMotion) private var reduced
    @State private var error: String?

    var body: some View {
        if let error {
            ContentUnavailableView("三维场景未能载入", systemImage: "cube", description: Text(error))
        } else {
            StageSurface(state: .init(moment: moment, active: active, inspecting: inspecting, handset: handset, clay: clay,
                                      reducedMotion: reduced, flute: flute), choose: choose, beginHold: beginHold, endHold: endHold,
                         failed: { error = $0 })
                .accessibilityLabel("三维场景，拖动环视，滚轮拉近")
        }
    }
}
