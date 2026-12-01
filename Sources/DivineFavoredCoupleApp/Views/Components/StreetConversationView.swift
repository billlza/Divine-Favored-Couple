import SwiftUI

/// The walking scene continues rendering behind the captions. The player chooses when to advance: the game's own
/// keys and click count `advances`, and each one moves the conversation on by a line.
struct StreetConversationView: View {
    @EnvironmentObject private var audio: AudioService
    @Environment(\.scenePhase) private var scenePhase
    /// Each line with where she looks while it is spoken: (yaw, pitch) in radians, a positive yaw to her right.
    private static let lines: [(take: DialogueLine, look: SIMD2<Float>)] = [
        (.streetQuestion, SIMD2(0.12, 0.025)), (.streetSleeves, SIMD2(-0.20, -0.045)),
        (.streetAnswer, SIMD2(0.09, -0.055))
    ]
    @State private var index = 0
    /// How often the player has asked for the next line so far.
    let advances: Int
    /// Where the traveller looks while a line is spoken.
    let glance: (SIMD2<Float>) -> Void
    let onClose: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                FolioMasthead(section: "平西镇 · 街口")
                Spacer()
                FolioCommand(title: "结束交谈", key: "Esc", action: onClose)
            }
            .padding(.horizontal, 44).padding(.vertical, 15)
            .background(LinearGradient(colors: [Folio.deep.opacity(0.88), Folio.deep.opacity(0.35)], startPoint: .top, endPoint: .bottom))
            Spacer()
            HStack(alignment: .bottom, spacing: 24) {
                VStack(alignment: .leading, spacing: 9) {
                    Text(Self.lines[index].take.voice.rawValue).font(Folio.title(23)).tracking(3).foregroundStyle(Folio.brass)
                    Text(Self.lines[index].take.words).font(.system(size: 19)).lineSpacing(6).foregroundStyle(Folio.paper)
                }
                Spacer()
                FolioCommand(title: index == Self.lines.count - 1 ? "继续赶路" : "听下去", key: "↵", action: advance)
            }
            .padding(.horizontal, 65).padding(.top, 45).padding(.bottom, 42)
            .background(LinearGradient(colors: [.clear, Folio.deep.opacity(0.94)], startPoint: .top, endPoint: .bottom))
        }
        .onAppear { glance(Self.lines[index].look) }
        .onChange(of: index) { glance(Self.lines[index].look); speakLine() }
        .onChange(of: advances) { advance() }
        .onChange(of: scenePhase == .active && audio.spokenLinesEnabled && !audio.isMuted, initial: true) { _, enabled in
            if enabled { speakLine() } else { audio.stopDialogue() }
        }
        .onDisappear { glance(.zero); audio.stopDialogue() }
    }

    private func advance() {
        if index == Self.lines.count - 1 { onClose() }
        else { index += 1; AudioService.shared.playSFX(.uiTap) }
    }

    private func speakLine() {
        guard scenePhase == .active else { return }
        audio.speak(Self.lines[index].take)
    }
}
