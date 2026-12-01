// HUDLayer.swift
// HUD 层数据模型
// Requirements: 3.4, 5.5

import Foundation

// MARK: - HUD Layer Types

/// HUD 层类型
public enum HUDLayerType: String, Codable, Sendable {
    case statusBar       // 状态栏
    case actionButtons   // 操作按钮
    case battleReport    // 战报列表
    case debug           // 调试面板
}

/// HUD 层配置
public struct HUDLayerConfig: Codable, Sendable, Equatable {
    /// 层类型
    public let type: HUDLayerType
    /// 是否可见
    public var isVisible: Bool
    /// 透明度（permille）
    public var opacityPermille: Int32
    /// Z 顺序（越大越靠前）
    public let zOrder: Int32
    
    public init(
        type: HUDLayerType,
        isVisible: Bool = true,
        opacityPermille: Int32 = 1000,
        zOrder: Int32 = 0
    ) {
        self.type = type
        self.isVisible = isVisible
        self.opacityPermille = opacityPermille
        self.zOrder = zOrder
    }
}

// MARK: - Status Bar HUD

/// 状态栏 HUD 数据
/// Requirements 3.4: 遮掩状态显示
public struct StatusBarHUDData: Sendable, Equatable {
    /// Y 资源
    public let y: Int64
    /// G 资源（功德）
    public let g: Int64
    /// T 资源
    public let t: Int64
    /// Reserve 资源
    public let reserve: Int64
    /// 遮掩状态
    public let concealmentStatus: ConcealmentStatusDisplay?
    /// 护道状态
    public let protectionStatus: BarrierProtectionInfo?
    
    public init(
        y: Int64 = 0,
        g: Int64 = 0,
        t: Int64 = 0,
        reserve: Int64 = 0,
        concealmentStatus: ConcealmentStatusDisplay? = nil,
        protectionStatus: BarrierProtectionInfo? = nil
    ) {
        self.y = y
        self.g = g
        self.t = t
        self.reserve = reserve
        self.concealmentStatus = concealmentStatus
        self.protectionStatus = protectionStatus
    }
}

/// 遮掩状态显示
/// Requirements 3.4: 显示 "遮掩：ON（MM:SS）" 倒计时
public struct ConcealmentStatusDisplay: Sendable, Equatable {
    /// 是否激活
    public let isActive: Bool
    /// 剩余时间（毫秒）
    public let remainingMillis: Int64
    
    public init(isActive: Bool, remainingMillis: Int64) {
        self.isActive = isActive
        self.remainingMillis = remainingMillis
    }
    
    /// 格式化显示文本
    /// Property 9: 格式必须为 "遮掩：ON（MM:SS）"
    public var displayText: String {
        guard isActive else {
            return "遮掩：OFF"
        }
        
        let totalSeconds = remainingMillis / 1000
        let minutes = totalSeconds / 60
        let seconds = totalSeconds % 60
        return String(format: "遮掩：ON（%02d:%02d）", minutes, seconds)
    }
}

// MARK: - Action Buttons HUD

/// 操作按钮 HUD 数据
public struct ActionButtonsHUDData: Sendable, Equatable {
    /// 可用操作列表
    public let availableActions: [ActionButtonData]
    
    public init(availableActions: [ActionButtonData] = []) {
        self.availableActions = availableActions
    }
}

/// 操作按钮数据
public struct ActionButtonData: Sendable, Equatable, Identifiable {
    public let id: String
    public let name: String
    public let iconTexture: String
    public let isEnabled: Bool
    public let cooldownMillis: Int64
    
    public init(
        id: String,
        name: String,
        iconTexture: String,
        isEnabled: Bool = true,
        cooldownMillis: Int64 = 0
    ) {
        self.id = id
        self.name = name
        self.iconTexture = iconTexture
        self.isEnabled = isEnabled
        self.cooldownMillis = cooldownMillis
    }
}

// MARK: - Battle Report HUD

/// 战报 HUD 数据
public struct BattleReportHUDData: Sendable, Equatable {
    /// 最近战报列表
    public let recentReports: [BattleReportSummary]
    /// 最大显示数量
    public let maxDisplayCount: Int32
    
