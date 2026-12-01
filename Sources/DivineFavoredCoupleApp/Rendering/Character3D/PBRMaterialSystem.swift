// PBRMaterialSystem.swift
// 基于物理的渲染材质系统
// Requirements: 6.1, 6.2, 6.3, 6.4, 6.5

import Metal
import simd

/// PBR 材质
public struct PBRMaterial: Sendable {
    // 基础属性
    public var albedo: SIMD3<Float>          // 基础颜色
    public var metallic: Float               // 金属度
    public var roughness: Float              // 粗糙度
    public var ao: Float                     // 环境光遮蔽
    public var emissive: SIMD3<Float>        // 自发光
    
    // 纹理 ID (用于 GPU 绑定)
    public var albedoTextureId: Int32
    public var normalTextureId: Int32
    public var roughnessTextureId: Int32
    public var aoTextureId: Int32
    
    // 特殊属性
    public var subsurfaceScattering: Float   // 次表面散射 (皮肤)
    public var anisotropy: Float             // 各向异性 (头发)
    public var sheen: Float                  // 光泽 (布料)
    public var translucency: Float           // 透光性 (布料/头发)
    
    public init(
        albedo: SIMD3<Float> = SIMD3<Float>(1, 1, 1),
        metallic: Float = 0,
        roughness: Float = 0.5,
        ao: Float = 1,
        emissive: SIMD3<Float> = .zero,
        albedoTextureId: Int32 = -1,
        normalTextureId: Int32 = -1,
        roughnessTextureId: Int32 = -1,
        aoTextureId: Int32 = -1,
        subsurfaceScattering: Float = 0,
        anisotropy: Float = 0,
        sheen: Float = 0,
        translucency: Float = 0
    ) {
        self.albedo = albedo
        self.metallic = metallic
        self.roughness = roughness
        self.ao = ao
        self.emissive = emissive
        self.albedoTextureId = albedoTextureId
        self.normalTextureId = normalTextureId
        self.roughnessTextureId = roughnessTextureId
        self.aoTextureId = aoTextureId
        self.subsurfaceScattering = subsurfaceScattering
        self.anisotropy = anisotropy
        self.sheen = sheen
        self.translucency = translucency
    }
    
    /// 验证材质完整性 (Property 14)
    public var isComplete: Bool {
        // 必须有 albedo, metallic, roughness, ao, emissive
        return metallic >= 0 && metallic <= 1 &&
               roughness >= 0 && roughness <= 1 &&
               ao >= 0 && ao <= 1
    }
}

/// 材质库
public final class MaterialLibrary {
    
    // MARK: - Preset Materials
    
    /// 皮肤材质 (SSS)
    public static let skin = PBRMaterial(
        albedo: SIMD3<Float>(0.9, 0.75, 0.65),  // 东亚肤色
        metallic: 0.0,
        roughness: 0.4,
        ao: 1.0,
        emissive: .zero,
        subsurfaceScattering: 0.5
    )
    
    /// 头发材质 (各向异性)
    public static let hair = PBRMaterial(
        albedo: SIMD3<Float>(0.05, 0.03, 0.02),  // 黑发
        metallic: 0.0,
        roughness: 0.3,
        ao: 1.0,
        emissive: .zero,
        anisotropy: 0.8,
        translucency: 0.2
    )
    
    /// 白色汉服布料材质
    public static let clothWhite = PBRMaterial(
        albedo: SIMD3<Float>(0.95, 0.95, 0.98),  // 白色
        metallic: 0.0,
        roughness: 0.6,
        ao: 1.0,
        emissive: .zero,
        sheen: 0.3,
        translucency: 0.1
    )
    
    /// 红色汉服布料材质
    public static let clothRed = PBRMaterial(
        albedo: SIMD3<Float>(0.8, 0.15, 0.1),  // 红色
        metallic: 0.0,
        roughness: 0.55,
        ao: 1.0,
        emissive: .zero,
        sheen: 0.25,
        translucency: 0.08
    )
    
    /// 金色饰品材质
    public static let ornamentGold = PBRMaterial(
        albedo: SIMD3<Float>(0.9, 0.7, 0.3),  // 金色
        metallic: 0.9,
        roughness: 0.2,
        ao: 1.0,
        emissive: .zero
    )
    
    /// 玉石材质 (发簪)
    public static let jade = PBRMaterial(
        albedo: SIMD3<Float>(0.6, 0.85, 0.65),  // 翠绿色
        metallic: 0.0,
        roughness: 0.15,
        ao: 1.0,
        emissive: .zero,
        subsurfaceScattering: 0.3,
        translucency: 0.4
    )
    
