// WindController.swift
// 风场控制器
// Requirements: 1.5

import Foundation

/// 风场控制器
/// 维护全局 windPhase(t)，所有受风元素共享
public final class WindController: @unchecked Sendable {
    
    /// 风场配置
    private var config: WindConfig
    
    /// 当前风相位（弧度）
    private var windPhase: Float = 0
    
    public init(config: WindConfig = .default) {
        self.config = config
    }
    
    // MARK: - Public Methods
    
    /// 更新风相位
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        let phaseSpeed = Float(config.phaseSpeedPermille) / 1000.0
        windPhase += phaseSpeed * dt
        
        // 保持相位在 [0, 2π] 范围内
        let twoPi = Float.pi * 2
        while windPhase > twoPi {
            windPhase -= twoPi
        }
    }
    
    /// 获取当前风相位
    public func getWindPhase() -> Float {
        windPhase
    }
    
    /// 获取当前风强度
    public func getWindStrength() -> Float {
        Float(config.strengthPermille) / 1000.0
    }
    
    /// 获取元素的风动偏移
    /// - Parameter windFlags: 元素的风响应参数
    /// - Returns: 偏移量（Vec2，permille）
    public func getOffset(for windFlags: WindFlags) -> Vec2 {
        guard windFlags.affected else {
            return .zero
        }
        
        let amplitude = Float(windFlags.amplitudePermille) / 1000.0
        let freqMult = Float(windFlags.freqMultPermille) / 1000.0
        let phaseOffset = Float(windFlags.phaseOffsetPermille) / 1000.0
        let strength = getWindStrength()
        
        // offset = amplitude * strength * sin(windPhase * freqMult + phaseOffset)
        let offset = amplitude * strength * sin(windPhase * freqMult + phaseOffset)
        
        // 根据风向计算 X/Y 分量
        let direction = Float(config.directionPermille) / 1000.0
        let offsetX = offset * cos(direction)
        let offsetY = offset * sin(direction)
        
        return Vec2(
            x: Int32(offsetX * 1000),
            y: Int32(offsetY * 1000)
        )
    }
    
    /// 获取角色风响应的偏移
    /// - Parameter windResponse: 角色的风响应参数
    /// - Returns: 发丝和衣袖的偏移量
    public func getCharacterOffset(for windResponse: WindResponse) -> (hair: Vec2, sleeve: Vec2) {
        let freqMult = Float(windResponse.freqMultPermille) / 1000.0
        let phaseOffset = Float(windResponse.phaseOffsetPermille) / 1000.0
        let strength = getWindStrength()
        
        let baseOffset = sin(windPhase * freqMult + phaseOffset) * strength
        
        let hairAmplitude = Float(windResponse.hairAmplitudePermille) / 1000.0
        let sleeveAmplitude = Float(windResponse.sleeveAmplitudePermille) / 1000.0
        
        let direction = Float(config.directionPermille) / 1000.0
        
        let hairOffset = Vec2(
            x: Int32(hairAmplitude * baseOffset * cos(direction) * 1000),
            y: Int32(hairAmplitude * baseOffset * sin(direction) * 1000)
        )
        
        let sleeveOffset = Vec2(
            x: Int32(sleeveAmplitude * baseOffset * cos(direction) * 1000),
            y: Int32(sleeveAmplitude * baseOffset * sin(direction) * 1000)
        )
        
        return (hair: hairOffset, sleeve: sleeveOffset)
    }
    
    /// 设置风场配置
    public func setConfig(_ config: WindConfig) {
        self.config = config
    }
    
    /// 获取当前配置
    public func getConfig() -> WindConfig {
        config
    }
    
    /// 重置风相位
    public func reset() {
        windPhase = 0
    }
}
