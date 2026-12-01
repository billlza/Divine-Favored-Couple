// QualitySettings.swift
// 质量档位配置
// Requirements: 10.3, 10.4, 10.6

import Foundation

/// 质量档位
public enum QualityTier: String, Codable, Sendable, CaseIterable {
    case low
    case mid
    case high
    
    /// 获取指定档位的完整配置
    public static func settings(for tier: QualityTier) -> QualitySettings {
        switch tier {
        case .low:
            return QualitySettings(
                tier: .low,
                particleLimit: 800,
                fogEnabled: true,
                fogNoiseEnabled: false,
                godRaysEnabled: false,
                lightShaftsEnhanced: false,
                textureMaxDimension: .standard,
                memoryBudget: .conservative
            )
        case .mid:
            return QualitySettings(
                tier: .mid,
                particleLimit: 2000,
                fogEnabled: true,
                fogNoiseEnabled: true,
                godRaysEnabled: true,
                lightShaftsEnhanced: false,
                textureMaxDimension: .standard,
                memoryBudget: .standard
            )
        case .high:
            return QualitySettings(
                tier: .high,
                particleLimit: 5000,
                fogEnabled: true,
                fogNoiseEnabled: true,
                godRaysEnabled: true,
                lightShaftsEnhanced: true,
                textureMaxDimension: .enhanced,
                memoryBudget: .generous
            )
        }
    }
}

/// 纹理尺寸限制
public struct TextureLimits: Codable, Sendable, Equatable {
    /// Hub 场景最大纹理尺寸（像素）
    public let hubMaxDimension: Int32  // 4096
    /// 室内场景最大纹理尺寸（像素）
    public let indoorMaxDimension: Int32  // 2048
    
    public init(hubMaxDimension: Int32, indoorMaxDimension: Int32) {
        self.hubMaxDimension = hubMaxDimension
        self.indoorMaxDimension = indoorMaxDimension
    }
    
    public static let standard = TextureLimits(hubMaxDimension: 4096, indoorMaxDimension: 2048)
    public static let enhanced = TextureLimits(hubMaxDimension: 4096, indoorMaxDimension: 2048)
}

/// 内存预算
public struct MemoryBudget: Codable, Sendable, Equatable {
    /// 目标内存（MB）
    public let targetMB: Int32
    /// 硬上限（MB）
    public let hardCapMB: Int32
    
    public init(targetMB: Int32, hardCapMB: Int32) {
        self.targetMB = targetMB
        self.hardCapMB = hardCapMB
    }
    
    public static let conservative = MemoryBudget(targetMB: 192, hardCapMB: 256)
    public static let standard = MemoryBudget(targetMB: 256, hardCapMB: 384)
    public static let generous = MemoryBudget(targetMB: 320, hardCapMB: 384)
}

/// 完整质量配置
public struct QualitySettings: Codable, Sendable, Equatable {
    public let tier: QualityTier
    public let particleLimit: Int32
    public let fogEnabled: Bool
    public let fogNoiseEnabled: Bool
    public let godRaysEnabled: Bool
    public let lightShaftsEnhanced: Bool
    public let textureMaxDimension: TextureLimits
    public let memoryBudget: MemoryBudget
    
    public init(
        tier: QualityTier,
        particleLimit: Int32,
        fogEnabled: Bool,
        fogNoiseEnabled: Bool,
        godRaysEnabled: Bool,
        lightShaftsEnhanced: Bool,
        textureMaxDimension: TextureLimits,
        memoryBudget: MemoryBudget
    ) {
        self.tier = tier
        self.particleLimit = particleLimit
        self.fogEnabled = fogEnabled
        self.fogNoiseEnabled = fogNoiseEnabled
        self.godRaysEnabled = godRaysEnabled
        self.lightShaftsEnhanced = lightShaftsEnhanced
        self.textureMaxDimension = textureMaxDimension
        self.memoryBudget = memoryBudget
    }
}
