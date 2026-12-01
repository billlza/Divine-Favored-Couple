// OcclusionConfig.swift
// GodRays 遮挡贴图提取参数
// Requirements: PostProcess tuning / scene pack configurable

import Foundation

/// Occlusion 遮挡贴图提取配置（half-res）
public struct OcclusionConfig: Codable, Sendable, Equatable {
    /// 是否启用 occlusion-based god rays（否则可走 simple）
    public var enabled: Bool
    /// 亮度阈值 (0-1)
    public var threshold: Float
    /// knee (0-1)：soft threshold 区间
    public var knee: Float
    /// 提取强度倍数
    public var intensity: Float

    public init(
        enabled: Bool = true,
        threshold: Float = 0.55,
        knee: Float = 0.25,
        intensity: Float = 1.4
    ) {
        self.enabled = enabled
        self.threshold = threshold
        self.knee = knee
        self.intensity = intensity
    }

    public static let `default` = OcclusionConfig()
}


