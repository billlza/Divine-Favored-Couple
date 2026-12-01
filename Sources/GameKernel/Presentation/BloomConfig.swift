// BloomConfig.swift
// Bloom 参数（scene pack 可调）
// Requirements: PostProcess tuning / scene pack configurable

import Foundation

/// Bloom 配置
public struct BloomConfig: Codable, Sendable, Equatable {
    /// 是否启用
    public var enabled: Bool
    /// 提取阈值 (0-1)
    public var threshold: Float
    /// knee (0-1)
    public var knee: Float
    /// 强度倍数
    public var intensity: Float

    public init(
        enabled: Bool = true,
        threshold: Float = 0.8,
        knee: Float = 0.2,
        intensity: Float = 0.6
    ) {
        self.enabled = enabled
        self.threshold = threshold
        self.knee = knee
        self.intensity = intensity
    }

    public static let `default` = BloomConfig()
}


