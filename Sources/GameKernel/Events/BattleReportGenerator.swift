import Foundation

/// 战报生成器
/// 负责生成完整的战报，包含所有必需字段
public struct BattleReportGenerator: Sendable {
    
    private let contentVersion: String
    
    public init(contentVersion: String) {
        self.contentVersion = contentVersion
    }
    
    /// 生成战报
    public func generate(
        event: EventConfig,
        candidates: [CandidateEvent],
        totalWeight: Int64,
        roll: Int64,
        rngState: UInt64,
        luckScore: Int64,
        threatLevel: Int64,
        backlashPoints: Int,
        concealmentActive: Bool,
        isInDebt: Bool,
        originalSeverity: EventSeverity,
        finalSeverity: EventSeverity,
        downgradeReason: DowngradeReason? = nil,
        isNearDeath: Bool = false,
        deltas: Deltas,
        protection: ProtectionInfo? = nil,
        selectedBranch: String? = nil,
        timestamp: Int64? = nil
    ) -> BattleReport {
        BattleReport(
            id: UUID(),
            timestamp: timestamp ?? Int64(Date().timeIntervalSince1970),
            eventId: event.id,
            eventName: event.name,
            contentVersion: contentVersion,
            originalSeverity: originalSeverity,
            finalSeverity: finalSeverity,
            downgradeReason: downgradeReason,
            isNearDeath: isNearDeath,
            triggerReason: TriggerReason(
                candidates: candidates,
                totalWeight: totalWeight,
                selectedEventId: event.id,
                luckScore: luckScore,
                threatLevel: threatLevel,
                backlashPoints: backlashPoints,
                concealmentActive: concealmentActive,
                isInDebt: isInDebt
            ),
            rollResult: RollResult(roll: roll, rngState: rngState),
            deltas: deltas,
            protection: protection,
            branchChoices: event.branches,
            selectedBranch: selectedBranch
        )
    }
    
    /// 从 EventEffects 生成 Deltas
    public func deltasFromEffects(_ effects: EventEffects) -> Deltas {
        Deltas(from: effects)
    }
}

// MARK: - Battle Report List Manager

/// 战报列表管理器
/// 负责维护战报列表，保证按时间戳升序排列
public actor BattleReportList {
    private var reports: [BattleReport] = []
    private let capacity: Int
    
    public init(capacity: Int = 100) {
        self.capacity = max(10, capacity)
    }
    
    /// 添加战报（自动按时间戳排序）
    public func append(_ report: BattleReport) {
        reports.append(report)
        
        // 保持按时间戳升序排列
        reports.sort { $0.timestamp < $1.timestamp }
        
        // 超出容量时移除最旧的
        if reports.count > capacity {
            reports.removeFirst(reports.count - capacity)
        }
    }
    
    /// 批量添加战报
    public func append(contentsOf newReports: [BattleReport]) {
        reports.append(contentsOf: newReports)
        reports.sort { $0.timestamp < $1.timestamp }
        
        if reports.count > capacity {
            reports.removeFirst(reports.count - capacity)
        }
    }
    
    /// 获取所有战报（按时间戳升序）
    public func snapshot() -> [BattleReport] {
        reports
    }
    
    /// 获取最近 N 条战报
    public func recent(_ count: Int) -> [BattleReport] {
        Array(reports.suffix(count))
    }
    
    /// 清空战报
    public func clear() {
        reports.removeAll()
    }
    
    /// 战报数量
    public var count: Int {
        reports.count
    }
    
    /// 检查战报是否按时间戳升序排列
    public var isSortedByTimestamp: Bool {
        for i in 1..<reports.count {
            if reports[i].timestamp < reports[i-1].timestamp {
                return false
            }
        }
        return true
    }
}
