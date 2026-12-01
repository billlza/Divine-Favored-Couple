// CharacterAnimator.swift
// 角色动画器
// Requirements: 2.1, 2.2, 2.3, 2.4, 2.5

import Foundation

/// 角色动画器
/// 实现分层立绘的呼吸、眨眼、风动、光晕同步和视线偏移
public final class CharacterAnimator: @unchecked Sendable {
    
    /// 角色配置
    private var rig: CharacterRig
    
    /// 风场控制器引用
    private weak var windController: WindController?
    
    // MARK: - Animation State
    
    /// 呼吸相位（弧度）
    private var breathingPhase: Float = 0
    
    /// 眨眼状态
    private var blinkState: BlinkState = .open
    
    /// 下次眨眼时间（毫秒）
    private var nextBlinkTimeMillis: Int32 = 0
    
    /// 当前眨眼进度（0-1）
    private var blinkProgress: Float = 0
    
    /// 视线偏移
    private var gazeOffset: Vec2 = .zero
    
    /// 目标视线偏移
    private var targetGazeOffset: Vec2 = .zero
    
    /// 下次视线偏移时间（毫秒）
    private var nextGazeShiftTimeMillis: Int32 = 0
    
    /// 视线过渡进度（0-1）
    private var gazeTransitionProgress: Float = 1.0
    
    /// 累计时间（毫秒）
    private var elapsedTimeMillis: Int32 = 0
    
    /// 随机数生成器
    private var rng: UInt64 = 12345
    
    public init(rig: CharacterRig = .default, windController: WindController? = nil) {
        self.rig = rig
        self.windController = windController
        scheduleNextBlink()
        scheduleNextGazeShift()
    }
    
    // MARK: - Public Methods
    
    /// 更新动画状态
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        let dtMillis = Int32(dt * 1000)
        elapsedTimeMillis += dtMillis
        
        updateBreathing(dt: dt)
        updateBlink(dtMillis: dtMillis)
        updateGaze(dt: dt)
    }
    
    /// 获取当前动画状态
    public func getAnimationState() -> CharacterAnimationState {
        // 计算呼吸偏移
        let breathingOffset = calculateBreathingOffset()
        
        // 计算风动偏移
        let windOffset = calculateWindOffset()
        
        // 计算光晕强度
        let haloIntensity = calculateHaloIntensity()
        
        return CharacterAnimationState(
            breathingOffset: breathingOffset,
            blinkProgress: blinkProgress,
            isBlinking: blinkState != .open,
            windHairOffset: windOffset.hair,
            windSleeveOffset: windOffset.sleeve,
            gazeOffset: gazeOffset,
            haloIntensityPermille: haloIntensity
        )
    }
    
    /// 获取呼吸相位（弧度）
    public func getBreathingPhase() -> Float {
        breathingPhase
    }
    
    /// 获取眨眼进度（0=睁眼, 1=闭眼）
    public func getBlinkProgress() -> Float {
        blinkProgress
    }
    
    /// 获取视线偏移
    public func getGazeOffset() -> Vec2 {
        gazeOffset
    }
    
    /// 设置角色配置
    public func setRig(_ rig: CharacterRig) {
        self.rig = rig
    }
    
    /// 获取当前配置
    public func getRig() -> CharacterRig {
        rig
    }
    
    /// 设置风场控制器
    public func setWindController(_ controller: WindController?) {
        windController = controller
    }
    
    /// 强制触发眨眼
    public func triggerBlink() {
        if blinkState == .open {
            blinkState = .closing
            blinkProgress = 0
        }
    }
    
    /// 重置动画状态
    public func reset() {
        breathingPhase = 0
        blinkState = .open
        blinkProgress = 0
        gazeOffset = .zero
        targetGazeOffset = .zero
        gazeTransitionProgress = 1.0
        elapsedTimeMillis = 0
        scheduleNextBlink()
        scheduleNextGazeShift()
    }
    
    // MARK: - Private Methods
    
    private func updateBreathing(dt: Float) {
        // 呼吸频率：cyclesPerMinutePermille / 60000 = cycles per millisecond
        let cyclesPerSecond = Float(rig.breathingCurve.cyclesPerMinutePermille) / 60000.0
        let phaseSpeed = cyclesPerSecond * 2 * Float.pi
        
        breathingPhase += phaseSpeed * dt
        
        // 保持相位在 [0, 2π] 范围内
        let twoPi = Float.pi * 2
        while breathingPhase > twoPi {
            breathingPhase -= twoPi
        }
    }
    
    private func updateBlink(dtMillis: Int32) {
        switch blinkState {
        case .open:
            // 检查是否到达眨眼时间
            if elapsedTimeMillis >= nextBlinkTimeMillis {
                blinkState = .closing
                blinkProgress = 0
            }
            
        case .closing:
            // 闭眼动画
            let duration = Float(rig.blinkTiming.blinkDurationMillis) / 2.0
            blinkProgress += Float(dtMillis) / duration
            
            if blinkProgress >= 1.0 {
                blinkProgress = 1.0
                blinkState = .opening
            }
            
        case .opening:
            // 睁眼动画
            let duration = Float(rig.blinkTiming.blinkDurationMillis) / 2.0
            blinkProgress -= Float(dtMillis) / duration
            
            if blinkProgress <= 0 {
                blinkProgress = 0
                blinkState = .open
                scheduleNextBlink()
            }
        }
    }
    
    private func updateGaze(dt: Float) {
        // 检查是否到达视线偏移时间
        if elapsedTimeMillis >= nextGazeShiftTimeMillis && gazeTransitionProgress >= 1.0 {
            // 生成新的目标视线偏移
            let maxX = rig.gazeBehavior.maxOffset.x
            let maxY = rig.gazeBehavior.maxOffset.y
            
            targetGazeOffset = Vec2(
                x: randomInt32(in: -maxX...maxX),
                y: randomInt32(in: -maxY...maxY)
            )
            gazeTransitionProgress = 0
        }
        
        // 平滑过渡到目标视线
        if gazeTransitionProgress < 1.0 {
            let transitionSpeed: Float = 2.0  // 0.5秒完成过渡
            gazeTransitionProgress = min(1.0, gazeTransitionProgress + dt * transitionSpeed)
            
            // 使用 ease-out 插值
            let t = 1.0 - pow(1.0 - gazeTransitionProgress, 2)
            
            let startX = Float(gazeOffset.x)
            let startY = Float(gazeOffset.y)
            let endX = Float(targetGazeOffset.x)
            let endY = Float(targetGazeOffset.y)
            
            gazeOffset = Vec2(
                x: Int32(startX + (endX - startX) * t),
                y: Int32(startY + (endY - startY) * t)
            )
            
            if gazeTransitionProgress >= 1.0 {
                gazeOffset = targetGazeOffset
                scheduleNextGazeShift()
            }
        }
    }
    
    private func calculateBreathingOffset() -> CharacterBreathingOffset {
        let breathValue = sin(breathingPhase)
        
        let chestAmplitude = Float(rig.breathingCurve.chestAmplitudePermille) / 1000.0
        let shoulderAmplitude = Float(rig.breathingCurve.shoulderAmplitudePermille) / 1000.0
        
        return CharacterBreathingOffset(
            chestOffsetPermille: Int32(breathValue * chestAmplitude * 1000),
            shoulderOffsetPermille: Int32(breathValue * shoulderAmplitude * 1000)
        )
    }
    
    private func calculateWindOffset() -> (hair: Vec2, sleeve: Vec2) {
        guard let windController = windController else {
            return (hair: .zero, sleeve: .zero)
        }
        
        return windController.getCharacterOffset(for: rig.windResponse)
    }
    
    private func calculateHaloIntensity() -> Int32 {
        let baseIntensity = rig.haloConfig.baseIntensityPermille
        
        if rig.haloConfig.breathingSync {
            // 光晕与呼吸同步
            let breathValue = sin(breathingPhase)
            let amplitude = rig.haloConfig.breathingAmplitudePermille
            return baseIntensity + Int32(Float(amplitude) * breathValue)
        }
        
        return baseIntensity
    }
    
    private func scheduleNextBlink() {
        let minInterval = rig.blinkTiming.minIntervalMillis
        let maxInterval = rig.blinkTiming.maxIntervalMillis
        let interval = randomInt32(in: minInterval...maxInterval)
        nextBlinkTimeMillis = elapsedTimeMillis + interval
    }
    
    private func scheduleNextGazeShift() {
        let minInterval = rig.gazeBehavior.idleShiftMinIntervalMillis
        let maxInterval = rig.gazeBehavior.idleShiftMaxIntervalMillis
        let interval = randomInt32(in: minInterval...maxInterval)
        nextGazeShiftTimeMillis = elapsedTimeMillis + interval
    }
    
    // Simple LCG random number generator
    private func randomInt32(in range: ClosedRange<Int32>) -> Int32 {
        rng = rng &* 6364136223846793005 &+ 1442695040888963407
        let random = UInt32(truncatingIfNeeded: rng >> 33)
        let rangeSize = UInt32(range.upperBound - range.lowerBound + 1)
        return range.lowerBound + Int32(random % rangeSize)
    }
}

