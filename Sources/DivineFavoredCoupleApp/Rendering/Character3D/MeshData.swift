// MeshData.swift
// 网格数据结构
// Requirements: 1.2

import Metal
import simd

// MARK: - Mesh Group

/// 网格组类型
public enum MeshGroup: String, CaseIterable, Sendable, Decodable {
    case face       // 面部
    case body       // 身体
    case hair       // 头发
    case innerRobe  // 内衣
    case outerRobe  // 外袍
    case ornaments  // 饰品（发簪、耳环等）
}

// MARK: - Mesh Submesh

/// DCC 导出的稳定分件和材质范围
public struct MeshSubmesh: Equatable, Sendable {
    public let id: String
    public let partId: String
    public let semantic: String
    public let materialId: String
    public let sourcePrimPath: String
    public let indexStart: Int
    public let indexCount: Int

    public init(
        id: String,
        partId: String,
        semantic: String,
        materialId: String,
        sourcePrimPath: String,
        indexStart: Int,
        indexCount: Int
    ) {
        self.id = id
        self.partId = partId
        self.semantic = semantic
        self.materialId = materialId
        self.sourcePrimPath = sourcePrimPath
        self.indexStart = indexStart
        self.indexCount = indexCount
    }
}

// MARK: - Mesh Data

/// 网格数据
/// 封装 Metal 缓冲区和顶点/索引信息
public final class MeshData: @unchecked Sendable {
    /// 顶点缓冲区
    public let vertices: MTLBuffer
    /// 法线缓冲区 (可选，某些网格类型内置法线)
    public let normals: MTLBuffer?
    /// 切线缓冲区 (可选)
    public let tangents: MTLBuffer?
    /// UV 缓冲区 (可选，某些网格类型内置 UV)
    public let uvs: MTLBuffer?
    /// 索引缓冲区
    public let indices: MTLBuffer
    /// 顶点数量
    public let vertexCount: Int
    /// 索引数量
    public let indexCount: Int
    /// 骨骼权重缓冲区 (可选)
    public let boneWeights: MTLBuffer?
    /// 骨骼索引缓冲区 (可选)
    public let boneIndices: MTLBuffer?
    /// 网格组类型
    public let group: MeshGroup
    /// LOD 等级 (0=最高质量)
    public let lodLevel: Int
    /// 组内稳定分件和材质范围
    public let submeshes: [MeshSubmesh]
    
    public init(
        vertices: MTLBuffer,
        normals: MTLBuffer? = nil,
        tangents: MTLBuffer? = nil,
        uvs: MTLBuffer? = nil,
        indices: MTLBuffer,
        vertexCount: Int,
        indexCount: Int,
        boneWeights: MTLBuffer? = nil,
        boneIndices: MTLBuffer? = nil,
        group: MeshGroup,
        lodLevel: Int = 0,
        submeshes: [MeshSubmesh] = []
    ) {
        self.vertices = vertices
        self.normals = normals
        self.tangents = tangents
        self.uvs = uvs
        self.indices = indices
        self.vertexCount = vertexCount
        self.indexCount = indexCount
        self.boneWeights = boneWeights
        self.boneIndices = boneIndices
        self.group = group
        self.lodLevel = lodLevel
        self.submeshes = submeshes
    }
}

// MARK: - Character Mesh Collection

/// 角色网格集合
/// 包含所有网格组的数据
public final class CharacterMeshCollection: @unchecked Sendable {
    /// 各网格组的数据
    public private(set) var meshes: [MeshGroup: MeshData] = [:]
    /// LOD 等级
    public let lodLevel: Int
    /// 总顶点数
    public var totalVertexCount: Int {
        var seen = Set<ObjectIdentifier>()
        return meshes.values.reduce(0) { count, mesh in
            count + (seen.insert(ObjectIdentifier(mesh.vertices)).inserted ? mesh.vertexCount : 0)
        }
    }
    /// 总索引数
    public var totalIndexCount: Int {
        meshes.values.reduce(0) { count, mesh in
            count + (mesh.submeshes.isEmpty ? mesh.indexCount : mesh.submeshes.reduce(0) { $0 + $1.indexCount })
        }
    }
    
