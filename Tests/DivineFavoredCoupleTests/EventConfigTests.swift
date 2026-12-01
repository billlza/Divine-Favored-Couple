import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property 20: Event Config Round-Trip**
/// **Validates: Requirements 7.5**
final class EventConfigTests: XCTestCase {
    
    // MARK: - Property 20: EventConfig Round-Trip
    
    /// 测试 EventConfig JSON 编解码往返一致性
    func testEventConfig_roundTrip_preservesAllFields() throws {
        let config = EventConfig(
            id: "beast_raid_trigger",
            name: "狂兽引偷家",
            severity: .s2,
            realmMin: 1,
            realmMax: 50,
            threatLevel: 600,
            baseWeight: 150,
            conditions: EventConditions(
                timeRange: HourRange(start: 18, end: 6),
                requiresDebt: false,
                requiresBacklash: true,
                requiresDefense: nil
            ),
            luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1200),
            cooldown: 6,
            chainNext: "beast_swarm",
            effects: EventEffects(
                deltaG: -30,
                deltaT: 0,
                deltaHP: -100,
                deltaReserve: 0,
                deltaY: 0,
                statusChanges: ["threat": "increased"],
                reportText: "山中狂兽嗅到了你的气息..."
            ),
            branches: [
                EventBranch(
                    id: "defend",
                    name: "护道抵御",
                    description: "消耗护道资源抵御",
                    cost: BranchCost(reserve: 60),
                    outcome: EventEffects(deltaHP: 150, reportText: "结界挡住了攻击")
                ),
                EventBranch(
                    id: "rescue",
                    name: "求援",
                    description: "消耗功德请求援助",
                    cost: BranchCost(g: 100),
                    outcome: EventEffects(deltaHP: 200, reportText: "道友及时赶到")
                )
            ]
        )
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let data = try encoder.encode(config)
        let decoded = try decoder.decode(EventConfig.self, from: data)
        
