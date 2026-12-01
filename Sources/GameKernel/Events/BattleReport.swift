import Foundation

// MARK: - Battle Report Model

/// 战报模型（可复算）
public struct BattleReport: Codable, Sendable, Equatable {
    public let id: UUID
    public let timestamp: Int64  // UTC 秒
    public let eventId: String
    public let eventName: String
    public let contentVersion: String
    
    // 严重等级（含降级信息）
    public let originalSeverity: EventSeverity
    public let finalSeverity: EventSeverity
    public let downgradeReason: DowngradeReason?
    public let isNearDeath: Bool
    
    // 触发原因（可复算）
    public let triggerReason: TriggerReason
    
    // Roll 结果（可复算）
    public let rollResult: RollResult
    
    // 数值变化
    public let deltas: Deltas
    
    // 保护信息
    public let protection: ProtectionInfo?
    
    // 分支选择（如果有）
    public let branchChoices: [EventBranch]?
    public let selectedBranch: String?
    
    public init(
        id: UUID = UUID(),
        timestamp: Int64,
        eventId: String,
        eventName: String,
        contentVersion: String,
        originalSeverity: EventSeverity,
        finalSeverity: EventSeverity,
        downgradeReason: DowngradeReason? = nil,
        isNearDeath: Bool = false,
        triggerReason: TriggerReason,
        rollResult: RollResult,
        deltas: Deltas,
        protection: ProtectionInfo? = nil,
        branchChoices: [EventBranch]? = nil,
        selectedBranch: String? = nil
    ) {
        self.id = id
        self.timestamp = timestamp
        self.eventId = eventId
        self.eventName = eventName
        self.contentVersion = contentVersion
        self.originalSeverity = originalSeverity
        self.finalSeverity = finalSeverity
        self.downgradeReason = downgradeReason
        self.isNearDeath = isNearDeath
        self.triggerReason = triggerReason
        self.rollResult = rollResult
        self.deltas = deltas
        self.protection = protection
        self.branchChoices = branchChoices
        self.selectedBranch = selectedBranch
    }
}

// MARK: - Downgrade Reason

/// 降级原因
public enum DowngradeReason: String, Codable, Sendable, Equatable {
    case s3_24h_limit
    case no_protection
}

// MARK: - Trigger Reason

/// 触发原因（可复算）
public struct TriggerReason: Codable, Sendable, Equatable {
    // 候选事件列表（可复算）
    public let candidates: [CandidateEvent]
    public let totalWeight: Int64
    public let selectedEventId: String
    
    // 当前状态快照
    public let luckScore: Int64  // -100000 to 100000，实际值 = luckScore / 1000
    public let threatLevel: Int64
    public let backlashPoints: Int
    public let concealmentActive: Bool
    public let isInDebt: Bool
    
    public init(
        candidates: [CandidateEvent],
        totalWeight: Int64,
        selectedEventId: String,
        luckScore: Int64,
        threatLevel: Int64,
        backlashPoints: Int,
        concealmentActive: Bool,
        isInDebt: Bool
    ) {
        self.candidates = candidates
        self.totalWeight = totalWeight
        self.selectedEventId = selectedEventId
        self.luckScore = luckScore
        self.threatLevel = threatLevel
        self.backlashPoints = backlashPoints
        self.concealmentActive = concealmentActive
        self.isInDebt = isInDebt
    }
}


// MARK: - Candidate Event

/// 候选事件（用于战报记录权重计算过程）
public struct CandidateEvent: Codable, Sendable, Equatable {
    public let eventId: String
    public let baseWeight: Int64
    public let fLuck: Int64      // 1000 = 1.0
    public let fThreat: Int64    // 1000 = 1.0
    public let fBacklash: Int64  // 1000 = 1.0
    public let fConcealment: Int64  // 1000 = 1.0
    public let finalWeight: Int64
    
    public init(
        eventId: String,
        baseWeight: Int64,
        fLuck: Int64,
        fThreat: Int64,
        fBacklash: Int64,
        fConcealment: Int64,
        finalWeight: Int64
    ) {
        self.eventId = eventId
        self.baseWeight = baseWeight
        self.fLuck = fLuck
        self.fThreat = fThreat
        self.fBacklash = fBacklash
        self.fConcealment = fConcealment
        self.finalWeight = finalWeight
    }
}

// MARK: - Roll Result

/// Roll 结果（可复算）
public struct RollResult: Codable, Sendable, Equatable {
    public let roll: Int64  // 0 to totalWeight
    public let rngState: UInt64  // RNG 状态快照（roll 后）
    
    public init(roll: Int64, rngState: UInt64) {
        self.roll = roll
        self.rngState = rngState
    }
}

// MARK: - Deltas

/// 数值变化
public struct Deltas: Codable, Sendable, Equatable {
    public let g: Int64
    public let t: Int64
    public let hp: Int64  // 0-1000
    public let reserve: Int64
    public let y: Int64
    
    public init(g: Int64 = 0, t: Int64 = 0, hp: Int64 = 0, reserve: Int64 = 0, y: Int64 = 0) {
        self.g = g
        self.t = t
        self.hp = hp
        self.reserve = reserve
        self.y = y
    }
    
    /// 从 EventEffects 创建
    public init(from effects: EventEffects) {
        self.g = effects.deltaG
        self.t = effects.deltaT
        self.hp = effects.deltaHP
        self.reserve = effects.deltaReserve
        self.y = effects.deltaY
    }
}

// MARK: - Protection Info

/// 保护信息
public struct ProtectionInfo: Codable, Sendable, Equatable {
    public let mode: ProtectionMode
    public let consumedReserve: Int64
    public let consumedY: Int64
    public let protected: Bool
    
    public init(mode: ProtectionMode, consumedReserve: Int64, consumedY: Int64, protected: Bool) {
        self.mode = mode
        self.consumedReserve = consumedReserve
        self.consumedY = consumedY
        self.protected = protected
    }
}

/// 保护模式
public enum ProtectionMode: String, Codable, Sendable, Equatable {
    case auto    // 自动护道（离线/S3防猝死）：Reserve → Y
    case manual  // 玩家主动护道：Y → Reserve
}
