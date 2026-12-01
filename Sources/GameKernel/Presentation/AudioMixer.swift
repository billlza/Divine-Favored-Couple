// AudioMixer.swift
// 音频混音器
// Requirements: 9.1, 9.2, 9.3, 9.4, 9.5

import Foundation

/// 音效请求
public struct SoundRequest: Sendable, Equatable {
    /// 音效 ID
    public let soundId: String
    /// 优先级（数字越小优先级越高）
    public let priority: Int32
    /// 音量（permille: 1000 = 1.0）
    public let volumePermille: Int32
    /// 是否启用 ducking（压低低优先级音效）
    public let ducking: Bool
    
    public init(
        soundId: String,
        priority: Int32,
        volumePermille: Int32 = 1000,
        ducking: Bool = false
    ) {
        self.soundId = soundId
        self.priority = priority
        self.volumePermille = volumePermille
        self.ducking = ducking
    }
}

/// 正在播放的音效
public struct PlayingSound: Sendable, Equatable, Identifiable {
    public let id: UUID
    public let request: SoundRequest
    public let startTime: Date
    
    public init(request: SoundRequest) {
        self.id = UUID()
        self.request = request
        self.startTime = Date()
    }
}

/// 音频混音器
public actor AudioMixer {
    
    // MARK: - Priority Constants
    
    /// 环境音优先级（最高，如濒死警告）
    public static let priorityAmbient: Int32 = 0
    /// 技能音效优先级
    public static let prioritySkill: Int32 = 1
    /// 事件音效优先级
    public static let priorityEvent: Int32 = 2
    /// UI 音效优先级（最低）
    public static let priorityUI: Int32 = 3
    
    // MARK: - Ducking Constants
    
    /// Ducking 系数（permille: 300 = 0.3x）
    public static let duckingFactorPermille: Int32 = 300
    
    // MARK: - State
    
    /// 当前质量档位
    private var qualityTier: QualityTier
    
    /// 主音量（permille）
    private var masterVolumePermille: Int32 = 1000
    
    /// 正在播放的音效（按优先级分组）
    private var playingSounds: [Int32: [PlayingSound]] = [:]
    
    /// 是否有高优先级音效正在播放（用于 ducking）
    private var highPriorityActive: Bool = false
    
    // MARK: - Initialization
    
    public init(qualityTier: QualityTier = .mid) {
        self.qualityTier = qualityTier
    }
    
    // MARK: - Public Methods
    
    /// 播放音效
    public func play(_ request: SoundRequest) async {
        let maxConcurrent = Self.maxConcurrentPerPriority(for: qualityTier)
        
        // 获取当前优先级的播放列表
        var sounds = playingSounds[request.priority] ?? []
        
        // 如果超过并发限制，丢弃最旧的
        while sounds.count >= maxConcurrent {
            sounds.removeFirst()
        }
        
        // 添加新音效
        let playingSound = PlayingSound(request: request)
        sounds.append(playingSound)
        playingSounds[request.priority] = sounds
        
        // 更新 ducking 状态
        if request.ducking && request.priority < Self.priorityEvent {
            highPriorityActive = true
        }
        
        // 实际播放逻辑由外部音频引擎处理
        // 这里只管理状态
    }
    
    /// 停止指定优先级的所有音效
    public func stopAll(withPriority priority: Int32) {
        playingSounds[priority] = []
        
        // 更新 ducking 状态
        updateDuckingState()
    }
    
    /// 设置主音量
    public func setMasterVolumePermille(_ volume: Int32) {
        masterVolumePermille = max(0, min(1000, volume))
    }
    
    /// 获取主音量
    public func getMasterVolumePermille() -> Int32 {
        masterVolumePermille
    }
    
    /// 设置质量档位
    public func setQualityTier(_ tier: QualityTier) {
        qualityTier = tier
    }
    
    /// 获取指定优先级的有效音量
    public func getEffectiveVolume(for priority: Int32, baseVolume: Int32) -> Int32 {
        var volume = baseVolume * masterVolumePermille / 1000
        
        // 如果有高优先级音效正在播放，低优先级音效应用 ducking
        if highPriorityActive && priority > Self.prioritySkill {
            volume = volume * Self.duckingFactorPermille / 1000
        }
        
        return volume
    }
    
    /// 获取当前播放的音效数量
    public func getPlayingCount(for priority: Int32) -> Int {
        playingSounds[priority]?.count ?? 0
    }
    
    /// 获取所有正在播放的音效
    public func getAllPlayingSounds() -> [PlayingSound] {
        playingSounds.values.flatMap { $0 }
    }
    
    /// 清除所有音效
    public func stopAll() {
        playingSounds.removeAll()
        highPriorityActive = false
    }
    
    // MARK: - Static Methods
    
    /// 获取指定质量档位的并发限制
    public static func maxConcurrentPerPriority(for tier: QualityTier) -> Int32 {
        switch tier {
        case .low: return 2
        case .mid: return 3
        case .high: return 5
        }
    }
    
    // MARK: - Private Methods
    
    private func updateDuckingState() {
        // 检查是否有高优先级音效正在播放
        let hasHighPriority = (playingSounds[Self.priorityAmbient]?.isEmpty == false) ||
                             (playingSounds[Self.prioritySkill]?.isEmpty == false)
        highPriorityActive = hasHighPriority
    }
}
