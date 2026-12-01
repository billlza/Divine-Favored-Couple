// ProceduralMeshGenerator.swift
// 程序化网格生成器
// Requirements: 1.1, 1.3, 1.4, 1.5

import Metal
import simd

/// 程序化网格生成器
/// 使用 Metal Compute Shaders 生成角色几何体
public final class ProceduralMeshGenerator {
    
    // MARK: - Properties
    
    private let device: MTLDevice
    private let commandQueue: MTLCommandQueue
    private let meshBuilder: MeshBuilder
    private let appearance: LiQingranAppearanceProfile
    
    // Compute Pipelines
    private var faceMeshPipeline: MTLComputePipelineState?
    private var bodyMeshPipeline: MTLComputePipelineState?
    private var hairMeshPipeline: MTLComputePipelineState?
    private var clothMeshPipeline: MTLComputePipelineState?
    
    /// 质量等级
    public enum QualityLevel: Int, CaseIterable, Sendable {
        case low = 0
        case medium = 1
        case high = 2
        case ultra = 3
        
        /// 面部细分级别
        public var faceSubdivisions: Int {
            switch self {
            case .low: return 16
            case .medium: return 24
            case .high: return 32
            case .ultra: return 48
            }
        }
        
        /// 身体细分级别
        public var bodySubdivisions: Int {
            switch self {
            case .low: return 12
            case .medium: return 18
            case .high: return 24
            case .ultra: return 32
            }
        }
        
        /// 头发发丝数量
        public var hairStrandCount: Int {
            switch self {
            case .low: return 100
            case .medium: return 250
            case .high: return 400
            case .ultra: return 500
            }
        }
        
        /// 衣物网格分辨率
        public var clothResolution: Int {
            switch self {
            case .low: return 16
            case .medium: return 32
            case .high: return 48
            case .ultra: return 64
            }
        }
        
        /// 目标顶点数范围
        public var targetVertexRange: ClosedRange<Int> {
            switch self {
            case .low: return 15000...25000
            case .medium: return 30000...45000
            case .high: return 50000...75000
            case .ultra: return 75000...100000
            }
        }
    }
    
    // MARK: - Initialization
    
    public init(device: MTLDevice, appearance: LiQingranAppearanceProfile = .reference) {
        self.device = device
        self.appearance = appearance
        self.commandQueue = device.makeCommandQueue()!
        self.meshBuilder = MeshBuilder(device: device)
        setupComputePipelines()
    }
    
    private func setupComputePipelines() {
        // Compute Shader 将在 .metal 文件中定义
        // CPU 生成作为后备方案
    }
    
    // MARK: - Public Methods
    
    /// 生成完整角色网格
    public func generateCharacterMesh(quality: QualityLevel) -> CharacterMeshCollection {
        let collection = CharacterMeshCollection(lodLevel: 0)
        
        if let faceMesh = generateFaceMesh(quality: quality) {
            collection.addMesh(faceMesh)
        }
        if let bodyMesh = generateBodyMesh(quality: quality) {
            collection.addMesh(bodyMesh)
        }
        if let hairMesh = generateHairMesh(quality: quality) {
            collection.addMesh(hairMesh)
        }
        if let innerRobeMesh = generateClothMesh(quality: quality, layer: .innerRobe) {
            collection.addMesh(innerRobeMesh)
        }
        if let outerRobeMesh = generateClothMesh(quality: quality, layer: .outerRobe) {
            collection.addMesh(outerRobeMesh)
        }
        if let ornamentsMesh = generateOrnamentsMesh(quality: quality) {
            collection.addMesh(ornamentsMesh)
        }
        
        return collection
    }
    
    /// 生成 LOD 网格
    public func generateLOD(baseMesh: CharacterMeshCollection, lodLevel: Int) -> CharacterMeshCollection {
        let quality: QualityLevel
        switch lodLevel {
        case 1: quality = .medium
        case 2: quality = .low
        default: quality = .low
        }
        return generateCharacterMesh(quality: quality)
    }
    
    // MARK: - Face Mesh Generation
    
