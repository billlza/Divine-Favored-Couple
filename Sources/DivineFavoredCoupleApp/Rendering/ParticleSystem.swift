// ParticleSystem.swift
// 粒子系统
// Requirements: 13.1, 13.2, 13.3, 13.4

import Foundation
import simd

/// 粒子类型
public enum ParticleType: Int, CaseIterable {
    case dust           // 尘埃
    case lightPoint     // 光点
    case spiritualEnergy // 灵气
}

/// 单个粒子
public struct Particle {
    /// 位置 (归一化 0-1)
    public var position: SIMD2<Float>
    /// 速度
    public var velocity: SIMD2<Float>
    /// 生命周期 (0-1, 1=刚生成)
    public var life: Float
    /// 最大生命周期
    public var maxLife: Float
    /// 粒子类型
    public var type: ParticleType
    /// 大小
    public var size: Float
    /// 透明度
    public var alpha: Float
    /// 颜色 RGB (0-1)
    public var color: SIMD3<Float>
    
    public init(
        position: SIMD2<Float> = .zero,
        velocity: SIMD2<Float> = .zero,
        life: Float = 1.0,
        maxLife: Float = 5.0,
        type: ParticleType = .dust,
        size: Float = 2.0,
        alpha: Float = 1.0,
        color: SIMD3<Float> = SIMD3<Float>(1, 1, 1)
    ) {
        self.position = position
        self.velocity = velocity
        self.life = life
        self.maxLife = maxLife
        self.type = type
        self.size = size
        self.alpha = alpha
        self.color = color
    }
}

/// 粒子系统
/// 管理尘埃、光点、灵气粒子
public class ParticleSystem {
    
    // MARK: - Properties
    
    /// 活跃粒子
    public private(set) var particles: [Particle] = []
    
    /// 配置
    private let config: ParticleConfig
    
    /// 最大粒子数
    public var maxCount: Int {
        return Int(config.maxCount)
    }
    
    /// 风相位（与 WindController 同步）
    public var windPhase: Float = 0
    
    /// 风强度
    public var windStrength: Float = 0.5
    
    /// 风向
    public var windDirection: Float = Float.pi * 0.75
    
    // MARK: - Private Properties
    
    /// 生成计时器
    private var spawnTimers: [ParticleType: Float] = [:]
    
    /// 聚散状态
    private var gatheringPhase: Float = 0
    private var isGathering: Bool = false
    
    // MARK: - Initialization
    
    public init(config: ParticleConfig) {
        self.config = config
        
        // 初始化生成计时器
        for type in ParticleType.allCases {
            spawnTimers[type] = 0
        }
    }
    
    public convenience init(quality: QualityLevel) {
        self.init(config: CangyunSceneConfig.particleConfig(for: quality))
    }
    
    // MARK: - Update
    
    /// 更新粒子系统
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        // 更新聚散状态
        updateGatheringState(dt: dt)
        
        // 更新现有粒子
        updateParticles(dt: dt)
        
        // 生成新粒子
        spawnParticles(dt: dt)
        
        // 移除死亡粒子
        removeDeadParticles()
        
