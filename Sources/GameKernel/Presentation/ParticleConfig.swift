// ParticleConfig.swift
// 粒子配置数据模型
// Requirements: 1.4

import Foundation

/// 粒子类型
public enum ParticleType: String, Codable, Sendable, CaseIterable {
    case dust           // 尘埃
    case lightPoint     // 光点
    case spiritualEnergy // 灵气
    case leaf           // 落叶
}

/// 粒子发射器
public struct ParticleEmitter: Codable, Sendable, Equatable {
    /// 发射器 ID
    public let id: String
    /// 粒子类型
    public let type: ParticleType
    /// 生成速率（粒子/秒 * 1000）
    public let spawnRatePermille: Int32
    /// 生命周期（毫秒）
    public let lifetimeMillis: Int32
    /// 纹理文件
    public let texture: String
    
    public init(
        id: String,
        type: ParticleType,
        spawnRatePermille: Int32,
        lifetimeMillis: Int32,
        texture: String
    ) {
        self.id = id
        self.type = type
        self.spawnRatePermille = spawnRatePermille
        self.lifetimeMillis = lifetimeMillis
        self.texture = texture
    }
    
    /// 转换为运行时 Float 值
    public var spawnRateFloat: Float { Float(spawnRatePermille) / 1000.0 }
    public var lifetimeSeconds: Float { Float(lifetimeMillis) / 1000.0 }
}

/// 粒子配置
public struct ParticleConfig: Codable, Sendable, Equatable {
    /// 最大粒子数（受质量档位限制）
    public var maxCount: Int32
    /// 发射器列表
    public var emitters: [ParticleEmitter]
    
    public init(maxCount: Int32 = 2000, emitters: [ParticleEmitter] = []) {
        self.maxCount = maxCount
        self.emitters = emitters
    }
    
    /// 默认配置
    public static let `default` = ParticleConfig()
    
    /// 验证粒子数是否在质量档位限制内
    public func isWithinLimit(for tier: QualityTier) -> Bool {
        let settings = QualityTier.settings(for: tier)
        return maxCount <= settings.particleLimit
    }
}