    public init(recentReports: [BattleReportSummary] = [], maxDisplayCount: Int32 = 5) {
        self.recentReports = recentReports
        self.maxDisplayCount = maxDisplayCount
    }
}

/// 战报摘要
public struct BattleReportSummary: Sendable, Equatable, Identifiable {
    public let id: UUID
    public let eventName: String
    public let timestamp: Int64
    public let severityLevel: Int32
    public let isNearDeath: Bool
    
    public init(
        id: UUID,
        eventName: String,
        timestamp: Int64,
        severityLevel: Int32,
        isNearDeath: Bool
    ) {
        self.id = id
        self.eventName = eventName
        self.timestamp = timestamp
        self.severityLevel = severityLevel
        self.isNearDeath = isNearDeath
    }
}

// MARK: - HUD Manager

/// HUD 管理器
public final class HUDManager: @unchecked Sendable {
    
    /// 层配置
    private var layerConfigs: [HUDLayerType: HUDLayerConfig] = [:]
    
    /// 状态栏数据
    private var statusBarData: StatusBarHUDData = StatusBarHUDData()
    
    /// 操作按钮数据
    private var actionButtonsData: ActionButtonsHUDData = ActionButtonsHUDData()
    
    /// 战报数据
    private var battleReportData: BattleReportHUDData = BattleReportHUDData()
    
    /// 数据变化回调
    public var onStatusBarChanged: ((StatusBarHUDData) -> Void)?
    public var onActionButtonsChanged: ((ActionButtonsHUDData) -> Void)?
    public var onBattleReportChanged: ((BattleReportHUDData) -> Void)?
    
    public init() {
        setupDefaultLayers()
    }
    
    private func setupDefaultLayers() {
        layerConfigs[.statusBar] = HUDLayerConfig(type: .statusBar, zOrder: 100)
        layerConfigs[.actionButtons] = HUDLayerConfig(type: .actionButtons, zOrder: 90)
        layerConfigs[.battleReport] = HUDLayerConfig(type: .battleReport, zOrder: 80)
        layerConfigs[.debug] = HUDLayerConfig(type: .debug, isVisible: false, zOrder: 200)
    }
    
    // MARK: - Public Methods
    
    /// 更新状态栏数据
    public func updateStatusBar(_ data: StatusBarHUDData) {
        statusBarData = data
        onStatusBarChanged?(data)
    }
    
    /// 更新操作按钮数据
    public func updateActionButtons(_ data: ActionButtonsHUDData) {
        actionButtonsData = data
        onActionButtonsChanged?(data)
    }
    
    /// 更新战报数据
    public func updateBattleReport(_ data: BattleReportHUDData) {
        battleReportData = data
        onBattleReportChanged?(data)
    }
    
    /// 设置层可见性
    public func setLayerVisible(_ type: HUDLayerType, visible: Bool) {
        layerConfigs[type]?.isVisible = visible
    }
    
    /// 获取层配置
    public func getLayerConfig(_ type: HUDLayerType) -> HUDLayerConfig? {
        layerConfigs[type]
    }
    
    /// 获取所有可见层（按 Z 顺序排序）
    public func getVisibleLayers() -> [HUDLayerConfig] {
        layerConfigs.values
            .filter { $0.isVisible }
            .sorted { $0.zOrder < $1.zOrder }
    }
    
    /// 获取状态栏数据
    public func getStatusBarData() -> StatusBarHUDData {
        statusBarData
    }
    
    /// 获取操作按钮数据
    public func getActionButtonsData() -> ActionButtonsHUDData {
        actionButtonsData
    }
    
    /// 获取战报数据
    public func getBattleReportData() -> BattleReportHUDData {
        battleReportData
    }
}

// MARK: - Render Order

/// 渲染顺序
/// Requirements: 场景 → 角色 → VFX → HUD
public enum RenderLayer: Int32, Comparable, Sendable {
    case scene = 0       // 场景（视差层）
    case character = 10  // 角色
    case vfx = 20        // VFX 特效
    case hud = 30        // HUD
    
    public static func < (lhs: RenderLayer, rhs: RenderLayer) -> Bool {
        lhs.rawValue < rhs.rawValue
    }
}
