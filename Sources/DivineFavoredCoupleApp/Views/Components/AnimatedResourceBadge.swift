// AnimatedResourceBadge.swift
// 动画资源徽章组件
// Requirements: 1.4

import SwiftUI

/// 动画资源徽章
/// 显示图标 + 标签 + 数值，数值变化时有动画效果
public struct AnimatedResourceBadge: View {
    let icon: String
    let label: String
    let value: Int64
    let maxValue: Int64?
    let color: Color
    let showTrend: Bool
    
    @State private var displayValue: Int64
    @State private var previousValue: Int64
    @State private var isAnimating: Bool = false
    
    public init(
        icon: String,
        label: String,
        value: Int64,
        maxValue: Int64? = nil,
        color: Color,
        showTrend: Bool = true
    ) {
        self.icon = icon
        self.label = label
        self.value = value
        self.maxValue = maxValue
        self.color = color
        self.showTrend = showTrend
        self._displayValue = State(initialValue: value)
        self._previousValue = State(initialValue: value)
    }
    
    public var body: some View {
        HStack(spacing: 6) {
            // 图标
            Image(systemName: icon)
                .foregroundColor(color)
                .font(.system(size: 16))
                .scaleEffect(isAnimating ? 1.2 : 1.0)
                .animation(.spring(response: 0.3, dampingFraction: 0.5), value: isAnimating)
            
            VStack(alignment: .leading, spacing: 2) {
                // 标签
                Text(label)
                    .font(.caption2)
                    .foregroundColor(.white.opacity(0.7))
                
                HStack(spacing: 2) {
                    // 数值
                    Text("\(displayValue)")
                        .font(.system(size: 16, weight: .bold, design: .rounded))
                        .foregroundColor(.white)
                        .contentTransition(.numericText())
                    
                    // 最大值
                    if let max = maxValue {
                        Text("/\(max)")
                            .font(.caption)
                            .foregroundColor(.white.opacity(0.5))
                    }
                    
                    // 趋势指示器
                    if showTrend && previousValue != displayValue {
                        TrendIndicator(
                            isPositive: displayValue > previousValue,
                            color: color
                        )
                    }
                }
            }
        }
        .onChange(of: value) { oldValue, newValue in
            // 使用 Task 避免 "Publishing changes from within view updates" 警告
            Task { @MainActor in
                previousValue = displayValue
                
                // 触发动画
                isAnimating = true
                
                withAnimation(.spring(response: 0.3, dampingFraction: 0.7)) {
                    displayValue = newValue
                }
                
                // 重置动画状态
                try? await Task.sleep(nanoseconds: 300_000_000)
                isAnimating = false
            }
        }
    }
}

/// 趋势指示器
struct TrendIndicator: View {
    let isPositive: Bool
    let color: Color
    
    var body: some View {
        Image(systemName: isPositive ? "arrow.up" : "arrow.down")
            .font(.system(size: 10, weight: .bold))
            .foregroundColor(isPositive ? .green : .red)
            .transition(.scale.combined(with: .opacity))
    }
}

/// 紧凑型资源徽章（用于空间有限的场景）
public struct CompactResourceBadge: View {
    let icon: String
    let value: Int64
    let color: Color
    
    @State private var displayValue: Int64
    
    public init(icon: String, value: Int64, color: Color) {
        self.icon = icon
        self.value = value
        self.color = color
        self._displayValue = State(initialValue: value)
    }
    
    public var body: some View {
        HStack(spacing: 4) {
            Image(systemName: icon)
                .foregroundColor(color)
                .font(.system(size: 12))
            
            Text("\(displayValue)")
                .font(.system(size: 12, weight: .semibold, design: .rounded))
                .foregroundColor(.white)
                .contentTransition(.numericText())
        }
        .onChange(of: value) { _, newValue in
            withAnimation(.spring(response: 0.3, dampingFraction: 0.7)) {
                displayValue = newValue
            }
        }
    }
}

/// 带进度条的资源徽章
public struct ProgressResourceBadge: View {
    let icon: String
    let label: String
    let value: Int64
    let maxValue: Int64
    let color: Color
    
    @State private var displayValue: Int64
    
    public init(
        icon: String,
        label: String,
        value: Int64,
        maxValue: Int64,
        color: Color
    ) {
        self.icon = icon
        self.label = label
        self.value = value
        self.maxValue = maxValue
        self.color = color
        self._displayValue = State(initialValue: value)
    }
    
    public var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack(spacing: 6) {
                Image(systemName: icon)
                    .foregroundColor(color)
                    .font(.system(size: 14))
                
                Text(label)
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.7))
                
                Spacer()
                
                Text("\(displayValue)/\(maxValue)")
                    .font(.system(size: 12, weight: .semibold, design: .rounded))
                    .foregroundColor(.white)
                    .contentTransition(.numericText())
            }
            
            // 进度条
            GeometryReader { geometry in
                ZStack(alignment: .leading) {
                    // 背景
                    RoundedRectangle(cornerRadius: 2)
                        .fill(Color.white.opacity(0.2))
                    
                    // 进度
                    RoundedRectangle(cornerRadius: 2)
                        .fill(color)
                        .frame(width: progressWidth(totalWidth: geometry.size.width))
                        .animation(.spring(response: 0.3, dampingFraction: 0.7), value: displayValue)
                }
            }
            .frame(height: 4)
        }
        .onChange(of: value) { _, newValue in
            withAnimation(.spring(response: 0.3, dampingFraction: 0.7)) {
                displayValue = newValue
            }
        }
    }
    
    private func progressWidth(totalWidth: CGFloat) -> CGFloat {
        guard maxValue > 0 else { return 0 }
        let progress = CGFloat(displayValue) / CGFloat(maxValue)
        return totalWidth * min(1, max(0, progress))
    }
}

// MARK: - Preview

#Preview("Animated Resource Badge") {
    ZStack {
        Color.black.ignoresSafeArea()
        
        VStack(spacing: 20) {
            // 基础徽章
            AnimatedResourceBadge(
                icon: "sparkles",
                label: "功德",
                value: 1500,
                maxValue: 2000,
                color: .yellow
            )
            .padding()
            .glassBackground()
            
            // 紧凑型徽章
            HStack(spacing: 16) {
                CompactResourceBadge(icon: "sparkles", value: 1500, color: .yellow)
                CompactResourceBadge(icon: "moon.stars", value: 45, color: .cyan)
                CompactResourceBadge(icon: "leaf", value: 200, color: .green)
            }
            .padding()
            .glassBackground()
            
            // 带进度条的徽章
            ProgressResourceBadge(
                icon: "sparkles",
                label: "功德",
                value: 1500,
                maxValue: 2000,
                color: .yellow
            )
            .frame(width: 200)
            .padding()
            .glassBackground()
        }
    }
}
