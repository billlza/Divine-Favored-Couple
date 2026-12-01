// SkillVFXController.swift
// 技能 VFX 控制器
// Requirements: 3.1, 3.2, 3.5

import Foundation

/// 技能 VFX 控制器
/// 加载 SkillVFXConfig，按 phase 播放 VFX 元素，应用 EnvironmentEffects
public final class SkillVFXController: @unchecked Sendable {
    
    /// 当前技能配置
    private var currentConfig: SkillVFXConfig?
    
    /// 当前阶段索引
    private var currentPhaseIndex: Int = 0
    
    /// 当前阶段已播放时间（毫秒）
    private var phaseElapsedMillis: Int32 = 0
    
    /// 是否正在播放
    private var isPlaying: Bool = false
    
    /// 是否已完成
    private var isComplete: Bool = false
    
    /// 雾效控制器引用
    private weak var fogController: FogController?
    
    /// 音频混音器引用
    private weak var audioMixer: AudioMixer?
    
    /// 环境效果回调
    public var onEnvironmentEffectChanged: ((EnvironmentEffects?) -> Void)?
    
    /// 音效触发回调
    public var onSoundTriggered: ((SoundTrigger) -> Void)?
    
    /// VFX 元素状态回调
    public var onElementStateChanged: ((VFXElementState) -> Void)?
    
    public init(fogController: FogController? = nil, audioMixer: AudioMixer? = nil) {
        self.fogController = fogController
        self.audioMixer = audioMixer
    }
    
    // MARK: - Public Methods
    
    /// 播放技能 VFX
    /// - Parameter config: 技能 VFX 配置
    public func play(_ config: SkillVFXConfig) {
        currentConfig = config
        currentPhaseIndex = 0
        phaseElapsedMillis = 0
        isPlaying = true
        isComplete = false
        
        // 应用环境效果
        if let envEffects = config.environmentEffects {
            applyEnvironmentEffects(envEffects)
        }
        
        // 触发 onActivate 音效
        triggerSounds(for: .onActivate)
        
        // 开始第一个阶段
        startCurrentPhase()
    }
    
    /// 更新 VFX 状态
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        guard isPlaying, let config = currentConfig else { return }
        guard currentPhaseIndex < config.phases.count else {
            complete()
            return
        }
        
        let dtMillis = Int32(dt * 1000)
        phaseElapsedMillis += dtMillis
        
        let currentPhase = config.phases[currentPhaseIndex]
        
        // 更新当前阶段的元素
        updatePhaseElements(currentPhase, elapsedMillis: phaseElapsedMillis)
        
