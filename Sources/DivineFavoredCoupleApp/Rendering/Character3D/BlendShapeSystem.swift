// BlendShapeSystem.swift
// 面部表情混合变形系统
// Requirements: 3.1, 3.2, 3.3, 3.4

import Metal
import simd

/// 混合变形系统
/// 支持 20+ 面部表情和眨眼动画
public final class BlendShapeSystem {
    
    // MARK: - Expression Enum
    
    /// 表情类型 (22 种)
    public enum Expression: String, CaseIterable, Sendable {
        // 基础表情 (6)
        case neutral
        case smile
        case sad
        case surprised
        case angry
        case thoughtful
        
        // 眼睛状态 (7)
        case eyesOpen
        case eyesHalf
        case eyesClosed
        case eyesLookLeft
        case eyesLookRight
        case eyesLookUp
        case eyesLookDown
        
        // 嘴巴状态 (9)
        case mouthClosed
        case mouthSlightlyOpen
        case mouthA
        case mouthE
        case mouthI
        case mouthO
        case mouthU
        case mouthSmile
        case mouthSad
    }
    
    // MARK: - Properties
    
    /// 表情权重 (0-1)
    public var weights: [Expression: Float] = [:]
    
    /// 目标权重 (用于过渡)
    private var targetWeights: [Expression: Float] = [:]
    
    /// 过渡进度
    private var transitionProgress: Float = 1.0
    
    /// 过渡时长
    private var transitionDuration: Float = 0.3
    
    /// 眨眼计时器
    private var blinkTimer: Float = 0
    
    /// 下次眨眼时间 (2-4 秒随机)
    private var nextBlinkTime: Float = 3.0
    
    /// 眨眼状态
    private var isBlinking: Bool = false
    
    /// 眨眼进度
    private var blinkProgress: Float = 0
    
    /// 眨眼持续时间
    private let blinkDuration: Float = 0.15
    
    /// Metal 设备
    private let device: MTLDevice
    
    /// 混合变形缓冲区
    private var blendShapeBuffer: MTLBuffer?
    
    // MARK: - Initialization
    
    public init(device: MTLDevice) {
        self.device = device
        
        // 初始化所有权重为 0
        for expression in Expression.allCases {
            weights[expression] = 0
        }
        
        // 默认表情
        weights[.neutral] = 1.0
        weights[.eyesOpen] = 1.0
        weights[.mouthClosed] = 1.0
        
        // 随机初始眨眼时间
        nextBlinkTime = Float.random(in: 2.0...4.0)
        
        createBlendShapeBuffer()
    }
    
    /// 创建混合变形缓冲区
    private func createBlendShapeBuffer() {
        let bufferSize = Expression.allCases.count * MemoryLayout<Float>.stride
        blendShapeBuffer = device.makeBuffer(length: bufferSize, options: .storageModeShared)
    }
    
    // MARK: - Update
    
    /// 更新表情系统
    /// - Parameter dt: 时间增量 (秒)
    public func update(dt: Float) {
        // 更新表情过渡
        updateTransition(dt: dt)
        
        // 更新眨眼
        updateBlink(dt: dt)
        
        // 上传到 GPU
        uploadBlendShapeData()
    }
    
    /// 更新表情过渡
    private func updateTransition(dt: Float) {
        guard transitionProgress < 1.0 else { return }
        
        transitionProgress += dt / transitionDuration
        if transitionProgress >= 1.0 {
            transitionProgress = 1.0
            // 完成过渡
            for (expression, targetWeight) in targetWeights {
                weights[expression] = targetWeight
            }
            targetWeights.removeAll()
        } else {
            // 插值
            for (expression, targetWeight) in targetWeights {
                let currentWeight = weights[expression] ?? 0
                weights[expression] = currentWeight + (targetWeight - currentWeight) * (dt / transitionDuration)
            }
        }
    }
    
