// EquippedSkill.swift
// 装配的功法技能模型
// Requirements: Platform Scope (UIOL)

import Foundation

/// 装配的功法技能
public struct EquippedSkill: Codable, Sendable, Identifiable, Equatable {
    public let id: String
    public let name: String
    public let icon: String
    public let vfxId: String
    public let cooldown: TimeInterval
    public var lastUsedTime: Date?
    public let cost: SkillCost
    
    // 镜头效果
    public let hasCameraEffect: Bool
    public let cameraZoom: Int32
    public let cameraShakeX: Int32
    public let cameraShakeY: Int32
    public let vignetteIntensity: Int32
    public let glowIntensity: Int32
    
    public init(
        id: String,
        name: String,
        icon: String,
        vfxId: String,
        cooldown: TimeInterval,
        lastUsedTime: Date? = nil,
        cost: SkillCost = SkillCost(),
        hasCameraEffect: Bool = false,
        cameraZoom: Int32 = 1000,
        cameraShakeX: Int32 = 0,
        cameraShakeY: Int32 = 0,
        vignetteIntensity: Int32 = 0,
        glowIntensity: Int32 = 0
    ) {
        self.id = id
        self.name = name
        self.icon = icon
        self.vfxId = vfxId
        self.cooldown = cooldown
        self.lastUsedTime = lastUsedTime
        self.cost = cost
        self.hasCameraEffect = hasCameraEffect
        self.cameraZoom = cameraZoom
        self.cameraShakeX = cameraShakeX
        self.cameraShakeY = cameraShakeY
        self.vignetteIntensity = vignetteIntensity
        self.glowIntensity = glowIntensity
    }
    
    /// 技能是否就绪（冷却完成）
    public var isReady: Bool {
        guard let lastUsed = lastUsedTime else { return true }
        return Date().timeIntervalSince(lastUsed) >= cooldown
    }
    
    /// 剩余冷却时间
    public var remainingCooldown: TimeInterval {
        guard let lastUsed = lastUsedTime else { return 0 }
        return max(0, cooldown - Date().timeIntervalSince(lastUsed))
    }
    
    /// 冷却进度 (0-1)
    public var cooldownProgress: Double {
        guard cooldown > 0 else { return 1 }
        return 1 - (remainingCooldown / cooldown)
    }
    
    /// 标记技能已使用
    public mutating func markUsed() {
        lastUsedTime = Date()
    }
}

/// 技能消耗
public struct SkillCost: Codable, Sendable, Equatable {
    public var gongde: Int64
    public var reserve: Int64
    public var yBuffer: Int64
    
    public init(gongde: Int64 = 0, reserve: Int64 = 0, yBuffer: Int64 = 0) {
        self.gongde = gongde
        self.reserve = reserve
        self.yBuffer = yBuffer
    }
    
    /// 是否有消耗
    public var hasCost: Bool {
        gongde > 0 || reserve > 0 || yBuffer > 0
    }
    
    /// 格式化消耗描述
    public var description: String {
        var parts: [String] = []
        if gongde > 0 { parts.append("功德 \(gongde)") }
        if reserve > 0 { parts.append("护道 \(reserve)") }
        if yBuffer > 0 { parts.append("余庆 \(yBuffer)") }
        return parts.joined(separator: ", ")
    }
}

/// 技能槽位
public enum SkillSlot: Int, CaseIterable, Sendable {
    case slot1 = 0  // U
    case slot2 = 1  // I
    case slot3 = 2  // O
    case slot4 = 3  // L
    
    /// 快捷键
    public var shortcutKey: String {
        switch self {
        case .slot1: return "U"
        case .slot2: return "I"
        case .slot3: return "O"
        case .slot4: return "L"
        }
    }
    
    /// 槽位索引
    public var index: Int { rawValue }
}

// MARK: - 默认技能配置

extension EquippedSkill {
    /// 示例技能：御剑术
    public static let swordControl = EquippedSkill(
        id: "sword_control",
        name: "御剑术",
        icon: "bolt.horizontal",
        vfxId: "skill_sword",
        cooldown: 5,
        cost: SkillCost(gongde: 10),
        hasCameraEffect: true,
        cameraShakeX: 3,
        cameraShakeY: 2
    )
    
    /// 示例技能：金钟罩
    public static let goldenBell = EquippedSkill(
        id: "golden_bell",
        name: "金钟罩",
        icon: "shield.lefthalf.filled",
        vfxId: "skill_shield",
        cooldown: 15,
        cost: SkillCost(reserve: 20),
        hasCameraEffect: true,
        vignetteIntensity: 100
    )
    
    /// 示例技能：灵气爆发
    public static let spiritBurst = EquippedSkill(
        id: "spirit_burst",
        name: "灵气爆发",
        icon: "sparkles",
        vfxId: "skill_burst",
        cooldown: 30,
        cost: SkillCost(yBuffer: 50),
        hasCameraEffect: true,
        cameraZoom: 1100,
        glowIntensity: 300
    )
    
    /// 示例技能：瞬移
    public static let teleport = EquippedSkill(
        id: "teleport",
        name: "瞬移",
        icon: "figure.walk.motion",
        vfxId: "skill_teleport",
        cooldown: 10,
        cost: SkillCost(gongde: 5)
    )
}
