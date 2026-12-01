// SkillEquipPanel.swift
// 功法装配面板 (V)
// Requirements: Platform Scope (V)

import SwiftUI
import GameKernel

/// 功法装配面板内容
public struct SkillEquipPanel: View {
    @EnvironmentObject var gameState: GameStateManager
    
    @State private var selectedSkill: EquippedSkill?
    
    public init() {}
    
    public var body: some View {
        HStack(spacing: 16) {
            // 左侧：已学功法列表
            VStack(alignment: .leading, spacing: 12) {
                Text("已学功法")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.7))
                
                ScrollView {
                    VStack(spacing: 8) {
                        // 示例功法
                        SkillListItem(skill: .swordControl, isSelected: selectedSkill?.id == EquippedSkill.swordControl.id) {
                            selectedSkill = .swordControl
                        }
                        
                        SkillListItem(skill: .goldenBell, isSelected: selectedSkill?.id == EquippedSkill.goldenBell.id) {
                            selectedSkill = .goldenBell
                        }
                        
                        SkillListItem(skill: .spiritBurst, isSelected: selectedSkill?.id == EquippedSkill.spiritBurst.id) {
                            selectedSkill = .spiritBurst
                        }
                        
                        SkillListItem(skill: .teleport, isSelected: selectedSkill?.id == EquippedSkill.teleport.id) {
                            selectedSkill = .teleport
                        }
                    }
                }
                
                HStack(spacing: 8) {
                    Button("自动装配") {
                        guard let skill = selectedSkill else { return }
                        if !gameState.autoEquip(skill: skill) {
                            gameState.lastPurchaseResult = "没有空槽位可装配（可先移除一个技能）"
                        }
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(Folio.brass)
                    .disabled(selectedSkill == nil)
                    
                    Button("移除全部") {
                        for slot in SkillSlot.allCases {
                            gameState.unequip(slot: slot)
                        }
                    }
                    .buttonStyle(.bordered)
                }
            }
            .frame(width: 200)
            .padding()
            .background(Color.black.opacity(0.2))
            .cornerRadius(12)
            
            // 右侧：技能槽
            VStack(spacing: 16) {
                Text("技能槽 (UIOL)")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.7))
                
                // 技能槽
                HStack(spacing: 12) {
                    ForEach(SkillSlot.allCases, id: \.rawValue) { slot in
                        EquipSlot(
                            slot: slot,
                            skill: gameState.equippedSkill(for: slot),
                            isArmed: selectedSkill != nil,
                            onEquip: {
                                guard let skill = selectedSkill else { return }
                                gameState.equip(skill: skill, to: slot)
                            },
                            onUnequip: {
                                gameState.unequip(slot: slot)
                            }
                        )
                    }
                }
                
                Text("提示：先在左侧选择功法，再点击右侧槽位装配；右键槽位可移除。")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.5))
                
                Spacer()
                
                // 选中技能详情
                if let skill = selectedSkill {
                    SkillDetailView(skill: skill)
                } else {
                    Text("选择一个功法查看详情")
                        .font(.subheadline)
                        .foregroundColor(.white.opacity(0.5))
                }
                
                Spacer()
                
                // 提示
                Text("快捷键：U/I/O/L 释放对应槽位技能（受冷却与资源消耗限制）")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.5))
            }
            .padding()
        }
        .padding()
    }
}

/// 功法列表项
struct SkillListItem: View {
    let skill: EquippedSkill
    let isSelected: Bool
    let onSelect: () -> Void
    
    @State private var isHovered = false
    
    var body: some View {
        Button(action: onSelect) {
            HStack(spacing: 8) {
                Image(systemName: skill.icon)
                    .font(.system(size: 18))
                    .foregroundColor(Folio.brass)
                    .frame(width: 32, height: 32)
                    .background(Folio.brass.opacity(0.2))
                    .cornerRadius(6)
                
                VStack(alignment: .leading, spacing: 2) {
                    Text(skill.name)
                        .font(.system(size: 13, weight: .medium))
                        .foregroundColor(.white)
                    
                    Text("CD: \(Int(skill.cooldown))s")
                        .font(.caption2)
                        .foregroundColor(.white.opacity(0.5))
                }
                
                Spacer()
            }
            .padding(8)
            .background(
                RoundedRectangle(cornerRadius: 8)
                    .fill(isSelected ? Folio.brass.opacity(0.3) : (isHovered ? Color.white.opacity(0.1) : Color.clear))
            )
            .overlay(
                RoundedRectangle(cornerRadius: 8)
                    .stroke(isSelected ? Folio.brass.opacity(0.5) : Color.clear, lineWidth: 1)
            )
        }
        .buttonStyle(.plain)
        .onHover { hovering in
            isHovered = hovering
        }
    }
}

/// 装配槽
struct EquipSlot: View {
    let slot: SkillSlot
    let skill: EquippedSkill?
    let isArmed: Bool
    let onEquip: () -> Void
    let onUnequip: () -> Void
    
    @State private var isHovered = false
    
    var body: some View {
        VStack(spacing: 4) {
            Button(action: onEquip) {
                ZStack {
                    RoundedRectangle(cornerRadius: 10)
                        .fill(skill != nil ? Folio.brass.opacity(0.2) : Color.white.opacity(0.05))
                        .frame(width: 64, height: 64)
                        .overlay(
                            RoundedRectangle(cornerRadius: 10)
                                .stroke(
                                    isHovered ? Folio.brass.opacity(0.9) : (isArmed ? Folio.brass.opacity(0.5) : Color.white.opacity(0.2)),
                                    lineWidth: isHovered ? 2 : 1
                                )
                        )
                    
                    if let skill = skill {
                        Image(systemName: skill.icon)
                            .font(.system(size: 26))
                            .foregroundColor(Folio.brass)
                    } else {
                        Image(systemName: "plus")
                            .font(.system(size: 20))
                            .foregroundColor(.white.opacity(0.3))
                    }
                }
            }
            .buttonStyle(.plain)
            .contextMenu {
                if skill != nil {
                    Button("移除") { onUnequip() }
                }
            }
            
            Text(slot.shortcutKey)
                .font(.system(size: 11, design: .monospaced))
                .foregroundColor(.white.opacity(0.6))
        }
        .onHover { hovering in
            isHovered = hovering
        }
    }
}

/// 技能详情视图
struct SkillDetailView: View {
    let skill: EquippedSkill
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: skill.icon)
                    .font(.system(size: 24))
                    .foregroundColor(Folio.brass)
                
                Text(skill.name)
                    .font(.headline)
                    .foregroundColor(.white)
            }
            
            Divider()
                .background(Color.white.opacity(0.2))
            
            // 消耗
            if skill.cost.hasCost {
                HStack {
                    Text("消耗:")
                        .foregroundColor(.white.opacity(0.7))
                    Text(skill.cost.description)
                        .foregroundColor(Folio.brass)
                }
                .font(.subheadline)
            }
            
            // 冷却
            HStack {
                Text("冷却:")
                    .foregroundColor(.white.opacity(0.7))
                Text("\(Int(skill.cooldown))秒")
                    .foregroundColor(Folio.jade)
            }
            .font(.subheadline)
            
            // 效果描述
            Text("释放强力攻击，对敌人造成伤害。")
                .font(.caption)
                .foregroundColor(.white.opacity(0.6))
        }
        .padding()
        .background(Color.black.opacity(0.3))
        .cornerRadius(8)
    }
}

// MARK: - Preview

#Preview("Skill Equip Panel") {
    ZStack {
        Color.black.ignoresSafeArea()
        
        SkillEquipPanel()
            .frame(width: 600, height: 450)
    }
}