        XCTAssertEqual(decoded, config)
    }
    
    /// 测试 EventEffects 缺字段默认值
    func testEventEffects_missingFields_defaultToZero() throws {
        let json = """
        {
            "deltaG": -50,
            "reportText": "测试文本"
        }
        """.data(using: .utf8)!
        
        let decoder = JSONDecoder()
        let effects = try decoder.decode(EventEffects.self, from: json)
        
        XCTAssertEqual(effects.deltaG, -50)
        XCTAssertEqual(effects.deltaT, 0)
        XCTAssertEqual(effects.deltaHP, 0)
        XCTAssertEqual(effects.deltaReserve, 0)
        XCTAssertEqual(effects.deltaY, 0)
        XCTAssertEqual(effects.statusChanges, [:])
        XCTAssertEqual(effects.reportText, "测试文本")
    }
    
    /// 测试 EventEffects 空 JSON 对象
    func testEventEffects_emptyJson_allDefaults() throws {
        let json = "{}".data(using: .utf8)!
        
        let decoder = JSONDecoder()
        let effects = try decoder.decode(EventEffects.self, from: json)
        
        XCTAssertEqual(effects.deltaG, 0)
        XCTAssertEqual(effects.deltaT, 0)
        XCTAssertEqual(effects.deltaHP, 0)
        XCTAssertEqual(effects.deltaReserve, 0)
        XCTAssertEqual(effects.deltaY, 0)
        XCTAssertEqual(effects.statusChanges, [:])
        XCTAssertEqual(effects.reportText, "")
    }
    
    /// 测试 HourRange 包含检查
    func testHourRange_contains_normalRange() {
        let range = HourRange(start: 9, end: 17)
        
        XCTAssertFalse(range.contains(hour: 8))
        XCTAssertTrue(range.contains(hour: 9))
        XCTAssertTrue(range.contains(hour: 12))
        XCTAssertTrue(range.contains(hour: 17))
        XCTAssertFalse(range.contains(hour: 18))
    }
    
    /// 测试 HourRange 跨午夜范围
    func testHourRange_contains_midnightCrossing() {
        let range = HourRange(start: 22, end: 6)
        
        XCTAssertFalse(range.contains(hour: 21))
        XCTAssertTrue(range.contains(hour: 22))
        XCTAssertTrue(range.contains(hour: 23))
        XCTAssertTrue(range.contains(hour: 0))
        XCTAssertTrue(range.contains(hour: 3))
        XCTAssertTrue(range.contains(hour: 6))
        XCTAssertFalse(range.contains(hour: 7))
    }
    
    /// 测试 BranchCost 辅助方法
    func testBranchCost_helpers() {
        let emptyCost = BranchCost()
        XCTAssertFalse(emptyCost.hasAnyCost)
        XCTAssertEqual(emptyCost.totalCost, 0)
        
        let gCost = BranchCost(g: 100)
        XCTAssertTrue(gCost.hasAnyCost)
        XCTAssertEqual(gCost.totalCost, 100)
        
        let mixedCost = BranchCost(g: 50, reserve: 30, y: 20)
        XCTAssertTrue(mixedCost.hasAnyCost)
        XCTAssertEqual(mixedCost.totalCost, 100)
    }
    
    /// 测试 EventConfigFile 往返
    func testEventConfigFile_roundTrip() throws {
        let file = EventConfigFile(
            contentVersion: "1.0.0",
            events: [
                EventConfig(id: "event1", name: "事件1", severity: .s0),
                EventConfig(id: "event2", name: "事件2", severity: .s1, chainNext: "event1")
            ]
        )
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let data = try encoder.encode(file)
        let decoded = try decoder.decode(EventConfigFile.self, from: data)
        
        XCTAssertEqual(decoded, file)
        XCTAssertEqual(decoded.contentVersion, "1.0.0")
        XCTAssertEqual(decoded.events.count, 2)
    }
    
    /// 测试多个随机 EventConfig 往返一致性
    func testEventConfig_multipleRoundTrips_consistent() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        for i in 0..<20 {
            let config = generateRandomEventConfig(seed: i)
            
            let data = try encoder.encode(config)
            let decoded = try decoder.decode(EventConfig.self, from: data)
            
            XCTAssertEqual(decoded, config, "Round-trip failed for seed \(i)")
        }
    }
    
    // MARK: - Helper
    
    private func generateRandomEventConfig(seed: Int) -> EventConfig {
        var rng = SeededRNG(seed: UInt64(seed))
        
        let severities: [EventSeverity] = [.s0, .s1, .s2, .s3]
        let severityIndex = Int(rng.nextUInt64(upperBound: 4))
        
        return EventConfig(
            id: "event_\(seed)",
            name: "测试事件\(seed)",
            severity: severities[severityIndex],
            realmMin: Int(rng.nextUInt64(upperBound: 50)),
            realmMax: Int(rng.nextUInt64(upperBound: 50)) + 50,
            threatLevel: rng.nextInt64(in: 0...1000),
            baseWeight: rng.nextInt64(in: 0...1000),
            conditions: EventConditions(
                timeRange: rng.nextUInt64(upperBound: 2) == 1 
                    ? HourRange(start: Int(rng.nextUInt64(upperBound: 24)), end: Int(rng.nextUInt64(upperBound: 24)))
                    : nil,
                requiresDebt: rng.nextUInt64(upperBound: 3) == 0 ? true : (rng.nextUInt64(upperBound: 3) == 1 ? false : nil)
            ),
            luckModifiers: LuckModifiers(
                useBadMult: rng.nextUInt64(upperBound: 2) == 1,
                multiplierScale: rng.nextInt64(in: 500...2000)
            ),
            cooldown: Int(rng.nextUInt64(upperBound: 24)),
            chainNext: rng.nextUInt64(upperBound: 2) == 1 ? "chain_\(seed)" : nil,
            effects: EventEffects(
                deltaG: rng.nextInt64(in: -500...500),
                deltaHP: rng.nextInt64(in: -500...0),
                reportText: "随机事件文本\(seed)"
            ),
            branches: rng.nextUInt64(upperBound: 2) == 1 ? [
                EventBranch(
                    id: "branch_\(seed)",
                    name: "分支\(seed)",
                    description: "描述\(seed)",
                    cost: BranchCost(g: rng.nextInt64(in: 0...100)),
                    outcome: EventEffects(deltaHP: rng.nextInt64(in: 0...200))
                )
            ] : nil
        )
    }
}


// MARK: - Property 21: Config Validation by Mode

extension EventConfigTests {
    
    /// **Feature: vertical-slice-v01, Property 21: Config Validation by Mode**
    /// **Validates: Requirements 7.3, 7.4**
    
