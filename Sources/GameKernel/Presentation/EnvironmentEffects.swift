// EnvironmentEffects.swift
// 环境效果数据模型
// Requirements: 3.2

import Foundation

/// 环境效果（技能激活时的环境变化）
public struct EnvironmentEffects: Codable, Sendable, Equatable {
    /// 雾密度倍数（permille: 1300 = 1.3x，用于遮掩天机）
    public var fogDensityMultPermille: Int32?
    /// 环境光倍数（permille: 800 = 0.8x，用于遮掩天机）
    public var ambientLightMultPermille: Int32?
    /// 过渡时间（毫秒）
    public var transitionDurationMillis: Int32
    
    public init(
        fogDensityMultPermille: Int32? = nil,
        ambientLightMultPermille: Int32? = nil,
        transitionDurationMillis: Int32 = 500
    ) {
        self.fogDensityMultPermille = fogDensityMultPermille
        self.ambientLightMultPermille = ambientLightMultPermille
        self.transitionDurationMillis = transitionDurationMillis
    }
    
    /// 遮掩天机的环境效果
    public static let concealment = EnvironmentEffects(
        fogDensityMultPermille: 1300,
        ambientLightMultPermille: 800,
        transitionDurationMillis: 500
    )
    
    /// 转换为运行时 Float 值
    public var fogDensityMultFloat: Float? {
        fogDensityMultPermille.map { Float($0) / 1000.0 }
    }
    
    public var ambientLightMultFloat: Float? {
        ambientLightMultPermille.map { Float($0) / 1000.0 }
    }
    
    public var transitionDurationSeconds: Float {
        Float(transitionDurationMillis) / 1000.0
    }
}
