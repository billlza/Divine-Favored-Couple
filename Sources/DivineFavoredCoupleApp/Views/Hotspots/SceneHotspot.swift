// SceneHotspot.swift
// 场景热点模型
// Requirements: 11.1

import SwiftUI

/// 热点目的地
public enum HotspotDestination: String, CaseIterable, Sendable {
    case sectHall        // 宗门牌楼 → 宗门大殿
    case trainingGround  // 演武场 → 功法/战斗演练
    case scriptureLibrary // 藏经阁 → 功法装配
    case guardianAltar   // 护法坛 → 护法任命/护道事务
    case augury          // 宗门牌楼 → 推演/事件
    case dailyReward     // 小破屋 → 日功德领取/休整
    case starChart       // 云台/观星台 → 天机推演
    
    /// 显示名称
    public var displayName: String {
        switch self {
        case .sectHall: return "宗门大殿"
        case .trainingGround: return "功法演练"
        case .scriptureLibrary: return "藏经阁"
        case .guardianAltar: return "护法坛"
        case .augury: return "推演/事件"
        case .dailyReward: return "日功德领取"
        case .starChart: return "天机推演"
        }
    }
    
    /// 热点名称
    public var hotspotName: String {
        switch self {
        case .sectHall: return "宗门牌楼"
        case .trainingGround: return "演武场"
        case .scriptureLibrary: return "藏经阁"
        case .guardianAltar: return "护法坛"
        case .augury: return "宗门牌楼"
        case .dailyReward: return "小破屋"
        case .starChart: return "云台"
        }
    }
    
    /// 热点光晕颜色
    public var glowColor: Color {
        switch self {
        case .sectHall: return .teal
        case .trainingGround: return .orange
        case .scriptureLibrary: return .mint
        case .guardianAltar: return .green
        case .augury: return .purple
        case .dailyReward: return .yellow
        case .starChart: return .cyan
        }
    }

    public var iconName: String {
        switch self {
        case .sectHall: return "building.columns"
        case .trainingGround: return "figure.martial.arts"
        case .scriptureLibrary: return "books.vertical"
        case .guardianAltar: return "shield.lefthalf.filled"
        case .augury: return "sparkle.magnifyingglass"
        case .dailyReward: return "house.fill"
        case .starChart: return "sparkles"
        }
    }

    public var shortPitch: String {
        switch self {
        case .sectHall: return "声望、任务线、宗门总览"
        case .trainingGround: return "功法手感与战斗节奏"
        case .scriptureLibrary: return "研习、装配、调整功法"
        case .guardianAltar: return "护法任命与护道资源"
        case .augury: return "事件权重与天道变化"
        case .dailyReward: return "日课休整与功德领取"
        case .starChart: return "观星推演与反噬抉择"
        }
    }
}

/// 热点配置数据（Sendable）
public struct HotspotData: Sendable {
    public let id: String
    public let name: String
    public let positionX: Double  // 归一化坐标 (0-1)
    public let positionY: Double
    public let width: Double
    public let height: Double
    public let depth: Double
    public let labelOffsetY: Double
    public let destination: HotspotDestination
    
    public init(
        id: String,
        name: String,
        positionX: Double,
        positionY: Double,
        width: Double,
        height: Double,
        depth: Double = 0.5,
        labelOffsetY: Double = 46,
        destination: HotspotDestination
    ) {
        self.id = id
        self.name = name
        self.positionX = positionX
        self.positionY = positionY
        self.width = width
        self.height = height
        self.depth = depth
        self.labelOffsetY = labelOffsetY
        self.destination = destination
    }
}

/// 场景热点（用于 SwiftUI 视图）
public struct SceneHotspot: Identifiable {
    public let id: String
    public let name: String
    public let position: CGPoint  // 归一化坐标 (0-1)
    public let size: CGSize
    public let depth: Double
    public let labelOffsetY: Double
    public let destination: HotspotDestination
    
    public var glowColor: Color { destination.glowColor }
    
    public init(
        id: String,
        name: String,
        position: CGPoint,
        size: CGSize,
        depth: Double = 0.5,
        labelOffsetY: Double = 46,
        destination: HotspotDestination
    ) {
        self.id = id
        self.name = name
        self.position = position
        self.size = size
        self.depth = min(1, max(0, depth))
        self.labelOffsetY = labelOffsetY
        self.destination = destination
    }
    
    public init(from data: HotspotData) {
        self.id = data.id
        self.name = data.name
        self.position = CGPoint(x: data.positionX, y: data.positionY)
        self.size = CGSize(width: data.width, height: data.height)
        self.depth = min(1, max(0, data.depth))
        self.labelOffsetY = data.labelOffsetY
        self.destination = data.destination
    }
}

// MARK: - 默认热点配置

extension HotspotData {
    /// 苍云界默认热点配置数据
    public static let cangyunHotspots: [HotspotData] = [
        // 宗门大殿 - 中央主建筑
        facilityHotspot(
            .mainHall,
            id: "main_hall",
            name: "宗门大殿",
            width: 88,
            height: 88,
            labelOffsetY: 56,
            destination: .sectHall
        ),
        // 演武场 - 右侧平台
        facilityHotspot(
            .trainingGround,
            id: "training_ground",
            name: "演武场",
            width: 76,
            height: 76,
            labelOffsetY: 52,
            destination: .trainingGround
        ),
        // 藏经阁 - 右上山路
        facilityHotspot(
            .scriptureLibrary,
            id: "scripture_library",
            name: "藏经阁",
            width: 70,
            height: 70,
            labelOffsetY: 50,
            destination: .scriptureLibrary
        ),
        // 护法坛 - 宗主峰/镇守位
        facilityHotspot(
            .masterPeak,
            id: "guardian_altar",
            name: "护法坛",
            width: 72,
            height: 72,
            labelOffsetY: 50,
            destination: .guardianAltar
        ),
        // 云台/观星台 - 湖前灵脉汇聚处
        facilityHotspot(
            .starPlatform,
            id: "star_platform",
            name: "云台",
            width: 72,
            height: 72,
            labelOffsetY: 52,
            destination: .starChart
        ),
        // 小破屋 - 玩家住所
        facilityHotspot(
            .playerHut,
            id: "small_hut",
            name: "小破屋",
            width: 60,
            height: 60,
            labelOffsetY: 46,
            destination: .dailyReward
        )
    ]

    private static func facilityHotspot(
        _ facility: CangyunFacility,
        id: String,
        name: String,
        width: Double,
        height: Double,
        labelOffsetY: Double,
        destination: HotspotDestination
    ) -> HotspotData {
        let item = CangyunFacilityLayout.item(facility)
        let position = item.hotspotPosition
        return HotspotData(
            id: id,
            name: name,
            positionX: Double(position.x),
            positionY: Double(position.y),
            width: width,
            height: height,
            depth: Double(item.depth),
            labelOffsetY: labelOffsetY,
            destination: destination
        )
    }
}

extension SceneHotspot {
    /// 苍云界默认热点配置
    public static var cangyunHotspots: [SceneHotspot] {
        HotspotData.cangyunHotspots.map { SceneHotspot(from: $0) }
    }
}
