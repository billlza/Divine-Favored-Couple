// CharacterRig.swift
// 角色动画配置数据模型
// Requirements: 2.1, 2.2, 2.3, 2.4, 2.5

import Foundation

/// 眨眼时序配置
public struct BlinkTiming: Codable, Sendable, Equatable {
    /// 最小间隔（毫秒，2000 = 2.0 秒）
    public var minIntervalMillis: Int32
    /// 最大间隔（毫秒，4000 = 4.0 秒）
    public var maxIntervalMillis: Int32
    /// 眨眼持续时间（毫秒，150 = 0.15 秒）
    public var blinkDurationMillis: Int32
    
    public init(
        minIntervalMillis: Int32 = 2000,
        maxIntervalMillis: Int32 = 4000,
        blinkDurationMillis: Int32 = 150
    ) {
        self.minIntervalMillis = minIntervalMillis
        self.maxIntervalMillis = maxIntervalMillis
        self.blinkDurationMillis = blinkDurationMillis
    }
    
    /// 验证配置是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        
        if minIntervalMillis < 2000 {
            errors.append("BlinkTiming.minIntervalMillis must be >= 2000, got \(minIntervalMillis)")
        }
        
        if maxIntervalMillis > 4000 {
            errors.append("BlinkTiming.maxIntervalMillis must be <= 4000, got \(maxIntervalMillis)")
        }
        
        if minIntervalMillis > maxIntervalMillis {
            errors.append("BlinkTiming.minIntervalMillis (\(minIntervalMillis)) must be <= maxIntervalMillis (\(maxIntervalMillis))")
        }
        
        return errors
    }
    
    /// 默认配置
    public static let `default` = BlinkTiming()
}

/// 呼吸曲线配置
public struct BreathingCurve: Codable, Sendable, Equatable {
    /// 每分钟呼吸次数（permille: 12000-15000 = 12-15 cpm）
    public var cyclesPerMinutePermille: Int32
    /// 胸部振幅（像素 * 1000）
    public var chestAmplitudePermille: Int32
    /// 肩部振幅（像素 * 1000）
    public var shoulderAmplitudePermille: Int32
    
    public init(
        cyclesPerMinutePermille: Int32 = 13000,
        chestAmplitudePermille: Int32 = 3000,
        shoulderAmplitudePermille: Int32 = 1500
    ) {
        self.cyclesPerMinutePermille = cyclesPerMinutePermille
        self.chestAmplitudePermille = chestAmplitudePermille
        self.shoulderAmplitudePermille = shoulderAmplitudePermille
    }
    
    /// 验证配置是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        
        if cyclesPerMinutePermille < 12000 || cyclesPerMinutePermille > 15000 {
            errors.append("BreathingCurve.cyclesPerMinutePermille must be in [12000, 15000], got \(cyclesPerMinutePermille)")
        }
        
        return errors
    }
    
    /// 默认配置
    public static let `default` = BreathingCurve()
    
    /// 转换为运行时 Float 值
    public var cyclesPerMinuteFloat: Float { Float(cyclesPerMinutePermille) / 1000.0 }
    public var chestAmplitudeFloat: Float { Float(chestAmplitudePermille) / 1000.0 }
    public var shoulderAmplitudeFloat: Float { Float(shoulderAmplitudePermille) / 1000.0 }
}

/// 风响应配置
public struct WindResponse: Codable, Sendable, Equatable {
    /// 发丝振幅（像素 * 1000）
    public var hairAmplitudePermille: Int32
    /// 衣袖振幅（像素 * 1000）
    public var sleeveAmplitudePermille: Int32
    /// 频率倍数（1000 = 1x）
    public var freqMultPermille: Int32
    /// 相位偏移（弧度 * 1000）
    public var phaseOffsetPermille: Int32
    
    public init(
        hairAmplitudePermille: Int32 = 5000,
        sleeveAmplitudePermille: Int32 = 3000,
        freqMultPermille: Int32 = 1000,
        phaseOffsetPermille: Int32 = 0
    ) {
        self.hairAmplitudePermille = hairAmplitudePermille
        self.sleeveAmplitudePermille = sleeveAmplitudePermille
        self.freqMultPermille = freqMultPermille
        self.phaseOffsetPermille = phaseOffsetPermille
    }
    
    /// 默认配置
    public static let `default` = WindResponse()
    
    /// 转换为运行时 Float 值
    public var hairAmplitudeFloat: Float { Float(hairAmplitudePermille) / 1000.0 }
    public var sleeveAmplitudeFloat: Float { Float(sleeveAmplitudePermille) / 1000.0 }
    public var freqMultFloat: Float { Float(freqMultPermille) / 1000.0 }
    public var phaseOffsetFloat: Float { Float(phaseOffsetPermille) / 1000.0 }
}

/// 视线行为配置
public struct GazeBehavior: Codable, Sendable, Equatable {
    /// 空闲时视线偏移最小间隔（毫秒）
    public var idleShiftMinIntervalMillis: Int32
    /// 空闲时视线偏移最大间隔（毫秒）
    public var idleShiftMaxIntervalMillis: Int32
    /// 最大偏移量（像素 * 1000）
    public var maxOffset: Vec2
    