        // Property 12: 粒子数量限制
        enforceMaxCount()
    }
    
    private func updateGatheringState(dt: Float) {
        gatheringPhase += dt * 0.1
        if gatheringPhase > 2 * .pi {
            gatheringPhase -= 2 * .pi
        }
        
        // 偶尔聚散（约每 10 秒一次）
        let gatheringChance = sin(gatheringPhase) * 0.5 + 0.5
        isGathering = gatheringChance > 0.7
    }
    
    private func updateParticles(dt: Float) {
        // 风向分量
        let windDirX = cos(windDirection)
        let windDirY = sin(windDirection)
        
        for i in 0..<particles.count {
            // 减少生命
            particles[i].life -= dt / particles[i].maxLife
            
            // 基础速度
            var velocity = particles[i].velocity
            
            // 风力影响（轻度耦合）
            let windInfluence = sin(windPhase + Float(i) * 0.1) * windStrength * 0.01
            velocity.x += windDirX * windInfluence
            velocity.y += windDirY * windInfluence * 0.3
            
            // 聚散效果
            if isGathering && particles[i].type == .spiritualEnergy {
                // 向中心聚集
                let center = SIMD2<Float>(0.5, 0.5)
                let toCenter = center - particles[i].position
                let dist = length(toCenter)
                if dist > 0.01 {
                    velocity += normalize(toCenter) * 0.02
                }
            }
            
            // 更新位置
            particles[i].position += velocity * dt
            particles[i].velocity = velocity
            
            // 边界处理（环绕）
            if particles[i].position.x < 0 { particles[i].position.x += 1 }
            if particles[i].position.x > 1 { particles[i].position.x -= 1 }
            if particles[i].position.y < 0 { particles[i].position.y += 1 }
            if particles[i].position.y > 1 { particles[i].position.y -= 1 }
            
            // 更新透明度（生命周期淡出）
            let lifeFactor = particles[i].life
            particles[i].alpha = lifeFactor * (0.3 + sin(windPhase * 2 + Float(i)) * 0.1)
        }
    }
    
    private func spawnParticles(dt: Float) {
        // 尘埃
        spawnTimers[.dust, default: 0] += dt
        let dustInterval = 1.0 / config.dustSpawnRate
        if spawnTimers[.dust, default: 0] >= dustInterval {
            spawnTimers[.dust] = 0
            spawnParticle(type: .dust)
        }
        
        // 光点
        spawnTimers[.lightPoint, default: 0] += dt
        let lightInterval = 1.0 / config.lightPointSpawnRate
        if spawnTimers[.lightPoint, default: 0] >= lightInterval {
            spawnTimers[.lightPoint] = 0
            spawnParticle(type: .lightPoint)
        }
        
        // 灵气
        spawnTimers[.spiritualEnergy, default: 0] += dt
        let spiritInterval = 1.0 / config.spiritualEnergySpawnRate
        if spawnTimers[.spiritualEnergy, default: 0] >= spiritInterval {
            spawnTimers[.spiritualEnergy] = 0
            spawnParticle(type: .spiritualEnergy)
        }
    }
    
    private func spawnParticle(type: ParticleType) {
        guard particles.count < maxCount else { return }
        
        let position = SIMD2<Float>(
            Float.random(in: 0...1),
            Float.random(in: 0...1)
        )
        
        // 慢速飘动
        let baseSpeed: Float = 0.01
        let velocity = SIMD2<Float>(
            Float.random(in: -baseSpeed...baseSpeed),
            Float.random(in: -baseSpeed * 0.5...baseSpeed * 0.5)
        )
        
        var particle = Particle(
            position: position,
            velocity: velocity,
            life: 1.0,
            type: type
        )
        
        // 根据类型设置属性
        switch type {
        case .dust:
            particle.maxLife = Float.random(in: 4...8)
            particle.size = Float.random(in: 1...3)
            particle.color = SIMD3<Float>(0.8, 0.8, 0.85)
            
        case .lightPoint:
            particle.maxLife = Float.random(in: 3...6)
            particle.size = Float.random(in: 2...4)
            particle.color = SIMD3<Float>(1.0, 0.95, 0.8)  // 金色
            
        case .spiritualEnergy:
            particle.maxLife = Float.random(in: 5...10)
            particle.size = Float.random(in: 3...6)
            particle.color = SIMD3<Float>(0.7, 0.8, 1.0)  // 淡蓝
        }
        
        particles.append(particle)
    }
    
    private func removeDeadParticles() {
        particles.removeAll { $0.life <= 0 }
    }
    
    private func enforceMaxCount() {
        // Property 12: 粒子数量限制
        if particles.count > maxCount {
            // 移除最老的粒子
            let excess = particles.count - maxCount
            particles.removeFirst(excess)
        }
    }
    
    // MARK: - Public Methods
    
    /// 清除所有粒子
    public func clear() {
        particles.removeAll()
    }
    
    /// 获取当前粒子数
    public var particleCount: Int {
        return particles.count
    }
    
    /// 获取指定类型的粒子数
    public func particleCount(of type: ParticleType) -> Int {
        return particles.filter { $0.type == type }.count
    }
}
