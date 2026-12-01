import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property 6: S3 Cooldown Enforcement**
/// **Feature: vertical-slice-v01, Property 7: Protection Resource Consumption Order (Auto Mode)**
/// **Feature: vertical-slice-v01, Property 8: Protection Resource Consumption Order (Manual Mode)**
/// **Feature: vertical-slice-v01, Property 9: Rescue Window Creation**
/// **Feature: vertical-slice-v01, Property 10: Chain Event Limiting**
/// **Validates: Requirements 2.3, 2.4, 2.5, 2.6, 5.4, 6.2, 6.3, 6.4**
final class EventProcessorTests: XCTestCase {
    
    let processor = EventProcessor()
    
    // MARK: - Property 6: S3 Cooldown Enforcement
    
    /// 测试 S3 在 24h 内降级为 S2
    func testS3Cooldown_withinWindow_downgradesTo_S2() {
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let lastS3 = rng.nextInt64(in: 1700000000...1800000000)
            // 在 24h 内的随机时间
            let elapsed = rng.nextInt64(in: 1...86399)
            let current = lastS3 + elapsed
            
            let result = processor.checkS3Downgrade(
                severity: .s3,
                lastS3Timestamp: lastS3,
                currentTimestamp: current,
                hasProtection: true
            )
            
            XCTAssertEqual(result.originalSeverity, .s3, "Original should be S3 (seed: \(seed))")
            XCTAssertEqual(result.finalSeverity, .s2, "Final should be S2 (seed: \(seed))")
            XCTAssertEqual(result.downgradeReason, .s3_24h_limit, "Reason should be s3_24h_limit (seed: \(seed))")
            XCTAssertFalse(result.isNearDeath, "Should not be near death (seed: \(seed))")
        }
    }
    
    /// 测试 S3 超过 24h 后正常触发
    func testS3Cooldown_afterWindow_triggersNormally() {
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let lastS3 = rng.nextInt64(in: 1700000000...1800000000)
            // 超过 24h 的随机时间
            let elapsed = rng.nextInt64(in: 86400...172800)
            let current = lastS3 + elapsed
            
            let result = processor.checkS3Downgrade(
                severity: .s3,
                lastS3Timestamp: lastS3,
                currentTimestamp: current,
                hasProtection: true
            )
            
            XCTAssertEqual(result.originalSeverity, .s3, "Original should be S3 (seed: \(seed))")
            XCTAssertEqual(result.finalSeverity, .s3, "Final should be S3 (seed: \(seed))")
            XCTAssertNil(result.downgradeReason, "Reason should be nil (seed: \(seed))")
        }
    }
    
    /// 测试首次 S3（无上次记录）正常触发
    func testS3Cooldown_firstTime_triggersNormally() {
        let result = processor.checkS3Downgrade(
            severity: .s3,
            lastS3Timestamp: nil,
            currentTimestamp: 1700000000,
            hasProtection: true
        )
        
        XCTAssertEqual(result.finalSeverity, .s3)
        XCTAssertNil(result.downgradeReason)
    }
    
    // MARK: - Property 9: Rescue Window Creation
    
    /// 测试 S3 无保护时创建救援窗口
    func testS3NoProtection_createsRescueWindow() {
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let current = rng.nextInt64(in: 1700000000...1800000000)
            
            let result = processor.checkS3Downgrade(
                severity: .s3,
                lastS3Timestamp: nil,
                currentTimestamp: current,
                hasProtection: false
            )
            
            XCTAssertEqual(result.originalSeverity, .s3, "Original should be S3 (seed: \(seed))")
            XCTAssertEqual(result.finalSeverity, .s2, "Final should be S2 (seed: \(seed))")
            XCTAssertEqual(result.downgradeReason, .no_protection, "Reason should be no_protection (seed: \(seed))")
            XCTAssertTrue(result.isNearDeath, "Should be near death (seed: \(seed))")
            XCTAssertEqual(result.rescueDeadline, current + 43200, "Rescue deadline should be +12h (seed: \(seed))")
        }
    }
    
    // MARK: - Property 7: Protection Resource Consumption Order (Auto Mode)
    
    /// 测试 Auto 模式：Reserve → Y 可组合消耗
    func testAutoProtection_reserveFirst_thenY() {
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let cost = rng.nextInt64(in: 30...100)
            let reserve = rng.nextInt64(in: 0...80)
            let yBuffer = rng.nextInt64(in: 0...80)
            
            let result = processor.consumeProtectionAuto(
                cost: cost,
                reserve: reserve,
                yBuffer: yBuffer
            )
            
            XCTAssertEqual(result.mode, .auto, "Mode should be auto (seed: \(seed))")
            
            // 验证消耗顺序：先 Reserve
            let expectedReserveConsumed = min(reserve, cost)
            XCTAssertEqual(result.consumedReserve, expectedReserveConsumed, "Reserve consumed mismatch (seed: \(seed))")
            
            // 剩余部分从 Y 消耗
            let remaining = cost - expectedReserveConsumed
            let expectedYConsumed = min(yBuffer, remaining)
            XCTAssertEqual(result.consumedY, expectedYConsumed, "Y consumed mismatch (seed: \(seed))")
            
            // 验证保护成功条件
            let totalConsumed = result.consumedReserve + result.consumedY
            XCTAssertEqual(result.protected, totalConsumed >= cost, "Protection status mismatch (seed: \(seed))")
            
            // 验证剩余资源
            XCTAssertEqual(result.remainingReserve, reserve - result.consumedReserve, "Remaining reserve mismatch (seed: \(seed))")
            XCTAssertEqual(result.remainingY, yBuffer - result.consumedY, "Remaining Y mismatch (seed: \(seed))")
        }
    }
    
    /// 测试 Auto 模式示例：cost=60, Reserve=30, Y=40
    func testAutoProtection_example() {
        let result = processor.consumeProtectionAuto(cost: 60, reserve: 30, yBuffer: 40)
        
        XCTAssertEqual(result.consumedReserve, 30)
        XCTAssertEqual(result.consumedY, 30)
        XCTAssertTrue(result.protected)
        XCTAssertEqual(result.remainingReserve, 0)
        XCTAssertEqual(result.remainingY, 10)
    }
    
    // MARK: - Property 8: Protection Resource Consumption Order (Manual Mode)
    
    /// 测试 Manual 模式：Y → Reserve 可组合消耗
    func testManualProtection_yFirst_thenReserve() {
        for seed in 0..<100 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let cost = rng.nextInt64(in: 30...100)
            let reserve = rng.nextInt64(in: 0...80)
            let yBuffer = rng.nextInt64(in: 0...80)
            
            let result = processor.consumeProtectionManual(
                cost: cost,
                reserve: reserve,
                yBuffer: yBuffer
            )
            
            XCTAssertEqual(result.mode, .manual, "Mode should be manual (seed: \(seed))")
            
            // 验证消耗顺序：先 Y
            let expectedYConsumed = min(yBuffer, cost)
            XCTAssertEqual(result.consumedY, expectedYConsumed, "Y consumed mismatch (seed: \(seed))")
            
            // 剩余部分从 Reserve 消耗
            let remaining = cost - expectedYConsumed
            let expectedReserveConsumed = min(reserve, remaining)
            XCTAssertEqual(result.consumedReserve, expectedReserveConsumed, "Reserve consumed mismatch (seed: \(seed))")
            
            // 验证保护成功条件
            let totalConsumed = result.consumedReserve + result.consumedY
            XCTAssertEqual(result.protected, totalConsumed >= cost, "Protection status mismatch (seed: \(seed))")
        }
    }
    
    /// 测试 Manual 模式示例：cost=60, Reserve=30, Y=40
    func testManualProtection_example() {
        let result = processor.consumeProtectionManual(cost: 60, reserve: 30, yBuffer: 40)
        
        XCTAssertEqual(result.consumedY, 40)
        XCTAssertEqual(result.consumedReserve, 20)
        XCTAssertTrue(result.protected)
        XCTAssertEqual(result.remainingY, 0)
        XCTAssertEqual(result.remainingReserve, 10)
    }
    
    // MARK: - Property 10: Chain Event Limiting
    
    /// 测试链式事件最多 2 个（1 base + 1 chain）
    func testChainEvent_maxTwoEvents() {
        let events: [String: EventConfig] = [
            "event_a": EventConfig(id: "event_a", name: "事件A", severity: .s2, chainNext: "event_b"),
            "event_b": EventConfig(id: "event_b", name: "事件B", severity: .s3, chainNext: "event_c"),
            "event_c": EventConfig(id: "event_c", name: "事件C", severity: .s1),
        ]
        
        let result = processor.processChainEvent(
            baseEvent: events["event_a"]!,
            allEvents: events
        )
        
        XCTAssertEqual(result.events.count, 2, "Should have exactly 2 events")
        XCTAssertEqual(result.events[0].id, "event_a")
        XCTAssertEqual(result.events[1].id, "event_b")
        XCTAssertTrue(result.limitReached, "Should indicate limit reached")
    }
    
    /// 测试无链式事件
    func testChainEvent_noChain() {
        let events: [String: EventConfig] = [
            "event_a": EventConfig(id: "event_a", name: "事件A", severity: .s1),
        ]
        
        let result = processor.processChainEvent(
            baseEvent: events["event_a"]!,
            allEvents: events
        )
        
        XCTAssertEqual(result.events.count, 1)
        XCTAssertFalse(result.limitReached)
    }
    
    /// 测试链式事件目标不存在
    func testChainEvent_targetNotFound() {
        let events: [String: EventConfig] = [
            "event_a": EventConfig(id: "event_a", name: "事件A", severity: .s2, chainNext: "nonexistent"),
        ]
        
        let result = processor.processChainEvent(
            baseEvent: events["event_a"]!,
            allEvents: events
        )
        
        XCTAssertEqual(result.events.count, 1)
        XCTAssertFalse(result.limitReached)
    }
    
    // MARK: - hasEnoughProtection
    
    func testHasEnoughProtection() {
        XCTAssertTrue(processor.hasEnoughProtection(cost: 60, reserve: 60, yBuffer: 0))
        XCTAssertTrue(processor.hasEnoughProtection(cost: 60, reserve: 30, yBuffer: 30))
        XCTAssertTrue(processor.hasEnoughProtection(cost: 60, reserve: 0, yBuffer: 60))
        XCTAssertFalse(processor.hasEnoughProtection(cost: 60, reserve: 30, yBuffer: 20))
    }
}
