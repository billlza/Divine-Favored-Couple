// LightingEffectsSystem.swift
// 光照和特效系统 - 多光源、边缘光、灵气粒子、Bloom、阴影
// Requirements: 7.1, 7.2, 7.3, 7.4, 7.6, 9.1, 9.2, 9.3

import Metal
import simd

// MARK: - Spiritual Particle System (灵气粒子)

/// 灵气粒子
public struct SpiritualParticle: Sendable {
    public var position: SIMD3<Float>
    public var velocity: SIMD3<Float>
    public var color: SIMD4<Float>
    public var size: Float
    public var life: Float           // 0 = 新生, 1 = 消亡
    public var maxLife: Float
    
    public init(
        position: SIMD3<Float> = .zero,
        velocity: SIMD3<Float> = .zero,
        color: SIMD4<Float> = SIMD4<Float>(0.6, 0.8, 1.0, 1.0),
        size: Float = 0.02,
        maxLife: Float = 2.0
    ) {
        self.position = position
        self.velocity = velocity
        self.color = color
        self.size = size
        self.life = 0
        self.maxLife = maxLife
    }
}

/// 灵气粒子系统配置
public struct SpiritualParticleConfig: Sendable {
    public var maxParticles: Int
    public var emissionRate: Float      // 每秒发射数量
    public var baseColor: SIMD3<Float>  // 基础颜色 (灵气蓝)
    public var colorVariation: Float    // 颜色变化范围
    public var minSize: Float
    public var maxSize: Float
    public var minLife: Float
    public var maxLife: Float
    public var emissionRadius: Float    // 发射半径 (角色周围)
    public var upwardForce: Float       // 向上漂浮力
    public var spiralStrength: Float    // 螺旋强度
    
    public static let `default` = SpiritualParticleConfig(
        maxParticles: 100,
        emissionRate: 20,
        baseColor: SIMD3<Float>(0.4, 0.7, 1.0),
        colorVariation: 0.2,
        minSize: 0.01,
        maxSize: 0.03,
        minLife: 1.5,
        maxLife: 3.0,
        emissionRadius: 0.5,
        upwardForce: 0.3,
        spiralStrength: 0.5
    )
    
    public init(
        maxParticles: Int = 100,
        emissionRate: Float = 20,
        baseColor: SIMD3<Float> = SIMD3<Float>(0.4, 0.7, 1.0),
        colorVariation: Float = 0.2,
        minSize: Float = 0.01,
        maxSize: Float = 0.03,
        minLife: Float = 1.5,
        maxLife: Float = 3.0,
        emissionRadius: Float = 0.5,
        upwardForce: Float = 0.3,
        spiralStrength: Float = 0.5
    ) {
        self.maxParticles = maxParticles
        self.emissionRate = emissionRate
        self.baseColor = baseColor
        self.colorVariation = colorVariation
        self.minSize = minSize
        self.maxSize = maxSize
        self.minLife = minLife
        self.maxLife = maxLife
        self.emissionRadius = emissionRadius
        self.upwardForce = upwardForce
        self.spiralStrength = spiralStrength
    }
}

/// 灵气粒子系统
public final class SpiritualParticleSystem {
    
    private let device: MTLDevice
    private var particles: [SpiritualParticle] = []
    private var particleBuffer: MTLBuffer?
    
    public var config: SpiritualParticleConfig
    
    /// 灵力强度 (0-1)，影响粒子发射率和亮度
    public var spiritualEnergy: Float = 0.5 {
        didSet {
            spiritualEnergy = max(0, min(1, spiritualEnergy))
        }
    }
    
    /// 角色位置
    public var characterPosition: SIMD3<Float> = .zero
    
    /// 是否启用
    public var isEnabled: Bool = true
    
    private var emissionAccumulator: Float = 0
    private var time: Float = 0
    
    public init(device: MTLDevice, config: SpiritualParticleConfig = .default) {
        self.device = device
        self.config = config
        
        particles.reserveCapacity(config.maxParticles)
        createBuffer()
    }
    
    private func createBuffer() {
        let bufferSize = MemoryLayout<SpiritualParticle>.stride * config.maxParticles
        particleBuffer = device.makeBuffer(length: bufferSize, options: .storageModeShared)
    }
    
