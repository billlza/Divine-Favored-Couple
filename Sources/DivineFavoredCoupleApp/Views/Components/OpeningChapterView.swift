import GameKernel
import SwiftUI

/// Live play and an optional read-only reprise share the same staging and input paths.
struct OpeningChapterView: View {
    let active: Bool
    let pause: () -> Void
    let finished: () -> Void
    let commit: ((RentalAction) async -> Bool)?
    @Binding var inspecting: Bool
    @State private var moment: RentalMoment
    @State private var impression: NarrativeProgress.FirstImpression?
    @State private var selection = 0
    @State private var busy = false
    @State private var display = RainStageDisplay.waiting
    @State private var holdStarted: Date?
    @State private var throughHandset = false
    @State private var clay = false
    @State private var playingFlute = false
    @State private var warning = WarningClock()
    @State private var reachedDoor = false
    @State private var holdTask: Task<Void, Never>?
    @EnvironmentObject private var audio: AudioService
    @Environment(\.scenePhase) private var phase
    @Environment(\.accessibilityReduceMotion) private var reduced
    @FocusState private var focused: Bool

    init(progress: NarrativeProgress, inspecting: Binding<Bool>, active: Bool, pause: @escaping () -> Void,
         finished: @escaping () -> Void, commit: ((RentalAction) async -> Bool)? = nil) {
        self.active = active
        self._inspecting = inspecting
        self.pause = pause
        self.finished = finished
        self.commit = commit
        _moment = State(initialValue: RentalMoment.resuming(progress))
        _impression = State(initialValue: progress.firstImpression)
    }

    private var stage: RainStagePlayer.State {
        .init(moment: moment, active: active && phase == .active, inspecting: inspecting, handset: throughHandset,
              clay: clay, reducedMotion: reduced, flute: playingFlute, warning: warning)
    }

    private var ready: Bool { display.isReady(for: stage) }
    private var running: Bool { stage.active && ready }
    private var selected: RentalAction? { moment.actions.indices.contains(selection) ? moment.actions[selection] : nil }
    private var canInspect: Bool { !moment.atDoor && moment != .television && moment != .warning }
    private var line: DialogueLine? { inspecting ? .report : moment.line(impression: impression) }