    public init(lodLevel: Int = 0) {
        self.lodLevel = lodLevel
    }
    
    /// 添加网格数据
    public func addMesh(_ mesh: MeshData) {
        meshes[mesh.group] = mesh
    }
    
    /// 获取指定组的网格
    public func getMesh(_ group: MeshGroup) -> MeshData? {
        meshes[group]
    }
    
    /// 检查是否包含所有必需的网格组
    public var isComplete: Bool {
        MeshGroup.allCases.allSatisfy { meshes[$0] != nil }
    }
    
    /// 缺失的网格组
    public var missingGroups: [MeshGroup] {
        MeshGroup.allCases.filter { meshes[$0] == nil }
    }
}

// MARK: - Mesh Builder Helper

/// 网格构建辅助类
public final class MeshBuilder {
    private let device: MTLDevice
    
    public init(device: MTLDevice) {
        self.device = device
    }
    
    /// 从 CharacterVertex 数组创建网格数据
    public func buildCharacterMesh(
        vertices: [CharacterVertex],
        indices: [UInt32],
        group: MeshGroup,
        lodLevel: Int = 0,
        submeshes: [MeshSubmesh] = []
    ) -> MeshData? {
        guard !vertices.isEmpty, !indices.isEmpty else { return nil }
        
        guard let vertexBuffer = device.makeBuffer(
            bytes: vertices,
            length: vertices.count * CharacterVertex.stride,
            options: .storageModeShared
        ) else { return nil }
        
        guard let indexBuffer = device.makeBuffer(
            bytes: indices,
            length: indices.count * MemoryLayout<UInt32>.stride,
            options: .storageModeShared
        ) else { return nil }
        
        return MeshData(
            vertices: vertexBuffer,
            indices: indexBuffer,
            vertexCount: vertices.count,
            indexCount: indices.count,
            group: group,
            lodLevel: lodLevel,
            submeshes: submeshes
        )
    }
    
    /// 从 HairVertex 数组创建网格数据
    public func buildHairMesh(
        vertices: [HairVertex],
        indices: [UInt32],
        lodLevel: Int = 0
    ) -> MeshData? {
        guard !vertices.isEmpty, !indices.isEmpty else { return nil }
        
        guard let vertexBuffer = device.makeBuffer(
            bytes: vertices,
            length: vertices.count * HairVertex.stride,
            options: .storageModeShared
        ) else { return nil }
        
        guard let indexBuffer = device.makeBuffer(
            bytes: indices,
            length: indices.count * MemoryLayout<UInt32>.stride,
            options: .storageModeShared
        ) else { return nil }
        
        return MeshData(
            vertices: vertexBuffer,
            indices: indexBuffer,
            vertexCount: vertices.count,
            indexCount: indices.count,
            group: .hair,
            lodLevel: lodLevel
        )
    }
    
    /// 从 ClothVertex 数组创建网格数据
    public func buildClothMesh(
        vertices: [ClothVertex],
        indices: [UInt32],
        group: MeshGroup,
        lodLevel: Int = 0
    ) -> MeshData? {
        guard !vertices.isEmpty, !indices.isEmpty else { return nil }
        guard group == .innerRobe || group == .outerRobe else { return nil }
        
        guard let vertexBuffer = device.makeBuffer(
            bytes: vertices,
            length: vertices.count * ClothVertex.stride,
            options: .storageModeShared
        ) else { return nil }
        
        guard let indexBuffer = device.makeBuffer(
            bytes: indices,
            length: indices.count * MemoryLayout<UInt32>.stride,
            options: .storageModeShared
        ) else { return nil }
        
        return MeshData(
            vertices: vertexBuffer,
            indices: indexBuffer,
            vertexCount: vertices.count,
            indexCount: indices.count,
            group: group,
            lodLevel: lodLevel
        )
    }
}