    /// 更新粒子系统
    public func update(dt: Float) {
        guard isEnabled else { return }
        
        time += dt
        
        // 更新现有粒子
        var i = 0
        while i < particles.count {
            particles[i].life += dt / particles[i].maxLife
            
            if particles[i].life >= 1.0 {
                // 移除死亡粒子
                particles.remove(at: i)
            } else {
                // 更新位置
                let spiral = SIMD3<Float>(
                    cos(time * 2 + Float(i)) * config.spiralStrength,
                    0,
                    sin(time * 2 + Float(i)) * config.spiralStrength
                )
                particles[i].velocity += SIMD3<Float>(0, config.upwardForce * dt, 0) + spiral * dt
                particles[i].position += particles[i].velocity * dt
                
                // 淡出
                particles[i].color.w = 1.0 - particles[i].life
                
                i += 1
            }
        }
        
        // 发射新粒子
        let effectiveRate = config.emissionRate * spiritualEnergy
        emissionAccumulator += effectiveRate * dt
        
        while emissionAccumulator >= 1.0 && particles.count < config.maxParticles {
            emitParticle()
            emissionAccumulator -= 1.0
        }
        
        // 更新 GPU 缓冲区
        uploadParticles()
    }
    
    private func emitParticle() {
        // 随机位置 (角色周围)
        let angle = Float.random(in: 0..<Float.pi * 2)
        let radius = Float.random(in: 0..<config.emissionRadius)
        let height = Float.random(in: -0.2..<1.5)
        
        let position = characterPosition + SIMD3<Float>(
            cos(angle) * radius,
            height,
            sin(angle) * radius
        )
        
        // 随机颜色变化
        let colorVar = config.colorVariation
        let color = SIMD4<Float>(
            config.baseColor.x + Float.random(in: -colorVar..<colorVar),
            config.baseColor.y + Float.random(in: -colorVar..<colorVar),
            config.baseColor.z + Float.random(in: -colorVar..<colorVar),
            1.0
        )
        
        // 随机大小和生命
        let size = Float.random(in: config.minSize..<config.maxSize)
        let maxLife = Float.random(in: config.minLife..<config.maxLife)
        
        // 初始速度 (轻微向上)
        let velocity = SIMD3<Float>(
            Float.random(in: -0.1..<0.1),
            Float.random(in: 0.1..<0.3),
            Float.random(in: -0.1..<0.1)
        )
        
        var particle = SpiritualParticle(
            position: position,
            velocity: velocity,
            color: color,
            size: size * (0.5 + spiritualEnergy * 0.5),  // 灵力越高粒子越大
            maxLife: maxLife
        )
        particle.life = 0
        
        particles.append(particle)
    }
    
    private func uploadParticles() {
        guard let buffer = particleBuffer, !particles.isEmpty else { return }
        
        let pointer = buffer.contents().bindMemory(
            to: SpiritualParticle.self,
            capacity: particles.count
        )
        
        for (i, particle) in particles.enumerated() {
            pointer[i] = particle
        }
    }
    
    /// 获取粒子缓冲区
    public func getParticleBuffer() -> MTLBuffer? {
        return particleBuffer
    }
    
    /// 获取活跃粒子数
    public var activeParticleCount: Int {
        return particles.count
    }
}


// MARK: - Bloom Post-Processor

/// Bloom 配置
public struct BloomConfig: Sendable {
    public var threshold: Float         // 亮度阈值
    public var intensity: Float         // Bloom 强度
    public var blurPasses: Int          // 模糊迭代次数
    public var isEnabled: Bool
    
    public static let `default` = BloomConfig(
        threshold: 0.8,
        intensity: 0.5,
        blurPasses: 2,
        isEnabled: true
    )
    
    public init(
        threshold: Float = 0.8,
        intensity: Float = 0.5,
        blurPasses: Int = 2,
        isEnabled: Bool = true
    ) {
        self.threshold = threshold
        self.intensity = intensity
        self.blurPasses = blurPasses
        self.isEnabled = isEnabled
    }
}

/// Bloom 后处理器
public final class BloomPostProcessor {
    
    private let device: MTLDevice
    private var extractPipeline: MTLRenderPipelineState?
    private var blurPipeline: MTLRenderPipelineState?
    private var compositePipeline: MTLRenderPipelineState?
    
    private var brightTexture: MTLTexture?
    private var blurTextureA: MTLTexture?
    private var blurTextureB: MTLTexture?
    
    public var config: BloomConfig
    
    public init(device: MTLDevice, config: BloomConfig = .default) {
        self.device = device
        self.config = config
    }
    