    /// 生成面部网格 - 椭圆形脸部 + 五官凹凸
    public func generateFaceMesh(quality: QualityLevel) -> MeshData? {
        let subdivisions = quality.faceSubdivisions
        var vertices: [CharacterVertex] = []
        var indices: [UInt32] = []
        
        // 李清然面部参数 (基于参考图)
        let faceWidth = appearance.faceWidth
        let faceHeight = appearance.faceHeight
        let faceDepth = appearance.faceDepth
        let jawTaper = appearance.jawTaper
        
        // 生成椭圆形脸部基础网格 (UV sphere 变形)
        for lat in 0...subdivisions {
            let theta = Float(lat) / Float(subdivisions) * Float.pi
            let sinTheta = sin(theta)
            let cosTheta = cos(theta)
            
            for lon in 0...subdivisions {
                let phi = Float(lon) / Float(subdivisions) * Float.pi * 2
                let sinPhi = sin(phi)
                let cosPhi = cos(phi)
                
                // 基础球面坐标
                var x = sinTheta * cosPhi
                var y = cosTheta
                var z = sinTheta * sinPhi
                
                // 变形为椭圆形脸部
                let heightFactor = (y + 1) / 2  // 0=下巴, 1=头顶
                let taperFactor = mix(jawTaper, 1.0, t: heightFactor)
                
                x *= faceWidth * taperFactor
                y *= faceHeight
                z *= faceDepth
                
                // 添加五官凹凸
                let position = addFacialFeatures(
                    basePosition: SIMD3<Float>(x, y, z),
                    heightFactor: heightFactor,
                    phi: phi
                ) + SIMD3<Float>(0, 0.52, -0.03)
                
                let normal = normalize(SIMD3<Float>(x, y, z))
                let tangent = SIMD4<Float>(normalize(SIMD3<Float>(-sinPhi, 0, cosPhi)), 1)
                let uv = SIMD2<Float>(Float(lon) / Float(subdivisions), Float(lat) / Float(subdivisions))
                
                // 面部骨骼绑定 (头部骨骼 index 0)
                let vertex = CharacterVertex(
                    position: position,
                    normal: normal,
                    tangent: tangent,
                    uv: uv,
                    boneIndices: SIMD4<UInt32>(0, 0, 0, 0),
                    boneWeights: SIMD4<Float>(1, 0, 0, 0)
                )
                vertices.append(vertex)
            }
        }
        
        // 生成索引
        for lat in 0..<subdivisions {
            for lon in 0..<subdivisions {
                let current = UInt32(lat * (subdivisions + 1) + lon)
                let next = current + UInt32(subdivisions + 1)
                
                indices.append(contentsOf: [current, next, current + 1])
                indices.append(contentsOf: [current + 1, next, next + 1])
            }
        }
        
        return meshBuilder.buildCharacterMesh(vertices: vertices, indices: indices, group: .face)
    }
    
    /// 添加五官凹凸细节
    private func addFacialFeatures(basePosition: SIMD3<Float>, heightFactor: Float, phi: Float) -> SIMD3<Float> {
        var pos = basePosition

        // Local face front is +Z. The old generator used cos(phi), which pushed
        // nose/lips toward the side of the head. Keep features on the visible
        // front hemisphere so the model reads like the reference portrait.
        let frontness = max(0, sin(phi))
        let eyeCenterX = appearance.faceWidth * appearance.eyeSeparation

        // 眼窝凹陷 (高度 0.55-0.65)
        if heightFactor > 0.55 && heightFactor < 0.65 {
            let eyeRegion = 1 - min(1, abs(abs(basePosition.x) - eyeCenterX) / max(0.001, appearance.faceWidth * 0.26))
            if frontness > 0.35 && eyeRegion > 0 {
                pos.z -= 0.010 * frontness * eyeRegion * (1 - abs(heightFactor - 0.60) * 8)
            }
        }
        
        // 鼻梁凸起 (高度 0.45-0.6, 中心区域)
        if heightFactor > 0.45 && heightFactor < 0.6 {
            let noseRegion = 1 - min(1, abs(basePosition.x) / max(0.001, appearance.faceWidth * 0.20))
            if frontness > 0.5 && noseRegion > 0 {
                pos.z -= 0.018 * frontness * noseRegion * (1 - abs(heightFactor - 0.52) * 5)
            }
        }
        
        // 嘴唇区域 (高度 0.35-0.42)
        if heightFactor > 0.35 && heightFactor < 0.42 {
            let lipRegion = 1 - min(1, abs(basePosition.x) / max(0.001, appearance.faceWidth * 0.36))
            if frontness > 0.55 && lipRegion > 0 {
                pos.z -= 0.007 * frontness * lipRegion * (1 - abs(heightFactor - 0.38) * 10)
            }
        }
        
        // 下巴 (高度 0.2-0.3)
        if heightFactor > 0.2 && heightFactor < 0.3 {
            let chinFactor = 1 - abs(heightFactor - 0.25) * 10
            pos.z -= 0.006 * chinFactor * frontness
        }
        
        return pos
    }

    
    // MARK: - Body Mesh Generation
    
