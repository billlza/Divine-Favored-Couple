// ProtectionBarrier.swift
// 护道结界数据模型
// Requirements: 5.1, 5.2, 5.3, 5.5

import Foundation

// Note: ProtectionMode is defined in BattleReport.swift
// We use that definition to avoid duplication

/// 护道显示信息
/// Requirements 5.5: 显示 mode (Manual/Auto) 和资源消耗 (Y→Reserve)
public struct BarrierProtectionInfo: Codable, Sendable, Equatable {
    /// 护道模式
    public let mode: ProtectionMode
    /// Y 资源消耗
    public let costY: Int64
    /// Reserve 资源消耗
    public let costReserve: Int64
    /// 总消耗
    public var totalCost: Int64 { costY + costReserve }
    
    public init(mode: ProtectionMode, costY: Int64, costReserve: Int64) {
        self.mode = mode
        self.costY = costY
        self.costReserve = costReserve
    }
    
    /// 验证有效性
    /// Property 12: BarrierProtectionInfo 必须包含 mode 和资源消耗
    /// - mode 必须是 Manual 或 Auto
    /// - costY 和 costReserve 必须 >= 0
    /// - totalCost = costY + costReserve
    public func validate() -> [String] {
        var errors: [String] = []
        
        if costY < 0 {
            errors.append("BarrierProtectionInfo.costY must be >= 0")
        }
        
        if costReserve < 0 {
            errors.append("BarrierProtectionInfo.costReserve must be >= 0")
        }
        
        return errors
    }
    
    /// 是否有效
    public var isValid: Bool {
        validate().isEmpty
    }
    
    /// 模式显示文本
    public var modeDisplayText: String {
        mode == .manual ? "Manual" : "Auto"
    }
    
    /// 资源消耗显示文本
    /// 格式: "Y: X → Reserve: Y"
    public var resourceDisplayText: String {
        "Y: \(costY) → Reserve: \(costReserve)"
    }
    
    /// 完整显示文本
    /// 格式: "模式: Manual/Auto | Y: X → Reserve: Y"
    public var displayText: String {
        "模式: \(modeDisplayText) | \(resourceDisplayText)"
    }
    
    /// 简短显示文本（用于 HUD）
    public var shortDisplayText: String {
        "[\(modeDisplayText)] \(costY)→\(costReserve)"
    }
}

/// 结界状态
public struct BarrierState: Sendable, Equatable {
    /// 是否激活
    public let isActive: Bool
    /// 当前强度（permille: 1000 = 100%）
    public let strengthPermille: Int32
    /// 最大强度
    public let maxStrengthPermille: Int32
    /// 裂纹强度（permille: 0-1000）
    public let crackIntensityPermille: Int32
    /// 护道信息
    public let protectionInfo: BarrierProtectionInfo?
    
    public init(
        isActive: Bool = false,
        strengthPermille: Int32 = 1000,
        maxStrengthPermille: Int32 = 1000,
        crackIntensityPermille: Int32 = 0,
        protectionInfo: BarrierProtectionInfo? = nil
    ) {
        self.isActive = isActive
        self.strengthPermille = strengthPermille
        self.maxStrengthPermille = maxStrengthPermille
        self.crackIntensityPermille = crackIntensityPermille
        self.protectionInfo = protectionInfo
    }
    
    /// 强度百分比
    public var strengthPercent: Float {
        guard maxStrengthPermille > 0 else { return 0 }
        return Float(strengthPermille) / Float(maxStrengthPermille)
    }
    
    /// 裂纹强度百分比
    public var crackIntensityPercent: Float {
        Float(crackIntensityPermille) / 1000.0
    }
    
    public static let inactive = BarrierState()
}

/// 结界受击响应
public struct BarrierDamageResponse: Sendable, Equatable {
    /// 伤害量
    public let damageAmount: Int64
    /// 结界总强度
    public let totalBarrierStrength: Int64
    /// 裂纹 VFX 强度（permille）
    public let crackIntensityPermille: Int32
    /// 是否破碎
    public let isShattered: Bool
    
    public init(damageAmount: Int64, totalBarrierStrength: Int64) {
        self.damageAmount = damageAmount
        self.totalBarrierStrength = totalBarrierStrength
        
        // Property 11: 裂纹强度与伤害量成正比
        // crackIntensity = damageAmount * 1000 / totalBarrierStrength
        if totalBarrierStrength > 0 {
            let intensity = (damageAmount * 1000) / totalBarrierStrength
            self.crackIntensityPermille = Int32(min(1000, intensity))
            self.isShattered = damageAmount >= totalBarrierStrength
        } else {
            self.crackIntensityPermille = 1000
            self.isShattered = true
        }
    }
}

/// 结界控制器
public final class BarrierController: @unchecked Sendable {
    
