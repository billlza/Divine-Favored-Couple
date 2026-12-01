// GodRayConfig.swift
// God Ray 光束配置数据模型
// Requirements: 1.6

import Foundation

/// God Ray 光束配置
/// 仅在 Mid/High 质量档位启用
public struct GodRayConfig: Codable, Sendable, Equatable {
    /// 是否启用
    public var enabled: Bool
    /// 光源位置（屏幕坐标 permille）
    public var sourcePosition: Vec2
    /// 强度（permille: 1000 = 1.0）
    public var intensityPermille: Int32
    /// 衰减（permille: 1000 = 1.0）
    public var decayPermille: Int32
    /// 采样数
    public var samples: Int32
    
    public init(
        enabled: Bool = true,
        sourcePosition: Vec2 = Vec2(x: 500, y: 200),
        intensityPermille: Int32 = 800,
        decayPermille: Int32 = 950,
        samples: Int32 = 64
    ) {
        self.enabled = enabled
        self.sourcePosition = sourcePosition
        self.intensityPermille = intensityPermille
        self.decayPermille = decayPermille
        self.samples = samples
    }
    
    /// 默认配置
    public static let `default` = GodRayConfig()
    
    /// 转换为运行时 Float 值
    public var intensityFloat: Float { Float(intensityPermille) / 1000.0 }
    public var decayFloat: Float { Float(decayPermille) / 1000.0 }
    
    /// 检查是否应该在指定质量档位启用
    public func shouldEnable(for tier: QualityTier) -> Bool {
        guard enabled else { return false }
        let settings = QualityTier.settings(for: tier)
        return settings.godRaysEnabled
    }
}
