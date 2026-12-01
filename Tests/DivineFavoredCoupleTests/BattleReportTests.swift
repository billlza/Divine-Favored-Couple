import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property 11: Battle Report Round-Trip**
/// **Feature: vertical-slice-v01, Property 5: Battle Report Completeness**
/// **Feature: vertical-slice-v01, Property 12: Battle Report Chronological Ordering**
/// **Validates: Requirements 2.2, 4.1, 4.4, 4.5**
final class BattleReportTests: XCTestCase {
    
    // MARK: - Property 11: BattleReport Round-Trip
    
    /// 测试 BattleReport JSON 编解码往返一致性
    func testBattleReport_roundTrip_preservesAllFields() throws {
        let report = BattleReport(
            id: UUID(),
            timestamp: 1702900000,
            eventId: "beast_swarm",
            eventName: "小型兽潮",
            contentVersion: "1.0.0",
            originalSeverity: .s3,
            finalSeverity: .s2,
            downgradeReason: .no_protection,
            isNearDeath: true,
            triggerReason: TriggerReason(
                candidates: [
                    CandidateEvent(
                        eventId: "beast_raid_trigger",
                        baseWeight: 150,
                        fLuck: 1500,
                        fThreat: 1100,
                        fBacklash: 1040,
                        fConcealment: 1000,
                        finalWeight: 257
                    ),
                    CandidateEvent(
                        eventId: "beast_swarm",
                        baseWeight: 0,
                        fLuck: 2000,
                        fThreat: 1200,
                        fBacklash: 1000,
                        fConcealment: 500,
                        finalWeight: 0
                    )
                ],
                totalWeight: 257,
                selectedEventId: "beast_raid_trigger",
                luckScore: -45000,
                threatLevel: 600,
                backlashPoints: 2,
                concealmentActive: false,
                isInDebt: true
            ),
            rollResult: RollResult(roll: 128, rngState: 0xDEADBEEF12345678),
            deltas: Deltas(g: -80, t: 0, hp: -300, reserve: -50, y: 0),
            protection: ProtectionInfo(
                mode: .auto,
                consumedReserve: 30,
                consumedY: 30,
                protected: true
            ),
            branchChoices: [
                EventBranch(
                    id: "defend",
                    name: "护道抵御",
                    description: "消耗护道资源",
                    cost: BranchCost(reserve: 60),
                    outcome: EventEffects(deltaHP: 150)
                )
            ],
            selectedBranch: "defend"
        )
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let data = try encoder.encode(report)
        let decoded = try decoder.decode(BattleReport.self, from: data)
        
        XCTAssertEqual(decoded, report)
    }
    
    /// 测试 BattleReport 无可选字段时的往返
    func testBattleReport_minimalFields_roundTrip() throws {
        let report = BattleReport(
            timestamp: 1702900000,
            eventId: "fortune_blessing",
            eventName: "福缘降临",
            contentVersion: "1.0.0",
            originalSeverity: .s0,
            finalSeverity: .s0,
            triggerReason: TriggerReason(
                candidates: [
                    CandidateEvent(
                        eventId: "fortune_blessing",
                        baseWeight: 300,
                        fLuck: 1500,
                        fThreat: 1000,
                        fBacklash: 1000,
                        fConcealment: 1000,
                        finalWeight: 450
                    )
                ],
                totalWeight: 450,
                selectedEventId: "fortune_blessing",
                luckScore: 50000,
                threatLevel: 0,
                backlashPoints: 0,
                concealmentActive: false,
                isInDebt: false
            ),
            rollResult: RollResult(roll: 200, rngState: 12345),
            deltas: Deltas(g: 50)
        )
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let data = try encoder.encode(report)
        let decoded = try decoder.decode(BattleReport.self, from: data)
        
        XCTAssertEqual(decoded, report)
        XCTAssertNil(decoded.downgradeReason)
        XCTAssertNil(decoded.protection)
        XCTAssertNil(decoded.branchChoices)
        XCTAssertNil(decoded.selectedBranch)
        XCTAssertFalse(decoded.isNearDeath)
    }
    