    public init(
        idleShiftMinIntervalMillis: Int32 = 5000,
        idleShiftMaxIntervalMillis: Int32 = 15000,
        maxOffset: Vec2 = Vec2(x: 10000, y: 5000)
    ) {
        self.idleShiftMinIntervalMillis = idleShiftMinIntervalMillis
        self.idleShiftMaxIntervalMillis = idleShiftMaxIntervalMillis
        self.maxOffset = maxOffset
    }
    
    /// 验证配置是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        
        if idleShiftMinIntervalMillis > idleShiftMaxIntervalMillis {
            errors.append("GazeBehavior.idleShiftMinIntervalMillis (\(idleShiftMinIntervalMillis)) must be <= idleShiftMaxIntervalMillis (\(idleShiftMaxIntervalMillis))")
        }
        
        return errors
    }
    
    /// 默认配置
    public static let `default` = GazeBehavior()
}

/// 光晕配置
public struct HaloConfig: Codable, Sendable, Equatable {
    /// 基础强度（permille: 0-1000）
    public var baseIntensityPermille: Int32
    /// 是否与呼吸同步
    public var breathingSync: Bool
    /// 呼吸振幅（强度变化 * 1000）
    public var breathingAmplitudePermille: Int32
    
    public init(
        baseIntensityPermille: Int32 = 600,
        breathingSync: Bool = true,
        breathingAmplitudePermille: Int32 = 200
    ) {
        self.baseIntensityPermille = baseIntensityPermille
        self.breathingSync = breathingSync
        self.breathingAmplitudePermille = breathingAmplitudePermille
    }
    
    /// 默认配置
    public static let `default` = HaloConfig()
    
    /// 转换为运行时 Float 值
    public var baseIntensityFloat: Float { Float(baseIntensityPermille) / 1000.0 }
    public var breathingAmplitudeFloat: Float { Float(breathingAmplitudePermille) / 1000.0 }
}

/// 动画状态枚举
public enum AnimationState: String, CaseIterable, Codable, Sendable {
    case idle           // 待机
    case meditation     // 打坐
    case combatReady    // 战斗准备
    case casting        // 施法
    case injured        // 受伤
    case victory        // 胜利
}

/// 面部表情枚举
public enum Expression: String, CaseIterable, Codable, Sendable {
    // 基础表情 (6)
    case neutral
    case smile
    case sad
    case surprised
    case angry
    case thoughtful
    
    // 眼睛状态 (6)
    case eyesOpen
    case eyesHalf
    case eyesClosed
    case eyesLookLeft
    case eyesLookRight
    case eyesLookUp
    
    // 嘴巴状态 (8)
    case mouthClosed
    case mouthSlightlyOpen
    case mouthA
    case mouthE
    case mouthI
    case mouthO
    case mouthU
    case mouthSmile
    
    // 额外表情 (2)
    case eyesLookDown
    case mouthSad
}

/// 角色动画配置
public struct CharacterRig: Codable, Sendable, Equatable {
    /// 眨眼时序
    public let blinkTiming: BlinkTiming
    /// 呼吸曲线
    public let breathingCurve: BreathingCurve
    /// 风响应
    public let windResponse: WindResponse
    /// 视线行为
    public let gazeBehavior: GazeBehavior
    /// 光晕配置
    public let haloConfig: HaloConfig
    
    public init(
        blinkTiming: BlinkTiming = .default,
        breathingCurve: BreathingCurve = .default,
        windResponse: WindResponse = .default,
        gazeBehavior: GazeBehavior = .default,
        haloConfig: HaloConfig = .default
    ) {
        self.blinkTiming = blinkTiming
        self.breathingCurve = breathingCurve
        self.windResponse = windResponse
        self.gazeBehavior = gazeBehavior
        self.haloConfig = haloConfig
    }
    
    /// 验证配置是否有效
    public func validate() -> [String] {
        var errors: [String] = []
        errors.append(contentsOf: blinkTiming.validate())
        errors.append(contentsOf: breathingCurve.validate())
        errors.append(contentsOf: gazeBehavior.validate())
        return errors
    }
    
    /// 默认配置
    public static let `default` = CharacterRig()
    
    // MARK: - 3D Character Properties (Requirements: 2.1, 3.1, 9.1)
    
    /// 骨骼数量 (Property 4: >= 60)
    /// 包括: 脊柱(5) + 手臂(6) + 手指(30) + 腿(6) + 头颈(3) + 头发(10) + 衣物(8) = 68
    public var boneCount: Int { 68 }
    
    /// 呼吸频率 (每分钟次数)
    public var breathingCyclesPerMinute: Float {
        breathingCurve.cyclesPerMinuteFloat
    }
    
    /// 默认动画混合时长 (秒)
    public var defaultBlendDuration: Float { 0.4 }
    
    /// 最小眨眼间隔 (秒)
    public var minBlinkInterval: Float {
        Float(blinkTiming.minIntervalMillis) / 1000.0
    }
    
    /// 最大眨眼间隔 (秒)
    public var maxBlinkInterval: Float {
        Float(blinkTiming.maxIntervalMillis) / 1000.0
    }
    
    /// 动画状态类型别名
    public typealias AnimationState = GameKernel.AnimationState
    
    /// 表情类型别名
    public typealias Expression = GameKernel.Expression
}