    /// 珍珠材质 (项链)
    public static let pearl = PBRMaterial(
        albedo: SIMD3<Float>(0.95, 0.92, 0.88),  // 珍珠白
        metallic: 0.0,
        roughness: 0.1,
        ao: 1.0,
        emissive: .zero,
        sheen: 0.5
    )
}

/// 材质统一变量 (用于 GPU)
public struct MaterialUniforms: Sendable {
    public var albedo: SIMD3<Float>
    public var metallic: Float
    public var roughness: Float
    public var ao: Float
    public var emissive: SIMD3<Float>
    public var subsurfaceScattering: Float
    public var anisotropy: Float
    public var sheen: Float
    public var translucency: Float
    public var padding: Float  // 对齐
    
    public init(from material: PBRMaterial) {
        self.albedo = material.albedo
        self.metallic = material.metallic
        self.roughness = material.roughness
        self.ao = material.ao
        self.emissive = material.emissive
        self.subsurfaceScattering = material.subsurfaceScattering
        self.anisotropy = material.anisotropy
        self.sheen = material.sheen
        self.translucency = material.translucency
        self.padding = 0
    }
}

/// PBR 材质系统
public final class PBRMaterialSystem {
    
    // MARK: - Properties
    
    private let device: MTLDevice
    
    /// 材质缓冲区
    private var materialBuffer: MTLBuffer?
    
    /// 当前材质集合
    public var materials: [MeshGroup: PBRMaterial] = [:]
    
    // MARK: - Initialization
    
    public init(device: MTLDevice) {
        self.device = device
        setupDefaultMaterials()
        createMaterialBuffer()
    }
    
    /// 设置默认材质
    private func setupDefaultMaterials() {
        let palette = LiQingranAppearanceProfile.reference.palette
        materials[.face] = PBRMaterial(albedo: palette.skin, roughness: 0.42, ao: 1, subsurfaceScattering: 0.52)
        materials[.body] = PBRMaterial(albedo: palette.innerBlue, roughness: 0.60, ao: 1, sheen: 0.24, translucency: 0.05)
        materials[.hair] = PBRMaterial(albedo: palette.hair, roughness: 0.26, ao: 1, anisotropy: 0.88, translucency: 0.16)
        materials[.innerRobe] = PBRMaterial(albedo: palette.innerBlue, roughness: 0.62, ao: 1, sheen: 0.34, translucency: 0.08)
        materials[.outerRobe] = PBRMaterial(albedo: palette.robeWhite, roughness: 0.68, ao: 1, sheen: 0.38, translucency: 0.10)
        materials[.ornaments] = PBRMaterial(albedo: palette.silver, metallic: 0.82, roughness: 0.18, ao: 1, emissive: palette.teal * 0.02)
    }
    
    /// 创建材质缓冲区
    private func createMaterialBuffer() {
        let bufferSize = MeshGroup.allCases.count * MemoryLayout<MaterialUniforms>.stride
        materialBuffer = device.makeBuffer(length: bufferSize, options: .storageModeShared)
        uploadMaterials()
    }
    
    // MARK: - Material Management
    
    /// 设置材质
    public func setMaterial(_ material: PBRMaterial, for group: MeshGroup) {
        materials[group] = material
        uploadMaterials()
    }
    
    /// 获取材质
    public func getMaterial(for group: MeshGroup) -> PBRMaterial? {
        return materials[group]
    }
    
    /// 上传材质到 GPU
    private func uploadMaterials() {
        guard let buffer = materialBuffer else { return }
        
        var uniforms: [MaterialUniforms] = []
        for group in MeshGroup.allCases {
            if let material = materials[group] {
                uniforms.append(MaterialUniforms(from: material))
            } else {
                uniforms.append(MaterialUniforms(from: PBRMaterial()))
            }
        }
        
        buffer.contents().copyMemory(
            from: uniforms,
            byteCount: uniforms.count * MemoryLayout<MaterialUniforms>.stride
        )
    }
    
    /// 获取材质缓冲区
    public func getMaterialBuffer() -> MTLBuffer? {
        return materialBuffer
    }
    
    /// 获取指定组的材质索引
    public func getMaterialIndex(for group: MeshGroup) -> Int {
        return MeshGroup.allCases.firstIndex(of: group) ?? 0
    }
}