    /// 测试多个随机 BattleReport 往返一致性
    func testBattleReport_multipleRoundTrips_consistent() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        for i in 0..<20 {
            let report = generateRandomBattleReport(seed: i)
            
            let data = try encoder.encode(report)
            let decoded = try decoder.decode(BattleReport.self, from: data)
            
            XCTAssertEqual(decoded, report, "Round-trip failed for seed \(i)")
        }
    }
    
    /// 测试 Deltas 从 EventEffects 创建
    func testDeltas_fromEventEffects() {
        let effects = EventEffects(
            deltaG: -100,
            deltaT: 10,
            deltaHP: -200,
            deltaReserve: -50,
            deltaY: 20
        )
        
        let deltas = Deltas(from: effects)
        
        XCTAssertEqual(deltas.g, -100)
        XCTAssertEqual(deltas.t, 10)
        XCTAssertEqual(deltas.hp, -200)
        XCTAssertEqual(deltas.reserve, -50)
        XCTAssertEqual(deltas.y, 20)
    }
    
    /// 测试 DowngradeReason 编解码
    func testDowngradeReason_roundTrip() throws {
        let reasons: [DowngradeReason] = [.s3_24h_limit, .no_protection]
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        for reason in reasons {
            let data = try encoder.encode(reason)
            let decoded = try decoder.decode(DowngradeReason.self, from: data)
            XCTAssertEqual(decoded, reason)
        }
    }
    
    /// 测试 ProtectionMode 编解码
    func testProtectionMode_roundTrip() throws {
        let modes: [ProtectionMode] = [.auto, .manual]
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        for mode in modes {
            let data = try encoder.encode(mode)
            let decoded = try decoder.decode(ProtectionMode.self, from: data)
            XCTAssertEqual(decoded, mode)
        }
    }
    
    // MARK: - Property 5: Battle Report Completeness
    
    /// **Feature: vertical-slice-v01, Property 5: Battle Report Completeness**
    /// **Validates: Requirements 2.2, 4.1**
    /// 测试 BattleReportGenerator 生成的战报包含所有必需字段
    func testBattleReportGenerator_completeness_allRequiredFields() {
        let generator = BattleReportGenerator(contentVersion: "1.0.0")
        
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let event = EventConfig(
                id: "test_event_\(seed)",
                name: "测试事件\(seed)",
                severity: [.s0, .s1, .s2, .s3][Int(rng.nextUInt64(upperBound: 4))],
                baseWeight: rng.nextInt64(in: 100...500),
                effects: EventEffects(deltaG: rng.nextInt64(in: -100...100))
            )
            
            let candidates = [
                CandidateEvent(
                    eventId: event.id,
                    baseWeight: event.baseWeight,
                    fLuck: rng.nextInt64(in: 500...2000),
                    fThreat: rng.nextInt64(in: 1000...1500),
                    fBacklash: rng.nextInt64(in: 1000...1200),
                    fConcealment: rng.nextUInt64(upperBound: 2) == 1 ? 500 : 1000,
                    finalWeight: rng.nextInt64(in: 50...500)
                )
            ]
            
            let totalWeight = candidates.reduce(0) { $0 + $1.finalWeight }
            let roll = rng.nextInt64(in: 0...max(0, totalWeight - 1))
            let rngState = rng.state
            
            let report = generator.generate(
                event: event,
                candidates: candidates,
                totalWeight: totalWeight,
                roll: roll,
                rngState: rngState,
                luckScore: rng.nextInt64(in: -100000...100000),
                threatLevel: rng.nextInt64(in: 0...1000),
                backlashPoints: Int(rng.nextUInt64(upperBound: 20)),
                concealmentActive: rng.nextUInt64(upperBound: 2) == 1,
                isInDebt: rng.nextUInt64(upperBound: 2) == 1,
                originalSeverity: event.severity,
                finalSeverity: event.severity,
                deltas: Deltas(from: event.effects),
                timestamp: rng.nextInt64(in: 1700000000...1800000000)
            )
            
            // 验证所有必需字段
            XCTAssertFalse(report.eventId.isEmpty, "eventId must not be empty (seed: \(seed))")
            XCTAssertFalse(report.eventName.isEmpty, "eventName must not be empty (seed: \(seed))")
            XCTAssertGreaterThan(report.timestamp, 0, "timestamp must be > 0 (seed: \(seed))")
            XCTAssertFalse(report.contentVersion.isEmpty, "contentVersion must not be empty (seed: \(seed))")
            
            // 验证 TriggerReason
            XCTAssertFalse(report.triggerReason.candidates.isEmpty, "candidates must not be empty (seed: \(seed))")
            XCTAssertGreaterThanOrEqual(report.triggerReason.totalWeight, 0, "totalWeight must be >= 0 (seed: \(seed))")
            XCTAssertFalse(report.triggerReason.selectedEventId.isEmpty, "selectedEventId must not be empty (seed: \(seed))")
            
            // 验证 RollResult
            XCTAssertGreaterThanOrEqual(report.rollResult.roll, 0, "roll must be >= 0 (seed: \(seed))")
            XCTAssertGreaterThan(report.rollResult.rngState, 0, "rngState must be > 0 (seed: \(seed))")
        }
    }
    
    /// 测试 BattleReportGenerator 生成的战报 eventId 与 selectedEventId 一致
    func testBattleReportGenerator_eventIdConsistency() {
        let generator = BattleReportGenerator(contentVersion: "1.0.0")
        
        for seed in 0..<50 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let event = EventConfig(
                id: "event_\(seed)",
                name: "事件\(seed)",
                severity: .s1
            )
            
            let candidates = [
                CandidateEvent(
                    eventId: event.id,
                    baseWeight: 100,
                    fLuck: 1000,
                    fThreat: 1000,
                    fBacklash: 1000,
                    fConcealment: 1000,
                    finalWeight: 100
                )
            ]
            
            let report = generator.generate(
                event: event,
                candidates: candidates,
                totalWeight: 100,
                roll: rng.nextInt64(in: 0...99),
                rngState: rng.state,
                luckScore: 0,
                threatLevel: 0,
                backlashPoints: 0,
                concealmentActive: false,
                isInDebt: false,
                originalSeverity: event.severity,
                finalSeverity: event.severity,
                deltas: Deltas()
            )
            
            XCTAssertEqual(report.eventId, report.triggerReason.selectedEventId,
                          "eventId must match selectedEventId (seed: \(seed))")
        }
    }
    
    // MARK: - Property 12: Battle Report Chronological Ordering
    
    /// **Feature: vertical-slice-v01, Property 12: Battle Report Chronological Ordering**
    /// **Validates: Requirements 4.4**
    /// 测试 BattleReportList 保持按时间戳升序排列
    func testBattleReportList_chronologicalOrdering() async {
        let list = BattleReportList(capacity: 100)
        
        for seed in 0..<50 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            // 生成随机顺序的战报
            var reports: [BattleReport] = []
            for i in 0..<20 {
                let timestamp = rng.nextInt64(in: 1700000000...1800000000)
                reports.append(BattleReport(
                    timestamp: timestamp,
                    eventId: "event_\(i)",
                    eventName: "事件\(i)",
                    contentVersion: "1.0.0",
                    originalSeverity: .s1,
                    finalSeverity: .s1,
                    triggerReason: TriggerReason(
                        candidates: [],
                        totalWeight: 0,
                        selectedEventId: "event_\(i)",
                        luckScore: 0,
                        threatLevel: 0,
                        backlashPoints: 0,
                        concealmentActive: false,
                        isInDebt: false
                    ),
                    rollResult: RollResult(roll: 0, rngState: 1),
                    deltas: Deltas()
                ))
            }
            
            // 打乱顺序添加
            for report in reports.shuffled() {
                await list.append(report)
            }
            
            // 验证排序
            let snapshot = await list.snapshot()
            for i in 1..<snapshot.count {
                XCTAssertLessThanOrEqual(snapshot[i-1].timestamp, snapshot[i].timestamp,
                    "Reports must be sorted by timestamp (seed: \(seed), index: \(i))")
            }
            
            let isSorted = await list.isSortedByTimestamp
            XCTAssertTrue(isSorted, "isSortedByTimestamp must be true (seed: \(seed))")
            
            await list.clear()
        }
    }
    
    /// 测试 BattleReportList 批量添加保持排序
    func testBattleReportList_batchAppend_maintainsOrder() async {
        let list = BattleReportList(capacity: 100)
        
        var rng = SeededRNG(seed: 42)
        
        // 生成两批战报
        var batch1: [BattleReport] = []
        var batch2: [BattleReport] = []
        
        for i in 0..<10 {
            batch1.append(BattleReport(
                timestamp: rng.nextInt64(in: 1700000000...1750000000),
                eventId: "batch1_\(i)",
                eventName: "批次1事件\(i)",
                contentVersion: "1.0.0",
                originalSeverity: .s1,
                finalSeverity: .s1,
                triggerReason: TriggerReason(
                    candidates: [],
                    totalWeight: 0,
                    selectedEventId: "batch1_\(i)",
                    luckScore: 0,
                    threatLevel: 0,
                    backlashPoints: 0,
                    concealmentActive: false,
                    isInDebt: false
                ),
                rollResult: RollResult(roll: 0, rngState: 1),
                deltas: Deltas()
            ))
        }
        
        for i in 0..<10 {
            batch2.append(BattleReport(
                timestamp: rng.nextInt64(in: 1750000000...1800000000),
                eventId: "batch2_\(i)",
                eventName: "批次2事件\(i)",
                contentVersion: "1.0.0",
                originalSeverity: .s1,
                finalSeverity: .s1,
                triggerReason: TriggerReason(
                    candidates: [],
                    totalWeight: 0,
                    selectedEventId: "batch2_\(i)",
                    luckScore: 0,
                    threatLevel: 0,
                    backlashPoints: 0,
                    concealmentActive: false,
                    isInDebt: false
                ),
                rollResult: RollResult(roll: 0, rngState: 1),
                deltas: Deltas()
            ))
        }
        
        // 先添加 batch2，再添加 batch1
        await list.append(contentsOf: batch2)
        await list.append(contentsOf: batch1)
        
        let snapshot = await list.snapshot()
        XCTAssertEqual(snapshot.count, 20)
        
        for i in 1..<snapshot.count {
            XCTAssertLessThanOrEqual(snapshot[i-1].timestamp, snapshot[i].timestamp,
                "Reports must be sorted by timestamp after batch append")
        }
    }
    
    /// 测试 BattleReportList 容量限制
    func testBattleReportList_capacityLimit() async {
        let capacity = 10
        let list = BattleReportList(capacity: capacity)
        
        // 添加超过容量的战报
        for i in 0..<20 {
            await list.append(BattleReport(
                timestamp: Int64(1700000000 + i * 1000),
                eventId: "event_\(i)",
                eventName: "事件\(i)",
                contentVersion: "1.0.0",
                originalSeverity: .s1,
                finalSeverity: .s1,
                triggerReason: TriggerReason(
                    candidates: [],
                    totalWeight: 0,
                    selectedEventId: "event_\(i)",
                    luckScore: 0,
                    threatLevel: 0,
                    backlashPoints: 0,
                    concealmentActive: false,
                    isInDebt: false
                ),
                rollResult: RollResult(roll: 0, rngState: 1),
                deltas: Deltas()
            ))
        }
        
        let snapshot = await list.snapshot()
        XCTAssertEqual(snapshot.count, capacity, "List should be capped at capacity")
        
        // 验证保留的是最新的战报
        XCTAssertEqual(snapshot.first?.eventId, "event_10", "Oldest reports should be removed")
        XCTAssertEqual(snapshot.last?.eventId, "event_19", "Newest reports should be kept")
    }
    
    // MARK: - Helper
    
    private func generateRandomBattleReport(seed: Int) -> BattleReport {
        var rng = SeededRNG(seed: UInt64(seed))
        
        let severities: [EventSeverity] = [.s0, .s1, .s2, .s3]
        let originalIndex = Int(rng.nextUInt64(upperBound: 4))
        let finalIndex = Int(rng.nextUInt64(upperBound: UInt64(originalIndex + 1)))
        
        let hasDowngrade = originalIndex != finalIndex
        let downgradeReason: DowngradeReason? = hasDowngrade 
            ? (rng.nextUInt64(upperBound: 2) == 0 ? .s3_24h_limit : .no_protection)
            : nil
        
        return BattleReport(
            id: UUID(),
            timestamp: rng.nextInt64(in: 1700000000...1800000000),
            eventId: "event_\(seed)",
            eventName: "测试事件\(seed)",
            contentVersion: "1.0.\(seed % 10)",
            originalSeverity: severities[originalIndex],
            finalSeverity: severities[finalIndex],
            downgradeReason: downgradeReason,
            isNearDeath: rng.nextUInt64(upperBound: 2) == 1,
            triggerReason: TriggerReason(
                candidates: [
                    CandidateEvent(
                        eventId: "event_\(seed)",
                        baseWeight: rng.nextInt64(in: 0...1000),
                        fLuck: rng.nextInt64(in: 500...2000),
                        fThreat: rng.nextInt64(in: 1000...1500),
                        fBacklash: rng.nextInt64(in: 1000...1200),
                        fConcealment: rng.nextUInt64(upperBound: 2) == 1 ? 500 : 1000,
                        finalWeight: rng.nextInt64(in: 0...500)
                    )
                ],
                totalWeight: rng.nextInt64(in: 100...1000),
                selectedEventId: "event_\(seed)",
                luckScore: rng.nextInt64(in: -100000...100000),
                threatLevel: rng.nextInt64(in: 0...1000),
                backlashPoints: Int(rng.nextUInt64(upperBound: 20)),
                concealmentActive: rng.nextUInt64(upperBound: 2) == 1,
                isInDebt: rng.nextUInt64(upperBound: 2) == 1
            ),
            rollResult: RollResult(
                roll: rng.nextInt64(in: 0...500),
                rngState: rng.next()
            ),
            deltas: Deltas(
                g: rng.nextInt64(in: -500...500),
                t: rng.nextInt64(in: -100...100),
                hp: rng.nextInt64(in: -500...0),
                reserve: rng.nextInt64(in: -200...0),
                y: rng.nextInt64(in: -100...100)
            ),
            protection: rng.nextUInt64(upperBound: 2) == 1 ? ProtectionInfo(
                mode: rng.nextUInt64(upperBound: 2) == 0 ? .auto : .manual,
                consumedReserve: rng.nextInt64(in: 0...100),
                consumedY: rng.nextInt64(in: 0...100),
                protected: rng.nextUInt64(upperBound: 2) == 1
            ) : nil
        )
    }
}
