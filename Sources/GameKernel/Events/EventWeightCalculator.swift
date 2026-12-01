import Foundation

/// 事件权重计算器
/// 实现 Appendix A.3 的 Weighted Roulette 算法
public struct EventWeightCalculator: Sendable {
    
    /// 计算单个事件的权重因子
    public struct WeightFactors: Sendable, Equatable {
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
            fConcealment: Int64
        ) {
            self.eventId = eventId
            self.baseWeight = baseWeight
            self.fLuck = fLuck
            self.fThreat = fThreat
            self.fBacklash = fBacklash
            self.fConcealment = fConcealment
            
            // 逐步乘除计算 finalWeight（避免溢出）
            var w = baseWeight
            w = w * fLuck / 1000
            w = w * fThreat / 1000
            w = w * fBacklash / 1000
            w = w * fConcealment / 1000
            self.finalWeight = max(w, 0)
        }
    }
    
    /// 事件选择上下文
    public struct SelectionContext: Sendable {
        public let luckScore: Int64  // -100000 to 100000
        public let threatLevel: Int64  // 0-1000
        public let backlashPoints: Int
        public let concealmentActive: Bool
        public let isInDebt: Bool
        public let currentHour: Int  // 0-23
        public let playerRealm: Int
        
        public init(
            luckScore: Int64,
            threatLevel: Int64,
            backlashPoints: Int,
            concealmentActive: Bool,
            isInDebt: Bool,
            currentHour: Int = 0,
            playerRealm: Int = 0
        ) {
            self.luckScore = luckScore
            self.threatLevel = threatLevel
            self.backlashPoints = backlashPoints
            self.concealmentActive = concealmentActive
            self.isInDebt = isInDebt
            self.currentHour = currentHour
            self.playerRealm = playerRealm
        }
    }
    
    /// Roulette 选择结果
    public struct RouletteResult: Sendable {
        public let candidates: [CandidateEvent]
        public let totalWeight: Int64
        public let roll: Int64
        public let selectedEventId: String
        public let rngStateAfterRoll: UInt64
    }
    
    public init() {}
    
    /// 检查事件是否满足触发条件
    public func checkConditions(
        event: EventConfig,
        context: SelectionContext,
        cooldowns: [String: Int]
    ) -> Bool {
        // 检查境界范围
        if context.playerRealm < event.realmMin || context.playerRealm > event.realmMax {
            return false
        }
        
        // 检查冷却
        if let cd = cooldowns[event.id], cd > 0 {
            return false
        }
        
        // 检查时间范围
        if let timeRange = event.conditions.timeRange {
            if !timeRange.contains(hour: context.currentHour) {
                return false
            }
        }
        
        // 检查负债要求
        if let requiresDebt = event.conditions.requiresDebt, requiresDebt && !context.isInDebt {
            return false
        }
        
        // 检查反噬要求
        if let requiresBacklash = event.conditions.requiresBacklash, requiresBacklash && context.backlashPoints <= 0 {
            return false
        }
        
        return true
    }
    
    /// 计算事件的权重因子
    public func calculateWeightFactors(
        event: EventConfig,
        context: SelectionContext
    ) -> WeightFactors {
        // 计算 fLuck
        let luckScore = LuckScore(milli: context.luckScore)
        var fLuck: Int64
        if event.luckModifiers.useBadMult {
            fLuck = luckScore.badMult
            // 负债状态下 BadMult * 1.2
            if context.isInDebt {
                fLuck = fLuck * 1200 / 1000
            }
        } else {
            fLuck = luckScore.goodMult
        }
        // 应用 multiplierScale
        fLuck = fLuck * event.luckModifiers.multiplierScale / 1000
        
        // 计算 fThreat: 1.0 + threatLevel * 0.1 = 1000 + threatLevel / 10
        var fThreat: Int64 = 1000 + context.threatLevel / 10
        
        // 狂兽引特殊权重修正：threatLevel > 500 且 LS < 0 时
        // 额外乘以 (1000 + threatLevel) / 1000
        if event.id == "beast_raid_trigger" && context.threatLevel > 500 && context.luckScore < 0 {
            fThreat = fThreat * (1000 + context.threatLevel) / 1000
        }
        
        // 计算 fBacklash: 1.0 + R * 0.02 = 1000 + R * 20（仅对坏事件）
        var fBacklash: Int64 = 1000
        if event.luckModifiers.useBadMult {
            fBacklash = 1000 + Int64(context.backlashPoints) * 20
        }
        
        // 计算 fConcealment: 0.5（激活时）或 1.0（未激活）
        let fConcealment: Int64 = context.concealmentActive ? 500 : 1000
        
        return WeightFactors(
            eventId: event.id,
            baseWeight: event.baseWeight,
            fLuck: fLuck,
            fThreat: fThreat,
            fBacklash: fBacklash,
            fConcealment: fConcealment
        )
    }

    
    /// 收集候选事件并计算权重
    /// 按 eventId 字典序升序排序
    public func collectCandidates(
        events: [EventConfig],
        context: SelectionContext,
        cooldowns: [String: Int]
    ) -> [CandidateEvent] {
        // 1. 收集所有满足条件的候选事件
        var candidates: [(event: EventConfig, factors: WeightFactors)] = []
        
        for event in events {
            if checkConditions(event: event, context: context, cooldowns: cooldowns) {
                let factors = calculateWeightFactors(event: event, context: context)
                if factors.finalWeight > 0 {
                    candidates.append((event, factors))
                }
            }
        }
        
        // 2. 按 eventId 字典序升序排序
        candidates.sort { $0.event.id < $1.event.id }
        
        // 3. 转换为 CandidateEvent
        return candidates.map { item in
            CandidateEvent(
                eventId: item.factors.eventId,
                baseWeight: item.factors.baseWeight,
                fLuck: item.factors.fLuck,
                fThreat: item.factors.fThreat,
                fBacklash: item.factors.fBacklash,
                fConcealment: item.factors.fConcealment,
                finalWeight: item.factors.finalWeight
            )
        }
    }
    
    /// 执行 Weighted Roulette 选择
    /// 返回选中的事件 ID 和 roll 结果
    public func selectEvent(
        candidates: [CandidateEvent],
        rng: inout SeededRNG
    ) -> RouletteResult? {
        guard !candidates.isEmpty else { return nil }
        
        // 计算 totalWeight
        let totalWeight = candidates.reduce(Int64(0)) { $0 + $1.finalWeight }
        guard totalWeight > 0 else { return nil }
        
        // 生成 roll
        let roll = Int64(rng.nextUInt64(upperBound: UInt64(totalWeight)))
        let rngStateAfterRoll = rng.state
        
        // 按顺序累加 finalWeight，找到第一个累加值 > roll 的事件
        var accumulator: Int64 = 0
        var selectedEventId = candidates[0].eventId
        
        for candidate in candidates {
            accumulator += candidate.finalWeight
            if accumulator > roll {
                selectedEventId = candidate.eventId
                break
            }
        }
        
        return RouletteResult(
            candidates: candidates,
            totalWeight: totalWeight,
            roll: roll,
            selectedEventId: selectedEventId,
            rngStateAfterRoll: rngStateAfterRoll
        )
    }
    
    /// 完整的事件选择流程
    public func selectEventFromPool(
        events: [EventConfig],
        context: SelectionContext,
        cooldowns: [String: Int],
        rng: inout SeededRNG
    ) -> (event: EventConfig, result: RouletteResult)? {
        let candidates = collectCandidates(events: events, context: context, cooldowns: cooldowns)
        
        guard let result = selectEvent(candidates: candidates, rng: &rng) else {
            return nil
        }
        
        guard let selectedEvent = events.first(where: { $0.id == result.selectedEventId }) else {
            return nil
        }
        
        return (selectedEvent, result)
    }
}
