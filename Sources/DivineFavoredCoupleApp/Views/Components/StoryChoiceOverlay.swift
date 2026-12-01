import GameKernel
import SwiftUI

/// Resource-bearing world events have their own choices, costs and failure feedback.
struct StoryChoiceOverlay: View {
    @EnvironmentObject private var game: GameStateManager
    @FocusState private var focused: Bool
    @State private var selected = 0
    @State private var feedback: String?
    let choice: StoryChoice
    let openJourney: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 15) {
            HStack {
                FolioMasthead(section: "机缘")
                Spacer()
                if choice.dismissLabel != nil { FolioCommand(title: "山河图志", action: openJourney) }
            }
            Rectangle().fill(Folio.rule).frame(height: 1)
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Text(choice.title).font(Folio.title(38))
                    Text(choice.body).lineSpacing(5)
                    ForEach(Array(choice.options.enumerated()), id: \.element.id) { i, option in
                        Button { submit(option) } label: {
                            VStack(alignment: .leading, spacing: 5) {
                                Text(option.title).font(Folio.title(20))
                                Text(option.description).font(.callout).foregroundStyle(Folio.mist)
                                let cost = option.cost
                                let parts = [price(cost.g, "功德"), price(cost.t, "天机券"), price(cost.reserve, "护道"),
                                             price(cost.y, "余庆"), option.backlashLayersDelta > 0 ? "反噬 +\(option.backlashLayersDelta) 层" : nil]
                                if parts.contains(where: { $0 != nil }) {
                                    Text(parts.compactMap { $0 }.joined(separator: " · ")).font(.caption).foregroundStyle(Folio.warning)
                                }
                            }
                            .padding(14).frame(maxWidth: .infinity, alignment: .leading)
                            .background(i == selected ? Folio.brass.opacity(0.15) : Folio.paper.opacity(0.035))
                            .overlay(alignment: .leading) { Rectangle().fill(i == selected ? Folio.brass : Folio.rule).frame(width: 2) }
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain).onHover { if $0 { selected = i } }
                        .accessibilityAddTraits(i == selected ? .isSelected : [])
                    }
                    if let feedback { Text(feedback).font(.callout).foregroundStyle(Folio.warning) }
                }.padding(.vertical, 12)
            }
            if let label = choice.dismissLabel { FolioCommand(title: label, key: "Esc") { game.dismissStoryChoice() } }
        }
        .padding(40).frame(maxWidth: 790).frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Folio.deep.opacity(0.97)).foregroundStyle(Folio.paper)
        .disabled(game.isCommittingStoryChoice)
        .focusable().focusEffectDisabled().focused($focused)
        .onAppear { focused = true }
        .onChange(of: choice.id) { selected = 0; feedback = nil; focused = true }
        .onKeyPress(keys: [.upArrow, .downArrow, .return], phases: .down) { press in
            guard !choice.options.isEmpty else { return .ignored }
            switch press.key {
            case .upArrow: selected = max(0, selected - 1)
            case .downArrow: selected = min(choice.options.count - 1, selected + 1)
            default: if choice.options.indices.contains(selected) { submit(choice.options[selected]) }
            }
            return .handled
        }
    }

    private func price<T: BinaryInteger>(_ quantity: T?, _ unit: String) -> String? {
        quantity.flatMap { $0 > 0 ? "\($0) \(unit)" : nil }
    }

    private func submit(_ option: StoryChoice.Option) {
        guard !game.isCommittingStoryChoice else { return }
        Task {
            await game.selectStoryChoiceOption(option)
            if game.activeStoryChoice?.id == choice.id { feedback = game.lastPurchaseResult }
        }
    }
}