    /// 当前状态
    private var state: BarrierState = .inactive
    
    /// VFX 控制器引用
    private weak var vfxController: SkillVFXController?
    
    /// 裂纹衰减速度（permille/秒）
    private let crackDecayRatePermille: Int32 = 200
    
    /// 状态变化回调
    public var onStateChanged: ((BarrierState) -> Void)?
    
    /// 受击回调
    public var onDamageReceived: ((BarrierDamageResponse) -> Void)?
    
    /// 音效触发回调
    /// Requirements 5.4: 护盾嗡鸣音效
    public var onSoundTriggered: ((SoundTrigger) -> Void)?
    
    public init(vfxController: SkillVFXController? = nil) {
        self.vfxController = vfxController
    }
    
    // MARK: - Public Methods
    
    /// 激活结界
    /// Requirements 5.4: 播放护盾嗡鸣音效
    public func activate(strengthPermille: Int32, info: BarrierProtectionInfo) {
        state = BarrierState(
            isActive: true,
            strengthPermille: strengthPermille,
            maxStrengthPermille: strengthPermille,
            crackIntensityPermille: 0,
            protectionInfo: info
        )
        
        // 播放 VFX
        vfxController?.play(.defense)
        
        // 触发护盾嗡鸣音效
        let humSound = SoundTrigger(
            soundId: SkillSoundId.defenseHum,
            trigger: .onActivate,
            delayMillis: 0,
            priority: AudioMixer.prioritySkill
        )
        onSoundTriggered?(humSound)
        
        onStateChanged?(state)
    }
    
    /// 受击
    /// Property 11: 裂纹 VFX 强度与伤害量成正比
    /// crackIntensityPermille = damageAmount * 1000 / totalBarrierStrength
    public func receiveDamage(_ amount: Int64) {
        guard state.isActive else { return }
        
        let response = BarrierDamageResponse(
            damageAmount: amount,
            totalBarrierStrength: Int64(state.maxStrengthPermille)
        )
        
        // 更新裂纹强度（累加，但不超过 1000）
        let newCrackIntensity = min(1000, state.crackIntensityPermille + response.crackIntensityPermille)
        
        // 更新结界强度
        let damagePermille = Int32((amount * 1000) / Int64(state.maxStrengthPermille))
        let newStrength = max(0, state.strengthPermille - damagePermille)
        
        state = BarrierState(
            isActive: newStrength > 0,
            strengthPermille: newStrength,
            maxStrengthPermille: state.maxStrengthPermille,
            crackIntensityPermille: newCrackIntensity,
            protectionInfo: state.protectionInfo
        )
        
        // 触发裂纹 VFX
        triggerCrackVFX(intensityPermille: response.crackIntensityPermille)
        
        onDamageReceived?(response)
        onStateChanged?(state)
        
        if response.isShattered {
            deactivate()
        }
    }
    
    /// 触发裂纹 VFX 和音效
    /// - Parameter intensityPermille: 裂纹强度（0-1000）
    private func triggerCrackVFX(intensityPermille: Int32) {
        // 通知 VFX 控制器播放裂纹效果
        onCrackVFXTriggered?(intensityPermille)
        
        // 触发裂纹音效
        let crackSound = SoundTrigger(
            soundId: SkillSoundId.defenseCrack,
            trigger: .onDamage,
            delayMillis: 0,
            priority: AudioMixer.prioritySkill
        )
        onSoundTriggered?(crackSound)
    }
    
    /// 裂纹 VFX 触发回调
    public var onCrackVFXTriggered: ((Int32) -> Void)?
    
    /// 更新状态
    public func update(dt: Float) {
        guard state.isActive, state.crackIntensityPermille > 0 else { return }
        
        // 裂纹衰减
        let decay = Int32(Float(crackDecayRatePermille) * dt)
        let newCrackIntensity = max(0, state.crackIntensityPermille - decay)
        
        if newCrackIntensity != state.crackIntensityPermille {
            state = BarrierState(
                isActive: state.isActive,
                strengthPermille: state.strengthPermille,
                maxStrengthPermille: state.maxStrengthPermille,
                crackIntensityPermille: newCrackIntensity,
                protectionInfo: state.protectionInfo
            )
            onStateChanged?(state)
        }
    }
    
    /// 取消结界
    public func deactivate() {
        state = .inactive
        vfxController?.stop()
        onStateChanged?(state)
    }
    
    /// 获取当前状态
    public func getState() -> BarrierState {
        state
    }
    
    /// 是否激活
    public var isActive: Bool {
        state.isActive
    }
    
    /// 设置 VFX 控制器
    public func setVFXController(_ controller: SkillVFXController?) {
        vfxController = controller
    }
}

