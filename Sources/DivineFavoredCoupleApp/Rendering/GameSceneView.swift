// GameSceneView.swift
// Metal 视图 + SwiftUI HUD 叠加 + 交互热点
// Requirements: 6.2, 7.1, 11.1, 11.5, 11.6, 11.7

import SwiftUI
import GameKernel

/// 游戏场景视图
/// Metal 渲染 + SwiftUI HUD 叠加 + 交互热点
/// Requirements 6.2: HUD 显示在 Metal 视图上方
/// Requirements 6.3: HUD 透明度变化应用到 HUD 层
/// Requirements 11.1: 交互热点系统
struct GameSceneView: View {
    @ObservedObject var session: PlaySession
    @EnvironmentObject var gameState: GameStateManager

    /// HUD 透明度 (0-1)
    /// Requirements 6.3: HUD opacity changes
    @State private var hudOpacity: Double = 1.0
    private var chromeVisible = true
    private var onJourney: () -> Void = {}
    private var onMenu: () -> Void = {}

    /// 热点导航回调
    var onNavigate: ((HotspotDestination) -> Void)?

    /// 面板绑定（用于热点右键菜单"今日事务"等）
    @Binding var showingPanel: PanelType?
    private let showsNavigationHotspots: Bool
    private let showsResourceBar: Bool

    init(
        session: PlaySession,
        onNavigate: ((HotspotDestination) -> Void)? = nil,
        showingPanel: Binding<PanelType?> = .constant(nil),
        showsNavigationHotspots: Bool = false,
        showsResourceBar: Bool = true, chromeVisible: Bool = true,
        onJourney: @escaping () -> Void = {}, onMenu: @escaping () -> Void = {}
    ) {
        self.session = session
        self.chromeVisible = chromeVisible
        self.onJourney = onJourney
        self.onMenu = onMenu
        self.onNavigate = onNavigate
        self._showingPanel = showingPanel
        self.showsNavigationHotspots = showsNavigationHotspots
        self.showsResourceBar = showsResourceBar
    }

    var body: some View {
        ZStack {
            // Metal 渲染层（底层）: drawn frame by frame by the play session's host.
            WorldViewRepresentable(session: session)
                .ignoresSafeArea()

            // 交互热点层
            // Requirements 11.1: 场景热点系统
            // Requirements 11.5: 宗门牌楼 → 宗门大殿
            // Requirements 11.6: 小破屋 → 日功德领取/休整
            // Requirements 11.7: 云台 → 天机推演
            if chromeVisible && showsNavigationHotspots {
                HotspotOverlay(
                    hotspots: SceneHotspot.cangyunHotspots,
                    onNavigate: handleHotspotNavigation,
                    showingPanel: $showingPanel
                )
            }

            GlassmorphicHUD(hud: session.hud, renderState: session.renderState, opacity: hudOpacity,
                            showsResourceBar: showsResourceBar, onOpenPanel: { showingPanel = $0 },
                            onJourney: onJourney, onMenu: onMenu)
                .opacity(chromeVisible ? 1 : 0)
                .accessibilityHidden(!chromeVisible)
                .allowsHitTesting(chromeVisible)

            // 性能 HUD
            if chromeVisible && WindowConfig.showPerformanceOverlay {
                VStack {
                    PerformanceOverlay()
                        .padding(.top, 8)
                        .padding(.leading, 8)
                    Spacer()
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                .allowsHitTesting(false)
            }
        }
        .onAppear {
            if WindowConfig.showPerformanceOverlay {
                PerformanceMonitor.shared.startMonitoring()
            }
        }
    }

    /// 处理热点导航
    /// Requirements 11.5, 11.6, 11.7
    private func handleHotspotNavigation(_ destination: HotspotDestination) {
        // 播放导航音效
        #if os(macOS)
        AudioService.shared.playSFX(.uiTap)
        #endif

        // 触发导航 VFX
        let state = session.renderState
        switch destination {
        case .sectHall:
            state.activateVFX(skillId: "hotspot_sect")
        case .trainingGround:
            state.activateVFX(skillId: "hotspot_training")
        case .scriptureLibrary:
            state.activateVFX(skillId: "hotspot_scripture")
        case .guardianAltar:
            state.activateVFX(skillId: "hotspot_guardian")
        case .augury:
            state.activateVFX(skillId: "hotspot_augury")
        case .dailyReward:
            state.activateVFX(skillId: "hotspot_daily")
        case .starChart:
            state.activateVFX(skillId: "hotspot_starchart")
        }

        // 调用外部导航回调
        onNavigate?(destination)
    }

    /// 设置 HUD 透明度
    /// Requirements 6.3: HUD opacity changes
    mutating func setHUDOpacity(_ opacity: Double) {
        hudOpacity = max(0, min(1, opacity))
    }
}
