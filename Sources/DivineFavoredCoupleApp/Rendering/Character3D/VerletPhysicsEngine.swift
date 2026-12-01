// VerletPhysicsEngine.swift
// Verlet 积分物理引擎
// Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 5.1, 5.2, 5.3, 5.4, 5.5

import Metal
import simd

/// Verlet 物理引擎
/// 用于头发和衣物的实时物理模拟
public final class VerletPhysicsEngine {
    
    // MARK: - Data Structures
    
    /// 物理粒子
    public struct Particle: Sendable {
        public var position: SIMD3<Float>
        public var previousPosition: SIMD3<Float>
        public var acceleration: SIMD3<Float>
        public var mass: Float
        public var pinned: Bool  // 是否固定 (如发根)
        
        public init(
            position: SIMD3<Float>,
            previousPosition: SIMD3<Float>? = nil,
            acceleration: SIMD3<Float> = .zero,
            mass: Float = 1.0,
            pinned: Bool = false
        ) {
            self.position = position
            self.previousPosition = previousPosition ?? position
            self.acceleration = acceleration
            self.mass = mass
            self.pinned = pinned
        }
    }
    
    /// 距离约束
    public struct Constraint: Sendable {
        public let particleA: Int
        public let particleB: Int
        public let restLength: Float
        public let stiffness: Float
        
        public init(particleA: Int, particleB: Int, restLength: Float, stiffness: Float = 1.0) {
            self.particleA = particleA
            self.particleB = particleB
            self.restLength = restLength
            self.stiffness = stiffness
        }
    }
    
    /// 碰撞球体
    public struct CollisionSphere: Sendable {
        public var center: SIMD3<Float>
        public var radius: Float
        
        public init(center: SIMD3<Float>, radius: Float) {
            self.center = center
            self.radius = radius
        }
    }
    
    // MARK: - Properties
    
    /// 头发粒子系统
    public var hairParticles: [Particle] = []
    public var hairConstraints: [Constraint] = []
    
    /// 衣物粒子系统 (内衣层)
    public var innerClothParticles: [Particle] = []
    public var innerClothConstraints: [Constraint] = []
    
    /// 衣物粒子系统 (外袍层)
    public var outerClothParticles: [Particle] = []
    public var outerClothConstraints: [Constraint] = []
    
    /// 碰撞体
    public var collisionSpheres: [CollisionSphere] = []
    
    /// 风力
    public var windForce: SIMD3<Float> = .zero
    
    /// 风力湍流强度
    public var windTurbulence: Float = 0.2
    
    /// 重力
    public var gravity: SIMD3<Float> = SIMD3<Float>(0, -9.8, 0)
    
    /// 阻尼系数
    public var damping: Float = 0.98
    
    /// 约束求解迭代次数
    public var constraintIterations: Int = 4
    
    /// Metal 设备
    private let device: MTLDevice
    
    /// 粒子位置缓冲区 (用于 GPU 渲染)
    private var hairPositionBuffer: MTLBuffer?
    private var innerClothPositionBuffer: MTLBuffer?
    private var outerClothPositionBuffer: MTLBuffer?
    
    /// 时间累积 (用于湍流)
    private var time: Float = 0
    
    // MARK: - Initialization
    
    public init(device: MTLDevice) {
        self.device = device
        setupDefaultCollisionSpheres()
    }
    
    /// 设置默认碰撞球体 (身体碰撞)
    private func setupDefaultCollisionSpheres() {
        // 头部
        collisionSpheres.append(CollisionSphere(center: SIMD3<Float>(0, 0.25, 0), radius: 0.1))
        // 躯干
        collisionSpheres.append(CollisionSphere(center: SIMD3<Float>(0, 0.1, 0), radius: 0.12))
        collisionSpheres.append(CollisionSphere(center: SIMD3<Float>(0, -0.05, 0), radius: 0.1))
        // 肩膀
        collisionSpheres.append(CollisionSphere(center: SIMD3<Float>(0.15, 0.2, 0), radius: 0.05))
        collisionSpheres.append(CollisionSphere(center: SIMD3<Float>(-0.15, 0.2, 0), radius: 0.05))
    }
    
    // MARK: - Hair System Setup
    
