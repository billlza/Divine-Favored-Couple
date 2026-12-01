// CameraEffectConfig.swift
// 镜头效果配置数据模型
// Requirements: 7.1, 7.4, 7.5

import Foundation

/// 镜头触发类型
public enum CameraTrigger: String, Codable, Sendable {
    case eventTrigger  // 普通事件
    case s3Event       // S3 严重事件
    case nearDeath     // 濒死
    case reward        // 奖励
}

/// 镜头效果类型
public enum CameraEffectType: String, Codable, Sendable {
    case zoomIn      // 推进
    case zoomOut     // 拉远
    case shake       // 抖动
    case vignette    // 暗角
    case glowExpand  // 光晕扩散
}

/// 镜头效果
public struct CameraEffect: Codable, Sendable, Equatable {
    /// 效果类型
    public let type: CameraEffectType
    /// 强度（permille）
    public let intensityPermille: Int32
    /// 持续时间（毫秒）
    public let durationMillis: Int32
    /// 缓动类型
    public let easing: EasingType
    
    public init(
        type: CameraEffectType,
        intensityPermille: Int32,
        durationMillis: Int32,
        easing: EasingType = .easeOut
    ) {
        self.type = type
        self.intensityPermille = intensityPermille
        self.durationMillis = durationMillis
        self.easing = easing
    }
}

/// 镜头效果配置
public struct CameraEffectConfig: Codable, Sendable, Equatable {
    /// 效果 ID
    public let effectId: String
    /// 触发类型
    public let trigger: CameraTrigger
    /// 效果列表
    public let effects: [CameraEffect]
    /// 最大持续时间（毫秒，500ms 上限）
    public let maxDurationMillis: Int32
    
    public init(
        effectId: String,
        trigger: CameraTrigger,
        effects: [CameraEffect],
        maxDurationMillis: Int32 = 500
    ) {
        self.effectId = effectId
        self.trigger = trigger
        self.effects = effects
        self.maxDurationMillis = min(maxDurationMillis, 500)  // 强制 500ms 上限
    }
    
    /// 验证配置是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        
        if maxDurationMillis > 500 {
            errors.append("CameraEffectConfig.maxDurationMillis must be <= 500, got \(maxDurationMillis)")
        }
        
        for effect in effects {
            if effect.durationMillis > 500 {
                errors.append("CameraEffect duration must be <= 500ms, got \(effect.durationMillis)")
            }
        }
        
        return errors
    }
}

/// 镜头状态
public struct CameraState: Sendable, Equatable {
    /// 缩放（permille: 1000 = 正常）
    public var zoomPermille: Int32
    /// 抖动偏移（像素 * 1000）
    public var shakeOffset: Vec2
    /// 暗角强度（permille）
    public var vignetteIntensityPermille: Int32
    /// 光晕强度（permille）
    public var glowIntensityPermille: Int32
    
    /// 最大缩放变化（permille: 20 = 2%）
    public static let maxZoomDeltaPermille: Int32 = 20
    /// 最大抖动振幅（permille: 10000 = 10 像素）
    public static let maxShakeAmplitudePermille: Int32 = 10000
    
    public init(
        zoomPermille: Int32 = 1000,
        shakeOffset: Vec2 = .zero,
        vignetteIntensityPermille: Int32 = 0,
        glowIntensityPermille: Int32 = 0
    ) {
        self.zoomPermille = zoomPermille
        self.shakeOffset = shakeOffset
        self.vignetteIntensityPermille = vignetteIntensityPermille
        self.glowIntensityPermille = glowIntensityPermille
    }
    
    /// 默认状态
    public static let `default` = CameraState()
    
    /// 验证状态是否在有效范围内
    public func validate() -> [String] {
        var errors: [String] = []
        
        let zoomDelta = abs(zoomPermille - 1000)
        if zoomDelta > Self.maxZoomDeltaPermille {
            errors.append("CameraState zoom delta must be <= \(Self.maxZoomDeltaPermille), got \(zoomDelta)")
        }
        
        let shakeAmplitude = max(abs(shakeOffset.x), abs(shakeOffset.y))
        if shakeAmplitude > Self.maxShakeAmplitudePermille {
            errors.append("CameraState shake amplitude must be <= \(Self.maxShakeAmplitudePermille), got \(shakeAmplitude)")
        }
        
        return errors
    }
    
    /// 应用效果并限制在有效范围内
    public mutating func applyEffect(_ effect: CameraEffect) {
        switch effect.type {
        case .zoomIn:
            let delta = min(effect.intensityPermille, Self.maxZoomDeltaPermille)
            zoomPermille = 1000 + delta
        case .zoomOut:
            let delta = min(effect.intensityPermille, Self.maxZoomDeltaPermille)
            zoomPermille = 1000 - delta
        case .shake:
            // 抖动由外部动画系统处理，这里只记录强度
            break
        case .vignette:
            vignetteIntensityPermille = effect.intensityPermille
        case .glowExpand:
            glowIntensityPermille = effect.intensityPermille
        }
    }
    
    /// 重置到默认状态
    public mutating func reset() {
        self = .default
    }
}