    /// 生成身体网格 - 女性身体比例 + 骨骼权重
    public func generateBodyMesh(quality: QualityLevel) -> MeshData? {
        let subdivisions = quality.bodySubdivisions
        var vertices: [CharacterVertex] = []
        var indices: [UInt32] = []
        
        // 李清然身体参数 (仙侠风格纤细身材)
        let bodySegments = 12  // 身体分段数
        let shoulderWidth = appearance.shoulderWidth
        let waistWidth = appearance.waistWidth
        let hipWidth = appearance.hipWidth
        let bodyHeight: Float = 0.8
        
        // 身体轮廓控制点 (从肩到脚)
        let bodyProfile: [(height: Float, width: Float, depth: Float, boneIndex: UInt32)] = [
            (0.0, shoulderWidth, 0.08, 4),      // 肩部 - 上脊柱
            (0.1, 0.16, 0.09, 4),               // 上胸
            (0.2, 0.15, 0.10, 3),               // 胸部 - 中脊柱
            (0.35, waistWidth, 0.07, 2),        // 腰部 - 下脊柱
            (0.45, 0.13, 0.08, 1),              // 腹部
            (0.55, hipWidth, 0.10, 0),          // 臀部 - 根骨骼
            (0.65, 0.14, 0.09, 10),             // 大腿上部 - 左腿
            (0.80, 0.08, 0.08, 11),             // 膝盖
            (0.95, 0.05, 0.05, 12),             // 脚踝
            (1.0, 0.04, 0.08, 12),              // 脚
        ]
        
        // 生成身体网格
        for segIdx in 0..<bodyProfile.count {
            let segment = bodyProfile[segIdx]
            let nextSegment = segIdx < bodyProfile.count - 1 ? bodyProfile[segIdx + 1] : segment
            
            for ring in 0...subdivisions / bodySegments {
                let t = Float(ring) / Float(subdivisions / bodySegments)
                let height = mix(segment.height, nextSegment.height, t: t)
                let width = mix(segment.width, nextSegment.width, t: t)
                let depth = mix(segment.depth, nextSegment.depth, t: t)
                
                for lon in 0...subdivisions {
                    let phi = Float(lon) / Float(subdivisions) * Float.pi * 2
                    let x = cos(phi) * width
                    let y = bodyHeight * (1 - height) - 0.4  // 偏移使身体在正确位置
                    let z = sin(phi) * depth
                    
                    let normal = normalize(SIMD3<Float>(cos(phi), 0, sin(phi)))
                    let tangent = SIMD4<Float>(normalize(SIMD3<Float>(-sin(phi), 0, cos(phi))), 1)
                    let uv = SIMD2<Float>(Float(lon) / Float(subdivisions), height)
                    
                    // 骨骼权重混合
                    let boneIdx1 = segment.boneIndex
                    let boneIdx2 = nextSegment.boneIndex
                    let weight1 = 1 - t
                    let weight2 = t
                    
                    let vertex = CharacterVertex(
                        position: SIMD3<Float>(x, y, z),
                        normal: normal,
                        tangent: tangent,
                        uv: uv,
                        boneIndices: SIMD4<UInt32>(boneIdx1, boneIdx2, 0, 0),
                        boneWeights: SIMD4<Float>(weight1, weight2, 0, 0)
                    )
                    vertices.append(vertex)
                }
            }
        }
        
        // 生成索引
        let ringsPerSegment = subdivisions / bodySegments + 1
        let vertsPerRing = subdivisions + 1
        
        for seg in 0..<(bodyProfile.count - 1) {
            for ring in 0..<(ringsPerSegment - 1) {
                for lon in 0..<subdivisions {
                    let baseIdx = seg * ringsPerSegment * vertsPerRing + ring * vertsPerRing + lon
                    let current = UInt32(baseIdx)
                    let next = current + UInt32(vertsPerRing)
                    
                    indices.append(contentsOf: [current, next, current + 1])
                    indices.append(contentsOf: [current + 1, next, next + 1])
                }
            }
        }
        
        // 添加手臂
        appendArmMesh(to: &vertices, indices: &indices, quality: quality, isLeft: true)
        appendArmMesh(to: &vertices, indices: &indices, quality: quality, isLeft: false)
        
        return meshBuilder.buildCharacterMesh(vertices: vertices, indices: indices, group: .body)
    }
    
