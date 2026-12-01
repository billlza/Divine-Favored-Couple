import GameKernel
import SwiftUI

struct SceneTechniques: View {
    @ObservedObject var state: RenderState
    @EnvironmentObject private var game: GameStateManager
    let onOpenPanel: (PanelType) -> Void

    var body: some View {
        VStack(alignment: .trailing, spacing: 7) {
            if let cast = state.skillCastHUD {
                Text("\(cast.displayName) · \(cast.phaseLabel)" + (cast.hasBufferedSkill ? " · 已缓冲" : ""))
                    .font(.caption).foregroundStyle(Folio.jade)
                ThinGauge(fraction: Double(cast.progress), color: Folio.jade).frame(width: 180)
            }
            HStack(alignment: .center, spacing: 8) {
                ForEach(SkillSlot.allCases, id: \.rawValue) { slot in
                    let skill = game.equippedSkill(for: slot)
                    Button {
                        if game.tryActivateSkill(slotIndex: slot.index, renderState: state) { AudioService.shared.playSFX(.skill) }
                    } label: {
                        HStack(spacing: 4) {
                            Image(systemName: skill?.icon ?? "plus").font(.system(size: 13))
                            Text(slot.shortcutKey).font(.system(size: 10, design: .monospaced))
                            if let skill, !skill.isReady { Text("\(Int(ceil(skill.remainingCooldown)))").font(.caption2) }
                        }.padding(.horizontal, 6).frame(minHeight: 28)
                    }
                    .buttonStyle(.plain)
                    .foregroundStyle(skill?.isReady == true ? Folio.brass : Folio.mist)
                    .background(Folio.ink.opacity(0.75))
                    .overlay { Rectangle().strokeBorder(Folio.rule, lineWidth: 0.7) }
                    .disabled(skill?.isReady != true)
                    .help(skill?.name ?? "未装配功法").accessibilityLabel("\(slot.shortcutKey) · \(skill?.name ?? "未装配")")
                }
            }
            HStack(spacing: 12) {
                ForEach(WorldQuickAction.allCases, id: \.self) { action in
                    Button { action.perform(game: game, state: state, open: onOpenPanel) } label: {
                        Text(action.rawValue).font(.caption)
                    }
                    .buttonStyle(.plain)
                    .disabled(action.disabledReason(game) != nil)
                    .foregroundStyle(action.disabledReason(game) == nil ? Folio.paper : Folio.mist.opacity(0.69))
                    .help(action.disabledReason(game) ?? action.rawValue)
                }
            }
        }
    }
}

struct EncounterStatus: View {
    @ObservedObject var state: RenderState
    var body: some View {
        VStack(spacing: 6) {
            Text(state.isPlayerDefeated ? "濒死 · R 重整" : state.combatEnemy.name)
                .font(Folio.title(18)).foregroundStyle(Folio.paper)
            let enemy = state.combatEnemy
            ThinGauge(fraction: Double(enemy.hp) / Double(max(1, enemy.maxHP)), color: Folio.seal)
            Text("\(enemy.hp) / \(enemy.maxHP)   ·   \(state.combatDummy.name) \(state.combatDummy.hp)")
                .font(.caption.monospacedDigit()).foregroundStyle(Folio.mist)
            Text(state.combatDummy.lastMessage).font(.caption).foregroundStyle(Folio.brass).lineLimit(2)
        }
    }
}
