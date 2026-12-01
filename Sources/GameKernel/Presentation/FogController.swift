// FogController.swift
// 雾效控制器
// Requirements: 1.3, 10.1

import Foundation

/// 雾效控制器
/// 实现屏幕空间雾效，噪声滚动速度与 WindController.windPhase 联动
public final class FogController: @unchecked Sendable {
    
    /// 雾效配置
    private var config: FogConfig
    
    /// 质量档位
    private var qualityTier: QualityTier
    
    /// 当前雾密度倍数（permille: 1000 = 1.0x）
    private var densityMultPermille: Int32 = 1000
    
    /// 目标雾密度倍数（用于过渡动画）
    private var targetDensityMultPermille: Int32 = 1000
    
    /// 过渡剩余时间（毫秒）
    private var transitionRemainingMillis: Int32 = 0
    
    /// 过渡总时间（毫秒）
    private var transitionTotalMillis: Int32 = 0
    
    /// 起始雾密度倍数（用于过渡动画）
    private var startDensityMultPermille: Int32 = 1000
    
    /// 场景层深度信息（用于 layerDepth 模式）
    private var layerDepths: [Int32] = []
    
    public init(config: FogConfig = .default, qualityTier: QualityTier = .mid) {
        self.config = config
        self.qualityTier = qualityTier
    }
    
    // MARK: - Public Methods
    
    /// 更新雾效状态
    /// - Parameters:
    ///   - dt: 时间增量（秒）
    ///   - windPhase: 当前风相位（弧度）
    public func update(dt: Float, windPhase: Float) {
        // 更新密度过渡
        if transitionRemainingMillis > 0 {
            let dtMillis = Int32(dt * 1000)
            transitionRemainingMillis = max(0, transitionRemainingMillis - dtMillis)
            
            if transitionRemainingMillis == 0 {
                densityMultPermille = targetDensityMultPermille
            } else {
                // 线性插值
                let progress = 1.0 - Float(transitionRemainingMillis) / Float(transitionTotalMillis)
                let delta = Float(targetDensityMultPermille - startDensityMultPermille)
                densityMultPermille = startDensityMultPermille + Int32(delta * progress)
            }
        }
    }
    
    /// 获取当前雾效参数（用于 shader）
    /// - Parameter windPhase: 当前风相位（弧度）
    /// - Returns: 雾效 shader 参数
    public func getShaderParams(windPhase: Float) -> FogShaderParams {
        let settings = QualityTier.settings(for: qualityTier)
        
        // 计算有效密度
        let baseDensity = Float(config.densityPermille) / 1000.0
        let densityMult = Float(densityMultPermille) / 1000.0
        let effectiveDensity = baseDensity * densityMult
        
        // 噪声偏移与 windPhase 联动
        let noiseSpeed = Float(config.noiseSpeedPermille) / 1000.0
        let noiseOffset = windPhase * noiseSpeed
        
        return FogShaderParams(
            densityPermille: Int32(effectiveDensity * 1000),
            depthStartPermille: config.depthStartPermille,
            depthEndPermille: config.depthEndPermille,
            noiseEnabled: settings.fogNoiseEnabled,
            noiseScalePermille: config.noiseScalePermille,
            noiseOffsetPermille: Int32(noiseOffset * 1000),
            depthSource: config.depthSource
        )
    }
    
    /// 设置雾密度倍数（立即生效）
    public func setDensityMult(_ permille: Int32) {
        densityMultPermille = permille
        targetDensityMultPermille = permille
        transitionRemainingMillis = 0
    }
    
    /// 设置雾密度倍数（带过渡动画）
    public func setDensityMult(_ permille: Int32, transitionMillis: Int32) {
        if transitionMillis <= 0 {
            setDensityMult(permille)
            return
        }
        
        startDensityMultPermille = densityMultPermille
        targetDensityMultPermille = permille
        transitionTotalMillis = transitionMillis
        transitionRemainingMillis = transitionMillis
    }
    
