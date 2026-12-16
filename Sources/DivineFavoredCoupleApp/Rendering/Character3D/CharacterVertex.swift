// CharacterVertex.swift
// 3D 角色顶点数据结构
// Requirements: 1.1, 1.2

import Metal
import simd

// MARK: - Character Vertex (皮肤/身体)

/// 角色顶点结构
/// 用于皮肤和身体网格渲染
public struct CharacterVertex: Sendable {
    /// The packed stream uses the fourth word of the 16-byte position slot from v3 onward.
    /// Read that word directly from the bytes, never through Swift SIMD3 padding.
    static let occlusionOffset = 3 * MemoryLayout<Float>.stride
    /// Signed displacement in metres along cross(tangent, normal). A value of
    /// zero selects ordinary triangles, including the broad hair cards.
    static let strandOffset = MemoryLayout<CharacterVertex>.offset(of: \.normal)! + 3 * MemoryLayout<Float>.stride
    static let uvOffset = MemoryLayout<CharacterVertex>.offset(of: \.uv)!
    static let lidOffset = MemoryLayout<CharacterVertex>.offset(of: \.lidMicrometres)!

    /// 位置 (12 bytes)
    public var position: SIMD3<Float>
    /// 法线 (12 bytes)
    public var normal: SIMD3<Float>
    /// 切线 (16 bytes, w = handedness)
    public var tangent: SIMD4<Float>
    /// UV 坐标 (8 bytes)
    public var uv: SIMD2<Float>
    /// V4 stores the closed shape's XYZ displacement and the forward correction at half closure.
    /// Both are in the same bind space as position, in signed micrometres.
    public var lidMicrometres: SIMD4<Int16> = .zero
    /// 骨骼索引 (16 bytes, 最多 4 个骨骼)
    public var boneIndices: SIMD4<UInt32>
    /// 骨骼权重 (16 bytes, 对应 4 个骨骼)
    public var boneWeights: SIMD4<Float>
    
    public init(
        position: SIMD3<Float> = .zero,
        normal: SIMD3<Float> = SIMD3<Float>(0, 1, 0),
        tangent: SIMD4<Float> = SIMD4<Float>(1, 0, 0, 1),
        uv: SIMD2<Float> = .zero,
        boneIndices: SIMD4<UInt32> = .zero,
        boneWeights: SIMD4<Float> = SIMD4<Float>(1, 0, 0, 0)
    ) {
        self.position = position
        self.normal = normal
        self.tangent = tangent
        self.uv = uv
        self.boneIndices = boneIndices
        self.boneWeights = boneWeights
    }
    
    /// Metal 顶点描述符
    public static var vertexDescriptor: MTLVertexDescriptor {
        let descriptor = MTLVertexDescriptor()
        
        // Position (attribute 0)
        descriptor.attributes[0].format = .float3
        descriptor.attributes[0].offset = MemoryLayout<CharacterVertex>.offset(of: \.position)!
        descriptor.attributes[0].bufferIndex = 0
        descriptor.attributes[7].format = .float
        descriptor.attributes[7].offset = occlusionOffset
        descriptor.attributes[7].bufferIndex = 0
        
        // Normal (attribute 1)
        descriptor.attributes[1].format = .float3
        descriptor.attributes[1].offset = MemoryLayout<CharacterVertex>.offset(of: \.normal)!
        descriptor.attributes[1].bufferIndex = 0
        descriptor.attributes[8].format = .float
        descriptor.attributes[8].offset = strandOffset
        descriptor.attributes[8].bufferIndex = 0
        
        // Tangent (attribute 2)
        descriptor.attributes[2].format = .float4
        descriptor.attributes[2].offset = MemoryLayout<CharacterVertex>.offset(of: \.tangent)!
        descriptor.attributes[2].bufferIndex = 0
        
        // UV (attribute 3)
        descriptor.attributes[3].format = .float2
        descriptor.attributes[3].offset = uvOffset
        descriptor.attributes[3].bufferIndex = 0
        descriptor.attributes[6].format = .short4
        descriptor.attributes[6].offset = lidOffset
        descriptor.attributes[6].bufferIndex = 0
        
        // Bone Indices (attribute 4)
        descriptor.attributes[4].format = .uint4
        descriptor.attributes[4].offset = MemoryLayout<CharacterVertex>.offset(of: \.boneIndices)!
        descriptor.attributes[4].bufferIndex = 0
        
        // Bone Weights (attribute 5)
        descriptor.attributes[5].format = .float4
        descriptor.attributes[5].offset = MemoryLayout<CharacterVertex>.offset(of: \.boneWeights)!
        descriptor.attributes[5].bufferIndex = 0
        
        // Layout
        descriptor.layouts[0].stride = MemoryLayout<CharacterVertex>.stride
        descriptor.layouts[0].stepRate = 1
        descriptor.layouts[0].stepFunction = .perVertex
        
        return descriptor
    }
    
    /// 顶点大小 (bytes)
    public static var stride: Int {
        MemoryLayout<CharacterVertex>.stride
    }
}


// MARK: - Hair Vertex (头发)