    /// 初始化头发粒子系统
    /// - Parameters:
    ///   - strandCount: 发丝数量
    ///   - segmentsPerStrand: 每根发丝的分段数
    public func setupHairSystem(strandCount: Int, segmentsPerStrand: Int) {
        hairParticles.removeAll()
        hairConstraints.removeAll()
        
        let headCenter = SIMD3<Float>(0, 0.25, 0)
        let headRadius: Float = 0.1
        let hairLength: Float = 0.6
        
        for _ in 0..<strandCount {
            let baseParticleIdx = hairParticles.count
            
            // 发根位置 (头皮上)
            let theta = Float.random(in: 0.2...Float.pi * 0.6)
            let phi = Float.random(in: 0...Float.pi * 2)
            
            let rootPos = headCenter + SIMD3<Float>(
                sin(theta) * cos(phi) * headRadius,
                cos(theta) * headRadius,
                sin(theta) * sin(phi) * headRadius
            )
            
            // 发丝方向
            let strandDir = normalize(SIMD3<Float>(
                Float.random(in: -0.2...0.2),
                -1,
                Float.random(in: -0.3...0.1)
            ))
            
            let strandLength = hairLength * Float.random(in: 0.7...1.0)
            let segmentLength = strandLength / Float(segmentsPerStrand)
            
            // 创建发丝粒子
            for seg in 0...segmentsPerStrand {
                let t = Float(seg) / Float(segmentsPerStrand)
                let pos = rootPos + strandDir * strandLength * t
                
                let particle = Particle(
                    position: pos,
                    mass: 0.1 + t * 0.05,  // 发梢稍重
                    pinned: seg == 0  // 发根固定
                )
                hairParticles.append(particle)
                
                // 创建约束
                if seg > 0 {
                    let constraint = Constraint(
                        particleA: baseParticleIdx + seg - 1,
                        particleB: baseParticleIdx + seg,
                        restLength: segmentLength,
                        stiffness: 0.9
                    )
                    hairConstraints.append(constraint)
                }
            }
        }
        
        createHairPositionBuffer()
    }

    
    // MARK: - Cloth System Setup
    
    /// 初始化衣物粒子系统
    /// - Parameters:
    ///   - resolution: 网格分辨率
    ///   - layer: 衣物层 (0=内衣, 1=外袍)
    public func setupClothSystem(resolution: Int, layer: Int) {
        let particles: UnsafeMutablePointer<[Particle]>
        let constraints: UnsafeMutablePointer<[Constraint]>
        
        if layer == 0 {
            innerClothParticles.removeAll()
            innerClothConstraints.removeAll()
            particles = withUnsafeMutablePointer(to: &innerClothParticles) { $0 }
            constraints = withUnsafeMutablePointer(to: &innerClothConstraints) { $0 }
        } else {
            outerClothParticles.removeAll()
            outerClothConstraints.removeAll()
            particles = withUnsafeMutablePointer(to: &outerClothParticles) { $0 }
            constraints = withUnsafeMutablePointer(to: &outerClothConstraints) { $0 }
        }
        
        let layerOffset: Float = layer == 0 ? 0.01 : 0.025
        let robeLength: Float = layer == 0 ? 0.5 : 0.7
        let shoulderWidth: Float = 0.22 + layerOffset
        let hemWidth: Float = 0.35 + layerOffset
        
        // 创建布料网格粒子
        for row in 0...resolution {
            let t = Float(row) / Float(resolution)
            let y = 0.35 - t * robeLength
            let width = shoulderWidth + (hemWidth - shoulderWidth) * t
            
            for col in 0...resolution {
                let s = Float(col) / Float(resolution)
                let angle = (s - 0.5) * Float.pi * 0.8
                
                let x = sin(angle) * width
                let z = cos(angle) * (0.1 + layerOffset) - 0.05
                
                let particle = Particle(
                    position: SIMD3<Float>(x, y, z),
                    mass: 0.5,
                    pinned: row == 0  // 顶部固定
                )
                particles.pointee.append(particle)
            }
        }
        
        // 创建结构约束 (水平和垂直)
        let gridWidth = resolution + 1
        let restLengthH = (hemWidth - shoulderWidth) / Float(resolution) + shoulderWidth / Float(resolution)
        let restLengthV = robeLength / Float(resolution)
        
        for row in 0...resolution {
            for col in 0...resolution {
                let idx = row * gridWidth + col
                
                // 水平约束
                if col < resolution {
                    constraints.pointee.append(Constraint(
                        particleA: idx,
                        particleB: idx + 1,
                        restLength: restLengthH,
                        stiffness: 0.8
                    ))
                }
                
                // 垂直约束
                if row < resolution {
                    constraints.pointee.append(Constraint(
                        particleA: idx,
                        particleB: idx + gridWidth,
                        restLength: restLengthV,
                        stiffness: 0.8
                    ))
                }
                
                // 对角约束 (增加稳定性)
                if col < resolution && row < resolution {
                    let diagLength = sqrt(restLengthH * restLengthH + restLengthV * restLengthV)
                    constraints.pointee.append(Constraint(
                        particleA: idx,
                        particleB: idx + gridWidth + 1,
                        restLength: diagLength,
                        stiffness: 0.5
                    ))
                }
            }
        }
        
        if layer == 0 {
            createInnerClothPositionBuffer()
        } else {
            createOuterClothPositionBuffer()
        }
    }
    
