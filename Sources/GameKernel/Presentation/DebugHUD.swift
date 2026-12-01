// DebugHUD.swift
// 调试面板 ViewModel
// Requirements: 3.2 (Debug HUD exposure)

import Foundation

/// 调试面板 ViewModel
@MainActor
public final class DebugHUD: ObservableObject, Sendable {
    
    // MARK: - Fog Parameters (permille)
    
    /// 雾密度倍数（permille: 1000 = 1.0）
    @Published public var fogDensityMultPermille: Int32 = 1000
    
    /// 环境光倍数（permille: 1000 = 1.0）
    @Published public var ambientLightMultPermille: Int32 = 1000
    
    // MARK: - Wind Parameters (permille)
    
    /// 风相位（弧度 * 1000）
    @Published public var windPhasePermille: Int32 = 0
    
    /// 风强度（permille: 0-1000）
    @Published public var windStrengthPermille: Int32 = 500
    
    // MARK: - Camera Parameters (permille)
    
    /// 镜头缩放（permille: 1000 = 正常）
    @Published public var cameraZoomPermille: Int32 = 1000
    
    /// 暗角强度（permille）
    @Published public var vignetteIntensityPermille: Int32 = 0
    
    // MARK: - Quality
    
    /// 当前质量档位
    @Published public var currentTier: QualityTier = .mid
    
    /// 当前粒子数
    @Published public var particleCount: Int32 = 0
    
    /// 纹理内存占用（MB）
    @Published public var textureMemoryMB: Int32 = 0
    
    // MARK: - Toggle
    
    /// 是否显示调试面板
    @Published public var isVisible: Bool = false
    
    // MARK: - Initialization
    
    public init() {}
    
    // MARK: - Methods
    
    /// 重置所有参数到默认值
    public func reset() {
        fogDensityMultPermille = 1000
        ambientLightMultPermille = 1000
        windPhasePermille = 0
        windStrengthPermille = 500
        cameraZoomPermille = 1000
        vignetteIntensityPermille = 0
        particleCount = 0
    }
    
    /// 应用遮掩天机效果
    public func applyConcealmentEffect() {
        fogDensityMultPermille = 1300
        ambientLightMultPermille = 800
    }
    
    /// 移除遮掩天机效果
    public func removeConcealmentEffect() {
        fogDensityMultPermille = 1000
        ambientLightMultPermille = 1000
    }
    
    /// 创建当前状态的快照
    public func createSnapshot() -> PresentationSnapshot {
        PresentationSnapshot(
            fogDensityMultPermille: fogDensityMultPermille,
            ambientLightMultPermille: ambientLightMultPermille,
            windStrengthPermille: windStrengthPermille,
            qualityTier: currentTier,
            cameraZoomPermille: cameraZoomPermille,
            vignetteIntensityPermille: vignetteIntensityPermille,
            particleCount: particleCount,
            textureMemoryMB: textureMemoryMB
        )
    }
    
    /// 从快照恢复状态
    public func restoreFromSnapshot(_ snapshot: PresentationSnapshot) {
        fogDensityMultPermille = snapshot.fogDensityMultPermille
        ambientLightMultPermille = snapshot.ambientLightMultPermille
        windStrengthPermille = snapshot.windStrengthPermille
        currentTier = snapshot.qualityTier
        cameraZoomPermille = snapshot.cameraZoomPermille
        vignetteIntensityPermille = snapshot.vignetteIntensityPermille
        particleCount = snapshot.particleCount
        textureMemoryMB = snapshot.textureMemoryMB
    }
}
