// PanelType.swift
// 面板类型枚举
// Requirements: Platform Scope (CVBZ)

import SwiftUI

/// 面板类型
public enum PanelType: String, CaseIterable, Sendable {
    case character
    case gacha          // 锦鲤池
    case shop           // 商店
    case augury         // 推演
    case battleReport   // 战报
    case settings       // 设置
    case sectHall       // 宗门大殿
    case skillEquip     // 功法装配界面 (V)
    case inventory      // 背包 (C)
    case petMount       // 宠物/坐骑界面 (B)
    case dailyTasks     // 今日事务（热点右键菜单）
    case renderTuning   // 画面调参（雾效/遮挡/泛光）
    
    /// 面板标题
    public var title: String {
        switch self {
        case .character: return "人物志"
        case .gacha: return "锦鲤池"
        case .shop: return "商店"
        case .augury: return "推演"
        case .battleReport: return "战报"
        case .settings: return "设置"
        case .sectHall: return "宗门大殿"
        case .skillEquip: return "功法装配"
        case .inventory: return "背包"
        case .petMount: return "宠物坐骑"
        case .dailyTasks: return "今日事务"
        case .renderTuning: return "画面调参"
        }
    }
    
    /// 面板图标
    public var icon: String {
        switch self {
        case .character: return "person.crop.square"
        case .gacha: return "drop.circle"
        case .shop: return "cart"
        case .augury: return "sparkle.magnifyingglass"
        case .battleReport: return "doc.text"
        case .settings: return "gearshape"
        case .sectHall: return "building.columns"
        case .skillEquip: return "book.closed"
        case .inventory: return "bag"
        case .petMount: return "hare"
        case .dailyTasks: return "calendar.badge.clock"
        case .renderTuning: return "slider.horizontal.3"
        }
    }
    
    /// 快捷键（如有）
    public var shortcutKey: String? {
        switch self {
        case .inventory: return "C"
        case .skillEquip: return "V"
        case .petMount: return "B"
        case .renderTuning: return "T"
        default: return nil
        }
    }
    
    /// 面板颜色
    public var color: Color { self == .battleReport ? Folio.warning : Folio.brass }

    /// 默认面板尺寸。宗门大殿需要作为主玩法空间，而不是压在通用小弹窗里。
    public var preferredSize: CGSize {
        switch self {
        case .sectHall:
            return CGSize(width: 920, height: 640)
        case .gacha, .shop, .augury:
            return CGSize(width: 760, height: 680)
        case .renderTuning:
            return CGSize(width: 680, height: 560)
        default:
            return CGSize(width: 600, height: 500)
        }
    }
}

/// 面板容器（带自定义内容）
public struct PanelContainerWithContent<Content: View>: View {
    let panelType: PanelType
    let onClose: () -> Void
    let content: Content
    
    public init(
        panelType: PanelType,
        onClose: @escaping () -> Void,
        @ViewBuilder content: () -> Content
    ) {
        self.panelType = panelType
        self.onClose = onClose
        self.content = content()
    }
    
    public var body: some View {
        VStack(spacing: 0) {
            // 标题栏
            HStack {
                Image(systemName: panelType.icon)
                    .foregroundColor(panelType.color)
                
                Text(panelType.title)
                    .font(.headline)
                    .foregroundColor(.white)
                
                if let shortcut = panelType.shortcutKey {
                    Text(shortcut)
                        .font(.system(size: 10, design: .monospaced))
                        .foregroundColor(.white.opacity(0.5))
                        .padding(.horizontal, 4)
                        .padding(.vertical, 2)
                        .background(Color.white.opacity(0.1))
                        .cornerRadius(3)
                }
                
                Spacer()
                
                // 关闭按钮
                Button(action: onClose) {
                    Image(systemName: "xmark.circle.fill")
                        .font(.system(size: 20))
                        .foregroundColor(.white.opacity(0.6))
                }
                .buttonStyle(.plain)
                .keyboardShortcut(.escape, modifiers: [])
            }
            .padding()
            .background(Color.black.opacity(0.3))
            
            // 内容
            content
        }
        .background(GlassBackground(cornerRadius: 16))
        .frame(minWidth: 400, minHeight: 300)
    }
}

/// 面板容器（自动选择内容）
public struct PanelContainer: View {
    let type: PanelType
    let onClose: () -> Void
    @Binding var sectHallWing: SectHallWing
    
    public init(
        type: PanelType,
        sectHallWing: Binding<SectHallWing> = .constant(.overview),
        onClose: @escaping () -> Void
    ) {
        self.type = type
        self.onClose = onClose
        self._sectHallWing = sectHallWing
    }
    
    public var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                FolioMasthead(section: type.title)
                Spacer()
                FolioCommand(title: "返回", key: "Esc", action: onClose)
            }
            .padding(.horizontal, 26).padding(.vertical, 17)
            Rectangle().fill(Folio.rule).frame(height: 1)
            panelContent.frame(maxWidth: .infinity, maxHeight: .infinity)
        }
        .background(Folio.ink)
        .overlay { Rectangle().strokeBorder(Folio.rule, lineWidth: 0.8) }
        .padding(.horizontal, 38).padding(.vertical, 22)
        .frame(maxWidth: 1200, maxHeight: 820)
    }

    @ViewBuilder
    private var panelContent: some View {
        switch type {
        case .gacha:
            GachaTabView()
        case .shop:
            ShopTabView()
        case .augury:
            AuguryTabView()
        case .settings:
            SettingsPanel()
        case .inventory:
            InventoryTabView()
        case .character:
            HomeTabView()
        case .sectHall:
            SectHallPanel(selectedWing: $sectHallWing)
        case .skillEquip:
            SkillEquipPanel()
        case .petMount:
            PetMountPanel()
        case .dailyTasks:
            DailyTasksPanel(onClose: onClose)
        case .renderTuning:
            RenderTuningPanel(onClose: onClose)
        case .battleReport:
            ScrollView { EventLogPanel().padding() }
        }
    }
}

// MARK: - Preview
#if DEBUG
struct PanelContainer_Previews: PreviewProvider {
    static var previews: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            PanelContainer(type: .inventory, onClose: {})
        }
    }
}
#endif
