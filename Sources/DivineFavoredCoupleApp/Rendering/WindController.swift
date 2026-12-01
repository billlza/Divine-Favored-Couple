// WindController.swift
// 风场控制器
// Requirements: 1.3.1, 1.3.2, 1.3.3, 1.3.4, 1.3.5

import Foundation

/// 风场控制器
/// 管理统一风向和各层风动效果
public class WindController {
    
    // MARK: - Properties
    
    /// 风向（弧度）- 主方向固定
    public private(set) var direction: Float
    
    /// 风力强度 (0-1)
    public private(set) var strength: Float
    
    /// 风相位（0-2π）
    public private(set) var phase: Float = 0
    
    /// 相位速度
    private let phaseSpeed: Float
    
    // MARK: - Initialization
    
    public init(config: WindConfig) {
        self.direction = config.directionRadians
        self.strength = Float(config.strengthPermille) / 1000.0
        self.phaseSpeed = Float(config.phaseSpeed) / 100.0
    }
    
    public convenience init() {
        self.init(config: CangyunSceneConfig.wind)
    }
    
    // MARK: - Update
    
    /// 更新风相位
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        phase += dt * phaseSpeed
        if phase > 2 * .pi {
            phase -= 2 * .pi
        }
    }
    
    // MARK: - Wind Calculation
    
    /// 计算指定层的风动偏移
    /// - Parameters:
    ///   - layerIndex: 层索引
    ///   - amplitude: 振幅
    ///   - frequency: 频率
    /// - Returns: 风动偏移 (x, y)
    public func calculateWindOffset(
        layerIndex: Int,
        amplitude: Float,
        frequency: Float
    ) -> (x: Float, y: Float) {
        let layerPhaseOffset = Float(layerIndex) * 0.3
        let effectivePhase = phase * frequency + layerPhaseOffset
        
        // 风向分量
        let dirX = cos(direction)
        let dirY = sin(direction)
        
        // 计算风动偏移
        let magnitude = sin(effectivePhase) * amplitude * strength * 30
        let x = magnitude * dirX
        let y = magnitude * dirY * 0.3  // Y 方向较小
        
        return (x, y)
    }
    
    /// 计算角色风动偏移
    /// 与 L5 同相位但有轻微偏移
    /// - Returns: 风动偏移 (x, y)
    public func calculateCharacterWindOffset() -> (x: Float, y: Float) {
        // L5 的相位偏移 + 角色额外偏移
        let characterPhaseOffset: Float = 5 * 0.3 + 0.15
        let effectivePhase = phase * 0.4 + characterPhaseOffset  // L5 频率
        
        // 风向分量
        let dirX = cos(direction)
        let dirY = sin(direction)
        
        // 角色风动幅度较小
        let amplitude: Float = 0.6
        let magnitude = sin(effectivePhase) * amplitude * strength * 15
        let x = magnitude * dirX
        let y = magnitude * dirY * 0.5
        
        return (x, y)
    }
    
    /// 计算旗幡风动（L3）
    /// 中等振幅，低频率
    public func calculateFlagWindOffset() -> (x: Float, y: Float) {
        return calculateWindOffset(layerIndex: 3, amplitude: 0.5, frequency: 0.3)
    }
    
    /// 计算树叶风动（L4）
    /// 小振幅，稍高频率
    public func calculateLeafWindOffset() -> (x: Float, y: Float) {
        return calculateWindOffset(layerIndex: 4, amplitude: 0.3, frequency: 0.5)
    }
    
    /// 计算纱幔风动（L5）
    /// 最大振幅，"动"的存在感
    public func calculateGauzeWindOffset() -> (x: Float, y: Float) {
        return calculateWindOffset(layerIndex: 5, amplitude: 0.8, frequency: 0.4)
    }
    
    // MARK: - Configuration
    
    /// 设置风力强度
    public func setStrength(_ strength: Float) {
        self.strength = max(0, min(1, strength))
    }
}
