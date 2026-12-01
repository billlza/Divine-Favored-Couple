import Foundation

/// 事件处理器
/// 负责 S3 冷却、降级、保护资源消耗、链式事件等核心逻辑
public struct EventProcessor: Sendable {
    
    /// S3 冷却时间（秒）
    public static let s3CooldownSeconds: Int64 = 86400  // 24 hours
    
    /// 救援窗口时间（秒）
    public static let rescueWindowSeconds: Int64 = 43200  // 12 hours
    
    /// 每 tick 最大事件数
    public static let maxEventsPerTick: Int = 2  // 1 base + 1 chain
    
    public init() {}
    
    // MARK: - S3 Cooldown & Downgrade
    
    /// S3 降级结果
    public struct DowngradeResult: Sendable, Equatable {
        public let originalSeverity: EventSeverity
        public let finalSeverity: EventSeverity
        public let downgradeReason: DowngradeReason?
        public let isNearDeath: Bool
        public let rescueDeadline: Int64?
    }
    
    /// 检查并应用 S3 冷却降级
    /// - Parameters:
    ///   - severity: 原始严重等级
    ///   - lastS3Timestamp: 上次 S3 事件时间戳（UTC 秒）
    ///   - currentTimestamp: 当前时间戳（UTC 秒）
    ///   - hasProtection: 是否有足够保护资源
    /// - Returns: 降级结果
    public func checkS3Downgrade(
        severity: EventSeverity,
        lastS3Timestamp: Int64?,
        currentTimestamp: Int64,
        hasProtection: Bool
    ) -> DowngradeResult {
        guard severity == .s3 else {
            return DowngradeResult(
                originalSeverity: severity,
                finalSeverity: severity,
                downgradeReason: nil,
                isNearDeath: false,
                rescueDeadline: nil
            )
        }
        
        // 检查 24h 冷却
        if let lastS3 = lastS3Timestamp {
            let elapsed = currentTimestamp - lastS3
            if elapsed < Self.s3CooldownSeconds {
                return DowngradeResult(
                    originalSeverity: .s3,
                    finalSeverity: .s2,
                    downgradeReason: .s3_24h_limit,
                    isNearDeath: false,
                    rescueDeadline: nil
                )
            }
        }
        
        // 检查保护资源
        if !hasProtection {
            let rescueDeadline = currentTimestamp + Self.rescueWindowSeconds
            return DowngradeResult(
                originalSeverity: .s3,
                finalSeverity: .s2,
                downgradeReason: .no_protection,
                isNearDeath: true,
                rescueDeadline: rescueDeadline
            )
        }
        
        // S3 正常触发
        return DowngradeResult(
            originalSeverity: .s3,
            finalSeverity: .s3,
            downgradeReason: nil,
            isNearDeath: false,
            rescueDeadline: nil
        )
    }
    
    // MARK: - Protection Resource Consumption
    
    /// 保护消耗结果
    public struct ProtectionResult: Sendable, Equatable {
        public let mode: ProtectionMode
        public let consumedReserve: Int64
        public let consumedY: Int64
        public let protected: Bool
        public let remainingReserve: Int64
        public let remainingY: Int64
    }
    
    /// 计算保护资源消耗（Auto 模式：Reserve → Y）
    /// - Parameters:
    ///   - cost: 所需保护成本
    ///   - reserve: 当前 Reserve
    ///   - yBuffer: 当前 Y
    /// - Returns: 消耗结果
    public func consumeProtectionAuto(
        cost: Int64,
        reserve: Int64,
        yBuffer: Int64
    ) -> ProtectionResult {
        var consumedReserve: Int64 = 0
        var consumedY: Int64 = 0
        var remaining = cost
        
        // 1. 先扣 Reserve
        if reserve > 0 && remaining > 0 {
            consumedReserve = min(reserve, remaining)
            remaining -= consumedReserve
        }
        
        // 2. 不足部分扣 Y
        if yBuffer > 0 && remaining > 0 {
            consumedY = min(yBuffer, remaining)
            remaining -= consumedY
        }
        
        let protected = remaining == 0
        
        return ProtectionResult(
            mode: .auto,
            consumedReserve: consumedReserve,
            consumedY: consumedY,
            protected: protected,
            remainingReserve: reserve - consumedReserve,
            remainingY: yBuffer - consumedY
        )
    }
    