// MARK: - SkillVFXConfig Extension

extension SkillVFXConfig {
    /// 护道技能配置
    /// Requirements: 5.1, 5.2, 5.3
    /// - 5.1: 半透明圆顶结界罩
    /// - 5.2: 波纹动画
    /// - 5.3: 裂纹闪光（受击时）
    public static let defense: SkillVFXConfig = {
        // 结界罩元素（半透明圆顶）- Requirements 5.1
        let barrierElement = VFXElement(
            type: .barrier,
            renderMode: .procedural,
            params: [
                "radiusPermille": 1200,           // 结界半径
                "opacityPermille": 400,           // 半透明度 40%
                "pulseSpeedPermille": 500,        // 脉动速度
                "domeHeightPermille": 800,        // 圆顶高度
                "edgeGlowPermille": 600           // 边缘发光强度
            ],
            position: .characterOverlay,
            timing: VFXTiming(delayMillis: 0, durationMillis: -1, easing: .easeOut)
        )
        
        // 波纹动画元素 - Requirements 5.2
        let rippleElement = VFXElement(
            type: .ripple,
            renderMode: .procedural,
            params: [
                "waveCountPermille": 3000,        // 波纹数量
                "speedPermille": 800,             // 波纹扩散速度
                "amplitudePermille": 200,         // 波纹振幅
                "decayPermille": 900              // 波纹衰减率
            ],
            position: .characterOverlay,
            timing: VFXTiming(delayMillis: 0, durationMillis: 500, easing: .easeOut)
        )
        
        // 裂纹闪光元素（受击时触发）- Requirements 5.3
        let crackElement = VFXElement(
            type: .crack,
            renderMode: .procedural,
            params: [
                "intensityPermille": 0,           // 初始强度（由 BarrierDamageResponse 动态设置）
                "flashDurationMillis": 200,       // 闪光持续时间
                "crackPatternSeed": 0,            // 裂纹图案种子（随机）
                "spreadSpeedPermille": 1500       // 裂纹扩散速度
            ],
            position: .characterOverlay,
            timing: VFXTiming(delayMillis: 0, durationMillis: 300, easing: .easeOut)
        )
        
        // 施法阶段：结界展开 + 初始波纹
        let castPhase = VFXPhase(
            phaseId: "cast",
            durationMillis: 500,
            elements: [barrierElement, rippleElement]
        )
        
        // 激活阶段：持续显示结界
        let activePhase = VFXPhase(
            phaseId: "active",
            durationMillis: -1,  // 持续直到取消
            elements: [barrierElement]
        )
        
        // 受击阶段：裂纹闪光 + 波纹
        let damagePhase = VFXPhase(
            phaseId: "damage",
            durationMillis: 300,
            elements: [crackElement, rippleElement]
        )
        
        // 过期阶段：结界消散
        let expirePhase = VFXPhase(
            phaseId: "expire",
            durationMillis: 500,
            elements: []  // 结界淡出由控制器处理
        )
        
        return SkillVFXConfig(
            skillId: "defense",
            phases: [castPhase, activePhase, damagePhase, expirePhase],
            environmentEffects: nil,  // 护道不改变环境效果
            soundEffects: [
                SoundTrigger(soundId: SkillSoundId.defenseHum, trigger: .onActivate, delayMillis: 0, priority: 1),
                SoundTrigger(soundId: SkillSoundId.defenseCrack, trigger: .onDamage, delayMillis: 0, priority: 1)
            ]
        )
    }()
    
    /// 获取护道受击阶段配置
    /// - Parameter crackIntensityPermille: 裂纹强度（0-1000）
    /// - Returns: 受击阶段的 VFX 元素列表
    public static func defenseDamageElements(crackIntensityPermille: Int32) -> [VFXElement] {
        let crackElement = VFXElement(
            type: .crack,
            renderMode: .procedural,
            params: [
                "intensityPermille": crackIntensityPermille,
                "flashDurationMillis": 200,
                "crackPatternSeed": Int32.random(in: 0...10000),
                "spreadSpeedPermille": 1500
            ],
            position: .characterOverlay,
            timing: VFXTiming(delayMillis: 0, durationMillis: 300, easing: .easeOut)
        )
        
        let rippleElement = VFXElement(
            type: .ripple,
            renderMode: .procedural,
            params: [
                "waveCountPermille": 2000,
                "speedPermille": 1200,  // 受击时波纹更快
                "amplitudePermille": Int32(Float(crackIntensityPermille) * 0.3),  // 振幅与伤害成正比
                "decayPermille": 800
            ],
            position: .characterOverlay,
            timing: VFXTiming(delayMillis: 0, durationMillis: 400, easing: .easeOut)
        )
        
        return [crackElement, rippleElement]
    }
}
