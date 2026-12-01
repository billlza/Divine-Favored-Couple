// GlassBackground.swift
// 玻璃拟态背景组件
// Requirements: 1.3

import SwiftUI

/// 玻璃拟态背景
/// 使用 ultraThinMaterial 实现毛玻璃效果
public struct GlassBackground: View {
    let cornerRadius: CGFloat
    let borderOpacity: Double
    let borderWidth: CGFloat
    
    public init(
        cornerRadius: CGFloat = 16,
        borderOpacity: Double = 0.2,
        borderWidth: CGFloat = 1
    ) {
        self.cornerRadius = cornerRadius
        self.borderOpacity = borderOpacity
        self.borderWidth = borderWidth
    }
    
    public var body: some View {
        RoundedRectangle(cornerRadius: cornerRadius)
            .fill(.ultraThinMaterial)
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius)
                    .stroke(Color.white.opacity(borderOpacity), lineWidth: borderWidth)
            )
    }
}

/// 带阴影的玻璃背景
public struct GlassBackgroundWithShadow: View {
    let cornerRadius: CGFloat
    let borderOpacity: Double
    let shadowRadius: CGFloat
    let shadowOpacity: Double
    
    public init(
        cornerRadius: CGFloat = 16,
        borderOpacity: Double = 0.2,
        shadowRadius: CGFloat = 10,
        shadowOpacity: Double = 0.3
    ) {
        self.cornerRadius = cornerRadius
        self.borderOpacity = borderOpacity
        self.shadowRadius = shadowRadius
        self.shadowOpacity = shadowOpacity
    }
    
    public var body: some View {
        RoundedRectangle(cornerRadius: cornerRadius)
            .fill(.ultraThinMaterial)
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius)
                    .stroke(Color.white.opacity(borderOpacity), lineWidth: 1)
            )
            .shadow(color: .black.opacity(shadowOpacity), radius: shadowRadius, x: 0, y: 4)
    }
}

/// 胶囊形玻璃背景
public struct GlassCapsule: View {
    let borderOpacity: Double
    
    public init(borderOpacity: Double = 0.2) {
        self.borderOpacity = borderOpacity
    }
    
    public var body: some View {
        Capsule()
            .fill(.ultraThinMaterial)
            .overlay(
                Capsule()
                    .stroke(Color.white.opacity(borderOpacity), lineWidth: 1)
            )
    }
}

// MARK: - View Extension

extension View {
    /// 应用玻璃背景
    public func glassBackground(
        cornerRadius: CGFloat = 16,
        borderOpacity: Double = 0.2
    ) -> some View {
        self.background(
            GlassBackground(cornerRadius: cornerRadius, borderOpacity: borderOpacity)
        )
    }
    
    /// 应用带阴影的玻璃背景
    public func glassBackgroundWithShadow(
        cornerRadius: CGFloat = 16,
        borderOpacity: Double = 0.2,
        shadowRadius: CGFloat = 10
    ) -> some View {
        self.background(
            GlassBackgroundWithShadow(
                cornerRadius: cornerRadius,
                borderOpacity: borderOpacity,
                shadowRadius: shadowRadius
            )
        )
    }
}

// MARK: - Preview

#Preview("Glass Background") {
    ZStack {
        // 背景图案
        LinearGradient(
            colors: [.blue, .purple],
            startPoint: .topLeading,
            endPoint: .bottomTrailing
        )
        .ignoresSafeArea()
        
        VStack(spacing: 20) {
            // 基础玻璃背景
            Text("基础玻璃背景")
                .foregroundColor(.white)
                .padding()
                .background(GlassBackground())
            
            // 带阴影的玻璃背景
            Text("带阴影的玻璃背景")
                .foregroundColor(.white)
                .padding()
                .background(GlassBackgroundWithShadow())
            
            // 胶囊形玻璃背景
            Text("胶囊形玻璃背景")
                .foregroundColor(.white)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .background(GlassCapsule())
            
            // 使用 modifier
            Text("使用 modifier")
                .foregroundColor(.white)
                .padding()
                .glassBackground()
        }
    }
}
