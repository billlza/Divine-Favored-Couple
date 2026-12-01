// SceneParticlePool.swift
// 苍云界场景粒子池 - GPU 实例化渲染
// Requirements: 5.1, 5.2, 5.3, 5.4

import Metal
import simd

/// 场景粒子类型 (Task 9.1)
public enum SceneParticleType: Int32, CaseIterable {
    case spiritualEnergy = 0  // 灵气 - 发光浮动
    case firefly = 1          // 萤火虫 - 夜间发光
    case fallingLeaf = 2      // 落叶 - 秋季
    case cherryBlossom = 3    // 樱花 - 春季
    case waterfallMist = 4    // 瀑布水雾
    case alchemySmoke = 5     // 炼丹烟雾
}

/// 场景粒子数据 (与 Metal 着色器对应)
public struct SceneParticle {
    var position: SIMD2<Float>    // 位置 (归一化)
    var velocity: SIMD2<Float>    // 速度
    var color: SIMD4<Float>       // 颜色 (RGBA)
    var size: Float               // 大小
    var life: Float               // 生命周期 (0=新生, 1=死亡)
    var type: Int32               // 粒子类型
    var rotation: Float           // 旋转角度 (落叶/花瓣)
    var rotationSpeed: Float      // 旋转速度
    
    public init() {
        position = .zero
        velocity = .zero
        color = SIMD4<Float>(1, 1, 1, 1)
        size = 1.0
        life = 1.0
        type = 0
        rotation = 0
        rotationSpeed = 0
    }
}

/// 粒子发射器配置
public struct ParticleEmitterConfig {
    var type: SceneParticleType
    var position: SIMD2<Float>      // 发射位置
    var positionVariance: SIMD2<Float>  // 位置随机范围
    var velocity: SIMD2<Float>      // 初始速度
    var velocityVariance: SIMD2<Float>  // 速度随机范围
    var color: SIMD4<Float>         // 基础颜色
    var colorVariance: SIMD4<Float> // 颜色随机范围
    var size: Float                 // 基础大小
    var sizeVariance: Float         // 大小随机范围
    var lifespan: Float             // 生命周期 (秒)
    var emitRate: Float             // 每秒发射数量
    var maxParticles: Int           // 最大粒子数
    
    public init(type: SceneParticleType) {
        self.type = type
        position = SIMD2<Float>(0.5, 0.5)
        positionVariance = SIMD2<Float>(0.1, 0.1)
        velocity = .zero
        velocityVariance = SIMD2<Float>(0.01, 0.01)
        color = SIMD4<Float>(1, 1, 1, 1)
        colorVariance = .zero
        size = 4.0
        sizeVariance = 1.0
        lifespan = 3.0
        emitRate = 10.0
        maxParticles = 100
    }
}

/// 场景粒子池 - GPU 实例化管理
public final class SceneParticlePool {
    
    // MARK: - Properties
    
    private let device: MTLDevice
    private var particles: [SceneParticle] = []
    private var particleBuffer: MTLBuffer?
    
    // 发射器
    private var emitters: [ParticleEmitterConfig] = []
    private var emitAccumulators: [Float] = []
    
    // 配置
    public let maxParticles: Int
    private var activeCount: Int = 0
    
    // 随机数生成
    private var rng: UInt64 = 12345
    
    // 场景状态引用
    public var timeOfDay: Float = 0.5
    public var windDirection: SIMD2<Float> = SIMD2(1, 0)
    public var windStrength: Float = 0.3
    public var season: Int = 0  // 0=春, 1=夏, 2=秋, 3=冬
    
    // MARK: - Initialization
    
    public init(device: MTLDevice, maxParticles: Int = 5000) {
        self.device = device
        self.maxParticles = maxParticles
        
        // 预分配粒子数组
        particles = Array(repeating: SceneParticle(), count: maxParticles)
        
        // 创建 GPU 缓冲区
        let bufferSize = MemoryLayout<SceneParticle>.stride * maxParticles
        particleBuffer = device.makeBuffer(length: bufferSize, options: .storageModeShared)
        
        // 设置默认发射器
        setupDefaultEmitters()
    }
    
    // MARK: - Setup
    