    /// 设置渲染管线
    public func setupPipelines(library: MTLLibrary, pixelFormat: MTLPixelFormat) throws {
        // Extract pipeline
        let extractDesc = MTLRenderPipelineDescriptor()
        extractDesc.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader")
        extractDesc.fragmentFunction = library.makeFunction(name: "bloomExtractFragmentShader")
        extractDesc.colorAttachments[0].pixelFormat = pixelFormat
        extractPipeline = try device.makeRenderPipelineState(descriptor: extractDesc)
        
        // Blur pipeline
        let blurDesc = MTLRenderPipelineDescriptor()
        blurDesc.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader")
        blurDesc.fragmentFunction = library.makeFunction(name: "bloomBlurFragmentShader")
        blurDesc.colorAttachments[0].pixelFormat = pixelFormat
        blurPipeline = try device.makeRenderPipelineState(descriptor: blurDesc)
        
        // Composite pipeline
        let compositeDesc = MTLRenderPipelineDescriptor()
        compositeDesc.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader")
        compositeDesc.fragmentFunction = library.makeFunction(name: "bloomCompositeFragmentShader")
        compositeDesc.colorAttachments[0].pixelFormat = pixelFormat
        compositePipeline = try device.makeRenderPipelineState(descriptor: compositeDesc)
    }
    
    /// 创建中间纹理
    public func createTextures(width: Int, height: Int) {
        let desc = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba16Float,
            width: width / 2,  // 半分辨率
            height: height / 2,
            mipmapped: false
        )
        desc.usage = [.renderTarget, .shaderRead]
        desc.storageMode = .private
        
        brightTexture = device.makeTexture(descriptor: desc)
        blurTextureA = device.makeTexture(descriptor: desc)
        blurTextureB = device.makeTexture(descriptor: desc)
    }
    
    /// 是否已初始化
    public var isInitialized: Bool {
        return extractPipeline != nil && brightTexture != nil
    }
}

// MARK: - Shadow System

/// 阴影配置
public struct ShadowConfig: Sendable {
    public var mapSize: Int             // 阴影贴图尺寸
    public var bias: Float              // 深度偏移
    public var softness: Float          // 软阴影程度
    public var isEnabled: Bool
    
    public static let `default` = ShadowConfig(
        mapSize: 1024,
        bias: 0.005,
        softness: 1.0,
        isEnabled: true
    )
    
    public init(
        mapSize: Int = 1024,
        bias: Float = 0.005,
        softness: Float = 1.0,
        isEnabled: Bool = true
    ) {
        self.mapSize = mapSize
        self.bias = bias
        self.softness = softness
        self.isEnabled = isEnabled
    }
}

/// 阴影系统
public final class ShadowSystem {
    
    private let device: MTLDevice
    private var shadowPipeline: MTLRenderPipelineState?
    private var shadowDepthState: MTLDepthStencilState?
    
    public var shadowMap: MTLTexture?
    public var lightViewProjection: simd_float4x4 = matrix_identity_float4x4
    
    public var config: ShadowConfig
    
    /// 光源方向 (用于计算光源视图矩阵)
    public var lightDirection: SIMD3<Float> = normalize(SIMD3<Float>(0.5, 1, 0.3)) {
        didSet {
            updateLightMatrix()
        }
    }
    
    /// 场景边界 (用于计算正交投影)
    public var sceneBounds: Float = 5.0
    
    public init(device: MTLDevice, config: ShadowConfig = .default) {
        self.device = device
        self.config = config
        
        createShadowMap()
        createDepthState()
    }
    
    private func createShadowMap() {
        let desc = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .depth32Float,
            width: config.mapSize,
            height: config.mapSize,
            mipmapped: false
        )
        desc.usage = [.renderTarget, .shaderRead]
        desc.storageMode = .private
        