    /// 获取当前雾密度倍数
    public func getDensityMult() -> Int32 {
        densityMultPermille
    }
    
    /// 设置场景层深度信息（用于 layerDepth 模式）
    public func setLayerDepths(_ depths: [Int32]) {
        layerDepths = depths.sorted()
    }
    
    /// 根据深度值计算雾效强度
    /// - Parameter depthPermille: 深度值（0=远, 1000=近）
    /// - Returns: 雾效强度（permille: 0-1000）
    public func getFogIntensity(at depthPermille: Int32) -> Int32 {
        let depthStart = config.depthStartPermille
        let depthEnd = config.depthEndPermille
        
        // 深度范围外
        if depthPermille <= depthStart {
            return 0
        }
        if depthPermille >= depthEnd {
            return densityMultPermille
        }
        
        // 线性插值
        let range = depthEnd - depthStart
        if range == 0 {
            return densityMultPermille
        }
        
        let progress = Float(depthPermille - depthStart) / Float(range)
        let baseDensity = Float(config.densityPermille) / 1000.0
        let densityMult = Float(densityMultPermille) / 1000.0
        let intensity = progress * baseDensity * densityMult
        
        return Int32(intensity * 1000)
    }
    
    /// 设置配置
    public func setConfig(_ config: FogConfig) {
        self.config = config
    }
    
    /// 获取当前配置
    public func getConfig() -> FogConfig {
        config
    }
    
    /// 设置质量档位
    public func setQualityTier(_ tier: QualityTier) {
        qualityTier = tier
    }
    
    /// 获取质量档位
    public func getQualityTier() -> QualityTier {
        qualityTier
    }
    
    /// 重置到默认状态
    public func reset() {
        densityMultPermille = 1000
        targetDensityMultPermille = 1000
        transitionRemainingMillis = 0
    }
    
    /// 是否正在过渡中
    public var isTransitioning: Bool {
        transitionRemainingMillis > 0
    }
}

// MARK: - FogShaderParams

/// 雾效 shader 参数
public struct FogShaderParams: Sendable, Equatable {
    /// 有效密度（permille）
    public let densityPermille: Int32
    /// 深度起始（permille）
    public let depthStartPermille: Int32
    /// 深度结束（permille）
    public let depthEndPermille: Int32
    /// 是否启用噪声
    public let noiseEnabled: Bool
    /// 噪声缩放（permille）
    public let noiseScalePermille: Int32
    /// 噪声偏移（permille，与 windPhase 联动）
    public let noiseOffsetPermille: Int32
    /// 深度来源
    public let depthSource: FogDepthSource
    
    public init(
        densityPermille: Int32 = 1000,
        depthStartPermille: Int32 = 0,
        depthEndPermille: Int32 = 1000,
        noiseEnabled: Bool = true,
        noiseScalePermille: Int32 = 100,
        noiseOffsetPermille: Int32 = 0,
        depthSource: FogDepthSource = .layerDepth
    ) {
        self.densityPermille = densityPermille
        self.depthStartPermille = depthStartPermille
        self.depthEndPermille = depthEndPermille
        self.noiseEnabled = noiseEnabled
        self.noiseScalePermille = noiseScalePermille
        self.noiseOffsetPermille = noiseOffsetPermille
        self.depthSource = depthSource
    }
    
    /// 转换为 Float 值（用于 shader uniform）
    public var densityFloat: Float { Float(densityPermille) / 1000.0 }
    public var depthStartFloat: Float { Float(depthStartPermille) / 1000.0 }
    public var depthEndFloat: Float { Float(depthEndPermille) / 1000.0 }
    public var noiseScaleFloat: Float { Float(noiseScalePermille) / 1000.0 }
    public var noiseOffsetFloat: Float { Float(noiseOffsetPermille) / 1000.0 }
}
