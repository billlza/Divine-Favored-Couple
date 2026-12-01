// SkillVFXConfig.swift
// 技能 VFX 配置数据模型
// Requirements: 3.1, 4.1, 5.1, 6.1

import Foundation

/// VFX 元素类型
public enum VFXElementType: String, Codable, Sendable, CaseIterable {
    case talismanRing   // 符纹阵环
    case smoke          // 烟雾
    case starDisk       // 星盘
    case destinyLine    // 天机线
    case barrier        // 结界
    case ripple         // 波纹
    case crack          // 裂纹
    case waterSurface   // 水面
    case koiFish        // 锦鲤
    case splash         // 水花
    case scrollCard     // 卷轴卡片
}

/// VFX 渲染模式
public enum VFXRenderMode: String, Codable, Sendable {
    case sprite      // 贴图序列帧
    case procedural  // 程序生成（shader）
    case meshWarp    // 网格变形
}

/// VFX 位置
public enum VFXPosition: String, Codable, Sendable {
    case screenEdge       // 屏幕边缘
    case screenCenter     // 屏幕中心
    case characterOverlay // 角色覆盖
    case fullScreen       // 全屏
}

/// 缓动类型
public enum EasingType: String, Codable, Sendable {
    case linear
    case easeIn
    case easeOut
    case easeInOut
}

/// VFX 时序
public struct VFXTiming: Codable, Sendable, Equatable {
    /// 延迟（毫秒）
    public var delayMillis: Int32
    /// 持续时间（毫秒）
    public var durationMillis: Int32
    /// 缓动类型
    public var easing: EasingType
    
    public init(
        delayMillis: Int32 = 0,
        durationMillis: Int32 = 1000,
        easing: EasingType = .easeOut
    ) {
        self.delayMillis = delayMillis
        self.durationMillis = durationMillis
        self.easing = easing
    }
    
    /// 默认配置
    public static let `default` = VFXTiming()
}

/// VFX 元素
public struct VFXElement: Codable, Sendable, Equatable {
    /// 元素类型
    public let type: VFXElementType
    /// 渲染模式
    public let renderMode: VFXRenderMode
    /// 纹理文件（sprite 模式使用）
    public let texture: String?
    /// 程序参数（procedural 模式使用，所有值为 permille）
    public let params: [String: Int32]?
    /// 位置
    public let position: VFXPosition
    /// 时序
    public let timing: VFXTiming
    
    public init(
        type: VFXElementType,
        renderMode: VFXRenderMode,
        texture: String? = nil,
        params: [String: Int32]? = nil,
        position: VFXPosition,
        timing: VFXTiming
    ) {
        self.type = type
        self.renderMode = renderMode
        self.texture = texture
        self.params = params
        self.position = position
        self.timing = timing
    }
}

/// VFX 阶段
public struct VFXPhase: Codable, Sendable, Equatable {
    /// 阶段 ID（如 "cast", "active", "expire"）
    public let phaseId: String
    /// 持续时间（毫秒，-1 = 直到取消）
    public let durationMillis: Int32
    /// 元素列表
    public let elements: [VFXElement]
    
    public init(
        phaseId: String,
        durationMillis: Int32,
        elements: [VFXElement]
    ) {
        self.phaseId = phaseId
        self.durationMillis = durationMillis
        self.elements = elements
    }
}

/// 技能 VFX 配置
public struct SkillVFXConfig: Codable, Sendable, Equatable {
    /// 技能 ID（如 "concealment", "augury", "defense", "gacha"）
    public let skillId: String
    /// 阶段列表
    public let phases: [VFXPhase]
    /// 环境效果
    public let environmentEffects: EnvironmentEffects?
    /// 音效触发
    public let soundEffects: [SoundTrigger]
    
    public init(
        skillId: String,
        phases: [VFXPhase],
        environmentEffects: EnvironmentEffects? = nil,
        soundEffects: [SoundTrigger] = []
    ) {
        self.skillId = skillId
        self.phases = phases
        self.environmentEffects = environmentEffects
        self.soundEffects = soundEffects
    }
}
