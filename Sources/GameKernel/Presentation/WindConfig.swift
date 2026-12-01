// WindConfig.swift
// 风场配置数据模型
// Requirements: 1.5

import Foundation

/// 风场配置
/// 全局只维护一个 windPhase(t)，所有受风元素共享
public struct WindConfig: Codable, Sendable, Equatable {
    /// 风强度（permille: 0-1000，1000 = 1.0）
    public var strengthPermille: Int32
    /// 风方向（弧度 * 1000）
    public var directionPermille: Int32
    /// 相位速度（弧度/秒 * 1000）
    public var phaseSpeedPermille: Int32
    
    public init(
        strengthPermille: Int32 = 500,
        directionPermille: Int32 = 0,
        phaseSpeedPermille: Int32 = 1000
    ) {
        self.strengthPermille = strengthPermille
        self.directionPermille = directionPermille
        self.phaseSpeedPermille = phaseSpeedPermille
    }
    
    /// 验证配置是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        
        if strengthPermille < 0 || strengthPermille > 1000 {
            errors.append("WindConfig.strengthPermille must be in [0, 1000], got \(strengthPermille)")
        }
        
        return errors
    }
    
    /// 默认配置
    public static let `default` = WindConfig()
    
    /// 无风配置
    public static let calm = WindConfig(strengthPermille: 0, directionPermille: 0, phaseSpeedPermille: 0)
    
    /// 转换为运行时 Float 值
    public var strengthFloat: Float { Float(strengthPermille) / 1000.0 }
    public var directionFloat: Float { Float(directionPermille) / 1000.0 }
    public var phaseSpeedFloat: Float { Float(phaseSpeedPermille) / 1000.0 }
}
