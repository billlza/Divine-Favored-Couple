// CameraController.swift
// 镜头效果控制器
// Requirements: 7.1, 7.2, 7.3, 7.4, 7.5

import Foundation

/// 镜头效果控制器
/// 实现 zoom, shake, vignette, glow 效果
/// 实现 weighted blending 和 amplitude cap
public final class CameraController: @unchecked Sendable {
    
    /// 当前状态
    private var state: CameraState = .default
    
    /// 活跃效果队列
    private var activeEffects: [ActiveCameraEffect] = []
    
    /// 抖动相位（用于呼吸式暗角）
    private var shakePhase: Float = 0
    
    /// 状态变化回调
    public var onStateChanged: ((CameraState) -> Void)?
    
    public init() {}
    
    // MARK: - Public Methods
    
    /// 触发镜头效果
    /// - Parameter config: 效果配置
    public func trigger(_ config: CameraEffectConfig) {
        for effect in config.effects {
            let activeEffect = ActiveCameraEffect(
                effect: effect,
                startTime: Date(),
                trigger: config.trigger
            )
            activeEffects.append(activeEffect)
        }
        
        updateState()
    }
    
    /// 根据事件触发镜头效果
    /// Requirements 7.1, 7.2, 7.3
    /// - Parameters:
    ///   - severity: 事件严重程度 (1-3)
    ///   - isNearDeath: 是否濒死
    ///   - isReward: 是否奖励
    public func triggerForEvent(severity: Int32, isNearDeath: Bool, isReward: Bool) {
        if isNearDeath {
            // S3/濒死：shake + 呼吸式暗角
            trigger(.nearDeathEffect)
        } else if isReward {
            // 奖励：pull-back + 光晕扩散
            trigger(.rewardEffect)
        } else if severity >= 3 {
            // S3 事件：shake + 暗角
            trigger(.s3EventEffect)
        } else {
            // 普通事件：push-in 1-2% + 暗角
            trigger(.normalEventEffect)
        }
    }
    
    /// 更新状态
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        let now = Date()
        
        // 移除已完成的效果
        activeEffects.removeAll { effect in
            let elapsed = now.timeIntervalSince(effect.startTime) * 1000
            return elapsed >= Double(effect.effect.durationMillis)
        }
        
        // 更新抖动相位
        shakePhase += dt * 2 * .pi * 2  // 2Hz 呼吸频率
        if shakePhase > 2 * .pi {
            shakePhase -= 2 * .pi
        }
        
        updateState()
    }
    
    /// 获取当前状态
    public func getState() -> CameraState {
        state
    }
    
    /// 重置所有效果
    public func reset() {
        activeEffects.removeAll()
        state = .default
        onStateChanged?(state)
    }
    
    // MARK: - Private Methods
    
    private func updateState() {
        var newState = CameraState.default
        let now = Date()
        
        // 使用加权混合计算最终状态
        var totalZoomDelta: Int32 = 0
        var totalShakeX: Int32 = 0
        var totalShakeY: Int32 = 0
        var totalVignette: Int32 = 0
        var totalGlow: Int32 = 0
        
        for activeEffect in activeEffects {
            let elapsed = Float(now.timeIntervalSince(activeEffect.startTime) * 1000)
            let duration = Float(activeEffect.effect.durationMillis)
            let progress = min(1.0, elapsed / duration)
            let easedProgress = applyEasing(progress, type: activeEffect.effect.easing)
            
            // 计算当前强度（先增后减的曲线）
            let intensity = activeEffect.effect.intensityPermille
            let currentIntensity: Int32
            if easedProgress < 0.5 {
                currentIntensity = Int32(Float(intensity) * easedProgress * 2)
            } else {
                currentIntensity = Int32(Float(intensity) * (1 - easedProgress) * 2)
            }
            
            switch activeEffect.effect.type {
            case .zoomIn:
                totalZoomDelta += currentIntensity
            case .zoomOut:
                totalZoomDelta -= currentIntensity
            case .shake:
                // 使用正弦波生成抖动
                let shakeX = Int32(Float(currentIntensity) * sin(shakePhase))
                let shakeY = Int32(Float(currentIntensity) * cos(shakePhase * 1.3))
                totalShakeX += shakeX
                totalShakeY += shakeY
            case .vignette:
                // 呼吸式暗角
                if activeEffect.trigger == .nearDeath || activeEffect.trigger == .s3Event {
                    let breathingFactor = (1 + sin(shakePhase)) / 2  // 0-1
                    totalVignette += Int32(Float(currentIntensity) * breathingFactor)
                } else {
                    totalVignette += currentIntensity
                }
            case .glowExpand:
                totalGlow += currentIntensity
            }
        }
        
        // 应用上限
        totalZoomDelta = clamp(totalZoomDelta, -CameraState.maxZoomDeltaPermille, CameraState.maxZoomDeltaPermille)
        totalShakeX = clamp(totalShakeX, -CameraState.maxShakeAmplitudePermille, CameraState.maxShakeAmplitudePermille)
        totalShakeY = clamp(totalShakeY, -CameraState.maxShakeAmplitudePermille, CameraState.maxShakeAmplitudePermille)
        
        newState.zoomPermille = 1000 + totalZoomDelta
        newState.shakeOffset = Vec2(x: totalShakeX, y: totalShakeY)
        newState.vignetteIntensityPermille = min(1000, totalVignette)
        newState.glowIntensityPermille = min(1000, totalGlow)
        
        if newState != state {
            state = newState
            onStateChanged?(state)
        }
    }
    
    private func applyEasing(_ t: Float, type: EasingType) -> Float {
        switch type {
        case .linear:
            return t
        case .easeIn:
            return t * t
        case .easeOut:
            return 1 - (1 - t) * (1 - t)
        case .easeInOut:
            return t < 0.5 ? 2 * t * t : 1 - pow(-2 * t + 2, 2) / 2
        }
    }
    
    private func clamp(_ value: Int32, _ minVal: Int32, _ maxVal: Int32) -> Int32 {
        max(minVal, min(maxVal, value))
    }
}

