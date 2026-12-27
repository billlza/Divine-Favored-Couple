import GameKernel
import SwiftUI

/// A key press belongs to one visit to a page. The next reader must not
/// act on a key held while another chapter was loading.
struct ChapterInput: Equatable {
    let id = UUID()
    let action: InputAction
}

struct ChapterEncounterView: View {
    let prompt: JourneyGuide.Prompt
    let input: ChapterInput?
    struct Replay {
        let title: String
        let playing: Bool
        let start: () -> Void
        let close: () -> Void
    }
    let replay: Replay?
    let dismiss: () -> Void
    let remember: @MainActor (JourneyGuide.Note) async throws -> Void
    let enter: @MainActor (WalkRequest.Arrival) throws -> Void

    @State private var study = GuixuProblem()
    @State private var fair = LanternFair()
    @State private var working = false
    @State private var failure: String?
    @EnvironmentObject private var game: GameStateManager

    var body: some View {
        GeometryReader { geometry in
            Group {
                if let replay, replay.playing {
                    VStack {
                        Spacer()
                        HStack {
                            FolioCommand(title: "重看", key: "↵", icon: "arrow.counterclockwise", action: replay.start)
                            Spacer()
                            FolioCommand(title: "返回手记", key: "Esc", action: replay.close)
                        }
                        .padding(16)
                        .background(LinearGradient(colors: [.clear, Folio.deep.opacity(0.74)],
                                                   startPoint: .top, endPoint: .bottom))
                    }
                } else {
                    ZStack(alignment: .bottom) {
                        LinearGradient(colors: [Folio.deep.opacity(0.03), Folio.deep.opacity(0.16), Folio.deep.opacity(0.91)],
                                       startPoint: .top, endPoint: .bottom)
                        ViewThatFits(in: .vertical) {
                            contents
                            ScrollView { contents }
                        }
                        .frame(maxWidth: 660)
                        .padding(.horizontal, 34)
                        .padding(.vertical, 28)
                        .background(Folio.ink.opacity(0.96))
                        .overlay { Rectangle().stroke(Folio.rule, lineWidth: 1) }
                        .shadow(color: .black.opacity(0.24), radius: 17, y: 5)
                        .padding(.horizontal, 32)
                        .padding(.vertical, max(22, min(geometry.size.height * 0.065, 54)))
                    }
                }
            }
            .foregroundStyle(Folio.paper)
            .frame(width: geometry.size.width, height: geometry.size.height)
        }
        .onChange(of: input) { _, command in
            if let command { perform(command.action) }
        }
        .task(id: working) {
            if working { await commit() }
        }
    }

