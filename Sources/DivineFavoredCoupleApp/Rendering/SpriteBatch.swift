// SpriteBatch.swift
// 精灵批量渲染器
// Requirements: 1.1, 2.1

import Foundation
import Metal
import simd

// MARK: - Sprite Vertex

/// 精灵顶点结构（与 Shaders.metal 中的 SpriteVertexIn 对应）
public struct SpriteVertex {
    var position: SIMD2<Float>   // 位置
    var texCoord: SIMD2<Float>   // 纹理坐标
    var color: SIMD4<Float>      // 颜色（RGBA）
    
    public init(position: SIMD2<Float>, texCoord: SIMD2<Float>, color: SIMD4<Float> = SIMD4<Float>(1, 1, 1, 1)) {
        self.position = position
        self.texCoord = texCoord
        self.color = color
    }
    
    /// 顶点描述符
    public static var vertexDescriptor: MTLVertexDescriptor {
        let descriptor = MTLVertexDescriptor()
        
        // position
        descriptor.attributes[0].format = .float2
        descriptor.attributes[0].offset = 0
        descriptor.attributes[0].bufferIndex = 0
        
        // texCoord
        descriptor.attributes[1].format = .float2
        descriptor.attributes[1].offset = MemoryLayout<SIMD2<Float>>.stride
        descriptor.attributes[1].bufferIndex = 0
        
        // color
        descriptor.attributes[2].format = .float4
        descriptor.attributes[2].offset = MemoryLayout<SIMD2<Float>>.stride * 2
        descriptor.attributes[2].bufferIndex = 0
        
        // layout
        descriptor.layouts[0].stride = MemoryLayout<SpriteVertex>.stride
        descriptor.layouts[0].stepRate = 1
        descriptor.layouts[0].stepFunction = .perVertex
        
        return descriptor
    }
}

// MARK: - Sprite Uniforms

/// 精灵统一变量（与 Shaders.metal 中的 SpriteUniforms 对应）
public struct SpriteUniforms {
    var projectionMatrix: simd_float4x4
    var cameraOffset: SIMD2<Float>
    var cameraZoom: Float
    var time: Float
    
    public init(
        projectionMatrix: simd_float4x4 = matrix_identity_float4x4,
        cameraOffset: SIMD2<Float> = .zero,
        cameraZoom: Float = 1.0,
        time: Float = 0
    ) {
        self.projectionMatrix = projectionMatrix
        self.cameraOffset = cameraOffset
        self.cameraZoom = cameraZoom
        self.time = time
    }
    
    /// 创建正交投影矩阵
    public static func orthographicProjection(width: Float, height: Float) -> simd_float4x4 {
        let left: Float = 0
        let right: Float = width
        let bottom: Float = height
        let top: Float = 0
        let near: Float = -1
        let far: Float = 1
        
        let sx = 2 / (right - left)
        let sy = 2 / (top - bottom)
        let sz = 1 / (far - near)
        let tx = -(right + left) / (right - left)
        let ty = -(top + bottom) / (top - bottom)
        let tz = -near / (far - near)
        
        return simd_float4x4(columns: (
            SIMD4<Float>(sx, 0, 0, 0),
            SIMD4<Float>(0, sy, 0, 0),
            SIMD4<Float>(0, 0, sz, 0),
            SIMD4<Float>(tx, ty, tz, 1)
        ))
    }
}

// MARK: - Sprite Batch

/// 精灵批量渲染器
/// 收集多个精灵的顶点数据，一次性提交给 GPU
public final class SpriteBatch {
    
    /// 最大精灵数量
    public static let maxSprites = 10000
    
    /// 每个精灵的顶点数
    private static let verticesPerSprite = 4
    
    /// 每个精灵的索引数
    private static let indicesPerSprite = 6
    
    /// Metal 设备
    private let device: MTLDevice
    
    /// 顶点缓冲
    private var vertexBuffer: MTLBuffer?
    
    /// 索引缓冲
    private var indexBuffer: MTLBuffer?
    
    /// 顶点数据
    private var vertices: [SpriteVertex] = []
    
    /// 当前精灵总数（跨纹理）
    private var spriteCount: Int = 0
    
    /// 是否正在批处理
    private var isBatching: Bool = false
    