    /// 添加手臂网格
    private func appendArmMesh(to vertices: inout [CharacterVertex], indices: inout [UInt32], quality: QualityLevel, isLeft: Bool) {
        let baseIndex = UInt32(vertices.count)
        let subdivisions = quality.bodySubdivisions / 2
        let side: Float = isLeft ? 1 : -1
        
        // 手臂参数
        let armLength: Float = 0.35
        let shoulderOffset = SIMD3<Float>(side * 0.18, 0.35, 0)
        
        let armProfile: [(t: Float, radius: Float, boneIndex: UInt32)] = [
            (0.0, 0.035, isLeft ? 20 : 30),    // 肩部
            (0.3, 0.028, isLeft ? 21 : 31),    // 上臂
            (0.5, 0.025, isLeft ? 22 : 32),    // 肘部
            (0.8, 0.020, isLeft ? 23 : 33),    // 前臂
            (1.0, 0.015, isLeft ? 24 : 34),    // 手腕
        ]
        
        for profIdx in 0..<armProfile.count {
            let profile = armProfile[profIdx]
            
            for lon in 0...subdivisions {
                let phi = Float(lon) / Float(subdivisions) * Float.pi * 2
                let armDir = SIMD3<Float>(side * 0.3, -0.95, 0.1)  // 手臂方向
                let armPos = shoulderOffset + normalize(armDir) * armLength * profile.t
                
                let x = armPos.x + cos(phi) * profile.radius
                let y = armPos.y
                let z = armPos.z + sin(phi) * profile.radius
                
                let normal = normalize(SIMD3<Float>(cos(phi), 0, sin(phi)))
                let uv = SIMD2<Float>(Float(lon) / Float(subdivisions), profile.t)
                
                let vertex = CharacterVertex(
                    position: SIMD3<Float>(x, y, z),
                    normal: normal,
                    tangent: SIMD4<Float>(0, -1, 0, 1),
                    uv: uv,
                    boneIndices: SIMD4<UInt32>(profile.boneIndex, 0, 0, 0),
                    boneWeights: SIMD4<Float>(1, 0, 0, 0)
                )
                vertices.append(vertex)
            }
        }
        
        // 生成手臂索引
        let vertsPerRing = subdivisions + 1
        for ring in 0..<(armProfile.count - 1) {
            for lon in 0..<subdivisions {
                let current = baseIndex + UInt32(ring * vertsPerRing + lon)
                let next = current + UInt32(vertsPerRing)
                
                indices.append(contentsOf: [current, next, current + 1])
                indices.append(contentsOf: [current + 1, next, next + 1])
            }
        }
    }

    
    // MARK: - Hair Mesh Generation
    