// MARK: - Active Camera Effect

/// 活跃的镜头效果
private struct ActiveCameraEffect {
    let effect: CameraEffect
    let startTime: Date
    let trigger: CameraTrigger
}

// MARK: - Preset Configurations

extension CameraEffectConfig {
    /// 普通事件效果：push-in 1-2% + 暗角
    /// Requirements 7.1
    public static let normalEventEffect = CameraEffectConfig(
        effectId: "normal_event",
        trigger: .eventTrigger,
        effects: [
            CameraEffect(type: .zoomIn, intensityPermille: 15, durationMillis: 400, easing: .easeOut),
            CameraEffect(type: .vignette, intensityPermille: 200, durationMillis: 400, easing: .easeOut)
        ],
        maxDurationMillis: 400
    )
    
    /// S3 事件效果：shake + 暗角
    /// Requirements 7.2
    public static let s3EventEffect = CameraEffectConfig(
        effectId: "s3_event",
        trigger: .s3Event,
        effects: [
            CameraEffect(type: .shake, intensityPermille: 5000, durationMillis: 500, easing: .easeOut),
            CameraEffect(type: .vignette, intensityPermille: 400, durationMillis: 500, easing: .easeInOut)
        ],
        maxDurationMillis: 500
    )
    
    /// 濒死效果：shake + 呼吸式暗角
    /// Requirements 7.2
    public static let nearDeathEffect = CameraEffectConfig(
        effectId: "near_death",
        trigger: .nearDeath,
        effects: [
            CameraEffect(type: .shake, intensityPermille: 3000, durationMillis: 500, easing: .easeInOut),
            CameraEffect(type: .vignette, intensityPermille: 600, durationMillis: 500, easing: .easeInOut)
        ],
        maxDurationMillis: 500
    )
    
    /// 奖励效果：pull-back + 光晕扩散
    /// Requirements 7.3
    public static let rewardEffect = CameraEffectConfig(
        effectId: "reward",
        trigger: .reward,
        effects: [
            CameraEffect(type: .zoomOut, intensityPermille: 15, durationMillis: 400, easing: .easeOut),
            CameraEffect(type: .glowExpand, intensityPermille: 500, durationMillis: 400, easing: .easeOut)
        ],
        maxDurationMillis: 400
    )
}


// MARK: - BattleReport Integration

extension CameraController {
    /// 根据战报触发镜头效果
    /// Requirements 7.2: 根据 BattleReport 的 severity 和 isNearDeath 触发
    /// - Parameter report: 战报
    public func triggerForBattleReport(_ report: BattleReport) {
        let severity: Int32
        switch report.finalSeverity {
        case .s0:
            severity = 0
        case .s1:
            severity = 1
        case .s2:
            severity = 2
        case .s3:
            severity = 3
        }
        
        // 检查是否有奖励（正向 deltas）
        let isReward = report.deltas.y > 0 || report.deltas.g > 0
        
        triggerForEvent(
            severity: severity,
            isNearDeath: report.isNearDeath,
            isReward: isReward
        )
    }
}
