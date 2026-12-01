// ParallaxLayerConfig.swift
// 视差层配置数据模型
// Requirements: 1.1

import Foundation

/// 混合模式枚举
public enum ParallaxBlendMode: String, Codable, Sendable {
    case normal     // 标准混合
    case additive   // 加法混合 (用于灵气丝带、粒子)
    case multiply   // 乘法混合
}

/// 视差层配置
public struct ParallaxLayerConfig: Identifiable, Codable, Sendable {
    public let id: String
    
    /// 深度值 (0-1000 permille)，0 = 最远，1000 = 最近
    public let depthPermille: Int32
    
    /// 滚动速度 (相对于相机移动)
    public let scrollSpeed: Int32
    
    /// 是否启用风动效果
    public let windEnabled: Bool
    
    /// 风动振幅 (0.0-1.0)
    public var windAmplitude: Float = 0.5
    
    /// 风动频率 (0.0-1.0)
    public var windFrequency: Float = 0.5
    
    /// 混合模式
    public var blendMode: ParallaxBlendMode = .normal
    
    /// 雾效乘数 (1.0 = 标准，>1 更浓，<1 更淡)
    public var fogMultiplier: Float = 1.0
    
    /// 是否启用 UV 滚动 (用于云海层)
    public var uvScrollEnabled: Bool = false
    
    /// UV 滚动速度
    public var uvScrollSpeed: Float = 0.0
    
    /// 是否为粒子层 (使用 instancing)
    public var isParticleLayer: Bool = false
    
    public init(
        id: String,
        depthPermille: Int32,
        scrollSpeed: Int32,
        windEnabled: Bool,
        windAmplitude: Float = 0.5,
        windFrequency: Float = 0.5,
        blendMode: ParallaxBlendMode = .normal,
        fogMultiplier: Float = 1.0,
        uvScrollEnabled: Bool = false,
        uvScrollSpeed: Float = 0.0,
        isParticleLayer: Bool = false
    ) {
        self.id = id
        self.depthPermille = depthPermille
        self.scrollSpeed = scrollSpeed
        self.windEnabled = windEnabled
        self.windAmplitude = windAmplitude
        self.windFrequency = windFrequency
        self.blendMode = blendMode
        self.fogMultiplier = fogMultiplier
        self.uvScrollEnabled = uvScrollEnabled
        self.uvScrollSpeed = uvScrollSpeed
        self.isParticleLayer = isParticleLayer
    }
}

/// 雾效配置
public struct FogConfig: Codable, Sendable {
    /// 雾密度 (0-1000 permille)
    public let densityPermille: Int32
    
    /// 雾效起始深度
    public let depthStart: Int32
    
    /// 雾效结束深度
    public let depthEnd: Int32
    
    /// 噪声缩放
    public let noiseScale: Int32
    
    /// 噪声滚动速度
    public let noiseSpeed: Int32
    
    /// 雾颜色 R (0-1000 permille)
    public let colorR: Int32
    
    /// 雾颜色 G (0-1000 permille)
    public let colorG: Int32
    
    /// 雾颜色 B (0-1000 permille)
    public let colorB: Int32
    
    public init(
        densityPermille: Int32,
        depthStart: Int32,
        depthEnd: Int32,
        noiseScale: Int32,
        noiseSpeed: Int32,
        colorR: Int32,
        colorG: Int32,
        colorB: Int32
    ) {
        self.densityPermille = densityPermille
        self.depthStart = depthStart
        self.depthEnd = depthEnd
        self.noiseScale = noiseScale
        self.noiseSpeed = noiseSpeed
        self.colorR = colorR
        self.colorG = colorG
        self.colorB = colorB
    }
}

/// 风场配置
public struct WindConfig: Codable, Sendable {
    /// 风力强度 (0-1000 permille)
    public let strengthPermille: Int32
    
    /// 风向 (弧度)
    public let directionRadians: Float
    
    /// 相位速度
    public let phaseSpeed: Int32
    
    public init(strengthPermille: Int32, directionRadians: Float, phaseSpeed: Int32) {
        self.strengthPermille = strengthPermille
        self.directionRadians = directionRadians
        self.phaseSpeed = phaseSpeed
    }
}

/// 粒子配置
public struct ParticleConfig: Codable, Sendable {
    /// 最大粒子数
    public let maxCount: Int32
    
    /// 尘埃生成率
    public let dustSpawnRate: Float
    
    /// 光点生成率
    public let lightPointSpawnRate: Float
    
    /// 灵气生成率
    public let spiritualEnergySpawnRate: Float
    
    public init(maxCount: Int32, dustSpawnRate: Float, lightPointSpawnRate: Float, spiritualEnergySpawnRate: Float) {
        self.maxCount = maxCount
        self.dustSpawnRate = dustSpawnRate
        self.lightPointSpawnRate = lightPointSpawnRate
        self.spiritualEnergySpawnRate = spiritualEnergySpawnRate
    }
}

/// God Rays 配置
public struct GodRayConfig: Codable, Sendable {
    /// 是否启用
    public let enabled: Bool
    
    /// 光源 X 位置 (0-1 归一化)
    public let positionX: Float
    
    /// 光源 Y 位置 (0-1 归一化)
    public let positionY: Float
    
    /// 采样数
    public let samples: Int32
    
    /// 强度 (0-1000 permille)
    public let intensityPermille: Int32
    
    public init(enabled: Bool, positionX: Float, positionY: Float, samples: Int32, intensityPermille: Int32) {
        self.enabled = enabled
        self.positionX = positionX
        self.positionY = positionY
        self.samples = samples
        self.intensityPermille = intensityPermille
    }
}