    /// 纹理分桶（保持插入顺序，便于稳定渲染）
    private struct Bucket {
        var texture: MTLTexture
        var vertices: [SpriteVertex] = []
        var spriteCount: Int = 0
    }
    private var buckets: [ObjectIdentifier: Bucket] = [:]
    private var bucketOrder: [ObjectIdentifier] = []
    
    /// 采样器状态
    private var samplerState: MTLSamplerState?
    
    public init(device: MTLDevice) {
        self.device = device
        setupBuffers()
        setupSampler()
    }
    
    // MARK: - Setup
    
    private func setupBuffers() {
        // 预分配顶点缓冲
        let vertexBufferSize = Self.maxSprites * Self.verticesPerSprite * MemoryLayout<SpriteVertex>.stride
        vertexBuffer = device.makeBuffer(length: vertexBufferSize, options: .storageModeShared)
        
        // 创建索引缓冲（静态，因为索引模式固定）
        var indices = [UInt16]()
        indices.reserveCapacity(Self.maxSprites * Self.indicesPerSprite)
        
        for i in 0..<Self.maxSprites {
            let base = UInt16(i * Self.verticesPerSprite)
            // 两个三角形组成一个四边形
            // 0 -- 1
            // |  / |
            // 2 -- 3
            indices.append(base + 0)
            indices.append(base + 1)
            indices.append(base + 2)
            indices.append(base + 1)
            indices.append(base + 3)
            indices.append(base + 2)
        }
        
        indexBuffer = device.makeBuffer(
            bytes: indices,
            length: indices.count * MemoryLayout<UInt16>.stride,
            options: .storageModeShared
        )
    }
    
    private func setupSampler() {
        let descriptor = MTLSamplerDescriptor()
        descriptor.minFilter = .linear
        descriptor.magFilter = .linear
        descriptor.mipFilter = .notMipmapped
        descriptor.sAddressMode = .clampToEdge
        descriptor.tAddressMode = .clampToEdge
        samplerState = device.makeSamplerState(descriptor: descriptor)
    }
    
    // MARK: - Public Methods
    
    /// 开始批处理
    public func begin() {
        vertices.removeAll(keepingCapacity: true) // legacy buffer (not used for multi-texture draw)
        spriteCount = 0
        buckets.removeAll(keepingCapacity: true)
        bucketOrder.removeAll(keepingCapacity: true)
        isBatching = true
    }
    
    /// 绘制精灵
    /// - Parameters:
    ///   - texture: 纹理
    ///   - position: 位置（左上角）
    ///   - size: 大小
    ///   - color: 颜色
    ///   - srcRect: 源矩形（纹理坐标，0-1）
    public func draw(
        texture: MTLTexture,
        position: SIMD2<Float>,
        size: SIMD2<Float>,
        color: SIMD4<Float> = SIMD4<Float>(1, 1, 1, 1),
        srcRect: (x: Float, y: Float, w: Float, h: Float) = (0, 0, 1, 1)
    ) {
        guard isBatching, spriteCount < Self.maxSprites else { return }
        
        // 计算四个顶点
        let x = position.x
        let y = position.y
        let w = size.x
        let h = size.y
        
        let u0 = srcRect.x
        let v0 = srcRect.y
        let u1 = srcRect.x + srcRect.w
        let v1 = srcRect.y + srcRect.h
        
        let key = ObjectIdentifier(texture)
        if buckets[key] == nil {
            bucketOrder.append(key)
            buckets[key] = Bucket(texture: texture, vertices: [], spriteCount: 0)
        }
        guard var bucket = buckets[key] else { return }

        // 左上
        bucket.vertices.append(SpriteVertex(
            position: SIMD2<Float>(x, y),
            texCoord: SIMD2<Float>(u0, v0),
            color: color
        ))
        
        // 右上
        bucket.vertices.append(SpriteVertex(
            position: SIMD2<Float>(x + w, y),
            texCoord: SIMD2<Float>(u1, v0),
            color: color
        ))
        
        // 左下
        bucket.vertices.append(SpriteVertex(
            position: SIMD2<Float>(x, y + h),
            texCoord: SIMD2<Float>(u0, v1),
            color: color
        ))
        
        // 右下
        bucket.vertices.append(SpriteVertex(
            position: SIMD2<Float>(x + w, y + h),
            texCoord: SIMD2<Float>(u1, v1),
            color: color
        ))

        bucket.spriteCount += 1
        buckets[key] = bucket
        spriteCount += 1
    }
    