    /// 生成头发网格 - 长发 + 发簪位置
    public func generateHairMesh(quality: QualityLevel) -> MeshData? {
        let strandCount = quality.hairStrandCount
        var vertices: [HairVertex] = []
        var indices: [UInt32] = []
        
        // 李清然发型参数 (长发及腰，部分盘起)
        let hairLength = appearance.hairLength
        let segmentsPerStrand = 10
        let headRadius: Float = 0.1
        let headCenter = SIMD3<Float>(0, 0.54, 0)
        
        for strandIdx in 0..<strandCount {
            let baseIndex = UInt32(vertices.count)
            let strandId = UInt32(strandIdx)
            
            // 发根位置 (头皮上的随机分布)
            let theta = mix(0.20, Float.pi * 0.62, t: deterministicFloat(strandIdx, salt: 7))
            let phi = deterministicFloat(strandIdx, salt: 19) * Float.pi * 2
            
            let rootPos = headCenter + SIMD3<Float>(
                sin(theta) * cos(phi) * headRadius,
                cos(theta) * headRadius,
                sin(theta) * sin(phi) * headRadius
            )
            
            // 发丝方向 (重力 + 随机偏移)
            let baseDir = normalize(SIMD3<Float>(
                mix(-0.22, 0.22, t: deterministicFloat(strandIdx, salt: 31)),
                -1,
                mix(-0.36, 0.10, t: deterministicFloat(strandIdx, salt: 43))
            ))
            
            // 发丝长度变化
            let strandLength = hairLength * mix(0.72, 1.08, t: deterministicFloat(strandIdx, salt: 53))
            
            // 生成发丝顶点
            for seg in 0...segmentsPerStrand {
                let t = Float(seg) / Float(segmentsPerStrand)
                
                // 发丝曲线 (贝塞尔近似)
                let curveFactor = sin(t * Float.pi) * 0.1
                let pos = rootPos + baseDir * strandLength * t + SIMD3<Float>(curveFactor, 0, curveFactor * 0.5)
                
                // 发丝方向 (用于各向异性高光)
                let direction = normalize(baseDir + SIMD3<Float>(0, -t * 0.5, 0))
                
                let vertex = HairVertex(
                    position: pos,
                    direction: direction,
                    uv: SIMD2<Float>(Float(strandIdx % 16) / 16, t),
                    strandId: strandId,
                    strandParam: t
                )
                vertices.append(vertex)
            }
            
            // 生成发丝索引 (线段)
            for seg in 0..<segmentsPerStrand {
                let current = baseIndex + UInt32(seg)
                indices.append(contentsOf: [current, current + 1, current])  // 退化三角形作为线段
            }
        }
        
        // 添加盘发部分 (发髻)
        appendHairBun(to: &vertices, indices: &indices, quality: quality)
        
        return meshBuilder.buildHairMesh(vertices: vertices, indices: indices)
    }
    
    /// 添加发髻网格
    private func appendHairBun(to vertices: inout [HairVertex], indices: inout [UInt32], quality: QualityLevel) {
        let baseIndex = UInt32(vertices.count)
        let bunCenter = SIMD3<Float>(0, 0.70, 0.04)
        let bunRadius = appearance.bunRadius
        let subdivisions = quality.faceSubdivisions / 4
        
        // 生成发髻球体
        for lat in 0...subdivisions {
            let theta = Float(lat) / Float(subdivisions) * Float.pi
            for lon in 0...subdivisions {
                let phi = Float(lon) / Float(subdivisions) * Float.pi * 2
                
                let pos = bunCenter + SIMD3<Float>(
                    sin(theta) * cos(phi) * bunRadius,
                    cos(theta) * bunRadius * 0.8,
                    sin(theta) * sin(phi) * bunRadius
                )
                
                let direction = normalize(SIMD3<Float>(sin(theta) * cos(phi), cos(theta), sin(theta) * sin(phi)))
                
                let vertex = HairVertex(
                    position: pos,
                    direction: direction,
                    uv: SIMD2<Float>(Float(lon) / Float(subdivisions), Float(lat) / Float(subdivisions)),
                    strandId: UInt32.max,  // 特殊 ID 表示发髻
                    strandParam: 0.5
                )
                vertices.append(vertex)
            }
        }
        
        // 生成发髻索引
        for lat in 0..<subdivisions {
            for lon in 0..<subdivisions {
                let current = baseIndex + UInt32(lat * (subdivisions + 1) + lon)
                let next = current + UInt32(subdivisions + 1)
                
                indices.append(contentsOf: [current, next, current + 1])
                indices.append(contentsOf: [current + 1, next, next + 1])
            }
        }
    }
    
    // MARK: - Cloth Mesh Generation
    
