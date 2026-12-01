import Foundation

/// 离线模拟器
/// 按小时 tick，上限 168 小时，返回 finalState, reports, finalRngState
public struct OfflineSimulator: Sendable {
    
    /// 最大离线小时数
    public static let maxHours: Int = 168  // 1 week
    
    /// 每 tick 最大事件数
    public static let maxEventsPerTick: Int = 2  // 1 base + 1 chain
    
    private let events: [String: EventConfig]
    private let contentVersion: String
    private let weightCalculator: EventWeightCalculator
    private let eventProcessor: EventProcessor
    private let reportGenerator: BattleReportGenerator
    
    public init(
        events: [EventConfig],
        contentVersion: String
    ) {
        var eventDict: [String: EventConfig] = [:]
        for event in events {
            eventDict[event.id] = event
        }
        self.events = eventDict
        self.contentVersion = contentVersion
        self.weightCalculator = EventWeightCalculator()
        self.eventProcessor = EventProcessor()
        self.reportGenerator = BattleReportGenerator(contentVersion: contentVersion)
    }
    
    /// 离线模拟结果
    public struct SimulationResult: Sendable {
        public let finalState: SaveState
        public let reports: [BattleReport]
        public let finalRngState: UInt64
        public let ticksProcessed: Int
    }
    
    /// 执行离线模拟
    /// - Parameters:
    ///   - hours: 离线小时数
    ///   - startState: 起始状态
    /// - Returns: 模拟结果
    public func simulate(
        hours: Int,
        startState: SaveState
    ) -> SimulationResult {
        let cappedHours = min(hours, Self.maxHours)
        
        var state = startState
        var rng = SeededRNG(state: state.rngState)
        var reports: [BattleReport] = []
        var ticksProcessed = 0
        
        for tickIndex in 0..<cappedHours {
            // 检查冻结状态
            if state.world.isFrozen {
                break
            }
            
            // 检查救援窗口是否过期
            let tickTimestamp = state.lastSaveTimestamp + Int64((tickIndex + 1) * 3600)
            if let rescueDeadline = state.world.rescueDeadline,
               tickTimestamp > rescueDeadline {
                state.world.isFrozen = true
                break
            }
            
            // 处理单个 tick
            let tickReports = processTick(
                state: &state,
                tickTimestamp: tickTimestamp,
                rng: &rng
            )
            
            reports.append(contentsOf: tickReports)
            ticksProcessed += 1
            
            // 更新冷却
            decrementCooldowns(state: &state)
        }
        
        // 更新最终状态
        state.rngState = rng.state
        state.lastSaveTimestamp = state.lastSaveTimestamp + Int64(ticksProcessed * 3600)
        
        return SimulationResult(
            finalState: state,
            reports: reports,
            finalRngState: rng.state,
            ticksProcessed: ticksProcessed
        )
    }
    
    /// 处理单个 tick
    private func processTick(
        state: inout SaveState,
        tickTimestamp: Int64,
        rng: inout SeededRNG
    ) -> [BattleReport] {
        var tickReports: [BattleReport] = []
        
        // 构建选择上下文
        let context = EventWeightCalculator.SelectionContext(
            luckScore: state.player.luck.value,
            threatLevel: state.world.threatLevel,
            backlashPoints: Int(state.player.backlashMilli / 1000),
            concealmentActive: isConcealmentActive(state: state, timestamp: tickTimestamp),
            isInDebt: state.player.merit.gongde < 0,
            currentHour: Int((tickTimestamp / 3600) % 24),
            playerRealm: 0  // v0.1 固定为 0
        )
        
        // 选择事件
        guard let (selectedEvent, rouletteResult) = weightCalculator.selectEventFromPool(
            events: Array(events.values),
            context: context,
            cooldowns: state.world.eventCooldowns,
            rng: &rng
        ) else {
            return tickReports
        }
        
        // 处理链式事件
        let chainResult = eventProcessor.processChainEvent(
            baseEvent: selectedEvent,
            allEvents: events
        )
        
        // 处理每个事件（最多 2 个）
        for (index, event) in chainResult.events.prefix(Self.maxEventsPerTick).enumerated() {
            let eventTimestamp = tickTimestamp + Int64(index)
            
            let report = processEvent(
                event: event,
                state: &state,
                timestamp: eventTimestamp,
                rouletteResult: index == 0 ? rouletteResult : nil,
                context: context,
                rng: &rng
            )
            
            tickReports.append(report)
            
            // 设置冷却
            if event.cooldown > 0 {
                state.world.eventCooldowns[event.id] = event.cooldown
            }
        }
        
        return tickReports
    }
    