    /// 设置默认粒子发射器
    private func setupDefaultEmitters() {
        // Task 9.2: 灵气粒子 - 全场景漂浮
        var spiritualEnergy = ParticleEmitterConfig(type: .spiritualEnergy)
        spiritualEnergy.position = SIMD2<Float>(0.5, 0.4)
        spiritualEnergy.positionVariance = SIMD2<Float>(0.4, 0.3)
        spiritualEnergy.velocity = SIMD2<Float>(0.0, 0.01)
        spiritualEnergy.velocityVariance = SIMD2<Float>(0.005, 0.005)
        spiritualEnergy.color = SIMD4<Float>(0.6, 0.8, 1.0, 0.6)
        spiritualEnergy.colorVariance = SIMD4<Float>(0.2, 0.1, 0.0, 0.2)
        spiritualEnergy.size = 3.0
        spiritualEnergy.sizeVariance = 1.5
        spiritualEnergy.lifespan = 5.0
        spiritualEnergy.emitRate = 8.0
        spiritualEnergy.maxParticles = 200
        emitters.append(spiritualEnergy)
        emitAccumulators.append(0)
        
        // Task 9.3: 萤火虫 - 夜间发光
        var firefly = ParticleEmitterConfig(type: .firefly)
        firefly.position = SIMD2<Float>(0.5, 0.25)
        firefly.positionVariance = SIMD2<Float>(0.35, 0.15)
        firefly.velocity = SIMD2<Float>(0.0, 0.0)
        firefly.velocityVariance = SIMD2<Float>(0.008, 0.008)
        firefly.color = SIMD4<Float>(0.9, 1.0, 0.5, 0.8)
        firefly.colorVariance = SIMD4<Float>(0.1, 0.0, 0.2, 0.1)
        firefly.size = 2.5
        firefly.sizeVariance = 1.0
        firefly.lifespan = 4.0
        firefly.emitRate = 5.0
        firefly.maxParticles = 150
        emitters.append(firefly)
        emitAccumulators.append(0)
        
        // Task 9.4: 落叶 - 秋季
        var fallingLeaf = ParticleEmitterConfig(type: .fallingLeaf)
        fallingLeaf.position = SIMD2<Float>(0.5, 0.9)
        fallingLeaf.positionVariance = SIMD2<Float>(0.5, 0.05)
        fallingLeaf.velocity = SIMD2<Float>(0.02, -0.03)
        fallingLeaf.velocityVariance = SIMD2<Float>(0.01, 0.01)
        fallingLeaf.color = SIMD4<Float>(0.8, 0.5, 0.2, 0.9)
        fallingLeaf.colorVariance = SIMD4<Float>(0.2, 0.2, 0.1, 0.1)
        fallingLeaf.size = 6.0
        fallingLeaf.sizeVariance = 2.0
        fallingLeaf.lifespan = 6.0
        fallingLeaf.emitRate = 4.0
        fallingLeaf.maxParticles = 100
        emitters.append(fallingLeaf)
        emitAccumulators.append(0)
        
        // Task 9.4: 樱花 - 春季
        var cherryBlossom = ParticleEmitterConfig(type: .cherryBlossom)
        cherryBlossom.position = SIMD2<Float>(0.5, 0.85)
        cherryBlossom.positionVariance = SIMD2<Float>(0.45, 0.05)
        cherryBlossom.velocity = SIMD2<Float>(0.015, -0.02)
        cherryBlossom.velocityVariance = SIMD2<Float>(0.008, 0.005)
        cherryBlossom.color = SIMD4<Float>(1.0, 0.85, 0.9, 0.85)
        cherryBlossom.colorVariance = SIMD4<Float>(0.0, 0.1, 0.05, 0.1)
        cherryBlossom.size = 5.0
        cherryBlossom.sizeVariance = 1.5
        cherryBlossom.lifespan = 5.0
        cherryBlossom.emitRate = 6.0
        cherryBlossom.maxParticles = 120
        emitters.append(cherryBlossom)
        emitAccumulators.append(0)
        
        // 瀑布水雾
        var waterfallMist = ParticleEmitterConfig(type: .waterfallMist)
        waterfallMist.position = SIMD2<Float>(0.28, 0.32)
        waterfallMist.positionVariance = SIMD2<Float>(0.03, 0.02)
        waterfallMist.velocity = SIMD2<Float>(0.0, 0.015)
        waterfallMist.velocityVariance = SIMD2<Float>(0.01, 0.005)
        waterfallMist.color = SIMD4<Float>(0.9, 0.95, 1.0, 0.4)
        waterfallMist.colorVariance = SIMD4<Float>(0.05, 0.05, 0.0, 0.15)
        waterfallMist.size = 8.0
        waterfallMist.sizeVariance = 3.0
        waterfallMist.lifespan = 2.5
        waterfallMist.emitRate = 12.0
        waterfallMist.maxParticles = 80
        emitters.append(waterfallMist)
        emitAccumulators.append(0)
    }

    
    // MARK: - Update
    
    /// 更新粒子系统
    public func update(dt: Float) {
        // 更新现有粒子
        updateParticles(dt: dt)
        
        // 发射新粒子
        emitParticles(dt: dt)
        
        // 更新 GPU 缓冲区
        updateBuffer()
    }
    