        // 检查阶段是否完成
        if currentPhase.durationMillis >= 0 && phaseElapsedMillis >= currentPhase.durationMillis {
            advanceToNextPhase()
        }
    }
    
    /// 停止播放
    public func stop() {
        guard isPlaying else { return }
        
        isPlaying = false
        
        // 触发 onExpire 音效
        triggerSounds(for: .onExpire)
        
        // 恢复环境效果
        resetEnvironmentEffects()
        
        currentConfig = nil
    }
    
    /// 取消播放（不触发过期效果）
    public func cancel() {
        isPlaying = false
        resetEnvironmentEffects()
        currentConfig = nil
    }
    
    /// 获取当前状态
    public func getState() -> SkillVFXState {
        SkillVFXState(
            skillId: currentConfig?.skillId,
            isPlaying: isPlaying,
            isComplete: isComplete,
            currentPhaseId: currentConfig?.phases[safe: currentPhaseIndex]?.phaseId,
            phaseElapsedMillis: phaseElapsedMillis
        )
    }
    
    /// 是否正在播放
    public var playing: Bool { isPlaying }
    
    /// 是否已完成
    public var completed: Bool { isComplete }
    
    /// 设置雾效控制器
    public func setFogController(_ controller: FogController?) {
        fogController = controller
    }
    
    /// 设置音频混音器
    public func setAudioMixer(_ mixer: AudioMixer?) {
        audioMixer = mixer
    }
    
    // MARK: - Private Methods
    
    private func startCurrentPhase() {
        guard let config = currentConfig,
              currentPhaseIndex < config.phases.count else { return }
        
        let phase = config.phases[currentPhaseIndex]
        
        // 初始化阶段元素
        for element in phase.elements {
            let state = VFXElementState(
                element: element,
                isActive: element.timing.delayMillis == 0,
                progress: 0
            )
            onElementStateChanged?(state)
        }
    }
    
    private func updatePhaseElements(_ phase: VFXPhase, elapsedMillis: Int32) {
        for element in phase.elements {
            let timing = element.timing
            
            // 检查是否已开始
            if elapsedMillis < timing.delayMillis {
                continue
            }
            
            let elementElapsed = elapsedMillis - timing.delayMillis
            
            // 检查是否已结束
            if timing.durationMillis >= 0 && elementElapsed >= timing.durationMillis {
                let state = VFXElementState(
                    element: element,
                    isActive: false,
                    progress: 1.0
                )
                onElementStateChanged?(state)
                continue
            }
            
            // 计算进度
            let progress: Float
            if timing.durationMillis <= 0 {
                progress = 0  // 无限持续
            } else {
                progress = Float(elementElapsed) / Float(timing.durationMillis)
            }
            
            // 应用缓动
            let easedProgress = applyEasing(progress, type: timing.easing)
            
            let state = VFXElementState(
                element: element,
                isActive: true,
                progress: easedProgress
            )
            onElementStateChanged?(state)
        }
    }
    
    private func advanceToNextPhase() {
        currentPhaseIndex += 1
        phaseElapsedMillis = 0
        
        guard let config = currentConfig else { return }
        
        if currentPhaseIndex >= config.phases.count {
            complete()
        } else {
            startCurrentPhase()
        }
    }
    
    private func complete() {
        isComplete = true
        isPlaying = false
        
        // 触发 onComplete 音效
        triggerSounds(for: .onComplete)
        
        // 恢复环境效果
        resetEnvironmentEffects()
    }
    
    private func applyEnvironmentEffects(_ effects: EnvironmentEffects) {
        // 应用雾密度变化
        if let fogMult = effects.fogDensityMultPermille {
            fogController?.setDensityMult(fogMult, transitionMillis: effects.transitionDurationMillis)
        }
        
        onEnvironmentEffectChanged?(effects)
    }
    
    private func resetEnvironmentEffects() {
        // 恢复雾密度
        if let config = currentConfig, config.environmentEffects != nil {
            fogController?.setDensityMult(1000, transitionMillis: 500)
        }
        
        onEnvironmentEffectChanged?(nil)
    }
    
    private func triggerSounds(for triggerType: SoundTriggerType) {
        guard let config = currentConfig else { return }
        
        for sound in config.soundEffects where sound.trigger == triggerType {
            onSoundTriggered?(sound)
        }
    }
    
    private func applyEasing(_ t: Float, type: EasingType) -> Float {
        switch type {
        case .linear:
            return t
        case .easeIn:
            return t * t
        case .easeOut:
            return 1 - (1 - t) * (1 - t)
        case .easeInOut:
            return t < 0.5 ? 2 * t * t : 1 - pow(-2 * t + 2, 2) / 2
        }
    }
}

// MARK: - Supporting Types

/// 技能 VFX 状态
public struct SkillVFXState: Sendable, Equatable {
    public let skillId: String?
    public let isPlaying: Bool
    public let isComplete: Bool
    public let currentPhaseId: String?
    public let phaseElapsedMillis: Int32
    
    public init(
        skillId: String? = nil,
        isPlaying: Bool = false,
        isComplete: Bool = false,
        currentPhaseId: String? = nil,
        phaseElapsedMillis: Int32 = 0
    ) {
        self.skillId = skillId
        self.isPlaying = isPlaying
        self.isComplete = isComplete
        self.currentPhaseId = currentPhaseId
        self.phaseElapsedMillis = phaseElapsedMillis
    }
}

/// VFX 元素状态
public struct VFXElementState: Sendable {
    public let element: VFXElement
    public let isActive: Bool
    public let progress: Float  // 0-1
    
    public init(element: VFXElement, isActive: Bool, progress: Float) {
        self.element = element
        self.isActive = isActive
        self.progress = progress
    }
}

// MARK: - Array Extension

private extension Array {
    subscript(safe index: Int) -> Element? {
        indices.contains(index) ? self[index] : nil
    }
}