    /// 生成衣物网格 - 汉服内衣/外袍
    public func generateClothMesh(quality: QualityLevel, layer: MeshGroup) -> MeshData? {
        guard layer == .innerRobe || layer == .outerRobe else { return nil }
        
        let resolution = quality.clothResolution
        var vertices: [ClothVertex] = []
        var indices: [UInt32] = []
        
        let layerIndex: UInt32 = layer == .innerRobe ? 0 : 1
        let layerOffset: Float = layer == .innerRobe ? 0.01 : 0.025
        
        // 汉服参数
        let robeLength: Float = layer == .innerRobe ? appearance.robeLength * 0.72 : appearance.robeLength
        let shoulderWidth: Float = appearance.shoulderWidth + 0.05 + layerOffset
        let hemWidth: Float = appearance.hemWidth + layerOffset
        
        // 生成袍身
        for row in 0...resolution {
            let t = Float(row) / Float(resolution)
            let y = 0.35 - t * robeLength
            let width = mix(shoulderWidth, hemWidth, t: t)
            
            for col in 0...resolution {
                let s = Float(col) / Float(resolution)
                let angle = (s - 0.5) * Float.pi * 0.8
                
                let x = sin(angle) * width
                let z = cos(angle) * (0.1 + layerOffset) - 0.05
                
                let normal = normalize(SIMD3<Float>(sin(angle), 0, cos(angle)))
                let particleIdx = UInt32(row * (resolution + 1) + col)
                
                let vertex = ClothVertex(
                    position: SIMD3<Float>(x, y, z),
                    normal: normal,
                    uv: SIMD2<Float>(s, t),
                    layer: layerIndex,
                    particleIndex: particleIdx
                )
                vertices.append(vertex)
            }
        }
        
        // 生成索引
        for row in 0..<resolution {
            for col in 0..<resolution {
                let current = UInt32(row * (resolution + 1) + col)
                let next = current + UInt32(resolution + 1)
                
                indices.append(contentsOf: [current, next, current + 1])
                indices.append(contentsOf: [current + 1, next, next + 1])
            }
        }
        
        // 添加袖子
        appendSleeve(to: &vertices, indices: &indices, quality: quality, layer: layer, isLeft: true)
        appendSleeve(to: &vertices, indices: &indices, quality: quality, layer: layer, isLeft: false)
        
        return meshBuilder.buildClothMesh(vertices: vertices, indices: indices, group: layer)
    }
    
    /// 添加袖子网格
    private func appendSleeve(to vertices: inout [ClothVertex], indices: inout [UInt32], quality: QualityLevel, layer: MeshGroup, isLeft: Bool) {
        let baseIndex = UInt32(vertices.count)
        let resolution = quality.clothResolution / 2
        let side: Float = isLeft ? 1 : -1
        let layerIndex: UInt32 = layer == .innerRobe ? 0 : 1
        let layerOffset: Float = layer == .innerRobe ? 0.01 : 0.025
        
        // 汉服广袖参数
        let sleeveLength: Float = 0.35 * appearance.sleeveScale
        let shoulderRadius: Float = 0.05 + layerOffset
        let cuffRadius: Float = (layer == .outerRobe ? 0.15 : 0.08) * appearance.sleeveScale
        
        let shoulderPos = SIMD3<Float>(side * 0.2, 0.3, 0)
        
        for row in 0...resolution {
            let t = Float(row) / Float(resolution)
            let radius = mix(shoulderRadius, cuffRadius, t: t)
            let sleevePos = shoulderPos + SIMD3<Float>(side * 0.15 * t, -sleeveLength * t, 0.05 * t)
            
            for col in 0...resolution {
                let angle = Float(col) / Float(resolution) * Float.pi * 2
                
                let x = sleevePos.x + cos(angle) * radius * 0.5
                let y = sleevePos.y
                let z = sleevePos.z + sin(angle) * radius
                
                let normal = normalize(SIMD3<Float>(cos(angle), 0, sin(angle)))
                let particleIdx = baseIndex + UInt32(row * (resolution + 1) + col)
                
                let vertex = ClothVertex(
                    position: SIMD3<Float>(x, y, z),
                    normal: normal,
                    uv: SIMD2<Float>(Float(col) / Float(resolution), t),
                    layer: layerIndex,
                    particleIndex: particleIdx
                )
                vertices.append(vertex)
            }
        }
        
        // 生成袖子索引
        for row in 0..<resolution {
            for col in 0..<resolution {
                let current = baseIndex + UInt32(row * (resolution + 1) + col)
                let next = current + UInt32(resolution + 1)
                
                indices.append(contentsOf: [current, next, current + 1])
                indices.append(contentsOf: [current + 1, next, next + 1])
            }
        }
    }

    
    // MARK: - Ornaments Mesh Generation
    
    /// 生成饰品网格 - 发簪、耳环等
    public func generateOrnamentsMesh(quality: QualityLevel) -> MeshData? {
        var vertices: [CharacterVertex] = []
        var indices: [UInt32] = []
        
        // 发簪
        appendHairpin(to: &vertices, indices: &indices, quality: quality)
        
        // 耳环
        appendEarrings(to: &vertices, indices: &indices, quality: quality)
        
        // 项链/璎珞
        appendNecklace(to: &vertices, indices: &indices, quality: quality)
        
        return meshBuilder.buildCharacterMesh(vertices: vertices, indices: indices, group: .ornaments)
    }
    
