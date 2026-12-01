// CangyunSceneConfig.swift
// 苍云界场景配置
// Requirements: 1.1, 1.2, 1.3, 12, 13

import Foundation

/// 苍云界场景配置
/// 核心设计理念：苍云界不是"漂亮壁纸"，它得讲一句话
/// 玩家一眼明白：我在一个活着的地方，不是在看 UI
struct CangyunSceneConfig {
    
    // MARK: - 8 层视差配置
    
    /// 8 层视差背景配置 (L0-L7)
    static let layers: [ParallaxLayerConfig] = [
        // L0: 天穹/极远山影 - 几乎不动
        ParallaxLayerConfig(
            id: "L0_sky_mountain",
            depthPermille: 0,
            scrollSpeed: 20,
            windEnabled: false,
            blendMode: .normal
        ),
        
        // L1: 云海大体积 - UV 慢速漂移
        ParallaxLayerConfig(
            id: "L1_cloudsea",
            depthPermille: 120,
            scrollSpeed: 60,
            windEnabled: false,
            blendMode: .normal,
            uvScrollEnabled: true,
            uvScrollSpeed: 0.02
        ),
        
        // L2: 中远山脊 - 带雾遮罩
        ParallaxLayerConfig(
            id: "L2_ridge",
            depthPermille: 260,
            scrollSpeed: 140,
            windEnabled: false,
            blendMode: .normal,
            fogMultiplier: 1.2
        ),
        
        // L3: 宗门建筑群 - 旗幡风动
        ParallaxLayerConfig(
            id: "L3_sect_main",
            depthPermille: 520,
            scrollSpeed: 320,
            windEnabled: true,
            windAmplitude: 0.5,
            windFrequency: 0.3,
            blendMode: .normal
        ),
        
        // L4: 近景树木 - 叶子风动
        ParallaxLayerConfig(
            id: "L4_courtyard_foliage",
            depthPermille: 740,
            scrollSpeed: 520,
            windEnabled: true,
            windAmplitude: 0.3,
            windFrequency: 0.5,
            blendMode: .normal,
            fogMultiplier: 0.6
        ),
        
        // L5: 前景遮挡 - 框住画面，营造高级镜头感
        ParallaxLayerConfig(
            id: "L5_fg_branches_haze",
            depthPermille: 900,
            scrollSpeed: 700,
            windEnabled: true,
            windAmplitude: 0.8,  // 最大振幅，"动"的存在感
            windFrequency: 0.4,
            blendMode: .normal,
            fogMultiplier: 0.3
        ),
        
        // L6: 灵气丝带 - additive 混合
        ParallaxLayerConfig(
            id: "L6_spirit_ribbons",
            depthPermille: 920,
            scrollSpeed: 760,
            windEnabled: true,
            windAmplitude: 0.6,
            blendMode: .additive
        ),
        
        // L7: 浮游粒子 - instancing 渲染
        ParallaxLayerConfig(
            id: "L7_particles",
            depthPermille: 980,
            scrollSpeed: 820,
            windEnabled: true,
            blendMode: .additive,
            isParticleLayer: true
        )
    ]
    
    // MARK: - 雾效配置 (mid 档位)
    
    /// 雾效配置
    /// - densityPermille: 650-900 范围，mid 档位使用 780
    /// - depthStart: 150 (近处更清)
    /// - depthEnd: 950 (远处更浓)
    /// - noiseSpeed: 15-35 范围 (慢速!)
    static let fog = FogConfig(
        densityPermille: 780,
        depthStart: 150,
        depthEnd: 950,
        noiseScale: 120,
        noiseSpeed: 22,
        colorR: 600,    // 淡蓝灰色
        colorG: 650,
        colorB: 700
    )
    
    // MARK: - 风场配置 (mid 档位)
    
    /// 风场配置
    /// - 主方向固定：右→左上 (0.75π 弧度)
    static let wind = WindConfig(
        strengthPermille: 450,
        directionRadians: Float.pi * 0.75,  // 右→左上
        phaseSpeed: 35
    )
    
    // MARK: - 粒子配置 (mid 档位)
    
    /// 粒子配置
    /// - maxCount: 2000
    /// - 尘埃、光点、灵气三种类型
    static let particles = ParticleConfig(
        maxCount: 2000,
        dustSpawnRate: 0.6,
        lightPointSpawnRate: 0.25,
        spiritualEnergySpawnRate: 0.12
    )
    
    // MARK: - God Rays 配置
    
    /// 天光配置
    /// - 从右上方向渲染
    /// - 中等强度，"神秘"而非"探照灯"
    /// - mid 档位使用 28 samples
    static let godRays = GodRayConfig(
        enabled: true,
        positionX: 0.7,     // 右上
        positionY: 0.2,
        samples: 28,
        intensityPermille: 300  // 神秘不是探照灯
    )
    
    // MARK: - 质量档位配置
    
    /// 根据质量档位获取调整后的配置
    static func fogConfig(for quality: QualityLevel) -> FogConfig {
        switch quality {
        case .low:
            return FogConfig(
                densityPermille: 650,
                depthStart: 200,
                depthEnd: 900,
                noiseScale: 80,
                noiseSpeed: 15,
                colorR: 600,
                colorG: 650,
                colorB: 700
            )
        case .mid:
            return fog
        case .high:
            return FogConfig(
                densityPermille: 850,
                depthStart: 150,
                depthEnd: 950,
                noiseScale: 150,
                noiseSpeed: 28,
                colorR: 600,
                colorG: 650,
                colorB: 700
            )
        }
    }
    
    static func particleConfig(for quality: QualityLevel) -> ParticleConfig {
        switch quality {
        case .low:
            return ParticleConfig(
                maxCount: 500,
                dustSpawnRate: 0.3,
                lightPointSpawnRate: 0.1,
                spiritualEnergySpawnRate: 0.05
            )
        case .mid:
            return particles
        case .high:
            return ParticleConfig(
                maxCount: 5000,
                dustSpawnRate: 0.8,
                lightPointSpawnRate: 0.4,
                spiritualEnergySpawnRate: 0.2
            )
        }
    }
    
    static func godRayConfig(for quality: QualityLevel) -> GodRayConfig {
        switch quality {
        case .low:
            return GodRayConfig(
                enabled: true,
                positionX: 0.7,
                positionY: 0.2,
                samples: 12,
                intensityPermille: 250
            )
        case .mid:
            return godRays
        case .high:
            return GodRayConfig(
                enabled: true,
                positionX: 0.7,
                positionY: 0.2,
                samples: 48,
                intensityPermille: 350
            )
        }
    }
    
    /// 获取指定质量档位的视差层数
    static func layerCount(for quality: QualityLevel) -> Int {
        switch quality {
        case .low: return 6
        case .mid, .high: return 8
        }
    }
    
    /// 获取指定质量档位的视差层配置
    static func layers(for quality: QualityLevel) -> [ParallaxLayerConfig] {
        let count = layerCount(for: quality)
        return Array(layers.prefix(count))
    }
}

// MARK: - 质量档位枚举

/// 质量档位
public enum QualityLevel: String, Codable, CaseIterable, Sendable {
    case low    // Intel Mac / 低配
    case mid    // Apple Silicon 默认
    case high   // Apple Silicon 高配
    
    public var displayName: String {
        switch self {
        case .low: return "低"
        case .mid: return "中"
        case .high: return "高"
        }
    }
}
