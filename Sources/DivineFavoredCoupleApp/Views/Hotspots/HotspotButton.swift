// HotspotButton.swift
// 热点按钮组件
// Requirements: 11.2, 11.3, 11.4

import SwiftUI

/// 热点按钮
struct HotspotButton: View {
    let hotspot: SceneHotspot
    let isHovered: Bool
    let isFocused: Bool
    let containerSize: CGSize
    let onNavigate: (HotspotDestination) -> Void
    let onShowDetails: () -> Void
    let onShowToday: () -> Void
    let onOpenSectHall: () -> Void
    let onQuickAugury: () -> Void
    
    var body: some View {
        TimelineView(.animation) { timeline in
            let phase = timeline.date.timeIntervalSinceReferenceDate
            Button(action: { onNavigate(hotspot.destination) }) {
                HotspotMarker(
                    hotspot: hotspot,
                    isActive: isHovered || isFocused,
                    isFocused: isFocused,
                    phase: phase
                )
            }
            .buttonStyle(.plain)
            .scaleEffect(markerScale)
            .shadow(
                color: hotspot.glowColor.opacity(isHovered || isFocused ? 0.7 : 0.18),
                radius: isHovered || isFocused ? 24 : 12
            )
            .animation(.easeInOut(duration: 0.2), value: isHovered)
            .animation(.easeInOut(duration: 0.2), value: isFocused)
        }
        .position(
            x: hotspot.position.x * containerSize.width,
            y: hotspot.position.y * containerSize.height
        )
        .contextMenu {
            Button("查看详情") {
                onShowDetails()
            }
            Button("前往") {
                onNavigate(hotspot.destination)
            }
            Divider()
            if hotspot.destination != .sectHall {
                Button("宗门大殿") {
                    onOpenSectHall()
                }
            }
            Button("今日事务") {
                onShowToday()
            }
            if hotspot.destination == .trainingGround || hotspot.destination == .scriptureLibrary {
                Button("功法装配") {
                    onNavigate(hotspot.destination)
                }
            }
            if hotspot.destination == .starChart {
                Button("快速推演") {
                    onQuickAugury()
                }
            }
        }
        .focusEffectDisabled()
        .help(hotspot.name)  // Tooltip
    }

    private var markerScale: CGFloat {
        let depthBoost = 0.92 + (hotspot.depth * 0.18)
        let interactionBoost = isHovered ? 1.08 : (isFocused ? 1.05 : 1.0)
        return depthBoost * interactionBoost
    }
}

private struct HotspotMarker: View {
    let hotspot: SceneHotspot
    let isActive: Bool
    let isFocused: Bool
    let phase: TimeInterval

    var body: some View {
        let pulse = 0.5 + 0.5 * sin(phase * 2.4 + hotspot.depth * 3.0)
        let alpha = isActive ? 1.0 : 0.68

        return ZStack {
            Capsule()
                .fill(
                    LinearGradient(
                        colors: [
                            hotspot.glowColor.opacity(0),
                            hotspot.glowColor.opacity(isActive ? 0.32 : 0.12),
                            Color.white.opacity(isActive ? 0.18 : 0.05),
                            hotspot.glowColor.opacity(0)
                        ],
                        startPoint: .top,
                        endPoint: .bottom
                    )
                )
                .frame(width: 18 + CGFloat(pulse) * 6, height: 148 + hotspot.depth * 42)
                .offset(y: -52)
                .blur(radius: 1.5)
                .allowsHitTesting(false)

            Circle()
                .stroke(hotspot.glowColor.opacity(isActive ? 0.5 : 0.2), lineWidth: 1)
                .frame(width: hotspot.size.width * (1.55 + pulse * 0.18), height: hotspot.size.height * (1.55 + pulse * 0.18))
                .rotation3DEffect(.degrees(68), axis: (x: 1, y: 0, z: 0))
                .offset(y: 12)

            Circle()
                .fill(
                    RadialGradient(
                        colors: [
                            hotspot.glowColor.opacity(isActive ? 0.55 : 0.2),
                            hotspot.glowColor.opacity(0)
                        ],
                        center: .center,
                        startRadius: 0,
                        endRadius: hotspot.size.width
                    )
                )
                .frame(width: hotspot.size.width * 1.75, height: hotspot.size.height * 1.75)

            Circle()
                .fill(Color.black.opacity(0.24))
                .overlay(
                    Circle()
                        .stroke(
                            LinearGradient(
                                colors: [
                                    Color.white.opacity(0.75 * alpha),
                                    hotspot.glowColor.opacity(0.85 * alpha),
                                    Color.white.opacity(0.18)
                                ],
                                startPoint: .topLeading,
                                endPoint: .bottomTrailing
                            ),
                            lineWidth: isActive ? 2.4 : 1.4
                        )
                )
                .frame(width: hotspot.size.width, height: hotspot.size.height)

            Circle()
                .stroke(Color.accentColor.opacity(isFocused ? 0.95 : 0), lineWidth: 3)
                .frame(width: hotspot.size.width * 1.18, height: hotspot.size.height * 1.18)

            Image(systemName: hotspot.destination.iconName)
                .font(.system(size: hotspot.size.width * 0.34, weight: .semibold))
                .foregroundStyle(
                    LinearGradient(
                        colors: [.white.opacity(0.95), hotspot.glowColor.opacity(0.9)],
                        startPoint: .top,
                        endPoint: .bottom
                    )
                )

            VStack(spacing: 3) {
                Text(hotspot.name)
                    .font(.system(size: 12, weight: .bold, design: .serif))
                    .foregroundColor(.white)
                Text(hotspot.destination.shortPitch)
                    .font(.system(size: 10, weight: .semibold))
                    .foregroundColor(.white.opacity(isActive ? 0.72 : 0.46))
                    .lineLimit(1)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 6)
            .background(.black.opacity(isActive ? 0.42 : 0.28), in: RoundedRectangle(cornerRadius: 7))
            .overlay(
                RoundedRectangle(cornerRadius: 7)
                    .stroke(hotspot.glowColor.opacity(isActive ? 0.44 : 0.18), lineWidth: 1)
            )
            .offset(y: hotspot.labelOffsetY)
            .opacity(isActive ? 1.0 : 0.88)
        }
        .frame(width: max(170, hotspot.size.width * 2.2), height: max(160, hotspot.size.height * 2.5 + hotspot.labelOffsetY))
    }
}

// MARK: - Preview

#Preview {
    ZStack {
        Color.black
        
        GeometryReader { geometry in
            HotspotButton(
                hotspot: SceneHotspot.cangyunHotspots[0],
                isHovered: true,
                isFocused: false,
                containerSize: geometry.size,
                onNavigate: { _ in },
                onShowDetails: {},
                onShowToday: {},
                onOpenSectHall: {},
                onQuickAugury: {}
            )
        }
    }
    .frame(width: 800, height: 600)
}
