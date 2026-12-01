// SceneAssetPack.swift
// 场景资产包数据模型
// Requirements: 8.1, 8.3

import Foundation

/// 混合模式
public enum BlendMode: String, Codable, Sendable, CaseIterable {
    case normal
    case additive
    case multiply
    case screen
}

/// 风场标志（每个元素的风响应参数）
public struct WindFlags: Codable, Sendable, Equatable {
    /// 是否受风影响
    public let affected: Bool
    /// 振幅（像素 * 1000）
    public let amplitudePermille: Int32
    /// 频率倍数（1000 = 1x）
    public let freqMultPermille: Int32
    /// 相位偏移（弧度 * 1000）
    public let phaseOffsetPermille: Int32
    
    public init(
        affected: Bool,
        amplitudePermille: Int32 = 0,
        freqMultPermille: Int32 = 1000,
        phaseOffsetPermille: Int32 = 0
    ) {
        self.affected = affected
        self.amplitudePermille = amplitudePermille
        self.freqMultPermille = freqMultPermille
        self.phaseOffsetPermille = phaseOffsetPermille
    }
    
    /// 不受风影响的默认值
    public static let notAffected = WindFlags(affected: false)
}

/// 场景图层
public struct SceneLayer: Codable, Sendable, Equatable {
    /// 图层 ID（如 "L0", "L1", ...）
    public let layerId: String
    /// 纹理文件名（如 "L0_mountain.ktx2"）
    public let textureFile: String
    /// 深度（permille: 0-1000，0=远，1000=近）
    public let depthPermille: Int32
    /// 滚动速度（permille: 0-1000）
    public let scrollSpeedPermille: Int32
    /// 风场标志
    public let windFlags: WindFlags
    /// 混合模式
    public let blendMode: BlendMode
    /// 不透明度（permille: 0-1000）
    public let opacityPermille: Int32
    /// 是否为粒子层（显式标记，避免靠命名/混合模式猜测）
    public let isParticleLayer: Bool?
    
    public init(
        layerId: String,
        textureFile: String,
        depthPermille: Int32,
        scrollSpeedPermille: Int32,
        windFlags: WindFlags,
        blendMode: BlendMode,
        opacityPermille: Int32 = 1000,
        isParticleLayer: Bool? = nil
    ) {
        self.layerId = layerId
        self.textureFile = textureFile
        self.depthPermille = depthPermille
        self.scrollSpeedPermille = scrollSpeedPermille
        self.windFlags = windFlags
        self.blendMode = blendMode
        self.opacityPermille = opacityPermille
        self.isParticleLayer = isParticleLayer
    }

    private enum CodingKeys: String, CodingKey {
        case layerId
        case textureFile
        case depthPermille
        case scrollSpeedPermille
        case windFlags
        case blendMode
        case opacityPermille
        case isParticleLayer
    }

    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        layerId = try container.decode(String.self, forKey: .layerId)
        textureFile = try container.decode(String.self, forKey: .textureFile)
        depthPermille = try container.decode(Int32.self, forKey: .depthPermille)
        scrollSpeedPermille = try container.decode(Int32.self, forKey: .scrollSpeedPermille)
        windFlags = try container.decode(WindFlags.self, forKey: .windFlags)
        blendMode = try container.decode(BlendMode.self, forKey: .blendMode)
        opacityPermille = try container.decodeIfPresent(Int32.self, forKey: .opacityPermille) ?? 1000
        isParticleLayer = try container.decodeIfPresent(Bool.self, forKey: .isParticleLayer)
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(layerId, forKey: .layerId)
        try container.encode(textureFile, forKey: .textureFile)
        try container.encode(depthPermille, forKey: .depthPermille)
        try container.encode(scrollSpeedPermille, forKey: .scrollSpeedPermille)
        try container.encode(windFlags, forKey: .windFlags)
        try container.encode(blendMode, forKey: .blendMode)
        try container.encode(opacityPermille, forKey: .opacityPermille)
        try container.encodeIfPresent(isParticleLayer, forKey: .isParticleLayer)
    }
}

/// 场景资产包
public struct SceneAssetPack: Codable, Sendable, Equatable {
    /// 版本号（如 "1.0.0"）
    public let version: String
    /// 场景 ID（如 "hub_cangyun", "indoor_cave"）
    public let sceneId: String
    /// 图层列表（至少 6 层）
    public let layers: [SceneLayer]
    /// 雾效配置
    public let fogConfig: FogConfig
    /// 风场配置
    public let windConfig: WindConfig
    /// 粒子配置
    public let particleConfig: ParticleConfig
    /// God Ray 配置（nil 表示场景无 God Rays）
    public let godRayConfig: GodRayConfig?
    /// God Rays 遮挡提取配置（可选）
    public let occlusionConfig: OcclusionConfig?
    /// Bloom 配置（可选）
    public let bloomConfig: BloomConfig?
    
    public init(
        version: String,
        sceneId: String,
        layers: [SceneLayer],
        fogConfig: FogConfig,
        windConfig: WindConfig,
        particleConfig: ParticleConfig,
        godRayConfig: GodRayConfig?,
        occlusionConfig: OcclusionConfig? = nil,
        bloomConfig: BloomConfig? = nil
    ) {
        self.version = version
        self.sceneId = sceneId
        self.layers = layers
        self.fogConfig = fogConfig
        self.windConfig = windConfig
        self.particleConfig = particleConfig
        self.godRayConfig = godRayConfig
        self.occlusionConfig = occlusionConfig
        self.bloomConfig = bloomConfig
    }
    
    /// 验证场景资产包是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        
        // 至少 6 层
        if layers.count < 6 {
            errors.append("Scene must have at least 6 layers, got \(layers.count)")
        }
        
        // 检查 depth 范围
        for layer in layers {
            if layer.depthPermille < 0 || layer.depthPermille > 1000 {
                errors.append("Layer \(layer.layerId) has invalid depthPermille: \(layer.depthPermille)")
            }
            if layer.scrollSpeedPermille < 0 || layer.scrollSpeedPermille > 1000 {
                errors.append("Layer \(layer.layerId) has invalid scrollSpeedPermille: \(layer.scrollSpeedPermille)")
            }
            if layer.opacityPermille < 0 || layer.opacityPermille > 1000 {
                errors.append("Layer \(layer.layerId) has invalid opacityPermille: \(layer.opacityPermille)")
            }
        }
        
        // 检查 depth 唯一性
        let depths = layers.map { $0.depthPermille }
        let uniqueDepths = Set(depths)
        if depths.count != uniqueDepths.count {
            errors.append("Layer depthPermille values must be unique")
        }
        
        // 验证雾效配置
        errors.append(contentsOf: fogConfig.validate())
        
        // 验证风场配置
        errors.append(contentsOf: windConfig.validate())
        
        return errors
    }
}