    /// 更新所有活跃粒子
    private func updateParticles(dt: Float) {
        var writeIndex = 0
        
        for i in 0..<activeCount {
            var p = particles[i]
            
            // 更新生命周期
            let lifeSpeed = 1.0 / getLifespan(for: SceneParticleType(rawValue: p.type) ?? .spiritualEnergy)
            p.life += dt * lifeSpeed
            
            // 跳过死亡粒子
            if p.life >= 1.0 {
                continue
            }
            
            // 根据类型更新行为
            updateParticleBehavior(&p, dt: dt)
            
            // 保留活跃粒子
            particles[writeIndex] = p
            writeIndex += 1
        }
        
        activeCount = writeIndex
    }
    
    /// 根据粒子类型更新行为
    private func updateParticleBehavior(_ p: inout SceneParticle, dt: Float) {
        guard let type = SceneParticleType(rawValue: p.type) else { return }
        
        switch type {
        case .spiritualEnergy:
            // Task 9.2: 灵气粒子 - 发光浮动，随风飘动
            p.velocity.x += windDirection.x * windStrength * dt * 0.1
            p.velocity.y += sin(p.life * 10.0 + p.position.x * 5.0) * dt * 0.02
            // 缓慢上升
            p.velocity.y += dt * 0.005
            // 阻尼
            p.velocity *= 0.98
            
        case .firefly:
            // Task 9.3: 萤火虫 - 随机飞行路径
            // 只在夜间活跃
            let nightFactor = 1.0 - smoothstep(0.2, 0.35, timeOfDay) + smoothstep(0.65, 0.8, timeOfDay)
            if nightFactor < 0.3 {
                p.life = 1.0  // 白天消失
                return
            }
            
            // 随机方向变化
            let randomAngle = nextRandomFloat() * Float.pi * 2.0
            p.velocity.x += cos(randomAngle) * dt * 0.05
            p.velocity.y += sin(randomAngle) * dt * 0.05
            // 速度限制
            let speed = length(p.velocity)
            if speed > 0.02 {
                p.velocity = normalize(p.velocity) * 0.02
            }
            // 闪烁效果 (通过 alpha)
            let flicker = sin(p.life * 20.0 + p.position.x * 10.0) * 0.3 + 0.7
            p.color.w = flicker * (1.0 - p.life) * nightFactor
            
        case .fallingLeaf:
            // Task 9.4: 落叶 - 旋转下落
            // 只在秋季活跃
            if season != 2 {
                p.life = 1.0
                return
            }
            
            // 重力
            p.velocity.y -= dt * 0.01
            // 风力
            p.velocity.x += windDirection.x * windStrength * dt * 0.15
            // 摇摆
            p.velocity.x += sin(p.life * 8.0 + p.position.y * 3.0) * dt * 0.03
            // 旋转
            p.rotation += p.rotationSpeed * dt
            // 阻尼
            p.velocity *= 0.99
            
        case .cherryBlossom:
            // Task 9.4: 樱花 - 春季飘落
            // 只在春季活跃
            if season != 0 {
                p.life = 1.0
                return
            }
            
            // 轻柔下落
            p.velocity.y -= dt * 0.008
            // 风力
            p.velocity.x += windDirection.x * windStrength * dt * 0.12
            // 飘动
            p.velocity.x += sin(p.life * 6.0 + p.position.y * 4.0) * dt * 0.025
            p.velocity.y += cos(p.life * 5.0 + p.position.x * 3.0) * dt * 0.01
            // 旋转
            p.rotation += p.rotationSpeed * dt
            // 阻尼
            p.velocity *= 0.995
            
        case .waterfallMist:
            // 水雾上升扩散
            p.velocity.y += dt * 0.01
            p.velocity.x += sin(p.life * 5.0) * dt * 0.02
            // 扩散
            p.size += dt * 2.0
            // 淡出
            p.color.w = (1.0 - p.life) * 0.4
            
        case .alchemySmoke:
            // 烟雾上升 (已在建筑着色器中实现)
            p.velocity.y += dt * 0.015
            p.velocity.x += windDirection.x * windStrength * dt * 0.05
            p.size += dt * 1.5
            p.color.w = (1.0 - p.life) * 0.3
        }
        
        // 应用速度
        p.position += p.velocity * dt * 60.0
        
        // 边界检查
        if p.position.y < -0.1 || p.position.y > 1.1 ||
           p.position.x < -0.1 || p.position.x > 1.1 {
            p.life = 1.0
        }
    }
    
