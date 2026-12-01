import GameKernel
import SwiftUI

/// Scene controls stay on the edges so the traveller and the road remain visible.
struct GlassmorphicHUD: View {
    let hud: PlayHUD
    /// The arena's encounter, which only the arena's display watches.
    let renderState: RenderState
    let opacity: Double
    let showsResourceBar: Bool
    let onOpenPanel: (PanelType) -> Void
    let onJourney: () -> Void
    let onMenu: () -> Void

    init(hud: PlayHUD, renderState: RenderState, opacity: Double = 1, showsResourceBar: Bool = true,
         onOpenPanel: @escaping (PanelType) -> Void = { _ in },
         onJourney: @escaping () -> Void = {}, onMenu: @escaping () -> Void = {}) {
        self.hud = hud
        self.renderState = renderState
        self.opacity = opacity
        self.showsResourceBar = showsResourceBar
        self.onOpenPanel = onOpenPanel
        self.onJourney = onJourney
        self.onMenu = onMenu
    }

    var body: some View {
        if hud.onTheRoad {
            WalkingHUD(hud: hud, onJourney: onJourney, onMenu: onMenu).opacity(opacity)
        } else {
            ArenaHUD(state: renderState, hud: hud, showsResourceBar: showsResourceBar, onOpenPanel: onOpenPanel,
                     onJourney: onJourney, onMenu: onMenu)
                .opacity(opacity)
        }
    }
}

/// The arena's display: where the player is, the encounter, the traveller's strength and the scene's techniques.
private struct ArenaHUD: View {
    @EnvironmentObject private var game: GameStateManager
    @ObservedObject var state: RenderState
    @State private var notice: String?
    let hud: PlayHUD
    let showsResourceBar: Bool
    let onOpenPanel: (PanelType) -> Void
    let onJourney: () -> Void
    let onMenu: () -> Void

    var body: some View {
        ZStack {
            VStack(spacing: 0) {
                LinearGradient(colors: [Folio.deep.opacity(0.75), .clear], startPoint: .top, endPoint: .bottom).frame(height: 126)
                Spacer()
                LinearGradient(colors: [.clear, Folio.deep.opacity(0.86)], startPoint: .top, endPoint: .bottom).frame(height: 162)
            }.allowsHitTesting(false).accessibilityHidden(true)
            VStack(spacing: 0) {
                HStack(alignment: .top) {
                    HStack(spacing: 11) {
                        CangyunMark().frame(width: 38, height: 38)
                        VStack(alignment: .leading, spacing: 3) {
                            Text("苍云界").font(.system(size: 11, weight: .medium)).tracking(3).foregroundStyle(Folio.brass)
                            Text(hud.location).font(Folio.title(23)).tracking(2)
                        }
                    }
                    Spacer()
                    FolioCommand(title: "山河图志", icon: "map", action: onJourney)
                    FolioCommand(title: "菜单", key: "Esc", action: onMenu)
                }
                if state.isCombatEngaged || state.isPlayerDefeated {
                    EncounterStatus(state: state)
                        .frame(maxWidth: 292)
                        .frame(maxWidth: .infinity, alignment: .center)
                }
                Spacer()
                HStack(alignment: .bottom) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("李清然").font(Folio.title(22)).tracking(3)
                        ThinGauge(fraction: Double(state.playerCombatHP) / 1000,
                                  color: state.isPlayerDefeated ? Folio.warning : Folio.jade)
                        Text("气血 \(state.playerCombatHP) / 1000" +
                             (state.playerCombatShield > 0 ? "  ·  护盾 \(state.playerCombatShield)" : ""))
                            .font(.caption).foregroundStyle(Folio.paper)
                        if showsResourceBar {
                            HStack(spacing: 14) {
                                counter("功德", "\(game.merit.gongde)")
                                counter("运势", String(format: "%.1f", game.luck.displayValue))
                                counter("余庆", "\(game.yBuffer)")
                                counter("天机券", "\(game.coupons)")
                            }
                        }
                        if game.concealmentActive || game.isInDebt || game.isFrozen || game.backlashMilli > 10_000 {
                            Text([game.concealmentActive ? "遮掩中" : nil, game.isInDebt ? "负债" : nil,
                                  game.isFrozen ? "冻结" : nil, game.backlashMilli > 10_000 ? "天道注视" : nil]
                                .compactMap { $0 }.joined(separator: "  ·  "))
                                .font(.caption).foregroundStyle(Folio.warning)
                        }
                        if let fault = hud.fault { Text(fault).foregroundStyle(Folio.warning).font(.caption) }
                        if hud.characterBlocked {
                            Text("人物资源未能载入").font(.caption).foregroundStyle(Folio.warning)
                        }
                    }
                    .frame(width: 268, alignment: .leading)
                    Spacer()
                    VStack(alignment: .trailing, spacing: 9) {
                        if let notice { Text(notice).font(.caption).foregroundStyle(Folio.paper) }
                        SceneTechniques(state: state, onOpenPanel: onOpenPanel)
                        ArenaControls()
                    }
                }
            }
            .padding(.horizontal, 28).padding(.top, 17).padding(.bottom, 20)
            .foregroundStyle(Folio.paper)
        }
        .onChange(of: game.lastPurchaseResult) { _, text in notice = text.isEmpty ? nil : text }
        .task(id: notice) {
            guard notice != nil else { return }
            do {
                try await Task.sleep(for: .seconds(3))
                notice = nil
            } catch is CancellationError { return }
            catch { assertionFailure(error.localizedDescription) }
        }
    }

    private func counter(_ name: String, _ amount: String) -> some View {
        HStack(spacing: 4) {
            Text(name).foregroundStyle(Folio.mist)
            Text(amount).foregroundStyle(Folio.brass).monospacedDigit()
        }.font(.system(size: 11)).accessibilityElement(children: .combine)
    }
}

struct ThinGauge: View {
    let fraction: Double
    let color: Color

    var body: some View {
        GeometryReader { bounds in
            Rectangle().fill(Folio.paper.opacity(0.22))
                .overlay(alignment: .leading) {
                    Rectangle().fill(color).frame(width: bounds.size.width * min(1, max(0, fraction)))
                }
        }.frame(height: 2.5).accessibilityHidden(true)
    }
}

/// The arena's keys and the mouse, as a reminder.
private struct ArenaControls: View {
    var body: some View {
        HStack(spacing: 10) {
            KeyLegend(key: "J")
            Text("普攻").font(.caption)
            KeyLegend(key: "WASD")
            Text("移动").font(.caption)
            Rectangle().fill(Folio.rule).frame(width: 1, height: 13)
            Image(systemName: "computermouse").font(.caption)
            Text("环视").font(.caption)
        }.foregroundStyle(Folio.mist)
    }
}
