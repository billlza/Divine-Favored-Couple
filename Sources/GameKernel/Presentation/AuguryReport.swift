// AuguryReport.swift
// 天机推演报告数据模型
// Requirements: 4.1, 4.4, 4.5

import Foundation

/// 推演候选事件
public struct AuguryCandidateEvent: Codable, Sendable, Equatable {
    /// 事件 ID
    public let eventId: String
    /// 事件名称
    public let eventName: String
    /// 概率提示（定性描述或百分比）
    public let probabilityHint: ProbabilityHint
    /// 严重程度（S1-S3）
    public let severity: Int32
    
    public init(
        eventId: String,
        eventName: String,
        probabilityHint: ProbabilityHint,
        severity: Int32 = 1
    ) {
        self.eventId = eventId
        self.eventName = eventName
        self.probabilityHint = probabilityHint
        self.severity = severity
    }
}

/// 概率提示
public enum ProbabilityHint: Codable, Sendable, Equatable {
    /// 定性描述（高/中/低）
    case qualitative(String)
    /// 百分比（permille: 1000 = 100%）
    case percentage(Int32)
    
    public var displayText: String {
        switch self {
        case .qualitative(let text):
            return text
        case .percentage(let permille):
            let percent = Float(permille) / 10.0
            return String(format: "%.1f%%", percent)
        }
    }
    
    // Codable implementation
    private enum CodingKeys: String, CodingKey {
        case type, value
    }
    
    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        let type = try container.decode(String.self, forKey: .type)
        
        switch type {
        case "qualitative":
            let value = try container.decode(String.self, forKey: .value)
            self = .qualitative(value)
        case "percentage":
            let value = try container.decode(Int32.self, forKey: .value)
            self = .percentage(value)
        default:
            throw DecodingError.dataCorruptedError(forKey: .type, in: container, debugDescription: "Unknown type")
        }
    }
    
    public func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        
        switch self {
        case .qualitative(let value):
            try container.encode("qualitative", forKey: .type)
            try container.encode(value, forKey: .value)
        case .percentage(let value):
            try container.encode("percentage", forKey: .type)
            try container.encode(value, forKey: .value)
        }
    }
}

/// 推演报告
public struct AuguryReport: Codable, Sendable, Equatable {
    /// 报告 ID
    public let reportId: String
    /// 生成时间戳（毫秒）
    public let timestampMillis: Int64
    /// 候选事件列表
    public let candidateEvents: [AuguryCandidateEvent]
    /// 推演消耗的资源
    public let costY: Int64
    
    public init(
        reportId: String = UUID().uuidString,
        timestampMillis: Int64 = Int64(Date().timeIntervalSince1970 * 1000),
        candidateEvents: [AuguryCandidateEvent],
        costY: Int64 = 0
    ) {
        self.reportId = reportId
        self.timestampMillis = timestampMillis
        self.candidateEvents = candidateEvents
        self.costY = costY
    }
    
    /// 验证报告完整性
    /// Property 10: 推演报告必须包含非空候选事件列表，每个事件有 eventId 和概率提示
    public func validate() -> [String] {
        var errors: [String] = []
        
        if candidateEvents.isEmpty {
            errors.append("AuguryReport must contain at least one candidate event")
        }
        
        for (index, event) in candidateEvents.enumerated() {
            if event.eventId.isEmpty {
                errors.append("Candidate event \(index) must have a non-empty eventId")
            }
        }
        
        return errors
    }
    
    /// 是否有效
    public var isValid: Bool {
        validate().isEmpty
    }
}

/// 推演报告卡片状态
public struct AuguryReportCardState: Sendable, Equatable {
    /// 报告数据
    public let report: AuguryReport
    /// 卷轴展开进度（0-1）
    public let scrollProgress: Float
    /// 是否完全展开
    public let isFullyExpanded: Bool
    /// 当前高亮的事件索引
    public let highlightedEventIndex: Int?
    
    public init(
        report: AuguryReport,
        scrollProgress: Float = 0,
        isFullyExpanded: Bool = false,
        highlightedEventIndex: Int? = nil
    ) {
        self.report = report
        self.scrollProgress = scrollProgress
        self.isFullyExpanded = isFullyExpanded
        self.highlightedEventIndex = highlightedEventIndex
    }
}

