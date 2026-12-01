import SwiftUI
import GameKernel

struct PauseMenu: View {
    /// Whether the traveller is on the road, from which the story is returned to.
    let onTheRoad: Bool
    @EnvironmentObject private var game: GameStateManager
    @FocusState private var focused: Bool
    @Binding var selected: Int
    let open: (GamePage) -> Void
    let resume: () -> Void
    let story: () -> Void

    private static let entries: [(String, GamePage)] = [
        ("山河图志", .journey), ("人物志", .panel(.character)), ("功法装配", .panel(.skillEquip)),
        ("乾坤袋", .panel(.inventory)), ("宗门大殿", .panel(.sectHall)), ("灵兽与坐骑", .panel(.petMount)),
        ("设置", .panel(.settings))
    ]

    var body: some View {
        GeometryReader { geometry in
            let inset = max(36, min(geometry.size.width * 0.055, 86))
            ZStack {
                Folio.deep
                RainStageView(moment: .reply(.voice))
                    .frame(width: geometry.size.width * 0.55)
                    .mask(LinearGradient(stops: [.init(color: .clear, location: 0), .init(color: .black, location: 0.27),
                                                 .init(color: .black, location: 1)], startPoint: .leading, endPoint: .trailing))
                    .frame(maxWidth: .infinity, alignment: .trailing)
                LinearGradient(stops: [.init(color: .clear, location: 0.49),
                                       .init(color: Folio.deep.opacity(0.96), location: 1)],
                               startPoint: .top, endPoint: .bottom)
                VStack(alignment: .leading, spacing: 0) {
                    HStack {
                        FolioMasthead(section: "行旅手记")
                        Spacer()
                        FolioCommand(title: "返回游戏", key: "Esc", action: resume)
                    }
                    .padding(.bottom, 17)
                    Rectangle().fill(Folio.rule).frame(height: 1)
                    HStack(alignment: .bottom) {
                        VStack(alignment: .leading, spacing: 12) {
                            Text("行旅手记").font(Folio.title(44)).tracking(5).foregroundStyle(Folio.paper)
                                .padding(.bottom, 8)
                            ForEach(Self.entries.indices, id: \.self) { i in
                                let entry = Self.entries[i], active = i == selected
                                Button { selected = i; open(entry.1) } label: {
                                    HStack {
                                        Image(systemName: active ? "diamond.fill" : "diamond")
                                            .font(.system(size: 8)).padding(.trailing, 7)
                                        Text(entry.0).font(Folio.title(20)).tracking(2)
                                        Spacer()
                                        if active { KeyLegend(key: "↵") }
                                    }
                                    .foregroundStyle(active ? Folio.brass : Folio.mist)
                                    .padding(.horizontal, 13).frame(height: 37)
                                    .background(active ? Folio.brass.opacity(0.13) : .clear)
                                    .overlay(alignment: .leading) { if active { Rectangle().fill(Folio.brass).frame(width: 2) } }
                                    .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain).onHover { if $0 { selected = i } }
                                .accessibilityAddTraits(active ? .isSelected : [])
                            }
                        }
                        .frame(width: min(340, geometry.size.width * 0.32))
                        Spacer()
                        VStack(alignment: .trailing, spacing: 10) {
                            Text("李清然").font(Folio.title(33)).tracking(4).foregroundStyle(Folio.paper)
                            HStack(spacing: 13) {
                                resource("功德", "\(game.merit.gongde)")
                                resource("运势", String(format: "%.1f", game.luck.displayValue))
                                resource("余庆", "\(game.yBuffer)")
                                resource("天机券", "\(game.coupons)")
                            }
                        }
                    }
                    .frame(maxHeight: .infinity, alignment: .center)
                    HStack(spacing: 10) {
                        FolioCommand(title: "今日事务") { open(.panel(.dailyTasks)) }
                        FolioCommand(title: "推演") { open(.panel(.augury)) }
                        FolioCommand(title: "锦鲤池") { open(.panel(.gacha)) }
                        FolioCommand(title: "商店") { open(.panel(.shop)) }
                        Spacer()
                        if game.saveState.narrative.isComplete {
                            FolioCommand(title: "护身符", icon: "seal") { open(.keepsake) }
                            FolioCommand(title: "重温出租屋", icon: "iphone") { open(.rentalReplay) }
                        }
                        if onTheRoad {
                            FolioCommand(title: "返回剧情", icon: "book", action: story)
                        } else if !game.saveState.narrative.isComplete {
                            FolioCommand(title: "继续雨夜来信", icon: "book", action: story)
                        }
                    }
                    .padding(.bottom, 17)
                    Rectangle().fill(Folio.rule).frame(height: 1)
                    PersistenceToolbar()
                        .padding(.top, 14)
                }
                .padding(.horizontal, inset).padding(.vertical, 24)
            }
        }
        .focusable().focusEffectDisabled().focused($focused)
        .onAppear { focused = true }
        .onKeyPress(keys: [.upArrow, .downArrow, .return], phases: .down) { press in
            switch press.key {
            case .upArrow: selected = max(0, selected - 1)
            case .downArrow: selected = min(Self.entries.count - 1, selected + 1)
            default: open(Self.entries[selected].1)
            }
            return .handled
        }
    }

    private func resource(_ label: String, _ value: String) -> some View {
        VStack(alignment: .trailing, spacing: 4) {
            Text(label).font(.caption).foregroundStyle(Folio.mist)
            Text(value).font(.system(size: 16, weight: .medium)).monospacedDigit().foregroundStyle(Folio.brass)
        }
    }
}