    /// 更新眨眼动画
    private func updateBlink(dt: Float) {
        blinkTimer += dt
        
        if isBlinking {
            // 眨眼进行中
            blinkProgress += dt / blinkDuration
            
            if blinkProgress < 0.5 {
                // 闭眼阶段
                let closeProgress = blinkProgress * 2
                weights[.eyesOpen] = 1.0 - closeProgress
                weights[.eyesHalf] = closeProgress < 0.5 ? closeProgress * 2 : (1 - closeProgress) * 2
                weights[.eyesClosed] = closeProgress > 0.5 ? (closeProgress - 0.5) * 2 : 0
            } else {
                // 睁眼阶段
                let openProgress = (blinkProgress - 0.5) * 2
                weights[.eyesClosed] = 1.0 - openProgress
                weights[.eyesHalf] = openProgress < 0.5 ? openProgress * 2 : (1 - openProgress) * 2
                weights[.eyesOpen] = openProgress > 0.5 ? (openProgress - 0.5) * 2 : 0
            }
            
            if blinkProgress >= 1.0 {
                // 眨眼结束
                isBlinking = false
                blinkProgress = 0
                weights[.eyesOpen] = 1.0
                weights[.eyesHalf] = 0
                weights[.eyesClosed] = 0
                
                // 设置下次眨眼时间
                nextBlinkTime = Float.random(in: 2.0...4.0)
                blinkTimer = 0
            }
        } else {
            // 等待下次眨眼
            if blinkTimer >= nextBlinkTime {
                isBlinking = true
                blinkProgress = 0
            }
        }
    }
    
    // MARK: - Expression Control
    
    /// 设置表情
    /// - Parameters:
    ///   - expression: 目标表情
    ///   - weight: 权重 (0-1)
    ///   - transitionDuration: 过渡时长 (0.2-0.5 秒)
    public func setExpression(_ expression: Expression, weight: Float, transitionDuration: Float = 0.3) {
        let clampedWeight = max(0, min(1, weight))
        let clampedDuration = max(0.2, min(0.5, transitionDuration))
        
        targetWeights[expression] = clampedWeight
        self.transitionDuration = clampedDuration
        transitionProgress = 0
    }
    
    /// 设置复合表情
    /// - Parameters:
    ///   - expressions: 表情权重字典
    ///   - transitionDuration: 过渡时长
    public func setExpressions(_ expressions: [Expression: Float], transitionDuration: Float = 0.3) {
        for (expression, weight) in expressions {
            targetWeights[expression] = max(0, min(1, weight))
        }
        self.transitionDuration = max(0.2, min(0.5, transitionDuration))
        transitionProgress = 0
    }
    
    /// 重置为中性表情
    public func resetToNeutral(transitionDuration: Float = 0.3) {
        targetWeights.removeAll()
        for expression in Expression.allCases {
            targetWeights[expression] = 0
        }
        targetWeights[.neutral] = 1.0
        targetWeights[.eyesOpen] = 1.0
        targetWeights[.mouthClosed] = 1.0
        
        self.transitionDuration = max(0.2, min(0.5, transitionDuration))
        transitionProgress = 0
    }
    
    /// 触发眨眼
    public func triggerBlink() {
        if !isBlinking {
            isBlinking = true
            blinkProgress = 0
        }
    }
    
    // MARK: - GPU Data
    
    /// 上传混合变形数据到 GPU
    private func uploadBlendShapeData() {
        guard let buffer = blendShapeBuffer else { return }
        
        var weightArray: [Float] = []
        for expression in Expression.allCases {
            weightArray.append(weights[expression] ?? 0)
        }
        
        buffer.contents().copyMemory(
            from: weightArray,
            byteCount: weightArray.count * MemoryLayout<Float>.stride
        )
    }
    
    /// 获取混合变形缓冲区
    public func getBlendShapeBuffer() -> MTLBuffer? {
        return blendShapeBuffer
    }
    
    /// 获取当前表情权重数组
    public func getWeightArray() -> [Float] {
        return Expression.allCases.map { weights[$0] ?? 0 }
    }
}