/// 推演报告卡片控制器
public final class AuguryReportCardController: @unchecked Sendable {
    
    /// 当前报告
    private var currentReport: AuguryReport?
    
    /// 卷轴展开进度（0-1）
    private var scrollProgress: Float = 0
    
    /// 展开动画持续时间（毫秒）
    private let expandDurationMillis: Int32 = 800
    
    /// 已播放时间（毫秒）
    private var elapsedMillis: Int32 = 0
    
    /// 是否正在展开
    private var isExpanding: Bool = false
    
    /// 状态变化回调
    public var onStateChanged: ((AuguryReportCardState) -> Void)?
    
    public init() {}
    
    // MARK: - Public Methods
    
    /// 显示报告
    public func show(_ report: AuguryReport) {
        currentReport = report
        scrollProgress = 0
        elapsedMillis = 0
        isExpanding = true
        notifyStateChanged()
    }
    
    /// 更新状态
    public func update(dt: Float) {
        guard isExpanding, currentReport != nil else { return }
        
        let dtMillis = Int32(dt * 1000)
        elapsedMillis += dtMillis
        
        // 计算展开进度（ease-out）
        let rawProgress = min(1.0, Float(elapsedMillis) / Float(expandDurationMillis))
        scrollProgress = 1.0 - pow(1.0 - rawProgress, 2)  // ease-out
        
        if elapsedMillis >= expandDurationMillis {
            scrollProgress = 1.0
            isExpanding = false
        }
        
        notifyStateChanged()
    }
    
    /// 隐藏报告
    public func hide() {
        currentReport = nil
        scrollProgress = 0
        isExpanding = false
        notifyStateChanged()
    }
    
    /// 获取当前状态
    public func getState() -> AuguryReportCardState? {
        guard let report = currentReport else { return nil }
        
        return AuguryReportCardState(
            report: report,
            scrollProgress: scrollProgress,
            isFullyExpanded: scrollProgress >= 1.0,
            highlightedEventIndex: nil
        )
    }
    
    /// 是否正在显示
    public var isShowing: Bool {
        currentReport != nil
    }
    
    // MARK: - Private Methods
    
    private func notifyStateChanged() {
        if let state = getState() {
            onStateChanged?(state)
        }
    }
}

// MARK: - SkillVFXConfig Extension

extension SkillVFXConfig {
    /// 天机推演技能配置
    public static let augury: SkillVFXConfig = {
        let starDiskElement = VFXElement(
            type: .starDisk,
            renderMode: .procedural,
            params: [
                "radiusPermille": 800,
                "rotationSpeedPermille": 200,
                "glowIntensityPermille": 600
            ],
            position: .screenCenter,
            timing: VFXTiming(delayMillis: 0, durationMillis: 1000, easing: .easeOut)
        )
        
        let destinyLineElement = VFXElement(
            type: .destinyLine,
            renderMode: .procedural,
            params: [
                "lineWidthPermille": 20,
                "glowIntensityPermille": 800,
                "trailLengthPermille": 500
            ],
            position: .screenCenter,
            timing: VFXTiming(delayMillis: 800, durationMillis: 600, easing: .easeInOut)
        )
        
        let castPhase = VFXPhase(
            phaseId: "cast",
            durationMillis: 1500,
            elements: [starDiskElement, destinyLineElement]
        )
        
        let revealPhase = VFXPhase(
            phaseId: "reveal",
            durationMillis: 800,
            elements: []  // Scroll card handled separately
        )
        
        return SkillVFXConfig(
            skillId: "augury",
            phases: [castPhase, revealPhase],
            environmentEffects: nil,
            soundEffects: [
                SoundTrigger(soundId: SkillSoundId.auguryBell, trigger: .onActivate, priority: 1),
                SoundTrigger(soundId: SkillSoundId.auguryReveal, trigger: .onComplete, delayMillis: 800, priority: 1)
            ]
        )
    }()
}

// MARK: - SkillSoundId Extension

extension SkillSoundId {
    /// 天机推演揭示音效
    public static let auguryReveal = "augury_reveal"
}