// MARK: - Supporting Types

/// 眨眼状态
public enum BlinkState: Sendable {
    case open
    case closing
    case opening
}

/// 角色动画状态
public struct CharacterAnimationState: Sendable, Equatable {
    /// 呼吸偏移
    public let breathingOffset: CharacterBreathingOffset
    /// 眨眼进度（0=睁眼, 1=闭眼）
    public let blinkProgress: Float
    /// 是否正在眨眼
    public let isBlinking: Bool
    /// 发丝风动偏移
    public let windHairOffset: Vec2
    /// 衣袖风动偏移
    public let windSleeveOffset: Vec2
    /// 视线偏移
    public let gazeOffset: Vec2
    /// 光晕强度（permille）
    public let haloIntensityPermille: Int32
    
    public init(
        breathingOffset: CharacterBreathingOffset = .zero,
        blinkProgress: Float = 0,
        isBlinking: Bool = false,
        windHairOffset: Vec2 = .zero,
        windSleeveOffset: Vec2 = .zero,
        gazeOffset: Vec2 = .zero,
        haloIntensityPermille: Int32 = 700
    ) {
        self.breathingOffset = breathingOffset
        self.blinkProgress = blinkProgress
        self.isBlinking = isBlinking
        self.windHairOffset = windHairOffset
        self.windSleeveOffset = windSleeveOffset
        self.gazeOffset = gazeOffset
        self.haloIntensityPermille = haloIntensityPermille
    }
}

/// 呼吸偏移
public struct CharacterBreathingOffset: Sendable, Equatable {
    /// 胸部偏移（permille）
    public let chestOffsetPermille: Int32
    /// 肩部偏移（permille）
    public let shoulderOffsetPermille: Int32
    
    public init(chestOffsetPermille: Int32 = 0, shoulderOffsetPermille: Int32 = 0) {
        self.chestOffsetPermille = chestOffsetPermille
        self.shoulderOffsetPermille = shoulderOffsetPermille
    }
    
    public static let zero = CharacterBreathingOffset()
    
    /// 转换为 Float 值
    public var chestOffsetFloat: Float { Float(chestOffsetPermille) / 1000.0 }
    public var shoulderOffsetFloat: Float { Float(shoulderOffsetPermille) / 1000.0 }
}
