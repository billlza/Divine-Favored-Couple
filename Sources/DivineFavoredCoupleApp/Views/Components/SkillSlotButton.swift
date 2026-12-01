// SkillSlotButton.swift
// 功法技能槽按钮
// Requirements: Platform Scope (UIOL)

import SwiftUI
import GameKernel

/// 功法技能槽按钮 - 使用 UIOL 键
public struct SkillSlotButton: View {
    let slot: SkillSlot
    let skill: EquippedSkill?
    let action: () -> Bool

    @State private var isHovered = false
    @State private var isPressed = false
    @State private var showTooltip = false

    public init(
        slot: SkillSlot,
        skill: EquippedSkill?,
        action: @escaping () -> Bool
    ) {
        self.slot = slot
        self.skill = skill
        self.action = action
    }

    public var body: some View {
        Button(action: {
            if skill != nil {
                let didStart = action()
                guard didStart else { return }
                #if os(macOS)
                AudioService.shared.playSFX(.uiTap)
                #endif
            }
        }) {
            VStack(spacing: 4) {
                ZStack {
                    // 技能槽背景
                    RoundedRectangle(cornerRadius: 8)
                        .fill(skill != nil ? Color.purple.opacity(0.2) : Color.gray.opacity(0.1))
                        .frame(width: 52, height: 52)
                        .overlay(
                            RoundedRectangle(cornerRadius: 8)
                                .stroke(
                                    skill != nil ? Color.purple.opacity(0.5) : Color.gray.opacity(0.3),
                                    lineWidth: 1
                                )
                        )

                    if let skill = skill {
                        // 已装配技能图标
                        Image(systemName: skill.icon)
                            .font(.system(size: 22))
                            .foregroundColor(skill.isReady ? .purple : .gray)

                        // 冷却覆盖
                        if !skill.isReady {
                            SkillCooldownOverlay(
                                remaining: skill.remainingCooldown,
                                progress: skill.cooldownProgress,
                                size: 52
                            )
                        }
                    } else {
                        // 空槽位
                        Image(systemName: "plus")
                            .font(.system(size: 18))
                            .foregroundColor(.gray.opacity(0.5))
                    }
                }
                .scaleEffect(isPressed ? 0.9 : (isHovered ? 1.05 : 1.0))
                .shadow(color: isHovered && skill != nil ? Color.purple.opacity(0.5) : .clear, radius: 8)
                .animation(.easeInOut(duration: 0.15), value: isHovered)
                .animation(.easeInOut(duration: 0.1), value: isPressed)

                // 快捷键提示
                Text(slot.shortcutKey)
                    .font(.system(size: 10, design: .monospaced))
                    .foregroundColor(.white.opacity(0.5))
                    .padding(.horizontal, 4)
                    .padding(.vertical, 2)
                    .background(Color.white.opacity(0.1))
                    .cornerRadius(3)
            }
        }
        .buttonStyle(.plain)
        .disabled(skill == nil)
        .onHover { hovering in
            isHovered = hovering
            if hovering && skill != nil {
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
                    if isHovered {
                        showTooltip = true
                    }
                }
            } else {
                showTooltip = false
            }
        }
        .simultaneousGesture(
            DragGesture(minimumDistance: 0)
                .onChanged { _ in isPressed = true }
                .onEnded { _ in isPressed = false }
        )
        .popover(isPresented: $showTooltip, arrowEdge: .top) {
            if let skill = skill {
                SkillTooltip(skill: skill, shortcutKey: slot.shortcutKey)
            }
        }
    }
}

/// 技能冷却覆盖层（带进度）
struct SkillCooldownOverlay: View {
    let remaining: TimeInterval
    let progress: Double
    let size: CGFloat

    var body: some View {
        ZStack {
            // 半透明遮罩
            RoundedRectangle(cornerRadius: 8)
                .fill(Color.black.opacity(0.6))
                .frame(width: size, height: size)

            // 冷却进度环
            Circle()
                .trim(from: 0, to: CGFloat(progress))
                .stroke(Color.purple.opacity(0.8), lineWidth: 3)
                .frame(width: size - 8, height: size - 8)
                .rotationEffect(.degrees(-90))

            // 冷却时间文字
            Text(formatCooldown(remaining))
                .font(.system(size: size * 0.22, weight: .bold, design: .monospaced))
                .foregroundColor(.white)
        }
    }