    /// 添加发簪
    private func appendHairpin(to vertices: inout [CharacterVertex], indices: inout [UInt32], quality: QualityLevel) {
        let baseIndex = UInt32(vertices.count)
        let subdivisions = max(8, quality.faceSubdivisions / 4)
        
        // 发簪参数 (玉簪风格)
        let pinLength: Float = 0.12
        let pinRadius: Float = 0.004
        let headRadius: Float = 0.015
        let pinCenter = SIMD3<Float>(0.03, 0.72, -0.02)
        let pinDirection = normalize(SIMD3<Float>(0.3, 0.1, -0.9))
        
        // 簪身 (圆柱)
        for seg in 0...subdivisions {
            let t = Float(seg) / Float(subdivisions)
            let pos = pinCenter + pinDirection * pinLength * t
            
            for ring in 0...8 {
                let angle = Float(ring) / 8 * Float.pi * 2
                let perpendicular = normalize(cross(pinDirection, SIMD3<Float>(0, 1, 0)))
                let perpendicular2 = cross(pinDirection, perpendicular)
                
                let offset = perpendicular * cos(angle) * pinRadius + perpendicular2 * sin(angle) * pinRadius
                let vertPos = pos + offset
                let normal = normalize(offset)
                
                let vertex = CharacterVertex(
                    position: vertPos,
                    normal: normal,
                    tangent: SIMD4<Float>(pinDirection, 1),
                    uv: SIMD2<Float>(Float(ring) / 8, t),
                    boneIndices: SIMD4<UInt32>(0, 0, 0, 0),  // 绑定到头部骨骼
                    boneWeights: SIMD4<Float>(1, 0, 0, 0)
                )
                vertices.append(vertex)
            }
        }
        
        // 簪身索引
        for seg in 0..<subdivisions {
            for ring in 0..<8 {
                let current = baseIndex + UInt32(seg * 9 + ring)
                let next = current + 9
                
                indices.append(contentsOf: [current, next, current + 1])
                indices.append(contentsOf: [current + 1, next, next + 1])
            }
        }
        
        // 簪头 (球形装饰)
        let headBaseIndex = UInt32(vertices.count)
        let headCenter = pinCenter
        
        for lat in 0...subdivisions / 2 {
            let theta = Float(lat) / Float(subdivisions / 2) * Float.pi
            for lon in 0...subdivisions / 2 {
                let phi = Float(lon) / Float(subdivisions / 2) * Float.pi * 2
                
                let pos = headCenter + SIMD3<Float>(
                    sin(theta) * cos(phi) * headRadius,
                    sin(theta) * sin(phi) * headRadius,
                    cos(theta) * headRadius
                )
                let normal = normalize(pos - headCenter)
                
                let vertex = CharacterVertex(
                    position: pos,
                    normal: normal,
                    tangent: SIMD4<Float>(1, 0, 0, 1),
                    uv: SIMD2<Float>(Float(lon) / Float(subdivisions / 2), Float(lat) / Float(subdivisions / 2)),
                    boneIndices: SIMD4<UInt32>(0, 0, 0, 0),
                    boneWeights: SIMD4<Float>(1, 0, 0, 0)
                )
                vertices.append(vertex)
            }
        }
        
        // 簪头索引
        let headSubdiv = subdivisions / 2
        for lat in 0..<headSubdiv {
            for lon in 0..<headSubdiv {
                let current = headBaseIndex + UInt32(lat * (headSubdiv + 1) + lon)
                let next = current + UInt32(headSubdiv + 1)
                
                indices.append(contentsOf: [current, next, current + 1])
                indices.append(contentsOf: [current + 1, next, next + 1])
            }
        }
    }
    