/// 头发顶点结构
/// 用于头发网格渲染，支持各向异性高光
public struct HairVertex: Sendable {
    /// 位置 (12 bytes)
    public var position: SIMD3<Float>
    /// 头发方向 (12 bytes, 用于各向异性高光)
    public var direction: SIMD3<Float>
    /// UV 坐标 (8 bytes)
    public var uv: SIMD2<Float>
    /// 发丝 ID (4 bytes, 用于实例化)
    public var strandId: UInt32
    /// 沿发丝的参数 (4 bytes, 0=发根, 1=发梢)
    public var strandParam: Float
    
    public init(
        position: SIMD3<Float> = .zero,
        direction: SIMD3<Float> = SIMD3<Float>(0, -1, 0),
        uv: SIMD2<Float> = .zero,
        strandId: UInt32 = 0,
        strandParam: Float = 0
    ) {
        self.position = position
        self.direction = direction
        self.uv = uv
        self.strandId = strandId
        self.strandParam = strandParam
    }
    
    /// Metal 顶点描述符
    public static var vertexDescriptor: MTLVertexDescriptor {
        let descriptor = MTLVertexDescriptor()
        
        // Position (attribute 0)
        descriptor.attributes[0].format = .float3
        descriptor.attributes[0].offset = MemoryLayout<HairVertex>.offset(of: \.position)!
        descriptor.attributes[0].bufferIndex = 0
        
        // Direction (attribute 1)
        descriptor.attributes[1].format = .float3
        descriptor.attributes[1].offset = MemoryLayout<HairVertex>.offset(of: \.direction)!
        descriptor.attributes[1].bufferIndex = 0
        
        // UV (attribute 2)
        descriptor.attributes[2].format = .float2
        descriptor.attributes[2].offset = MemoryLayout<HairVertex>.offset(of: \.uv)!
        descriptor.attributes[2].bufferIndex = 0
        
        // Strand ID (attribute 3)
        descriptor.attributes[3].format = .uint
        descriptor.attributes[3].offset = MemoryLayout<HairVertex>.offset(of: \.strandId)!
        descriptor.attributes[3].bufferIndex = 0
        
        // Strand Param (attribute 4)
        descriptor.attributes[4].format = .float
        descriptor.attributes[4].offset = MemoryLayout<HairVertex>.offset(of: \.strandParam)!
        descriptor.attributes[4].bufferIndex = 0
        
        // Layout
        descriptor.layouts[0].stride = MemoryLayout<HairVertex>.stride
        descriptor.layouts[0].stepRate = 1
        descriptor.layouts[0].stepFunction = .perVertex
        
        return descriptor
    }
    
    /// 顶点大小 (bytes)
    public static var stride: Int {
        MemoryLayout<HairVertex>.stride
    }
}

// MARK: - Cloth Vertex (衣物)

/// 衣物顶点结构
/// 用于汉服等布料网格渲染
public struct ClothVertex: Sendable {
    /// 位置 (12 bytes)
    public var position: SIMD3<Float>
    /// 法线 (12 bytes)
    public var normal: SIMD3<Float>
    /// UV 坐标 (8 bytes)
    public var uv: SIMD2<Float>
    /// 衣物层级 (4 bytes, 0=内衣, 1=外袍)
    public var layer: UInt32
    /// 物理粒子索引 (4 bytes, 用于布料模拟)
    public var particleIndex: UInt32
    
    public init(
        position: SIMD3<Float> = .zero,
        normal: SIMD3<Float> = SIMD3<Float>(0, 0, 1),
        uv: SIMD2<Float> = .zero,
        layer: UInt32 = 0,
        particleIndex: UInt32 = 0
    ) {
        self.position = position
        self.normal = normal
        self.uv = uv
        self.layer = layer
        self.particleIndex = particleIndex
    }
    
    /// Metal 顶点描述符
    public static var vertexDescriptor: MTLVertexDescriptor {
        let descriptor = MTLVertexDescriptor()
        
        // Position (attribute 0)
        descriptor.attributes[0].format = .float3
        descriptor.attributes[0].offset = MemoryLayout<ClothVertex>.offset(of: \.position)!
        descriptor.attributes[0].bufferIndex = 0
        
        // Normal (attribute 1)
        descriptor.attributes[1].format = .float3
        descriptor.attributes[1].offset = MemoryLayout<ClothVertex>.offset(of: \.normal)!
        descriptor.attributes[1].bufferIndex = 0
        
        // UV (attribute 2)
        descriptor.attributes[2].format = .float2
        descriptor.attributes[2].offset = MemoryLayout<ClothVertex>.offset(of: \.uv)!
        descriptor.attributes[2].bufferIndex = 0
        
        // Layer (attribute 3)
        descriptor.attributes[3].format = .uint
        descriptor.attributes[3].offset = MemoryLayout<ClothVertex>.offset(of: \.layer)!
        descriptor.attributes[3].bufferIndex = 0
        
        // Particle Index (attribute 4)
        descriptor.attributes[4].format = .uint
        descriptor.attributes[4].offset = MemoryLayout<ClothVertex>.offset(of: \.particleIndex)!
        descriptor.attributes[4].bufferIndex = 0
        
        // Layout
        descriptor.layouts[0].stride = MemoryLayout<ClothVertex>.stride
        descriptor.layouts[0].stepRate = 1
        descriptor.layouts[0].stepFunction = .perVertex
        
        return descriptor
    }
    
    /// 顶点大小 (bytes)
    public static var stride: Int {
        MemoryLayout<ClothVertex>.stride
    }
}