    var body: some View {
        ZStack {
            RainStageSurface(state: stage, display: $display, readAhead: true,
                             choose: choose, beginHold: startHold, endHold: cancelHold)
            if !playingFlute || !ready {
                RentalCaptions(moment: moment, line: moment == .warning && reachedDoor ? nil : line, ready: ready, inspecting: inspecting, canInspect: canInspect,
                               replay: commit == nil, memory: OpeningChapter.keepsakeMemory(impression),
                               inspect: toggleInspection, pause: pause)
            }
            if ready && moment == .warning && warning.seal == .waiting && !reduced {
                VStack {
                    Spacer()
                    Button(action: castSeal) {
                        HStack(spacing: 12) {
                            Image(systemName: "bolt.fill").foregroundStyle(Folio.brass)
                            VStack(alignment: .leading, spacing: 4) {
                                Text("截住最后一匹狼").font(Folio.title(19))
                                Text("空格 / 回车    祭出雷火符").font(.system(size: 13))
                            }
                        }
                        .foregroundStyle(Folio.paper)
                        .padding(.horizontal, 23).padding(.vertical, 12)
                        .background(.black.opacity(0.72), in: RoundedRectangle(cornerRadius: 5))
                        .overlay(RoundedRectangle(cornerRadius: 5).strokeBorder(Folio.brass.opacity(0.74)))
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("祭出雷火符，截住最后一匹狼")
                }.padding(.bottom, 47)
            } else if ready && !inspecting && !playingFlute {
                VStack { Spacer(); RentalCommands(moment: moment, selected: selected, holding: holdStarted,
                    choose: choose, select: select, beginHold: startHold, endHold: cancelHold) }
                    .padding(.bottom, moment == .memory ? 132 : 108)
            }
            if ready && canViewHut && !inspecting {
                VStack {
                    HStack {
                        Button(throughHandset ? "V  走近清然" : "V  看手中手机") { throughHandset.toggle() }
                        Button(clay ? "C  恢复材质" : "C  看素模") { clay.toggle() }
                        if canPlayFlute {
                            Button(playingFlute ? "F  返回炉边" : "F  听清然吹笛") { toggleFlute() }
                        }
                        Spacer()
                    }
                    Spacer()
                }.font(.caption).buttonStyle(.borderless).padding(.leading, 25).padding(.top, 28)
            } else if ready {
                Button(clay ? "C  恢复材质" : "C  看素模") { clay.toggle() }
                    .font(.caption).buttonStyle(.borderless)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
                    .padding(.top, 28)
            }
        }
        .focusable().focusEffectDisabled().focused($focused)
        .disabled(busy || !active)
        .onChange(of: running, initial: true) { _, now in
            if now { focused = true } else { cancelHold() }
        }
        .task(id: SoundCue(moment: moment, running: running, inspecting: inspecting,
                           muted: audio.isMuted, voices: audio.spokenLinesEnabled, flute: playingFlute)) { await playScene() }
        .onChange(of: running && moment == .warning, initial: true) { _, playing in
            warning.setPlaying(playing, at: CACurrentMediaTime())
        }
        .task(id: WarningPlayback(clock: warning, reduced: reduced)) { await waitForAnswer() }
        .onDisappear { cancelHold(); if active { audio.endRentalScene() } }
        .onKeyPress(keys: [.return, .space, .upArrow, .downArrow, .leftArrow, .rightArrow, "1", "2", "r", "v", "c", "f"],
                    phases: [.down, .up, .repeat], action: handleKey)
    }

    private var canViewHut: Bool { moment.inHands && moment != .balance && moment != .home }

    private var canPlayFlute: Bool {
        switch moment { case .meal, .reply, .safe: true; default: false }
    }

    private func toggleFlute() {
        guard canPlayFlute, running, !inspecting else { return }
        playingFlute.toggle()
        focused = true
    }

    private func select(_ action: RentalAction) {
        if let i = moment.actions.firstIndex(of: action) { selection = i }
    }

    private func toggleInspection() {
        guard canInspect, !busy, running else { return }
        cancelHold()
        withAnimation(reduced ? nil : .easeInOut(duration: 0.43)) { inspecting.toggle() }
        audio.playRentalEffect(.cloth)
        focused = true
    }

    private func choose(_ action: RentalAction) {
        guard running, !busy, !inspecting, !playingFlute, let destination = moment.applying(action) else { return }
        cancelHold()
        if action == .closeMemory { finished(); return }
        busy = true
        Task { @MainActor in
            defer { busy = false }
            if action.checkpoint != nil, let commit, !(await commit(action)) { return }
            if let value = action.impression { impression = value }
            audio.playAction(action)
            if action == .keepCharm && commit != nil { finished(); return }
            withAnimation(reduced ? nil : .easeInOut(duration: action == .liftPhone || action == .answerDoor ? 0.75 : 0.40)) {
                moment = destination
                selection = 0
            }
            focused = true
        }
    }

    private func startHold() {
        guard running, !busy, !inspecting, moment == .wolves, holdStarted == nil else { return }
        holdStarted = Date()
        holdTask = Task { @MainActor in
            do { try await Task.sleep(for: .seconds(0.62)) }
            catch { return }
            choose(.sendWarning)
        }
    }

    private func castSeal() {
        guard running, moment == .warning, !reduced, !busy, warning.cast(at: CACurrentMediaTime()) else { return }
        audio.playRentalEffect(.touch)
        focused = true
    }

    private func cancelHold() {
        holdTask?.cancel()
        holdTask = nil
        holdStarted = nil
    }

    private func handleKey(_ press: KeyPress) -> KeyPress.Result {
        guard running, !busy else { return .ignored }
        if press.key == .space && moment == .wolves && !inspecting {
            if press.phase == .down { startHold() }
            if press.phase == .up { cancelHold() }
            return .handled
        }
        guard press.phase == .down else { return .handled }
        if moment == .warning && (press.key == .return || press.key == .space) {
            castSeal()
            return .handled
        }
        if press.key == "c" { clay.toggle(); return .handled }
        if press.key == "f", canPlayFlute { toggleFlute(); return .handled }
        if playingFlute && press.key != "c" && press.key != "v" { return .handled }
        if press.key == "r" { toggleInspection(); return .handled }
        if inspecting {
            if press.key == .return || press.key == .space { toggleInspection() }
            return .handled
        }
        switch press.key {
        case "v" where canViewHut: throughHandset.toggle()
        case .leftArrow, .upArrow: selection = max(0, selection-1)
        case .rightArrow, .downArrow: selection = min(max(0, moment.actions.count-1), selection+1)
        case "1" where moment == .meal: choose(.turnUpVolume)
        case "2" where moment == .meal: choose(.watchChopsticks)
        case .return, .space: if let selected { choose(selected) }
        default: return .ignored
        }
        return .handled
    }

    private struct SoundCue: Equatable {
        let moment: RentalMoment
        let running, inspecting, muted, voices, flute: Bool
    }

    private struct WarningPlayback: Equatable {
        let clock: WarningClock
        let reduced: Bool
    }

    private func waitForAnswer() async {
        guard running, moment == .warning else { return }
        let playback = warning
        guard playback.isPlaying || (reduced && playback.seal == .waiting) else { return }
        let began = playback.elapsed(at: CACurrentMediaTime())
        func wait(until cue: TimeInterval) async throws {
            let delay = cue - playback.elapsed(at: CACurrentMediaTime())
            if delay > 0 { try await Task.sleep(for: .seconds(delay)) }
            try Task.checkCancellation()
        }
        do {
            if reduced {
                try await wait(until: 3.6)
                while audio.rentalLineInFlight && playback.isPlaying &&
                        playback.elapsed(at: CACurrentMediaTime()) < 11 {
                    try await Task.sleep(for: .milliseconds(100))
                }
            } else if playback.seal == .approaching {
                // Re-entering after a pause must not repeat a previous strike.
                let cues: [(Float, RentalEffect)] = [
                    (RetreatPath.shut, .shutter), (RetreatPath.grip, .cloth),
                    (RetreatPath.doorStrike, .send), (RetreatPath.windowStrike, .send)
                ]
                for (time, sound) in cues where Double(time) > began {
                    try await wait(until: Double(time))
                    if time == RetreatPath.shut { reachedDoor = true }
                    audio.playRentalEffect(sound)
                }
                try await wait(until: Double(RetreatPath.pursuit))
                guard running, moment == .warning, warning == playback else { return }
                warning.waitForSeal()
                return
            } else {
                if began < Double(RetreatPath.lastStrike) {
                    try await wait(until: Double(RetreatPath.lastStrike))
                    audio.playRentalEffect(.send)
                }
                try await wait(until: RetreatPath.duration)
            }
            try Task.checkCancellation()
        } catch is CancellationError {
            return
        } catch {
            display = .failed(error.localizedDescription)
            return
        }
        guard running, moment == .warning, warning == playback else { return }
        if reduced { audio.playRentalEffect(.send) }
        withAnimation(reduced ? nil : .easeInOut(duration: 0.5)) { moment = .safe }
    }

    private func playScene() async {
        guard running, !audio.isMuted else { audio.endRentalScene(); return }
        if playingFlute {
            audio.stopDialogue()
            audio.setBGM(.flutePerformance)
            return
        }
        audio.setRentalScene(moment, inspecting: inspecting)
        audio.stopDialogue()
        if moment == .desk && !inspecting {
            do { try await Task.sleep(for: .milliseconds(600)) } catch { return }
            audio.playRentalEffect(.motor)
            return
        }
        guard let line, moment != .warning || !reachedDoor else { return }
        do { try await Task.sleep(for: .milliseconds(reduced ? 120 : 430)) } catch { return }
        audio.speakRentalLine(line, handsetAmplified: impression == .voice)
    }
}