    @ViewBuilder private var contents: some View {
        VStack(alignment: .leading, spacing: 17) {
            switch prompt {
            case .note(let note):
                label(seal: "记", text: note.isRead(in: game.saveState.interactions) ? "沿途手记  ·  已收录" : "沿途手记")
                if note.isRiddle {
                    riddle
                } else if note.isGoProblem {
                    ForEach(note.item.dialogue.lines) { line in
                        Text(line.text).font(.system(size: 16)).lineSpacing(4)
                    }
                    GuixuBoard(study: $study)
                } else {
                    ForEach(note.item.dialogue.lines) { line in
                        entry(title: line.speaker, body: line.text)
                    }
                }
            case .onward(let stop):
                label(seal: "行", text: "接续行旅  ·  " + stop.chapter)
                entry(title: stop.name, body: stop.summary)
                Text(stop.perspective + "  ·  按原著章次前往，留在此处可继续探索。")
                    .font(.callout).foregroundStyle(Folio.mist)
            }
            if let replay, !working {
                FolioCommand(title: replay.title, key: "→", icon: "play.fill", action: replay.start)
            }
            if let failure {
                Text(failure).foregroundStyle(Folio.warning).textSelection(.enabled)
            }
            Rectangle().fill(Folio.rule).frame(height: 1)
            HStack(spacing: 12) {
                if working {
                    JourneyActivity(message: waitingText)
                } else if !choosing {
                    FolioCommand(title: primaryLabel, key: "↵", primary: true, action: accept)
                }
                Spacer()
                FolioCommand(title: secondaryLabel, key: "Esc", action: dismiss)
                    .disabled(working && isNote)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .fixedSize(horizontal: false, vertical: true)
    }

    private var isNote: Bool {
        if case .note = prompt { return true }
        return false
    }

    private var choosing: Bool {
        guard case .note(let note) = prompt else { return false }
        if note.isGoProblem { return !study.solved }
        return note.isRiddle && (fair.status == .asking || fair.status == .hint)
    }

    private var waitingText: String { isNote ? "正在收录手记" : "正在载入下一站" }

    private var primaryLabel: String {
        if failure != nil { return "重试" }
        switch prompt {
        case .onward(let stop): return stop.departure
        case .note(let note):
            if note.isRiddle && fair.status == .correct {
                return fair.index == LanternFair.slips.count - 1 ? "收起谜签" : "下一枝"
            }
            return note.isRead(in: game.saveState.interactions) ? "继续行走" : "记入手记"
        }
    }

    private var secondaryLabel: String {
        if working { return isNote ? "收录中" : "取消" }
        return isNote ? "合上" : "留在此处"
    }

    private func label(seal: String, text: String) -> some View {
        HStack(spacing: 12) {
            Seal(text: seal)
            Text(text).font(.callout).tracking(2).foregroundStyle(Folio.brass)
        }
    }

    private func entry(title: String, body: String) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(title).font(Folio.title(29)).tracking(2)
            Text(body).font(.system(size: 17)).lineSpacing(6).foregroundStyle(Folio.paper)
        }
    }

    @ViewBuilder private var riddle: some View {
        if fair.status == .completed {
            entry(title: "三签皆中", body: "灯影随波，月渐圆满。三道谜都解开了，沿河再走一段吧。")
        } else {
            entry(title: "元初灯谜  ·  \(fair.index + 1) / \(LanternFair.slips.count)", body: fair.current.verse)
            if fair.status == .correct {
                Text(fair.current.explanation).foregroundStyle(Folio.jade)
            } else {
                HStack(spacing: 12) {
                    ForEach(fair.current.options.indices, id: \.self) { i in
                        FolioCommand(title: fair.current.options[i], primary: i == fair.selection) { fair.answer(i) }
                    }
                }
                if fair.status == .hint {
                    Text(fair.current.hint).font(.callout).foregroundStyle(Folio.brass)
                } else {
                    Text("方向键选择，确认后揭晓谜底").font(.callout).foregroundStyle(Folio.mist)
                }
            }
        }
    }

    private func perform(_ action: InputAction) {
        guard !working else { return }
        if let replay {
            if replay.playing {
                if action == .menuConfirm { replay.start() }
                if action == .menuLeft { replay.close() }
                return
            }
            if action == .menuRight {
                replay.start()
                return
            }
        }
        if case .note(let note) = prompt, note.isGoProblem, !study.solved {
            study.handle(action)
            return
        }
        switch action {
        case .menuConfirm: accept()
        case .menuLeft, .menuUp: if choosing { fair.move(by: -1) }
        case .menuRight, .menuDown: if choosing { fair.move(by: 1) }
        default: break
        }
    }

    private func accept() {
        guard !working else { return }
        if case .note(let note) = prompt {
            if note.isGoProblem && !study.solved { return }
            if note.isRiddle && fair.status != .completed {
                fair.advance()
                return
            }
            if note.isRead(in: game.saveState.interactions) {
                dismiss()
                return
            }
        }
        failure = nil
        working = true
    }

    @MainActor private func commit() async {
        do {
            try Task.checkCancellation()
            switch prompt {
            case .note(let note):
                try await remember(note)
            case .onward(let stop):
                let arrival = try await WalkRequest(route: stop.walkingRoute, checkpoint: nil).load(current: nil)
                try Task.checkCancellation()
                try enter(arrival)
            }
        } catch {
            guard !Task.isCancelled else { return }
            failure = error.localizedDescription
            working = false
        }
    }
}