    /// 计算保护资源消耗（Manual 模式：Y → Reserve）
    /// - Parameters:
    ///   - cost: 所需保护成本
    ///   - reserve: 当前 Reserve
    ///   - yBuffer: 当前 Y
    /// - Returns: 消耗结果
    public func consumeProtectionManual(
        cost: Int64,
        reserve: Int64,
        yBuffer: Int64
    ) -> ProtectionResult {
        var consumedReserve: Int64 = 0
        var consumedY: Int64 = 0
        var remaining = cost
        
        // 1. 先扣 Y
        if yBuffer > 0 && remaining > 0 {
            consumedY = min(yBuffer, remaining)
            remaining -= consumedY
        }
        
        // 2. 不足部分扣 Reserve
        if reserve > 0 && remaining > 0 {
            consumedReserve = min(reserve, remaining)
            remaining -= consumedReserve
        }
        
        let protected = remaining == 0
        
        return ProtectionResult(
            mode: .manual,
            consumedReserve: consumedReserve,
            consumedY: consumedY,
            protected: protected,
            remainingReserve: reserve - consumedReserve,
            remainingY: yBuffer - consumedY
        )
    }
    
    /// 检查是否有足够保护资源
    public func hasEnoughProtection(cost: Int64, reserve: Int64, yBuffer: Int64) -> Bool {
        reserve + yBuffer >= cost
    }
    
    // MARK: - Chain Event
    
    /// 链式事件结果
    public struct ChainResult: Sendable {
        public let events: [EventConfig]
        public let limitReached: Bool
    }
    
    /// 处理链式事件（最多 1 个 chain）
    public func processChainEvent(
        baseEvent: EventConfig,
        allEvents: [String: EventConfig]
    ) -> ChainResult {
        var events = [baseEvent]
        
        // 检查是否有 chain_next
        if let chainNextId = baseEvent.chainNext,
           let chainEvent = allEvents[chainNextId] {
            events.append(chainEvent)
            // 即使 chainEvent 也有 chain_next，也不再递归
            return ChainResult(events: events, limitReached: chainEvent.chainNext != nil)
        }
        
        return ChainResult(events: events, limitReached: false)
    }
}


// MARK: - Branch Processing

extension EventProcessor {
    
    /// 分支选择结果
    public struct BranchResult: Sendable, Equatable {
        public let branchId: String
        public let originalDamage: Int64
        public let finalDamage: Int64
        public let damageReduction: Int64
        public let effects: EventEffects
    }
    
    /// 处理分支选择，应用伤害减免
    /// - Parameters:
    ///   - branch: 选择的分支
    ///   - baseEffects: 基础事件效果
    /// - Returns: 分支处理结果
    public func processBranch(
        branch: EventBranch,
        baseEffects: EventEffects
    ) -> BranchResult {
        let originalDamage = abs(baseEffects.deltaHP)
        var finalDamage = originalDamage
        var damageReduction: Int64 = 0
        
        // 防御分支（id == "defend"）伤害减半
        if branch.id == "defend" {
            damageReduction = originalDamage / 2
            finalDamage = originalDamage - damageReduction
        }
        
        // 合并基础效果和分支效果
        let mergedEffects = EventEffects(
            deltaG: baseEffects.deltaG + branch.outcome.deltaG,
            deltaT: baseEffects.deltaT + branch.outcome.deltaT,
            deltaHP: -finalDamage + branch.outcome.deltaHP,  // 应用减免后的伤害 + 分支恢复
            deltaReserve: baseEffects.deltaReserve + branch.outcome.deltaReserve,
            deltaY: baseEffects.deltaY + branch.outcome.deltaY,
            statusChanges: baseEffects.statusChanges.merging(branch.outcome.statusChanges) { _, new in new },
            reportText: branch.outcome.reportText.isEmpty ? baseEffects.reportText : branch.outcome.reportText
        )
        
        return BranchResult(
            branchId: branch.id,
            originalDamage: originalDamage,
            finalDamage: finalDamage,
            damageReduction: damageReduction,
            effects: mergedEffects
        )
    }
    
    /// 计算防御分支的伤害减免
    /// - Parameters:
    ///   - baseDamage: 基础伤害（正数）
    ///   - isDefenseBranch: 是否选择防御分支
    /// - Returns: (最终伤害, 减免量)
    public func calculateDefenseDamageReduction(
        baseDamage: Int64,
        isDefenseBranch: Bool
    ) -> (finalDamage: Int64, reduction: Int64) {
        if isDefenseBranch {
            let reduction = baseDamage / 2
            return (baseDamage - reduction, reduction)
        }
        return (baseDamage, 0)
    }
}