        shadowMap = device.makeTexture(descriptor: desc)
    }
    
    private func createDepthState() {
        let desc = MTLDepthStencilDescriptor()
        desc.depthCompareFunction = .less
        desc.isDepthWriteEnabled = true
        shadowDepthState = device.makeDepthStencilState(descriptor: desc)
    }
    
    private func updateLightMatrix() {
        // 光源视图矩阵 (从光源方向看向原点)
        let lightPos = lightDirection * sceneBounds * 2
        let viewMatrix = lookAt(eye: lightPos, center: .zero, up: SIMD3<Float>(0, 1, 0))
        
        // 正交投影矩阵
        let projMatrix = orthographic(
            left: -sceneBounds, right: sceneBounds,
            bottom: -sceneBounds, top: sceneBounds,
            near: 0.1, far: sceneBounds * 4
        )
        
        lightViewProjection = projMatrix * viewMatrix
    }
    
    /// 设置渲染管线
    public func setupPipeline(library: MTLLibrary, vertexDescriptor: MTLVertexDescriptor) throws {
        let desc = MTLRenderPipelineDescriptor()
        desc.vertexFunction = library.makeFunction(name: "shadowVertexShader")
        desc.fragmentFunction = library.makeFunction(name: "shadowFragmentShader")
        desc.vertexDescriptor = vertexDescriptor
        desc.depthAttachmentPixelFormat = .depth32Float
        
        shadowPipeline = try device.makeRenderPipelineState(descriptor: desc)
    }
    
    /// 获取阴影渲染管线
    public func getShadowPipeline() -> MTLRenderPipelineState? {
        return shadowPipeline
    }
    
    /// 获取深度状态
    public func getDepthState() -> MTLDepthStencilState? {
        return shadowDepthState
    }
    
    /// 是否已初始化
    public var isInitialized: Bool {
        return shadowPipeline != nil && shadowMap != nil
    }
}

// MARK: - Matrix Utilities

/// 创建 lookAt 矩阵
private func lookAt(eye: SIMD3<Float>, center: SIMD3<Float>, up: SIMD3<Float>) -> simd_float4x4 {
    let f = normalize(center - eye)
    let s = normalize(cross(f, up))
    let u = cross(s, f)
    
    var result = matrix_identity_float4x4
    result[0][0] = s.x
    result[1][0] = s.y
    result[2][0] = s.z
    result[0][1] = u.x
    result[1][1] = u.y
    result[2][1] = u.z
    result[0][2] = -f.x
    result[1][2] = -f.y
    result[2][2] = -f.z
    result[3][0] = -dot(s, eye)
    result[3][1] = -dot(u, eye)
    result[3][2] = dot(f, eye)
    
    return result
}

/// 创建正交投影矩阵
private func orthographic(
    left: Float, right: Float,
    bottom: Float, top: Float,
    near: Float, far: Float
) -> simd_float4x4 {
    var result = simd_float4x4(0)
    result[0][0] = 2 / (right - left)
    result[1][1] = 2 / (top - bottom)
    result[2][2] = -1 / (far - near)
    result[3][0] = -(right + left) / (right - left)
    result[3][1] = -(top + bottom) / (top - bottom)
    result[3][2] = -near / (far - near)
    result[3][3] = 1
    
    return result
}

// MARK: - Lighting Effects Manager

/// 光照特效管理器 - 整合所有光照和特效子系统
public final class LightingEffectsManager {
    
    private let device: MTLDevice
    
    /// 灵气粒子系统
    public let particleSystem: SpiritualParticleSystem
    
    /// Bloom 后处理器
    public let bloomProcessor: BloomPostProcessor
    
    /// 阴影系统
    public let shadowSystem: ShadowSystem
    
    /// 边缘光强度
    public var rimLightIntensity: Float = 0.3
    
    /// 边缘光方向
    public var rimLightDirection: SIMD3<Float> = normalize(SIMD3<Float>(-1, 0.5, -1))
    
    public init(device: MTLDevice) {
        self.device = device
        
        self.particleSystem = SpiritualParticleSystem(device: device)
        self.bloomProcessor = BloomPostProcessor(device: device)
        self.shadowSystem = ShadowSystem(device: device)
    }
    
    /// 更新所有特效系统
    public func update(dt: Float) {
        particleSystem.update(dt: dt)
    }
    
    /// 设置灵力强度 (影响粒子效果)
    public func setSpiritualEnergy(_ energy: Float) {
        particleSystem.spiritualEnergy = energy
    }
    
    /// 设置角色位置 (粒子发射中心)
    public func setCharacterPosition(_ position: SIMD3<Float>) {
        particleSystem.characterPosition = position
    }
    
    /// 启用/禁用 Bloom
    public func setBloomEnabled(_ enabled: Bool) {
        bloomProcessor.config.isEnabled = enabled
    }
    
    /// 设置 Bloom 强度
    public func setBloomIntensity(_ intensity: Float) {
        bloomProcessor.config.intensity = intensity
    }
    
    /// 启用/禁用阴影
    public func setShadowEnabled(_ enabled: Bool) {
        shadowSystem.config.isEnabled = enabled
    }
    
    /// 设置光源方向 (影响阴影)
    public func setLightDirection(_ direction: SIMD3<Float>) {
        shadowSystem.lightDirection = normalize(direction)
    }
}