    /// 绘制精灵（带旋转）
    public func drawRotated(
        texture: MTLTexture,
        position: SIMD2<Float>,
        size: SIMD2<Float>,
        rotation: Float,
        origin: SIMD2<Float> = SIMD2<Float>(0.5, 0.5),
        color: SIMD4<Float> = SIMD4<Float>(1, 1, 1, 1)
    ) {
        guard isBatching, spriteCount < Self.maxSprites else { return }

        let key = ObjectIdentifier(texture)
        if buckets[key] == nil {
            bucketOrder.append(key)
            buckets[key] = Bucket(texture: texture, vertices: [], spriteCount: 0)
        }
        guard var bucket = buckets[key] else { return }
        
        let cos_r = cos(rotation)
        let sin_r = sin(rotation)
        
        // 原点偏移
        let ox = origin.x * size.x
        let oy = origin.y * size.y
        
        // 四个角相对于原点的位置
        let corners: [(Float, Float)] = [
            (-ox, -oy),           // 左上
            (size.x - ox, -oy),   // 右上
            (-ox, size.y - oy),   // 左下
            (size.x - ox, size.y - oy)  // 右下
        ]
        
        let texCoords: [(Float, Float)] = [
            (0, 0), (1, 0), (0, 1), (1, 1)
        ]
        
        for i in 0..<4 {
            let (cx, cy) = corners[i]
            // 旋转
            let rx = cx * cos_r - cy * sin_r
            let ry = cx * sin_r + cy * cos_r
            // 平移到最终位置
            let fx = position.x + ox + rx
            let fy = position.y + oy + ry
            
            bucket.vertices.append(SpriteVertex(
                position: SIMD2<Float>(fx, fy),
                texCoord: SIMD2<Float>(texCoords[i].0, texCoords[i].1),
                color: color
            ))
        }

        bucket.spriteCount += 1
        buckets[key] = bucket
        spriteCount += 1
    }
    
    /// 结束批处理并渲染
    /// - Parameters:
    ///   - encoder: 渲染命令编码器
    ///   - pipelineState: 渲染管线状态
    ///   - uniforms: 统一变量
    public func end(
        encoder: MTLRenderCommandEncoder,
        pipelineState: MTLRenderPipelineState,
        uniforms: SpriteUniforms
    ) {
        guard isBatching, spriteCount > 0 else {
            isBatching = false
            return
        }
        
        isBatching = false
        
        guard let vertexBuffer = vertexBuffer else { return }
        guard let indexBuffer = indexBuffer else { return }

        // 设置渲染状态（同一批次保持同一 pipeline/uniforms，按纹理分桶最少 draw-call）
        encoder.setRenderPipelineState(pipelineState)
        encoder.setVertexBuffer(vertexBuffer, offset: 0, index: 0)

        // 设置统一变量
        var mutableUniforms = uniforms
        encoder.setVertexBytes(&mutableUniforms, length: MemoryLayout<SpriteUniforms>.stride, index: 1)

        // 设置采样器
        if let sampler = samplerState {
            encoder.setFragmentSamplerState(sampler, index: 0)
        }

        // 把各桶的顶点连续写入同一个 vertexBuffer，然后按桶 draw（baseVertex 偏移）
        let dst = vertexBuffer.contents().assumingMemoryBound(to: SpriteVertex.self)
        var baseVertex: Int = 0

        for key in bucketOrder {
            guard let bucket = buckets[key], bucket.spriteCount > 0 else { continue }

            bucket.vertices.withUnsafeBytes { bytes in
                let count = bytes.count
                memcpy(dst.advanced(by: baseVertex), bytes.baseAddress!, count)
            }

            encoder.setFragmentTexture(bucket.texture, index: 0)

            // 每个 sprite 6 indices；indexBufferOffset=0，靠 baseVertex 做偏移
            encoder.drawIndexedPrimitives(
                type: .triangle,
                indexCount: bucket.spriteCount * Self.indicesPerSprite,
                indexType: .uint16,
                indexBuffer: indexBuffer,
                indexBufferOffset: 0,
                instanceCount: 1,
                baseVertex: baseVertex,
                baseInstance: 0
            )

            baseVertex += bucket.spriteCount * Self.verticesPerSprite
        }
    }
    
    /// 获取当前精灵数量
    public var count: Int {
        spriteCount
    }
    
    /// 是否为空
    public var isEmpty: Bool {
        spriteCount == 0
    }
}
