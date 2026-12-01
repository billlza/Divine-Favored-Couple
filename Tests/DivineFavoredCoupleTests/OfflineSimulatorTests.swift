import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property 17: Offline Tick Count**
/// **Feature: vertical-slice-v01, Property 18: Freeze State on Rescue Expiry**
/// **Feature: vertical-slice-v01, Property 19: Offline Simulation Determinism**
/// **Validates: Requirements 6.1, 6.5, 6.6**
final class OfflineSimulatorTests: XCTestCase {
    
    // MARK: - Property 17: Offline Tick Count
    
    /// 测试离线 tick 数量正确
    func testOfflineTickCount_matchesHours() {
        let events = [
            EventConfig(id: "test_event", name: "测试事件", severity: .s1, baseWeight: 100)
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        for seed in 0..<50 {
            var rng = SeededRNG(seed: UInt64(seed))
            let hours = Int(rng.nextUInt64(upperBound: 100)) + 1
            
            var state = SaveState()
            state.rngState = rng.state
            
            let result = simulator.simulate(hours: hours, startState: state)
            
            XCTAssertEqual(result.ticksProcessed, hours, "Ticks should match hours (seed: \(seed))")
            XCTAssertLessThanOrEqual(result.reports.count, hours * 2, 
                "Reports should be <= 2 * hours (seed: \(seed))")
        }
    }
    
    /// 测试离线上限 168 小时
    func testOfflineTickCount_cappedAt168Hours() {
        let events = [
            EventConfig(id: "test_event", name: "测试事件", severity: .s1, baseWeight: 100)
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        var state = SaveState()
        state.rngState = 12345
        
        let result = simulator.simulate(hours: 500, startState: state)
        
        XCTAssertEqual(result.ticksProcessed, 168, "Ticks should be capped at 168")
    }
    
    // MARK: - Property 18: Freeze State on Rescue Expiry
    
    /// 测试救援窗口过期时冻结状态
    func testFreezeState_onRescueExpiry() {
        let events = [
            EventConfig(id: "test_event", name: "测试事件", severity: .s1, baseWeight: 100)
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        for seed in 0..<50 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            let baseTimestamp = rng.nextInt64(in: 1700000000...1800000000)
            // 救援窗口在 6 小时后过期
            let rescueDeadline = baseTimestamp + 6 * 3600
            
            var state = SaveState()
            state.lastSaveTimestamp = baseTimestamp
            state.world.rescueDeadline = rescueDeadline
            state.rngState = rng.state
            
            // 模拟 24 小时
            let result = simulator.simulate(hours: 24, startState: state)
            
            // 应该在第 7 个 tick 时冻结（因为第 7 小时 > rescueDeadline）
            XCTAssertTrue(result.finalState.world.isFrozen, "Should be frozen (seed: \(seed))")
            XCTAssertLessThanOrEqual(result.ticksProcessed, 6, 
                "Should stop at or before tick 6 (seed: \(seed))")
        }
    }
    
    /// 测试已冻结状态不处理 tick
    func testFreezeState_noTicksProcessed() {
        let events = [
            EventConfig(id: "test_event", name: "测试事件", severity: .s1, baseWeight: 100)
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        var state = SaveState()
        state.world.isFrozen = true
        state.rngState = 12345
        
        let result = simulator.simulate(hours: 24, startState: state)
        
        XCTAssertEqual(result.ticksProcessed, 0, "No ticks should be processed when frozen")
        XCTAssertTrue(result.reports.isEmpty, "No reports should be generated when frozen")
    }
    
    // MARK: - Property 19: Offline Simulation Determinism
    
    /// 测试相同 rngState 和 contentVersion 产生相同结果
    func testDeterminism_sameInputsSameOutput() {
        let events = [
            EventConfig(id: "event_a", name: "事件A", severity: .s1, baseWeight: 100),
            EventConfig(id: "event_b", name: "事件B", severity: .s2, baseWeight: 50),
            EventConfig(id: "event_c", name: "事件C", severity: .s0, baseWeight: 200),
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        for seed in 0..<50 {
            var rng = SeededRNG(seed: UInt64(seed))
            
            var state1 = SaveState()
            state1.rngState = rng.next()
            state1.lastSaveTimestamp = rng.nextInt64(in: 1700000000...1800000000)
            state1.player.merit = MeritState(gongde: rng.nextInt64(in: 0...1000))
            state1.player.reserve = rng.nextInt64(in: 0...200)
            state1.player.yBuffer = rng.nextInt64(in: 0...100)
            
            // 创建完全相同的第二个状态
            let state2 = state1
            
            let hours = Int(rng.nextUInt64(upperBound: 48)) + 1
            
            let result1 = simulator.simulate(hours: hours, startState: state1)
            let result2 = simulator.simulate(hours: hours, startState: state2)
            
            // 验证结果完全相同
            XCTAssertEqual(result1.finalRngState, result2.finalRngState, 
                "RNG state should be identical (seed: \(seed))")
            XCTAssertEqual(result1.ticksProcessed, result2.ticksProcessed, 
                "Ticks processed should be identical (seed: \(seed))")
            XCTAssertEqual(result1.reports.count, result2.reports.count, 
                "Report count should be identical (seed: \(seed))")
            
            // 验证每个战报相同
            for (r1, r2) in zip(result1.reports, result2.reports) {
                XCTAssertEqual(r1.eventId, r2.eventId, "Event ID should match (seed: \(seed))")
                XCTAssertEqual(r1.timestamp, r2.timestamp, "Timestamp should match (seed: \(seed))")
                XCTAssertEqual(r1.rollResult.roll, r2.rollResult.roll, "Roll should match (seed: \(seed))")
            }
            
            // 验证最终状态相同
            XCTAssertEqual(result1.finalState.player.merit.gongde, result2.finalState.player.merit.gongde,
                "Final gongde should match (seed: \(seed))")
            XCTAssertEqual(result1.finalState.player.reserve, result2.finalState.player.reserve,
                "Final reserve should match (seed: \(seed))")
        }
    }
    
    /// 测试不同 rngState 产生不同结果
    func testDeterminism_differentRngStatesDifferentOutput() {
        let events = [
            EventConfig(id: "event_a", name: "事件A", severity: .s1, baseWeight: 100),
            EventConfig(id: "event_b", name: "事件B", severity: .s2, baseWeight: 100),
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        var state1 = SaveState()
        state1.rngState = 12345
        
        var state2 = SaveState()
        state2.rngState = 67890
        
        let result1 = simulator.simulate(hours: 24, startState: state1)
        let result2 = simulator.simulate(hours: 24, startState: state2)
        
        // 不同的 rngState 应该产生不同的结果
        XCTAssertNotEqual(result1.finalRngState, result2.finalRngState, 
            "Different RNG states should produce different final states")
    }
    
    // MARK: - Chain Event Tests
    
    /// 测试链式事件每 tick 最多 2 个
    func testChainEvent_maxTwoPerTick() {
        let events = [
            EventConfig(id: "chain_start", name: "链式开始", severity: .s2, baseWeight: 1000, chainNext: "chain_middle"),
            EventConfig(id: "chain_middle", name: "链式中间", severity: .s2, baseWeight: 0, chainNext: "chain_end"),
            EventConfig(id: "chain_end", name: "链式结束", severity: .s1, baseWeight: 0),
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        var state = SaveState()
        state.rngState = 12345
        
        let result = simulator.simulate(hours: 1, startState: state)
        
        // 每 tick 最多 2 个事件
        XCTAssertLessThanOrEqual(result.reports.count, 2, "Max 2 events per tick")
    }
    
    // MARK: - Cooldown Tests
    
    /// 测试冷却递减
    func testCooldown_decrementsPerTick() {
        // 使用两个事件，一个有冷却一个没有，这样可以测试冷却递减
        let events = [
            EventConfig(id: "no_cooldown_event", name: "无冷却事件", severity: .s1, baseWeight: 1000),
            EventConfig(id: "cooldown_event", name: "冷却事件", severity: .s1, baseWeight: 0, cooldown: 6),
        ]
        let simulator = OfflineSimulator(events: events, contentVersion: "1.0.0")
        
        var state = SaveState()
        state.rngState = 12345
        state.world.eventCooldowns = ["cooldown_event": 3]
        
        let result = simulator.simulate(hours: 5, startState: state)
        
        // 冷却应该已经清除（3 - 5 = 负数，所以移除）
        // 因为 cooldown_event 的 baseWeight 是 0，不会被触发，所以冷却只会递减
        XCTAssertNil(result.finalState.world.eventCooldowns["cooldown_event"], 
            "Cooldown should be cleared after enough ticks")
    }
}
