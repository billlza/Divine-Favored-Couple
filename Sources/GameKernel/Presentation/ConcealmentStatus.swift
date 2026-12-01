// ConcealmentStatus.swift
// 遮掩状态显示
// Requirements: 3.4

import Foundation

/// 遮掩状态
public struct ConcealmentStatus: Sendable, Equatable {
    /// 是否激活
    public let isActive: Bool
    /// 剩余时间（毫秒）
    public let remainingMillis: Int32
    
    public init(isActive: Bool = false, remainingMillis: Int32 = 0) {
        self.isActive = isActive
        self.remainingMillis = remainingMillis
    }
    
    /// 格式化状态文本
    /// 格式: "遮掩：ON（MM:SS）" 或 "遮掩：OFF"
    public var statusText: String {
        if isActive {
            let totalSeconds = remainingMillis / 1000
            let minutes = totalSeconds / 60
            let seconds = totalSeconds % 60
            return String(format: "遮掩：ON（%02d:%02d）", minutes, seconds)
        } else {
            return "遮掩：OFF"
        }
    }
    
    /// 剩余秒数
    public var remainingSeconds: Int32 {
        remainingMillis / 1000
    }
    
    /// 剩余分钟数
    public var remainingMinutes: Int32 {
        remainingMillis / 60000
    }
    
    /// 静态工厂方法
    public static let inactive = ConcealmentStatus(isActive: false, remainingMillis: 0)
    
    public static func active(remainingMillis: Int32) -> ConcealmentStatus {
        ConcealmentStatus(isActive: true, remainingMillis: remainingMillis)
    }
}

/// 遮掩状态管理器
public final class ConcealmentStatusManager: @unchecked Sendable {
    
    /// 当前状态
    private var status: ConcealmentStatus = .inactive
    
    /// VFX 控制器引用
    private weak var vfxController: SkillVFXController?
    
    /// 状态变化回调
    public var onStatusChanged: ((ConcealmentStatus) -> Void)?
    
    public init(vfxController: SkillVFXController? = nil) {
        self.vfxController = vfxController
    }
    
    // MARK: - Public Methods
    
    /// 激活遮掩
    /// - Parameter durationMillis: 持续时间（毫秒）
    public func activate(durationMillis: Int32) {
        status = ConcealmentStatus(isActive: true, remainingMillis: durationMillis)
        onStatusChanged?(status)
        
        // 播放 VFX
        if let vfxController = vfxController {
            vfxController.play(SkillVFXConfig.concealment)
        }
    }
    
    /// 更新状态
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        guard status.isActive else { return }
        
        let dtMillis = Int32(dt * 1000)
        let newRemaining = max(0, status.remainingMillis - dtMillis)
        
        if newRemaining == 0 {
            deactivate()
        } else {
            status = ConcealmentStatus(isActive: true, remainingMillis: newRemaining)
            onStatusChanged?(status)
        }
    }
    
    /// 取消遮掩
    public func deactivate() {
        status = .inactive
        onStatusChanged?(status)
        
        // 停止 VFX
        vfxController?.stop()
    }
    
    /// 获取当前状态
    public func getStatus() -> ConcealmentStatus {
        status
    }
    
    /// 获取状态文本
    public func getStatusText() -> String {
        status.statusText
    }
    
    /// 是否激活
    public var isActive: Bool {
        status.isActive
    }
    
    /// 设置 VFX 控制器
    public func setVFXController(_ controller: SkillVFXController?) {
        vfxController = controller
    }
}

// MARK: - SkillVFXConfig Extension

extension SkillVFXConfig {
    /// 遮掩天机技能配置
    public static let concealment: SkillVFXConfig = {
        let talismanElement = VFXElement(
            type: .talismanRing,
            renderMode: .procedural,
            params: [
                "radiusPermille": 900,
                "thicknessPermille": 50,
                "glowIntensityPermille": 800,
                "rotationSpeedPermille": 500
            ],
            position: .screenEdge,
            timing: VFXTiming(delayMillis: 0, durationMillis: 1000, easing: .easeOut)
        )
        
        let smokeElement = VFXElement(
            type: .smoke,
            renderMode: .sprite,
            texture: "smoke_particles.png",
            position: .screenEdge,
            timing: VFXTiming(delayMillis: 500, durationMillis: 1000, easing: .easeIn)
        )
        
        let castPhase = VFXPhase(
            phaseId: "cast",
            durationMillis: 1500,
            elements: [talismanElement, smokeElement]
        )
        
        let activePhase = VFXPhase(
            phaseId: "active",
            durationMillis: -1,  // Until cancelled
            elements: []
        )
        
        let expirePhase = VFXPhase(
            phaseId: "expire",
            durationMillis: 2000,
            elements: []
        )
        
        return SkillVFXConfig(
            skillId: "concealment",
            phases: [castPhase, activePhase, expirePhase],
            environmentEffects: .concealment,
            soundEffects: [
                SoundTrigger(soundId: SkillSoundId.concealmentSeal, trigger: .onActivate, priority: 1),
                SoundTrigger(soundId: SkillSoundId.concealmentWind, trigger: .onActivate, delayMillis: 300, priority: 1)
            ]
        )
    }()
}
