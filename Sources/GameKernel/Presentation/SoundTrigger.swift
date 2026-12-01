// SoundTrigger.swift
// 音效触发数据模型
// Requirements: 9.3

import Foundation

/// 音效触发类型
public enum SoundTriggerType: String, Codable, Sendable {
    case onActivate  // 激活时
    case onComplete  // 完成时
    case onExpire    // 过期时
    case onDamage    // 受击时
}

/// 音效触发配置
public struct SoundTrigger: Codable, Sendable, Equatable {
    /// 音效 ID
    public let soundId: String
    /// 触发类型
    public let trigger: SoundTriggerType
    /// 延迟（毫秒）
    public let delayMillis: Int32
    /// 优先级（数字越小优先级越高）
    public let priority: Int32
    
    public init(
        soundId: String,
        trigger: SoundTriggerType,
        delayMillis: Int32 = 0,
        priority: Int32 = 1
    ) {
        self.soundId = soundId
        self.trigger = trigger
        self.delayMillis = delayMillis
        self.priority = priority
    }
}

/// 四核心技能的音效 ID 映射
public enum SkillSoundId {
    /// 遮掩天机
    public static let concealmentSeal = "seal_low_freq"
    public static let concealmentWind = "wind_converge"
    
    /// 天机推演
    public static let auguryBell = "augury_bell"
    
    /// 护道
    public static let defenseHum = "shield_hum"
    public static let defenseCrack = "shield_crack"
    
    /// 锦鲤池
    public static let gachaWater = "water_splash"
    public static let gachaChime = "reward_chime"
    
    /// 通用
    public static let dailyReward = "daily_reward"
    public static let eventNotify = "event_notify"
    public static let nearDeathWarning = "near_death_ambient"
}