    /// 发射新粒子
    private func emitParticles(dt: Float) {
        for i in 0..<emitters.count {
            let emitter = emitters[i]
            
            // 检查季节/时间条件
            if !shouldEmit(emitter: emitter) {
                continue
            }
            
            // 累积发射
            emitAccumulators[i] += emitter.emitRate * dt
            
            while emitAccumulators[i] >= 1.0 && activeCount < maxParticles {
                emitAccumulators[i] -= 1.0
                
                // 检查该类型粒子数量限制
                let typeCount = countParticles(ofType: emitter.type)
                if typeCount >= emitter.maxParticles {
                    break
                }
                
                // 创建新粒子
                var p = SceneParticle()
                p.type = emitter.type.rawValue
                p.position = emitter.position + randomVariance(emitter.positionVariance)
                p.velocity = emitter.velocity + randomVariance(emitter.velocityVariance)
                p.color = emitter.color + SIMD4<Float>(
                    randomVariance1D(emitter.colorVariance.x),
                    randomVariance1D(emitter.colorVariance.y),
                    randomVariance1D(emitter.colorVariance.z),
                    randomVariance1D(emitter.colorVariance.w)
                )
                p.size = emitter.size + randomVariance1D(emitter.sizeVariance)
                p.life = 0.0
                p.rotation = nextRandomFloat() * Float.pi * 2.0
                p.rotationSpeed = (nextRandomFloat() - 0.5) * 4.0
                
                particles[activeCount] = p
                activeCount += 1
            }
        }
    }
    
    /// 检查是否应该发射该类型粒子
    private func shouldEmit(emitter: ParticleEmitterConfig) -> Bool {
        switch emitter.type {
        case .firefly:
            // 夜间才发射
            let nightFactor = 1.0 - smoothstep(0.2, 0.35, timeOfDay) + smoothstep(0.65, 0.8, timeOfDay)
            return nightFactor > 0.3
        case .fallingLeaf:
            return season == 2  // 秋季
        case .cherryBlossom:
            return season == 0  // 春季
        default:
            return true
        }
    }
    
    /// 统计某类型粒子数量
    private func countParticles(ofType type: SceneParticleType) -> Int {
        var count = 0
        for i in 0..<activeCount {
            if particles[i].type == type.rawValue {
                count += 1
            }
        }
        return count
    }
    
    /// 获取粒子生命周期
    private func getLifespan(for type: SceneParticleType) -> Float {
        for emitter in emitters {
            if emitter.type == type {
                return emitter.lifespan
            }
        }
        return 3.0
    }
    
    /// 更新 GPU 缓冲区
    private func updateBuffer() {
        guard let buffer = particleBuffer, activeCount > 0 else { return }
        let ptr = buffer.contents().bindMemory(to: SceneParticle.self, capacity: maxParticles)
        for i in 0..<activeCount {
            ptr[i] = particles[i]
        }
    }
    
    // MARK: - Render
    
    /// 获取粒子缓冲区用于渲染
    public func getParticleBuffer() -> MTLBuffer? {
        return particleBuffer
    }
    
    /// 获取活跃粒子数量
    public func getActiveCount() -> Int {
        return activeCount
    }
    
    // MARK: - Emit API
    
    /// 在指定位置发射粒子
    public func emit(type: SceneParticleType, position: SIMD2<Float>, count: Int) {
        guard let emitterIndex = emitters.firstIndex(where: { $0.type == type }) else { return }
        let emitter = emitters[emitterIndex]
        
        for _ in 0..<count {
            guard activeCount < maxParticles else { break }
            
            var p = SceneParticle()
            p.type = type.rawValue
            p.position = position + randomVariance(emitter.positionVariance)
            p.velocity = emitter.velocity + randomVariance(emitter.velocityVariance)
            p.color = emitter.color
            p.size = emitter.size + randomVariance1D(emitter.sizeVariance)
            p.life = 0.0
            p.rotation = nextRandomFloat() * Float.pi * 2.0
            p.rotationSpeed = (nextRandomFloat() - 0.5) * 4.0
            
            particles[activeCount] = p
            activeCount += 1
        }
    }
    
    // MARK: - Random Helpers
    
    private func nextRandomFloat() -> Float {
        rng = rng &* 6364136223846793005 &+ 1442695040888963407
        return Float(rng >> 33) / Float(UInt32.max >> 1)
    }
    
    private func randomVariance(_ variance: SIMD2<Float>) -> SIMD2<Float> {
        return SIMD2<Float>(
            (nextRandomFloat() - 0.5) * 2.0 * variance.x,
            (nextRandomFloat() - 0.5) * 2.0 * variance.y
        )
    }
    
    private func randomVariance1D(_ variance: Float) -> Float {
        return (nextRandomFloat() - 0.5) * 2.0 * variance
    }
    
    private func smoothstep(_ edge0: Float, _ edge1: Float, _ x: Float) -> Float {
        let t = max(0, min(1, (x - edge0) / (edge1 - edge0)))
        return t * t * (3 - 2 * t)
    }
}