    /// 处理单个事件
    private func processEvent(
        event: EventConfig,
        state: inout SaveState,
        timestamp: Int64,
        rouletteResult: EventWeightCalculator.RouletteResult?,
        context: EventWeightCalculator.SelectionContext,
        rng: inout SeededRNG
    ) -> BattleReport {
        // 检查 S3 降级
        let hasProtection = eventProcessor.hasEnoughProtection(
            cost: getProtectionCost(severity: event.severity),
            reserve: state.player.reserve,
            yBuffer: state.player.yBuffer
        )
        
        let downgradeResult = eventProcessor.checkS3Downgrade(
            severity: event.severity,
            lastS3Timestamp: state.world.lastS3Date,
            currentTimestamp: timestamp,
            hasProtection: hasProtection
        )
        
        // 更新 lastS3Date
        if event.severity == .s3 && downgradeResult.downgradeReason == nil {
            state.world.lastS3Date = timestamp
        }
        
        // 更新救援窗口
        if let rescueDeadline = downgradeResult.rescueDeadline {
            state.world.rescueDeadline = rescueDeadline
        }
        
        // 处理保护消耗（Auto 模式）
        var protection: ProtectionInfo? = nil
        if downgradeResult.finalSeverity == .s3 || 
           (downgradeResult.finalSeverity == .s2 && !downgradeResult.isNearDeath) {
            let cost = getProtectionCost(severity: downgradeResult.finalSeverity)
            let protectionResult = eventProcessor.consumeProtectionAuto(
                cost: cost,
                reserve: state.player.reserve,
                yBuffer: state.player.yBuffer
            )
            
            if protectionResult.protected {
                state.player.reserve = protectionResult.remainingReserve
                state.player.yBuffer = protectionResult.remainingY
                protection = ProtectionInfo(
                    mode: .auto,
                    consumedReserve: protectionResult.consumedReserve,
                    consumedY: protectionResult.consumedY,
                    protected: true
                )
            }
        }
        
        // 应用事件效果
        let deltas = applyEventEffects(event: event, state: &state)
        
        // 生成战报
        let candidates = rouletteResult?.candidates ?? []
        let totalWeight = rouletteResult?.totalWeight ?? 0
        let roll = rouletteResult?.roll ?? 0
        let rngStateAfterRoll = rouletteResult?.rngStateAfterRoll ?? rng.state
        
        return reportGenerator.generate(
            event: event,
            candidates: candidates,
            totalWeight: totalWeight,
            roll: roll,
            rngState: rngStateAfterRoll,
            luckScore: context.luckScore,
            threatLevel: context.threatLevel,
            backlashPoints: context.backlashPoints,
            concealmentActive: context.concealmentActive,
            isInDebt: context.isInDebt,
            originalSeverity: downgradeResult.originalSeverity,
            finalSeverity: downgradeResult.finalSeverity,
            downgradeReason: downgradeResult.downgradeReason,
            isNearDeath: downgradeResult.isNearDeath,
            deltas: deltas,
            protection: protection,
            timestamp: timestamp
        )
    }
    
    /// 应用事件效果
    private func applyEventEffects(event: EventConfig, state: inout SaveState) -> Deltas {
        let effects = event.effects
        
        state.player.merit.add(effects.deltaG)
        state.shop.coupons += effects.deltaT
        state.player.hpPermille = max(0, min(1000, state.player.hpPermille + effects.deltaHP))
        state.player.reserve += effects.deltaReserve
        state.player.yBuffer += effects.deltaY
        
        return Deltas(from: effects)
    }
    
    /// 获取保护成本
    private func getProtectionCost(severity: EventSeverity) -> Int64 {
        switch severity {
        case .s3: return 120
        case .s2: return 60
        default: return 0
        }
    }
    
    /// 检查遮掩是否激活
    private func isConcealmentActive(state: SaveState, timestamp: Int64) -> Bool {
        guard let until = state.player.concealmentUntilUtc else { return false }
        return timestamp < until
    }
    
    /// 递减冷却
    private func decrementCooldowns(state: inout SaveState) {
        var newCooldowns: [String: Int] = [:]
        for (eventId, cd) in state.world.eventCooldowns {
            if cd > 1 {
                newCooldowns[eventId] = cd - 1
            }
        }
        state.world.eventCooldowns = newCooldowns
    }
}
