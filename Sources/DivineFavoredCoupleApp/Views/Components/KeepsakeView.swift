import SwiftUI

struct KeepsakeView: View {
    @EnvironmentObject private var game: GameStateManager
    let close: () -> Void
    let browse: () -> Void

    var body: some View {
        ZStack {
            RainStageView(moment: .parcel)
            LinearGradient(stops: [.init(color: Folio.deep.opacity(0.98), location: 0),
                                   .init(color: Folio.deep.opacity(0.79), location: 0.38),
                                   .init(color: .clear, location: 0.72)], startPoint: .leading, endPoint: .trailing)
            VStack(alignment: .leading, spacing: 16) {
                FolioMasthead(section: "行旅手记 · 信物")
                Spacer()
                Seal(text: "赠")
                Text("护身符").font(Folio.title(58)).tracking(8)
                Text("李清然亲制").font(Folio.title(20)).foregroundStyle(Folio.brass)
                Rectangle().fill(Folio.rule).frame(width: 75, height: 1)
                Text(OpeningChapter.keepsakeMemory(game.saveState.narrative.firstImpression))
                    .font(.system(size: 17)).lineSpacing(7).frame(maxWidth: 430, alignment: .leading)
                Spacer()
                HStack(spacing: 12) {
                    FolioCommand(title: "山河图志", primary: true, action: browse)
                    FolioCommand(title: "合上手记", key: "Esc", action: close)
                }
            }
            .padding(50).frame(maxWidth: .infinity, alignment: .leading).foregroundStyle(Folio.paper)
        }
    }
}