    private func formatCooldown(_ seconds: TimeInterval) -> String {
        if seconds >= 60 {
            let mins = Int(seconds) / 60
            return "\(mins)m"
        } else {
            return String(format: "%.0f", seconds)
        }
    }
}

/// 技能 Tooltip
struct SkillTooltip: View {
    let skill: EquippedSkill
    let shortcutKey: String

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            // 标题
            HStack {
                Image(systemName: skill.icon)
                    .foregroundColor(.purple)
                Text(skill.name)
                    .font(.headline)
                    .foregroundColor(.white)

                Spacer()

                // 快捷键
                Text(shortcutKey)
                    .font(.system(size: 12, design: .monospaced))
                    .foregroundColor(.white.opacity(0.6))
                    .padding(.horizontal, 6)
                    .padding(.vertical, 2)
                    .background(Color.white.opacity(0.1))
                    .cornerRadius(4)
            }

            // 消耗
            if skill.cost.hasCost {
                HStack(spacing: 4) {
                    Image(systemName: "sparkles")
                        .foregroundColor(.yellow)
                    Text("消耗: \(skill.cost.description)")
                        .font(.caption)
                        .foregroundColor(.yellow)
                }
            }

            // 冷却
            HStack(spacing: 4) {
                Image(systemName: "clock")
                    .foregroundColor(.cyan)
                Text("冷却: \(Int(skill.cooldown))秒")
                    .font(.caption)
                    .foregroundColor(.cyan)
            }

            // 冷却状态
            if !skill.isReady {
                HStack(spacing: 4) {
                    Image(systemName: "hourglass")
                        .foregroundColor(.orange)
                    Text("剩余: \(formatCooldown(skill.remainingCooldown))")
                        .font(.caption)
                        .foregroundColor(.orange)
                }
            }
        }
        .padding(12)
        .background(Color.black.opacity(0.9))
        .cornerRadius(8)
        .frame(minWidth: 180)
    }

    private func formatCooldown(_ seconds: TimeInterval) -> String {
        if seconds >= 60 {
            let mins = Int(seconds) / 60
            let secs = Int(seconds) % 60
            return String(format: "%d分%02d秒", mins, secs)
        } else {
            return String(format: "%.0f秒", seconds)
        }
    }
}

/// 技能槽栏
public struct SkillSlotBar: View {
    let skills: [EquippedSkill?]
    let onUseSkill: (Int) -> Bool

    public init(
        skills: [EquippedSkill?],
        onUseSkill: @escaping (Int) -> Bool
    ) {
        self.skills = skills
        self.onUseSkill = onUseSkill
    }

    public var body: some View {
        HStack(spacing: 8) {
            ForEach(SkillSlot.allCases, id: \.rawValue) { slot in
                SkillSlotButton(
                    slot: slot,
                    skill: slot.index < skills.count ? skills[slot.index] : nil
                ) {
                    onUseSkill(slot.index)
                }
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(GlassBackground(cornerRadius: 12))
    }
}

// MARK: - Preview

#Preview("Skill Slot Button") {
    ZStack {
        Color.black.ignoresSafeArea()

        HStack(spacing: 16) {
            // 有技能的槽位
            SkillSlotButton(
                slot: .slot1,
                skill: .swordControl,
                action: { true }
            )

            // 冷却中的技能
            SkillSlotButton(
                slot: .slot2,
                skill: EquippedSkill(
                    id: "test",
                    name: "测试",
                    icon: "flame",
                    vfxId: "test",
                    cooldown: 30,
                    lastUsedTime: Date().addingTimeInterval(-15)
                ),
                action: { true }
            )

            // 空槽位
            SkillSlotButton(
                slot: .slot3,
                skill: nil,
                action: { false }
            )

            SkillSlotButton(
                slot: .slot4,
                skill: nil,
                action: { false }
            )
        }
        .padding()
    }
}
