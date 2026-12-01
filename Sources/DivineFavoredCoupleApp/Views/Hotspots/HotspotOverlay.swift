// HotspotOverlay.swift
// 热点叠加层 - 支持 Tab 键焦点循环
// Requirements: 11.1, 11.8

import SwiftUI

/// 热点叠加层
public struct HotspotOverlay: View {
    let hotspots: [SceneHotspot]
    let onNavigate: (HotspotDestination) -> Void
    var showingPanel: Binding<PanelType?>?
    
    @State private var hoveredHotspotId: String?
    @State private var focusedIndex: Int = 0
    @FocusState private var isOverlayFocused: Bool
    
    @State private var alertTitle: String = ""
    @State private var alertMessage: String = ""
    @State private var showingAlert: Bool = false
    @State private var alertDestination: HotspotDestination? = nil
    
    public init(
        hotspots: [SceneHotspot] = SceneHotspot.cangyunHotspots,
        onNavigate: @escaping (HotspotDestination) -> Void,
        showingPanel: Binding<PanelType?>? = nil
    ) {
        self.hotspots = hotspots
        self.onNavigate = onNavigate
        self.showingPanel = showingPanel
    }
    
    public var body: some View {
        GeometryReader { geometry in
            ZStack {
                FacilityLeylineCanvas(hotspots: hotspots, containerSize: geometry.size)
                    .allowsHitTesting(false)

                // 热点按钮
                ForEach(Array(hotspots.enumerated()), id: \.element.id) { index, hotspot in
                    HotspotButton(
                        hotspot: hotspot,
                        isHovered: hoveredHotspotId == hotspot.id,
                        isFocused: isOverlayFocused && focusedIndex == index,
                        containerSize: geometry.size,
                        onNavigate: onNavigate,
                        onShowDetails: {
                            alertTitle = hotspot.name
                            alertMessage = "目的地：\(hotspot.destination.displayName)\n\(hotspot.destination.shortPitch)\n快捷方式：点击/回车/空格 进入；右键可查看更多操作。"
                            alertDestination = hotspot.destination
                            showingAlert = true
                        },
                        onShowToday: {
                            // 打开今日事务面板（显示今日战报 + 日功德状态）
                            showingPanel?.wrappedValue = .dailyTasks
                        },
                        onOpenSectHall: {
                            onNavigate(.sectHall)
                        },
                        onQuickAugury: {
                            // MVP：直接导航到云台/推演入口
                            onNavigate(.starChart)
                        }
                    )
                    .onHover { hovering in
                        hoveredHotspotId = hovering ? hotspot.id : nil
                    }
                }
            }
        }
        .focusable()
        .focused($isOverlayFocused)
        .alert(alertTitle, isPresented: $showingAlert) {
            Button("关闭", role: .cancel) {}
            Button("前往") {
                if let destination = alertDestination {
                    onNavigate(destination)
                }
            }
        } message: {
            Text(alertMessage)
        }
        .onKeyPress { keyPress in
            // 处理键盘导航
            switch keyPress.key {
            case .tab:
                // Tab 或 Shift+Tab 循环焦点
                let shift = keyPress.modifiers.contains(.shift)
                return handleTabKey(shift: shift)
            case .return, .space:
                return activateFocusedHotspot()
            default:
                return .ignored
            }
        }
    }
    
    // MARK: - Keyboard Navigation
    
    private func handleTabKey(shift: Bool) -> KeyPress.Result {
        guard !hotspots.isEmpty else { return .ignored }
        
        if shift {
            // Shift+Tab: 向前循环
            focusedIndex = (focusedIndex - 1 + hotspots.count) % hotspots.count
        } else {
            // Tab: 向后循环
            focusedIndex = (focusedIndex + 1) % hotspots.count
        }
        return .handled
    }
    
    private func activateFocusedHotspot() -> KeyPress.Result {
        guard !hotspots.isEmpty, focusedIndex < hotspots.count else {
            return .ignored
        }
        
        let hotspot = hotspots[focusedIndex]
        onNavigate(hotspot.destination)
        return .handled
    }
}

private struct FacilityLeylineCanvas: View {
    let hotspots: [SceneHotspot]
    let containerSize: CGSize

    var body: some View {
        TimelineView(.animation) { timeline in
            let phase = timeline.date.timeIntervalSinceReferenceDate

            Canvas { context, size in
                guard let center = hotspots.first(where: { $0.destination == .sectHall }) else { return }
                let origin = point(for: center, in: size)

                for hotspot in hotspots where hotspot.id != center.id {
                    let target = point(for: hotspot, in: size)
                    var path = Path()
                    path.move(to: origin)

                    let midpoint = CGPoint(
                        x: (origin.x + target.x) * 0.5,
                        y: min(origin.y, target.y) - 28 - CGFloat(hotspot.depth * 18)
                    )
                    path.addQuadCurve(to: target, control: midpoint)

                    context.stroke(
                        path,
                        with: .color(hotspot.glowColor.opacity(0.18)),
                        style: StrokeStyle(lineWidth: 8, lineCap: .round)
                    )
                    context.stroke(
                        path,
                        with: .color(Color.white.opacity(0.26)),
                        style: StrokeStyle(
                            lineWidth: 1.4,
                            lineCap: .round,
                            dash: [7, 16],
                            dashPhase: phase * (18 + hotspot.depth * 12)
                        )
                    )
                }
            }
            .frame(width: containerSize.width, height: containerSize.height)
        }
    }

    private func point(for hotspot: SceneHotspot, in size: CGSize) -> CGPoint {
        CGPoint(
            x: hotspot.position.x * size.width,
            y: hotspot.position.y * size.height
        )
    }
}

// MARK: - Preview

#Preview("Hotspot Overlay") {
    ZStack {
        // 模拟场景背景
        LinearGradient(
            colors: [.blue.opacity(0.3), .purple.opacity(0.3)],
            startPoint: .topLeading,
            endPoint: .bottomTrailing
        )
        
        HotspotOverlay { destination in
            print("Navigate to: \(destination.displayName)")
        }
    }
    .frame(width: 1100, height: 720)
}
