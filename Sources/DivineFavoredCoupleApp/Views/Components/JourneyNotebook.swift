import GameKernel
import SwiftUI

/// Only the notes already recorded in the save reveal their written text.
struct JourneyNotebook: View {
    let route: CangyunWalkRoute.ID
    let record: InteractionRecord
    @State private var opened = false
    @State private var notes: [JourneyGuide.Note] = []
    @State private var error: String?

    private var count: Int { notes.filter { $0.isRead(in: record) }.count }

    var body: some View {
        Group {
            if let error {
                Text(error).font(.caption).foregroundStyle(Folio.warning)
            } else if !notes.isEmpty {
                Button {
                    opened.toggle()
                } label: {
                    Label("沿途手记  \(count) / \(notes.count)", systemImage: "book")
                        .font(.system(size: 13, weight: .medium))
                        .foregroundStyle(Folio.brass).padding(.horizontal, 10).padding(.vertical, 5)
                        .background(Folio.ink.opacity(0.72), in: Capsule())
                }
                .buttonStyle(.plain)
                .popover(isPresented: $opened, arrowEdge: .top) { pages }
            }
        }
        .task(id: route) {
            opened = false
            error = nil
            notes = []
            do { notes = try JourneyGuide(route: CangyunWalkRoute.load(route)).notes }
            catch { self.error = error.localizedDescription }
        }
    }

    private var pages: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack(spacing: 12) {
                Seal(text: "记")
                Text("沿途手记").font(Folio.title(20)).tracking(2)
                Spacer()
                Button { opened = false } label: { Image(systemName: "xmark") }
                    .buttonStyle(.plain).accessibilityLabel("合上手记")
            }
            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    ForEach(notes) { note in
                        Rectangle().fill(Folio.rule).frame(height: 1)
                        if note.isRead(in: record) {
                            ForEach(note.item.dialogue.lines) { line in
                                Text(line.speaker).font(Folio.title(17)).foregroundStyle(Folio.brass)
                                Text(line.text).lineSpacing(4)
                            }
                            if note.isGoProblem {
                                Text("归墟残局  ·  已解。黑三子相连，共用最后一口气。")
                                    .foregroundStyle(Folio.jade)
                            }
                            if note.isRiddle {
                                ForEach(LanternFair.slips.indices, id: \.self) { i in
                                    let slip = LanternFair.slips[i]
                                    Text(slip.verse + "  ·  " + slip.options[slip.answer]).foregroundStyle(Folio.jade)
                                }
                            }
                        } else {
                            Label(note.item.verb, systemImage: "circle.dotted").foregroundStyle(Folio.mist)
                        }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            Text("走近线索，在提示出现时互动，便能把见闻记在这里。")
                .font(.caption).foregroundStyle(Folio.mist)
        }
        .padding(22)
        .frame(width: 396, height: 402)
        .foregroundStyle(Folio.paper)
        .background(Folio.ink)
    }
}