    /// 测试 Debug 模式下无效配置抛出错误
    func testConfigLoader_debugMode_throwsOnInvalidConfig() async throws {
        let loader = EventConfigLoader(mode: .debug)
        
        // Invalid: empty ID
        let invalidIdConfig = EventConfig(
            id: "",
            name: "Invalid",
            severity: .s0
        )
        
        do {
            try await loader.validate(invalidIdConfig)
            XCTFail("Should throw for empty ID in debug mode")
        } catch {
            // Expected
        }
        
        // Invalid: baseWeight out of range
        let invalidWeightConfig = EventConfig(
            id: "test",
            name: "Invalid",
            severity: .s0,
            baseWeight: 1500
        )
        
        do {
            try await loader.validate(invalidWeightConfig)
            XCTFail("Should throw for invalid baseWeight in debug mode")
        } catch {
            // Expected
        }
        
        // Invalid: threatLevel out of range
        let invalidThreatConfig = EventConfig(
            id: "test",
            name: "Invalid",
            severity: .s0,
            threatLevel: -100
        )
        
        do {
            try await loader.validate(invalidThreatConfig)
            XCTFail("Should throw for invalid threatLevel in debug mode")
        } catch {
            // Expected
        }
    }
    
    /// 测试 Release 模式下无效配置不抛出错误
    func testConfigLoader_releaseMode_doesNotThrowOnInvalidConfig() async throws {
        let loader = EventConfigLoader(mode: .release)
        
        // Invalid: baseWeight out of range - should not throw in release mode
        let invalidConfig = EventConfig(
            id: "test",
            name: "Invalid",
            severity: .s0,
            baseWeight: 1500
        )
        
        // Should not throw
        try await loader.validate(invalidConfig)
    }
    
    /// 测试 Debug 模式下未知 chainNext 抛出错误
    func testConfigLoader_debugMode_throwsOnUnknownChainNext() async throws {
        let loader = EventConfigLoader(mode: .debug)
        
        let config = EventConfig(
            id: "test",
            name: "Test",
            severity: .s0,
            chainNext: "unknown_event"
        )
        
        let knownIds: Set<String> = ["test", "other_event"]
        
        do {
            try await loader.validate(config, knownEventIds: knownIds)
            XCTFail("Should throw for unknown chainNext in debug mode")
        } catch {
            // Expected
        }
    }
    
    /// 测试有效配置在两种模式下都通过
    func testConfigLoader_validConfig_passesInBothModes() async throws {
        let validConfig = EventConfig(
            id: "valid_event",
            name: "Valid Event",
            severity: .s1,
            realmMin: 0,
            realmMax: 50,
            threatLevel: 500,
            baseWeight: 200,
            cooldown: 6,
            chainNext: "chain_event"
        )
        
        let knownIds: Set<String> = ["valid_event", "chain_event"]
        
        // Debug mode
        let debugLoader = EventConfigLoader(mode: .debug)
        try await debugLoader.validate(validConfig, knownEventIds: knownIds)
        
        // Release mode
        let releaseLoader = EventConfigLoader(mode: .release)
        try await releaseLoader.validate(validConfig, knownEventIds: knownIds)
    }
    
    /// 测试加载配置文件并获取版本号
    func testConfigLoader_loadAndGetVersion() async throws {
        // Create a temporary config file
        let tempDir = FileManager.default.temporaryDirectory
        let configURL = tempDir.appendingPathComponent("test_events_\(UUID()).json")
        
        let configFile = EventConfigFile(
            contentVersion: "1.2.3",
            events: [
                EventConfig(id: "event1", name: "Event 1", severity: .s0, baseWeight: 100),
                EventConfig(id: "event2", name: "Event 2", severity: .s1, baseWeight: 200)
            ]
        )
        
        let data = try JSONEncoder().encode(configFile)
        try data.write(to: configURL)
        
        defer {
            try? FileManager.default.removeItem(at: configURL)
        }
        
        let loader = EventConfigLoader(mode: .release)
        let configs = try await loader.loadEventConfigs(from: configURL)
        
        XCTAssertEqual(configs.count, 2)
        
        let version = await loader.getContentVersion()
        XCTAssertEqual(version, "1.2.3")
        
        let config1 = await loader.getConfig(id: "event1")
        XCTAssertNotNil(config1)
        
        let config2 = await loader.getConfig(id: "event2")
        XCTAssertNotNil(config2)
        
        let nonexistent = await loader.getConfig(id: "nonexistent")
        XCTAssertNil(nonexistent)
    }
}
