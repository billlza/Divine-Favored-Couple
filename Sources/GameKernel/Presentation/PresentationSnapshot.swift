// PresentationSnapshot.swift
// 呈现层快照（写入战报）
// Requirements: 4.1 (battle report enhancement)

import Foundation

/// 呈现层参数快照
/// 用于记录战报时的呈现层状态，便于调试和复现
public struct PresentationSnapshot: Codable, Sendable, Equatable {
    /// 雾密度倍数（permille）
    public let fogDensityMultPermille: Int32
    
    /// 环境光倍数（permille）
    public let ambientLightMultPermille: Int32
    
    /// 风强度（permille）
    public let windStrengthPermille: Int32
    
    /// 质量档位
    public let qualityTier: QualityTier
    
    /// 镜头缩放（permille）
    public let cameraZoomPermille: Int32
    
    /// 暗角强度（permille）
    public let vignetteIntensityPermille: Int32
    
    /// 粒子数
    public let particleCount: Int32
    
    /// 纹理内存占用（MB）
    public let textureMemoryMB: Int32
    
    public init(
        fogDensityMultPermille: Int32,
        ambientLightMultPermille: Int32,
        windStrengthPermille: Int32,
        qualityTier: QualityTier,
        cameraZoomPermille: Int32,
        vignetteIntensityPermille: Int32,
        particleCount: Int32,
        textureMemoryMB: Int32
    ) {
        self.fogDensityMultPermille = fogDensityMultPermille
        self.ambientLightMultPermille = ambientLightMultPermille
        self.windStrengthPermille = windStrengthPermille
        self.qualityTier = qualityTier
        self.cameraZoomPermille = cameraZoomPermille
        self.vignetteIntensityPermille = vignetteIntensityPermille
        self.particleCount = particleCount
        self.textureMemoryMB = textureMemoryMB
    }
    
    /// 默认快照（正常状态）
    public static let `default` = PresentationSnapshot(
        fogDensityMultPermille: 1000,
        ambientLightMultPermille: 1000,
        windStrengthPermille: 500,
        qualityTier: .mid,
        cameraZoomPermille: 1000,
        vignetteIntensityPermille: 0,
        particleCount: 0,
        textureMemoryMB: 0
    )
    
    /// 遮掩天机激活时的快照
    public static func withConcealment(
        base: PresentationSnapshot = .default,
        particleCount: Int32 = 0,
        textureMemoryMB: Int32 = 0
    ) -> PresentationSnapshot {
        PresentationSnapshot(
            fogDensityMultPermille: 1300,
            ambientLightMultPermille: 800,
            windStrengthPermille: base.windStrengthPermille,
            qualityTier: base.qualityTier,
            cameraZoomPermille: base.cameraZoomPermille,
            vignetteIntensityPermille: base.vignetteIntensityPermille,
            particleCount: particleCount,
            textureMemoryMB: textureMemoryMB
        )
    }
}
