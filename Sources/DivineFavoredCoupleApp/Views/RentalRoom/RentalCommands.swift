import SwiftUI

struct RentalCommands: View {
    let moment: RentalMoment
    let selected: RentalAction?
    let holding: Date?
    let choose, select: (RentalAction) -> Void
    let beginHold, endHold: () -> Void

    var body: some View {
        HStack(spacing: 20) {
            ForEach(Array(moment.actions.enumerated()), id: \.element) { index, action in
                if action == .sendWarning {
                    label(action, key: "按住", holding: holding != nil)
                        .gesture(DragGesture(minimumDistance: 0)
                            .onChanged { value in
                                if abs(value.translation.width) < 40 && abs(value.translation.height) < 32 { beginHold() }
                                else { endHold() }
                            }.onEnded { _ in endHold() })
                        .accessibilityElement().accessibilityAddTraits(.isButton)
                        .accessibilityLabel("传音示警").accessibilityHint("长按空格，或按回车示警")
                        .accessibilityAction { choose(action) }
                } else {
                    Button { choose(action) } label: { label(action, key: moment.actions.count == 1 ? "↵" : String(index+1), holding: false) }
                        .buttonStyle(.plain).onHover { over in if over { select(action) } }
                        .accessibilityLabel(action.title)
                }
            }
        }
    }

    private func label(_ action: RentalAction, key: String, holding: Bool) -> some View {
        HStack(spacing: 8) {
            Text(key).font(.system(size: 12, weight: .medium)).padding(5)
                .overlay { RoundedRectangle(cornerRadius: 3).strokeBorder(Folio.paper.opacity(0.48)) }
            Text(action == .mendRoof ? "修缮小屋 · 六元" : action.title).font(Folio.title(16)).tracking(1)
        }
        .foregroundStyle(holding || selected == action ? Folio.paper : Folio.mist)
        .padding(.horizontal, 13).padding(.vertical, 6)
        .background(.black.opacity(0.60), in: RoundedRectangle(cornerRadius: 3))
    }
}
