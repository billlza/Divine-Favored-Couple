// FunctionButtonWithTooltip.swift
// 功能按钮组件（带 Tooltip）
// Requirements: 2.1, 2.2, 2.3, 2.4, 2.5

import SwiftUI

/// 功能按钮（遮掩/推演/护道/锦鲤池）- 使用数字键 1-4
public struct FunctionButtonWithTooltip: View {
    let icon: String
    let label: String
    let shortcutNumber: Int  // 1-4
    let color: Color
    let isEnabled: Bool
    let disabledReason: String?
    let cost: String?
    let cooldown: TimeInterval?
    let action: () -> Void
    
    @State private var isHovered = false
    @State private var isPressed = false
    @State private var showTooltip = false
    
    public init(
        icon: String,
        label: String,
        shortcutNumber: Int,
        color: Color,
        isEnabled: Bool = true,
        disabledReason: String? = nil,
        cost: String? = nil,
        cooldown: TimeInterval? = nil,
        action: @escaping () -> Void
    ) {
        self.icon = icon
        self.label = label
        self.shortcutNumber = shortcutNumber
        self.color = color
        self.isEnabled = isEnabled
        self.disabledReason = disabledReason
        self.cost = cost
        self.cooldown = cooldown
        self.action = action
    }
    
    public var body: some View {
        Button(action: {
            if isEnabled {
                #if os(macOS)
                AudioService.shared.playSFX(.uiTap)
                #endif
                action()
            }
        }) {
            VStack(spacing: 4) {
                ZStack {
                    // 背景圆形
                    Circle()
                        .fill(isEnabled ? color.opacity(0.2) : Color.gray.opacity(0.1))
                        .frame(width: 56, height: 56)
                    
                    // 图标
                    Image(systemName: icon)
                        .font(.system(size: 24))
                        .foregroundColor(isEnabled ? color : .gray)
                    
                    // 冷却覆盖层
                    if let cd = cooldown, cd > 0 {
                        CooldownOverlay(remaining: cd, size: 56)
                    }
                }
                .scaleEffect(isPressed ? 0.9 : (isHovered ? 1.05 : 1.0))
                .shadow(color: isHovered && isEnabled ? color.opacity(0.5) : .clear, radius: 10)
                .animation(.easeInOut(duration: 0.15), value: isHovered)
                .animation(.easeInOut(duration: 0.1), value: isPressed)
                
                // 标签 + 快捷键
                HStack(spacing: 4) {
                    Text(label)
                        .font(.system(size: 11))
                    
                    // 数字快捷键 1-4
                    Text("\(shortcutNumber)")
                        .font(.system(size: 9, design: .monospaced))
                        .foregroundColor(.white.opacity(0.5))
                        .padding(.horizontal, 3)
                        .padding(.vertical, 1)
                        .background(Color.white.opacity(0.1))
                        .cornerRadius(2)
                }
                .foregroundColor(isEnabled ? .white : .gray)
            }
        }
        .buttonStyle(.plain)
        .disabled(!isEnabled)
        .onHover { hovering in
            isHovered = hovering
            // 延迟显示 tooltip
            if hovering {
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
            ActionTooltip(
                label: label,
                description: actionDescription,
                cost: cost,
                cooldown: cooldown,
                disabledReason: isEnabled ? nil : disabledReason
            )
        }
    }
    
    private var actionDescription: String {
        switch label {
        case "遮掩": return "降低高危事件概率 50%，持续 1 小时"
        case "推演": return "预测未来事件走向"
        case "护道": return "提升离线生存率"
        case "锦鲤池": return "消耗功德抽取奖励"
        default: return ""
        }
    }
}

/// 冷却覆盖层
public struct CooldownOverlay: View {
    let remaining: TimeInterval
    let size: CGFloat
    
    public init(remaining: TimeInterval, size: CGFloat = 56) {
        self.remaining = remaining
        self.size = size
    }
    
    public var body: some View {
        ZStack {
            // 半透明遮罩
            Circle()
                .fill(Color.black.opacity(0.6))
                .frame(width: size, height: size)
            
            // 冷却时间文字
            Text(formatCooldown(remaining))
                .font(.system(size: size * 0.25, weight: .bold, design: .monospaced))
                .foregroundColor(.white)
        }
    }
    
    private func formatCooldown(_ seconds: TimeInterval) -> String {
        if seconds >= 60 {
            let mins = Int(seconds) / 60
            let secs = Int(seconds) % 60
            return String(format: "%d:%02d", mins, secs)
        } else {
            return String(format: "%.0f", seconds)
        }
    }
}

/// 操作 Tooltip
struct ActionTooltip: View {
    let label: String
    let description: String
    let cost: String?
    let cooldown: TimeInterval?
    let disabledReason: String?
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            // 标题
            Text(label)
                .font(.headline)
                .foregroundColor(.white)
            
            // 描述
            Text(description)
                .font(.subheadline)
                .foregroundColor(.white.opacity(0.8))
            
            // 消耗
            if let cost = cost {
                HStack(spacing: 4) {
                    Image(systemName: "sparkles")
                        .foregroundColor(.yellow)
                    Text("消耗: \(cost)")
                        .font(.caption)
                        .foregroundColor(.yellow)
                }
            }
            
            // 冷却
            if let cd = cooldown, cd > 0 {
                HStack(spacing: 4) {
                    Image(systemName: "clock")
                        .foregroundColor(.orange)
                    Text("冷却中: \(formatCooldown(cd))")
                        .font(.caption)
                        .foregroundColor(.orange)
                }
            }
            
            // 禁用原因
            if let reason = disabledReason {
                HStack(spacing: 4) {
                    Image(systemName: "exclamationmark.triangle")
                        .foregroundColor(.red)
                    Text(reason)
                        .font(.caption)
                        .foregroundColor(.red)
                }
            }
        }
        .padding(12)
        .background(Color.black.opacity(0.9))
        .cornerRadius(8)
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

// MARK: - Preview

#Preview("Function Button") {
    ZStack {
        Color.black.ignoresSafeArea()
        
        HStack(spacing: 20) {
            FunctionButtonWithTooltip(
                icon: "eye.slash.circle",
                label: "遮掩",
                shortcutNumber: 1,
                color: .purple,
                isEnabled: true,
                action: {}
            )
            
            FunctionButtonWithTooltip(
                icon: "sparkle.magnifyingglass",
                label: "推演",
                shortcutNumber: 2,
                color: .cyan,
                isEnabled: false,
                disabledReason: "天机券不足",
                action: {}
            )
            
            FunctionButtonWithTooltip(
                icon: "shield.checkered",
                label: "护道",
                shortcutNumber: 3,
                color: .orange,
                cooldown: 45,
                action: {}
            )
        }
        .padding()
    }
}
