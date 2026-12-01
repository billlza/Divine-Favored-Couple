// FogConfig.swift
// 雾效配置数据模型
// Requirements: 1.3

import Foundation

/// 雾效深度来源
public enum FogDepthSource: String, Codable, Sendable {
    /// 使用 L0-L5 的 depthPermille 映射
    case layerDepth
    /// 使用 depthMaskTexture 灰度图
    case depthMask
}

/// 雾效配置
public struct FogConfig: Codable, Sendable, Equatable {
    /// 雾密度（permille: 1000 = baseline 1.0）
    public var densityPermille: Int32
    /// 深度起始（permille: 0-1000）
    public var depthStartPermille: Int32
    /// 深度结束（permille: 0-1000）
    public var depthEndPermille: Int32
    /// 深度来源
    public var depthSource: FogDepthSource
    /// 深度遮罩纹理（可选，仅当 depthSource == .depthMask 时使用）
    public var depthMaskTexture: String?
    /// 噪声纹理（可选）
    public var noiseTexture: String?
    /// 噪声缩放（permille: 100 = 0.1）
    public var noiseScalePermille: Int32
    /// 噪声速度（permille: 50 = 0.05，与 windPhase 联动）
    public var noiseSpeedPermille: Int32
    /// 雾强度倍率（permille: 1000 = 1.0；可选，缺省为 1.0，保持向后兼容）
    public var multiplierPermille: Int32?
    
    public init(
        densityPermille: Int32 = 1000,
        depthStartPermille: Int32 = 0,
        depthEndPermille: Int32 = 1000,
        depthSource: FogDepthSource = .layerDepth,
        depthMaskTexture: String? = nil,
        noiseTexture: String? = nil,
        noiseScalePermille: Int32 = 100,
        noiseSpeedPermille: Int32 = 50,
        multiplierPermille: Int32? = nil
    ) {
        self.densityPermille = densityPermille
        self.depthStartPermille = depthStartPermille
        self.depthEndPermille = depthEndPermille
        self.depthSource = depthSource
        self.depthMaskTexture = depthMaskTexture
        self.noiseTexture = noiseTexture
        self.noiseScalePermille = noiseScalePermille
        self.noiseSpeedPermille = noiseSpeedPermille
        self.multiplierPermille = multiplierPermille
    }
    
    /// 验证配置是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        
        if densityPermille < 0 {
            errors.append("FogConfig.densityPermille must be >= 0, got \(densityPermille)")
        }
        
        if depthStartPermille < 0 || depthStartPermille > 1000 {
            errors.append("FogConfig.depthStartPermille must be in [0, 1000], got \(depthStartPermille)")
        }
        
        if depthEndPermille < 0 || depthEndPermille > 1000 {
            errors.append("FogConfig.depthEndPermille must be in [0, 1000], got \(depthEndPermille)")
        }
        
        if depthStartPermille > depthEndPermille {
            errors.append("FogConfig.depthStartPermille (\(depthStartPermille)) must be <= depthEndPermille (\(depthEndPermille))")
        }
        
        if depthSource == .depthMask && depthMaskTexture == nil {
            errors.append("FogConfig.depthMaskTexture is required when depthSource is .depthMask")
        }

        if let m = multiplierPermille, m < 0 {
            errors.append("FogConfig.multiplierPermille must be >= 0, got \(m)")
        }
        
        return errors
    }
    
    /// 默认配置
    public static let `default` = FogConfig()
    
    /// 转换为运行时 Float 值
    public var densityFloat: Float { Float(densityPermille) / 1000.0 }
    public var depthStartFloat: Float { Float(depthStartPermille) / 1000.0 }
    public var depthEndFloat: Float { Float(depthEndPermille) / 1000.0 }
    public var noiseScaleFloat: Float { Float(noiseScalePermille) / 1000.0 }
    public var noiseSpeedFloat: Float { Float(noiseSpeedPermille) / 1000.0 }
    public var multiplierFloat: Float { Float(multiplierPermille ?? 1000) / 1000.0 }
}
