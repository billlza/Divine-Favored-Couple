import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property 4: Event Weight Calculation (Roulette)**
/// **Validates: Requirements 2.1**
final class EventWeightTests: XCTestCase {
    
    let calculator = EventWeightCalculator()
    
    // MARK: - Property 4: Event Weight Calculation
    
    /// 测试候选事件按 eventId 字典序排序
    func testCandidates_sortedByEventId() {
        let events = [
            EventConfig(id: "zebra_event", name: "Z事件", severity: .s1, baseWeight: 100),
            EventConfig(id: "alpha_event", name: "A事件", severity: .s1, baseWeight: 100),
            EventConfig(id: "middle_event", name: "M事件", severity: .s1, baseWeight: 100),
        ]
        
        let context = EventWeightCalculator.SelectionContext(
            luckScore: 0,
            threatLevel: 0,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: false
        )
        
        let candidates = calculator.collectCandidates(events: events, context: context, cooldowns: [:])
        
        XCTAssertEqual(candidates.count, 3)
        XCTAssertEqual(candidates[0].eventId, "alpha_event")
        XCTAssertEqual(candidates[1].eventId, "middle_event")
        XCTAssertEqual(candidates[2].eventId, "zebra_event")
    }
    
    /// 测试权重计算步骤正确性
    func testWeightCalculation_stepByStep() {
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let baseWeight = rng.nextInt64(in: 100...500)
            let luckScore = rng.nextInt64(in: -100000...100000)
            let threatLevel = rng.nextInt64(in: 0...1000)
            let backlashPoints = Int(rng.nextUInt64(upperBound: 20))
            let useBadMult = rng.nextUInt64(upperBound: 2) == 1
            let concealmentActive = rng.nextUInt64(upperBound: 2) == 1
            let isInDebt = rng.nextUInt64(upperBound: 2) == 1
            
            let event = EventConfig(
                id: "test_\(seed)",
                name: "测试\(seed)",
                severity: .s1,
                baseWeight: baseWeight,
                luckModifiers: LuckModifiers(useBadMult: useBadMult, multiplierScale: 1000)
            )
            
            let context = EventWeightCalculator.SelectionContext(
                luckScore: luckScore,
                threatLevel: threatLevel,
                backlashPoints: backlashPoints,
                concealmentActive: concealmentActive,
                isInDebt: isInDebt
            )
            
            let factors = calculator.calculateWeightFactors(event: event, context: context)
            
            // 手动计算验证
            let luck = LuckScore(milli: luckScore)
            var expectedFLuck: Int64
            if useBadMult {
                expectedFLuck = luck.badMult
                if isInDebt {
                    expectedFLuck = expectedFLuck * 1200 / 1000
                }
            } else {
                expectedFLuck = luck.goodMult
            }
            
            let expectedFThreat = 1000 + threatLevel / 10
            var expectedFBacklash: Int64 = 1000
            if useBadMult {
                expectedFBacklash = 1000 + Int64(backlashPoints) * 20
            }
            let expectedFConcealment: Int64 = concealmentActive ? 500 : 1000
            
            // 逐步计算
            var w = baseWeight
            w = w * expectedFLuck / 1000
            w = w * expectedFThreat / 1000
            w = w * expectedFBacklash / 1000
            w = w * expectedFConcealment / 1000
            let expectedFinalWeight = max(w, 0)
            
            XCTAssertEqual(factors.fLuck, expectedFLuck, "fLuck mismatch (seed: \(seed))")
            XCTAssertEqual(factors.fThreat, expectedFThreat, "fThreat mismatch (seed: \(seed))")
            XCTAssertEqual(factors.fBacklash, expectedFBacklash, "fBacklash mismatch (seed: \(seed))")
            XCTAssertEqual(factors.fConcealment, expectedFConcealment, "fConcealment mismatch (seed: \(seed))")
            XCTAssertEqual(factors.finalWeight, expectedFinalWeight, "finalWeight mismatch (seed: \(seed))")
        }
    }
    
    /// 测试负债状态下 BadMult 增加 20%
    func testDebtPenalty_badMultIncrease() {
        let event = EventConfig(
            id: "bad_event",
            name: "坏事件",
            severity: .s2,
            baseWeight: 100,
            luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1000)
        )
        
        let contextNoDebt = EventWeightCalculator.SelectionContext(
            luckScore: -50000,
            threatLevel: 0,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: false
        )
        
        let contextWithDebt = EventWeightCalculator.SelectionContext(
            luckScore: -50000,
            threatLevel: 0,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: true
        )
        
        let factorsNoDebt = calculator.calculateWeightFactors(event: event, context: contextNoDebt)
        let factorsWithDebt = calculator.calculateWeightFactors(event: event, context: contextWithDebt)
        
        // 负债时 fLuck 应该是非负债时的 1.2 倍
        XCTAssertEqual(factorsWithDebt.fLuck, factorsNoDebt.fLuck * 1200 / 1000)
    }
    
    /// 测试 Roulette 选择正确性
    func testRouletteSelection_correctEvent() {
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let candidates = [
                CandidateEvent(eventId: "a", baseWeight: 100, fLuck: 1000, fThreat: 1000, fBacklash: 1000, fConcealment: 1000, finalWeight: 100),
                CandidateEvent(eventId: "b", baseWeight: 200, fLuck: 1000, fThreat: 1000, fBacklash: 1000, fConcealment: 1000, finalWeight: 200),
                CandidateEvent(eventId: "c", baseWeight: 300, fLuck: 1000, fThreat: 1000, fBacklash: 1000, fConcealment: 1000, finalWeight: 300),
            ]
            
            guard let result = calculator.selectEvent(candidates: candidates, rng: &rng) else {
                XCTFail("Selection should succeed (seed: \(seed))")
                continue
            }
            
            // 验证 totalWeight
            XCTAssertEqual(result.totalWeight, 600, "totalWeight should be 600 (seed: \(seed))")
            
            // 验证 roll 在范围内
            XCTAssertGreaterThanOrEqual(result.roll, 0, "roll should be >= 0 (seed: \(seed))")
            XCTAssertLessThan(result.roll, result.totalWeight, "roll should be < totalWeight (seed: \(seed))")
            
            // 验证选择正确性
            if result.roll < 100 {
                XCTAssertEqual(result.selectedEventId, "a", "Should select 'a' for roll < 100 (seed: \(seed), roll: \(result.roll))")
            } else if result.roll < 300 {
                XCTAssertEqual(result.selectedEventId, "b", "Should select 'b' for roll < 300 (seed: \(seed), roll: \(result.roll))")
            } else {
                XCTAssertEqual(result.selectedEventId, "c", "Should select 'c' for roll >= 300 (seed: \(seed), roll: \(result.roll))")
            }
        }
    }
    
    /// 测试遮掩天机降低概率
    func testConcealment_reducesProbability() {
        let event = EventConfig(
            id: "danger",
            name: "危险事件",
            severity: .s3,
            baseWeight: 100,
            luckModifiers: LuckModifiers(useBadMult: true)
        )
        
        let contextNoConcealment = EventWeightCalculator.SelectionContext(
            luckScore: 0,
            threatLevel: 0,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: false
        )
        
        let contextWithConcealment = EventWeightCalculator.SelectionContext(
            luckScore: 0,
            threatLevel: 0,
            backlashPoints: 0,
            concealmentActive: true,
            isInDebt: false
        )
        
        let factorsNo = calculator.calculateWeightFactors(event: event, context: contextNoConcealment)
        let factorsWith = calculator.calculateWeightFactors(event: event, context: contextWithConcealment)
        
        XCTAssertEqual(factorsNo.fConcealment, 1000)
        XCTAssertEqual(factorsWith.fConcealment, 500)
        
        // 遮掩时权重应该是非遮掩时的一半
        XCTAssertEqual(factorsWith.finalWeight, factorsNo.finalWeight / 2)
    }
    
    /// 测试条件检查 - 时间范围
    func testConditionCheck_timeRange() {
        let event = EventConfig(
            id: "night_event",
            name: "夜间事件",
            severity: .s1,
            baseWeight: 100,
            conditions: EventConditions(timeRange: HourRange(start: 22, end: 6))
        )
        
        // 夜间应该通过
        let nightContext = EventWeightCalculator.SelectionContext(
            luckScore: 0, threatLevel: 0, backlashPoints: 0,
            concealmentActive: false, isInDebt: false, currentHour: 23
        )
        XCTAssertTrue(calculator.checkConditions(event: event, context: nightContext, cooldowns: [:]))
        
        // 白天应该不通过
        let dayContext = EventWeightCalculator.SelectionContext(
            luckScore: 0, threatLevel: 0, backlashPoints: 0,
            concealmentActive: false, isInDebt: false, currentHour: 12
        )
        XCTAssertFalse(calculator.checkConditions(event: event, context: dayContext, cooldowns: [:]))
    }
    
    /// 测试条件检查 - 冷却
    func testConditionCheck_cooldown() {
        let event = EventConfig(
            id: "cooldown_event",
            name: "冷却事件",
            severity: .s1,
            baseWeight: 100,
            cooldown: 6
        )
        
        let context = EventWeightCalculator.SelectionContext(
            luckScore: 0, threatLevel: 0, backlashPoints: 0,
            concealmentActive: false, isInDebt: false
        )
        
        // 无冷却应该通过
        XCTAssertTrue(calculator.checkConditions(event: event, context: context, cooldowns: [:]))
        
        // 有冷却应该不通过
        XCTAssertFalse(calculator.checkConditions(event: event, context: context, cooldowns: ["cooldown_event": 3]))
    }
    
    /// 测试条件检查 - 负债要求
    func testConditionCheck_requiresDebt() {
        let event = EventConfig(
            id: "debt_event",
            name: "负债事件",
            severity: .s2,
            baseWeight: 100,
            conditions: EventConditions(requiresDebt: true)
        )
        
        let noDebtContext = EventWeightCalculator.SelectionContext(
            luckScore: 0, threatLevel: 0, backlashPoints: 0,
            concealmentActive: false, isInDebt: false
        )
        XCTAssertFalse(calculator.checkConditions(event: event, context: noDebtContext, cooldowns: [:]))
        
        let debtContext = EventWeightCalculator.SelectionContext(
            luckScore: 0, threatLevel: 0, backlashPoints: 0,
            concealmentActive: false, isInDebt: true
        )
        XCTAssertTrue(calculator.checkConditions(event: event, context: debtContext, cooldowns: [:]))
    }
}
