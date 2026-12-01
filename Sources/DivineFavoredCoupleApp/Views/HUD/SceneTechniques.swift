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
                        if game.tryActivateSkill(slotIndex: slot.index, renderState: state),
                           skill.flatMap({ SwordForm(rawValue: $0.id) }) == nil { AudioService.shared.playSFX(.skill) }
                    } label: {
                        HStack(spacing: 4) {
                            Image(systemName: skill?.icon ?? "plus").font(.system(size: 13))
                            Text(slot.shortcutKey).font(.system(size: 11, weight:.medium, design: .monospaced))
                            if let form = skill.flatMap({ SwordForm(rawValue: $0.id) }) {
                                Text(form.title).font(.system(size:12,weight:.medium))
                            }
                            if let skill, !skill.isReady { Text("\(Int(ceil(skill.remainingCooldown)))").font(.caption2) }
                        }.padding(.horizontal, 8).frame(minHeight: 32)
                    }
                    .buttonStyle(.plain)
                    .foregroundStyle(skill?.isReady == true && !state.isPlayerDefeated ? Folio.paper : Folio.mist)
                    .background(Folio.ink.opacity(0.88))
                    .overlay { Rectangle().strokeBorder(Folio.rule, lineWidth: 0.7) }
                    .disabled(skill?.isReady != true || state.isPlayerDefeated)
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
        VStack(spacing: 5) {
            if state.isPlayerDefeated {
                Text("李清然 · 濒死").font(Folio.title(18)).foregroundStyle(Folio.paper)
                Button("重整遭遇战  R") { state.resetCombatDummy() }
                    .buttonStyle(.plain).foregroundStyle(Folio.brass)
                    .accessibilityLabel("重整遭遇战")
            } else {
                let enemy = state.combatEnemy
                HStack {
                    Text(enemy.name).font(Folio.title(17))
                    Spacer()
                    Text("\(enemy.hp) / \(enemy.maxHP)").font(.caption.monospacedDigit())
                }
                .foregroundStyle(Folio.paper)
                ThinGauge(fraction: Double(enemy.hp) / Double(max(1, enemy.maxHP)), color: Folio.seal)
                Text(state.combatDummy.lastMessage).font(.caption).foregroundStyle(Folio.paper)
                    .lineLimit(2).multilineTextAlignment(.center)
            }
        }
        .padding(.vertical,9).padding(.horizontal,15)
        .background(Color(red:0.055,green:0.079,blue:0.075).opacity(0.86),in:RoundedRectangle(cornerRadius:5))
    }
}