    // MARK: - Physics Update
    
    /// 更新物理模拟
    /// - Parameter dt: 时间增量 (秒)
    public func update(dt: Float) {
        time += dt
        
        // 计算风力 (包含湍流)
        let turbulentWind = calculateTurbulentWind()
        
        // 更新头发
        updateParticles(&hairParticles, wind: turbulentWind, dt: dt)
        solveConstraints(&hairParticles, constraints: hairConstraints)
        resolveCollisions(&hairParticles)
        
        // 更新内衣层
        updateParticles(&innerClothParticles, wind: turbulentWind * 0.5, dt: dt)
        solveConstraints(&innerClothParticles, constraints: innerClothConstraints)
        resolveCollisions(&innerClothParticles)
        
        // 更新外袍层
        updateParticles(&outerClothParticles, wind: turbulentWind, dt: dt)
        solveConstraints(&outerClothParticles, constraints: outerClothConstraints)
        resolveCollisions(&outerClothParticles)
        
        // 上传到 GPU
        uploadPositionBuffers()
    }
    
    /// 计算带湍流的风力
    private func calculateTurbulentWind() -> SIMD3<Float> {
        let turbulenceX = sin(time * 2.3) * cos(time * 1.7) * windTurbulence
        let turbulenceY = sin(time * 1.9) * cos(time * 2.1) * windTurbulence * 0.3
        let turbulenceZ = cos(time * 2.7) * sin(time * 1.3) * windTurbulence
        
        return windForce + SIMD3<Float>(turbulenceX, turbulenceY, turbulenceZ) * length(windForce)
    }
    
    /// 更新粒子位置 (Verlet 积分)
    private func updateParticles(_ particles: inout [Particle], wind: SIMD3<Float>, dt: Float) {
        for i in 0..<particles.count {
            guard !particles[i].pinned else { continue }
            
            // 计算加速度
            let windAccel = wind / particles[i].mass
            particles[i].acceleration = gravity + windAccel
            
            // Verlet 积分: newPos = 2 * currentPos - previousPos + acceleration * dt²
            let currentPos = particles[i].position
            let previousPos = particles[i].previousPosition
            let acceleration = particles[i].acceleration
            
            let newPos = 2 * currentPos - previousPos + acceleration * dt * dt
            
            // 应用阻尼
            let velocity = (newPos - currentPos) * damping
            
            particles[i].previousPosition = currentPos
            particles[i].position = currentPos + velocity
        }
    }
    
    /// 求解约束
    private func solveConstraints(_ particles: inout [Particle], constraints: [Constraint]) {
        for _ in 0..<constraintIterations {
            for constraint in constraints {
                let idxA = constraint.particleA
                let idxB = constraint.particleB
                
                guard idxA < particles.count && idxB < particles.count else { continue }
                
                let posA = particles[idxA].position
                let posB = particles[idxB].position
                
                let delta = posB - posA
                let currentLength = length(delta)
                
                guard currentLength > 0.0001 else { continue }
                
                let diff = (currentLength - constraint.restLength) / currentLength
                let correction = delta * diff * 0.5 * constraint.stiffness
                
                if !particles[idxA].pinned {
                    particles[idxA].position = posA + correction
                }
                if !particles[idxB].pinned {
                    particles[idxB].position = posB - correction
                }
            }
        }
    }
    
    /// 碰撞检测和响应
    private func resolveCollisions(_ particles: inout [Particle]) {
        for i in 0..<particles.count {
            guard !particles[i].pinned else { continue }
            
            for sphere in collisionSpheres {
                let toParticle = particles[i].position - sphere.center
                let dist = length(toParticle)
                
                if dist < sphere.radius {
                    // 将粒子推出碰撞体
                    let normal = normalize(toParticle)
                    particles[i].position = sphere.center + normal * sphere.radius
                }
            }
        }
    }

    
    // MARK: - Wind Control
    
    /// 设置风力
    /// - Parameters:
    ///   - direction: 风向 (会被归一化)
    ///   - strength: 风力强度
    public func setWind(direction: SIMD3<Float>, strength: Float) {
        if length(direction) > 0.0001 {
            windForce = normalize(direction) * strength
        } else {
            windForce = .zero
        }
    }
    