    /// 添加耳环
    private func appendEarrings(to vertices: inout [CharacterVertex], indices: inout [UInt32], quality: QualityLevel) {
        // 左右耳环
        for isLeft in [true, false] {
            let baseIndex = UInt32(vertices.count)
            let side: Float = isLeft ? 1 : -1
            let earPos = SIMD3<Float>(side * 0.08, 0.52, 0.00)
            let ringRadius: Float = 0.012
            let tubeRadius: Float = 0.002
            let segments = max(12, quality.faceSubdivisions / 3)
            
            // 环形耳环 (torus)
            for seg in 0...segments {
                let theta = Float(seg) / Float(segments) * Float.pi * 2
                let ringCenter = earPos + SIMD3<Float>(0, -ringRadius * sin(theta), ringRadius * cos(theta))
                
                for tube in 0...8 {
                    let phi = Float(tube) / 8 * Float.pi * 2
                    let tubeOffset = SIMD3<Float>(
                        cos(phi) * tubeRadius,
                        sin(phi) * tubeRadius * cos(theta),
                        sin(phi) * tubeRadius * sin(theta)
                    )
                    
                    let pos = ringCenter + tubeOffset
                    let normal = normalize(tubeOffset)
                    
                    let vertex = CharacterVertex(
                        position: pos,
                        normal: normal,
                        tangent: SIMD4<Float>(0, -cos(theta), -sin(theta), 1),
                        uv: SIMD2<Float>(Float(seg) / Float(segments), Float(tube) / 8),
                        boneIndices: SIMD4<UInt32>(0, 0, 0, 0),
                        boneWeights: SIMD4<Float>(1, 0, 0, 0)
                    )
                    vertices.append(vertex)
                }
            }
            
            // 耳环索引
            for seg in 0..<segments {
                for tube in 0..<8 {
                    let current = baseIndex + UInt32(seg * 9 + tube)
                    let next = current + 9
                    
                    indices.append(contentsOf: [current, next, current + 1])
                    indices.append(contentsOf: [current + 1, next, next + 1])
                }
            }
        }
    }
    
    /// 添加项链/璎珞
    private func appendNecklace(to vertices: inout [CharacterVertex], indices: inout [UInt32], quality: QualityLevel) {
        let beadCount = max(12, quality.faceSubdivisions / 2)
        let beadRadius: Float = 0.006
        let necklaceRadius: Float = 0.12
        let neckY: Float = 0.34
        
        // 珠子
        for beadIdx in 0..<beadCount {
            let beadBaseIndex = UInt32(vertices.count)
            let angle = Float(beadIdx) / Float(beadCount) * Float.pi + Float.pi / 2
            let beadCenter = SIMD3<Float>(
                sin(angle) * necklaceRadius,
                neckY - abs(cos(angle)) * 0.03,
                cos(angle) * 0.05 + 0.02
            )
            
            // 小球体
            for lat in 0...4 {
                let theta = Float(lat) / 4 * Float.pi
                for lon in 0...4 {
                    let phi = Float(lon) / 4 * Float.pi * 2
                    
                    let pos = beadCenter + SIMD3<Float>(
                        sin(theta) * cos(phi) * beadRadius,
                        cos(theta) * beadRadius,
                        sin(theta) * sin(phi) * beadRadius
                    )
                    let normal = normalize(pos - beadCenter)
                    
                    let vertex = CharacterVertex(
                        position: pos,
                        normal: normal,
                        tangent: SIMD4<Float>(1, 0, 0, 1),
                        uv: SIMD2<Float>(Float(lon) / 4, Float(lat) / 4),
                        boneIndices: SIMD4<UInt32>(3, 0, 0, 0),  // 绑定到颈部骨骼
                        boneWeights: SIMD4<Float>(1, 0, 0, 0)
                    )
                    vertices.append(vertex)
                }
            }
            
            // 珠子索引
            for lat in 0..<4 {
                for lon in 0..<4 {
                    let current = beadBaseIndex + UInt32(lat * 5 + lon)
                    let next = current + 5
                    
                    indices.append(contentsOf: [current, next, current + 1])
                    indices.append(contentsOf: [current + 1, next, next + 1])
                }
            }
        }
    }
    
    // MARK: - Utility Functions
    
    /// 线性插值
    private func mix(_ a: Float, _ b: Float, t: Float) -> Float {
        return a + (b - a) * t
    }

    private func deterministicFloat(_ index: Int, salt: UInt32) -> Float {
        var x = UInt32(truncatingIfNeeded: index)
        x = x &* 747796405 &+ 2891336453 &+ salt &* 1013904223
        x = ((x >> ((x >> 28) + 4)) ^ x) &* 277803737
        x = (x >> 22) ^ x
        return Float(x & 0x00FF_FFFF) / Float(0x00FF_FFFF)
    }
}
