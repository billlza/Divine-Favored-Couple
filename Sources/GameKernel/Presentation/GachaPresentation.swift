// GachaPresentation.swift
// 锦鲤池技能表现
// Requirements: 6.1, 6.2, 6.3, 6.4, 6.5

import Foundation

// MARK: - Gacha Result Display

/// 锦鲤池结果显示
/// Requirements 6.3: 卷轴展开结果卡
public struct GachaResultDisplay: Codable, Sendable, Equatable {
    /// 结果 ID
    public let resultId: String
    /// 结果名称
    public let resultName: String
    /// 稀有度（1-5）
    public let rarity: Int32
    /// 图标纹理
    public let iconTexture: String
    /// 描述文本
    public let description: String
    
    public init(
        resultId: String,
        resultName: String,
        rarity: Int32,
        iconTexture: String,
        description: String
    ) {
        self.resultId = resultId
        self.resultName = resultName
        self.rarity = rarity
        self.iconTexture = iconTexture
        self.description = description
    }
}

/// 锦鲤池成本显示
/// Requirements 6.5: 强调 "功德=命" 主题，成本只显示 G
public struct GachaCostDisplay: Codable, Sendable, Equatable {
    /// 功德消耗
    public let costG: Int64
    /// 显示文本
    public var displayText: String {
        "功德: \(costG)"
    }
    /// 主题强调文本
    public var themeText: String {
        "功德 = 命"
    }
    
    public init(costG: Int64) {
        self.costG = costG
    }
    
    /// 验证有效性
    public func validate() -> [String] {
        var errors: [String] = []
        if costG < 0 {
            errors.append("GachaCostDisplay.costG must be >= 0")
        }
        return errors
    }
    
    /// 是否有效
    public var isValid: Bool {
        validate().isEmpty
    }
}

// MARK: - Gacha Controller

/// 锦鲤池控制器
public final class GachaController: @unchecked Sendable {
    
    /// VFX 控制器引用
    private weak var vfxController: SkillVFXController?
    
    /// 当前状态
    private var state: GachaState = .idle
    
    /// 状态变化回调
    public var onStateChanged: ((GachaState) -> Void)?
    
    /// 结果显示回调
    public var onResultReady: ((GachaResultDisplay) -> Void)?
    
    /// 音效触发回调
    public var onSoundTriggered: ((SoundTrigger) -> Void)?
    
    public init(vfxController: SkillVFXController? = nil) {
        self.vfxController = vfxController
    }
    
    // MARK: - Public Methods
    
    /// 开始抽卡
    /// - Parameter cost: 成本显示
    public func startGacha(cost: GachaCostDisplay) {
        state = .animating
        onStateChanged?(state)
        
        // 播放 VFX
        vfxController?.play(.gacha)
        
        // 触发水声音效
        let waterSound = SoundTrigger(
            soundId: SkillSoundId.gachaWater,
            trigger: .onActivate,
            delayMillis: 0,
            priority: AudioMixer.prioritySkill
        )
        onSoundTriggered?(waterSound)
    }
    
    /// 显示结果
    /// - Parameter result: 结果显示
    public func showResult(_ result: GachaResultDisplay) {
        state = .showingResult(result)
        onStateChanged?(state)
        
        // 触发提示音
        let chimeSound = SoundTrigger(
            soundId: SkillSoundId.gachaChime,
            trigger: .onComplete,
            delayMillis: 0,
            priority: AudioMixer.prioritySkill
        )
        onSoundTriggered?(chimeSound)
        
        onResultReady?(result)
    }
    
    /// 完成抽卡
    public func complete() {
        state = .idle
        vfxController?.stop()
        onStateChanged?(state)
    }
    
    /// 获取当前状态
    public func getState() -> GachaState {
        state
    }
    
    /// 设置 VFX 控制器
    public func setVFXController(_ controller: SkillVFXController?) {
        vfxController = controller
    }
}

/// 锦鲤池状态
public enum GachaState: Sendable, Equatable {
    case idle
    case animating
    case showingResult(GachaResultDisplay)
}

// MARK: - SkillVFXConfig Extension

extension SkillVFXConfig {
    /// 锦鲤池技能配置
    /// Requirements: 6.1, 6.2, 6.3
    /// - 6.1: 水面 + 锦鲤影子
    /// - 6.2: 出水闪光
    /// - 6.3: 卷轴展开结果卡
    public static let gacha: SkillVFXConfig = {
        // 水面元素 - Requirements 6.1
        let waterSurfaceElement = VFXElement(
            type: .waterSurface,
            renderMode: .procedural,
            params: [
                "waveAmplitudePermille": 50,      // 波浪振幅
                "waveFrequencyPermille": 2000,   // 波浪频率
                "reflectionPermille": 600,        // 反射强度
                "transparencyPermille": 700       // 透明度
            ],
            position: .screenCenter,
            timing: VFXTiming(delayMillis: 0, durationMillis: 2000, easing: .easeOut)
        )
        
        // 锦鲤影子元素 - Requirements 6.1
        let koiFishElement = VFXElement(
            type: .koiFish,
            renderMode: .sprite,
            texture: "koi_shadow.png",
            params: [
                "swimSpeedPermille": 500,         // 游动速度
                "depthPermille": 300,             // 深度（影子效果）
                "countPermille": 3000             // 锦鲤数量 * 1000
            ],
            position: .screenCenter,
            timing: VFXTiming(delayMillis: 200, durationMillis: 1500, easing: .easeInOut)
        )
        
        // 出水闪光元素 - Requirements 6.2
        let splashElement = VFXElement(
            type: .splash,
            renderMode: .procedural,
            params: [
                "intensityPermille": 1000,        // 闪光强度
                "radiusPermille": 500,            // 闪光半径
                "particleCountPermille": 20000    // 水花粒子数
            ],
            position: .screenCenter,
            timing: VFXTiming(delayMillis: 1500, durationMillis: 500, easing: .easeOut)
        )
        
        // 卷轴卡片元素 - Requirements 6.3
        let scrollCardElement = VFXElement(
            type: .scrollCard,
            renderMode: .sprite,
            texture: "scroll_card.png",
            params: [
                "unfoldSpeedPermille": 800,       // 展开速度
                "scalePermille": 1000,            // 缩放
                "glowPermille": 500               // 发光强度
            ],
            position: .screenCenter,
            timing: VFXTiming(delayMillis: 2000, durationMillis: 1000, easing: .easeOut)
        )
        
        // 施法阶段：水面 + 锦鲤
        let castPhase = VFXPhase(
            phaseId: "cast",
            durationMillis: 1500,
            elements: [waterSurfaceElement, koiFishElement]
        )
        
        // 揭示阶段：出水闪光
        let revealPhase = VFXPhase(
            phaseId: "reveal",
            durationMillis: 500,
            elements: [splashElement]
        )
        
        // 结果阶段：卷轴展开
        let resultPhase = VFXPhase(
            phaseId: "result",
            durationMillis: 1000,
            elements: [scrollCardElement]
        )
        
        return SkillVFXConfig(
            skillId: "gacha",
            phases: [castPhase, revealPhase, resultPhase],
            environmentEffects: nil,
            soundEffects: [
                SoundTrigger(soundId: SkillSoundId.gachaWater, trigger: .onActivate, delayMillis: 0, priority: 1),
                SoundTrigger(soundId: SkillSoundId.gachaChime, trigger: .onComplete, delayMillis: 0, priority: 1)
            ]
        )
    }()
}