    /// 设置风力湍流
    /// - Parameter turbulence: 湍流强度 (0-1)
    public func setWindTurbulence(_ turbulence: Float) {
        windTurbulence = max(0, min(1, turbulence))
    }
    
    // MARK: - Collision Sphere Management
    
    /// 更新碰撞球体位置 (跟随骨骼)
    /// - Parameter transforms: 骨骼变换矩阵
    public func updateCollisionSpheres(with transforms: [simd_float4x4]) {
        // 头部 (骨骼 6)
        if transforms.count > 6 {
            let headPos = SIMD3<Float>(transforms[6][3].x, transforms[6][3].y, transforms[6][3].z)
            if collisionSpheres.count > 0 {
                collisionSpheres[0].center = headPos
            }
        }
        
        // 躯干 (骨骼 3, 4)
        if transforms.count > 4 {
            let chestPos = SIMD3<Float>(transforms[4][3].x, transforms[4][3].y, transforms[4][3].z)
            if collisionSpheres.count > 1 {
                collisionSpheres[1].center = chestPos
            }
        }
        if transforms.count > 3 {
            let spinePos = SIMD3<Float>(transforms[3][3].x, transforms[3][3].y, transforms[3][3].z)
            if collisionSpheres.count > 2 {
                collisionSpheres[2].center = spinePos
            }
        }
    }
    
    // MARK: - GPU Buffers
    
    /// 创建头发位置缓冲区
    private func createHairPositionBuffer() {
        let bufferSize = hairParticles.count * MemoryLayout<SIMD3<Float>>.stride
        hairPositionBuffer = device.makeBuffer(length: max(bufferSize, 16), options: .storageModeShared)
    }
    
    /// 创建内衣位置缓冲区
    private func createInnerClothPositionBuffer() {
        let bufferSize = innerClothParticles.count * MemoryLayout<SIMD3<Float>>.stride
        innerClothPositionBuffer = device.makeBuffer(length: max(bufferSize, 16), options: .storageModeShared)
    }
    
    /// 创建外袍位置缓冲区
    private func createOuterClothPositionBuffer() {
        let bufferSize = outerClothParticles.count * MemoryLayout<SIMD3<Float>>.stride
        outerClothPositionBuffer = device.makeBuffer(length: max(bufferSize, 16), options: .storageModeShared)
    }
    
    /// 上传位置数据到 GPU
    private func uploadPositionBuffers() {
        // 头发
        if let buffer = hairPositionBuffer, !hairParticles.isEmpty {
            let positions = hairParticles.map { $0.position }
            buffer.contents().copyMemory(
                from: positions,
                byteCount: positions.count * MemoryLayout<SIMD3<Float>>.stride
            )
        }
        
        // 内衣
        if let buffer = innerClothPositionBuffer, !innerClothParticles.isEmpty {
            let positions = innerClothParticles.map { $0.position }
            buffer.contents().copyMemory(
                from: positions,
                byteCount: positions.count * MemoryLayout<SIMD3<Float>>.stride
            )
        }
        
        // 外袍
        if let buffer = outerClothPositionBuffer, !outerClothParticles.isEmpty {
            let positions = outerClothParticles.map { $0.position }
            buffer.contents().copyMemory(
                from: positions,
                byteCount: positions.count * MemoryLayout<SIMD3<Float>>.stride
            )
        }
    }
    
    /// 获取头发位置缓冲区
    public func getHairPositionBuffer() -> MTLBuffer? {
        return hairPositionBuffer
    }
    
    /// 获取内衣位置缓冲区
    public func getInnerClothPositionBuffer() -> MTLBuffer? {
        return innerClothPositionBuffer
    }
    
    /// 获取外袍位置缓冲区
    public func getOuterClothPositionBuffer() -> MTLBuffer? {
        return outerClothPositionBuffer
    }
    
    // MARK: - Debug / Testing
    
    /// 获取头发粒子数量
    public var hairParticleCount: Int {
        return hairParticles.count
    }
    
    /// 获取衣物粒子数量 (两层总和)
    public var clothParticleCount: Int {
        return innerClothParticles.count + outerClothParticles.count
    }
    
    /// 检查粒子是否在碰撞体内
    public func isParticleInsideCollision(_ position: SIMD3<Float>) -> Bool {
        for sphere in collisionSpheres {
            if length(position - sphere.center) < sphere.radius {
                return true
            }
        }
        return false
    }
}
