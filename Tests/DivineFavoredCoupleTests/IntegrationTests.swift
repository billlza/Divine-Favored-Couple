import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Task 21: 集成测试**
/// 集成测试：验证完整游戏循环、离线模拟和确定性
final class IntegrationTests: XCTestCase {
    
    // MARK: - Test Fixtures
    
    /// 创建测试用事件配置
    private func createTestEventConfigs() -> [EventConfig] {
        [
            EventConfig(
                id: "daily_blessing",
                name: "每日祝福",
                severity: .s0,
                realmMin: 0,
                realmMax: 99,
                threatLevel: 0,
                baseWeight: 300,
                conditions: EventConditions(),
                luckModifiers: LuckModifiers(useBadMult: false, multiplierScale: 1000),
                cooldown: 0,
                chainNext: nil,
                effects: EventEffects(deltaG: 10, deltaT: 0, deltaHP: 0, deltaReserve: 0, deltaY: 0, statusChanges: [:], reportText: "获得祝福"),
                branches: nil
            ),
            EventConfig(
                id: "minor_mishap",
                name: "小意外",
                severity: .s1,
                realmMin: 0,
                realmMax: 99,
                threatLevel: 100,
                baseWeight: 200,
                conditions: EventConditions(),
                luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1000),
                cooldown: 0,
                chainNext: nil,
                effects: EventEffects(deltaG: -20, deltaT: 0, deltaHP: -50, deltaReserve: 0, deltaY: 0, statusChanges: [:], reportText: "遭遇小意外"),
                branches: nil
            ),
            EventConfig(
                id: "beast_raid_trigger",
                name: "狂兽引偷家",
                severity: .s2,
                realmMin: 0,
                realmMax: 99,
                threatLevel: 600,
                baseWeight: 150,
                conditions: EventConditions(),
                luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1200),
                cooldown: 6,
                chainNext: "beast_swarm",
                effects: EventEffects(deltaG: -30, deltaT: 0, deltaHP: -100, deltaReserve: 0, deltaY: 0, statusChanges: [:], reportText: "狂兽来袭"),
                branches: nil
            ),
            EventConfig(
                id: "beast_swarm",
                name: "小型兽潮",
                severity: .s3,
                realmMin: 0,
                realmMax: 99,
                threatLevel: 800,
                baseWeight: 0,  // 只通过 chain 触发
                conditions: EventConditions(),
                luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1500),
                cooldown: 12,
                effects: EventEffects(deltaG: -80, deltaT: 0, deltaHP: -300, deltaReserve: -50, deltaY: 0, statusChanges: [:], reportText: "兽潮来袭"),
                branches: [
                    EventBranch(
                        id: "defend",
                        name: "护道抵御",
                        description: "消耗护道资源抵御兽潮",
                        cost: BranchCost(g: nil, t: nil, reserve: 60, y: nil),
                        outcome: EventEffects(deltaG: 0, deltaT: 0, deltaHP: 150, deltaReserve: 0, deltaY: 0, statusChanges: [:], reportText: "成功抵御")
                    )
                ]
            )
        ]
    }
    
    // MARK: - 21.1 3 分钟闭环集成测试
    
    /// **Feature: vertical-slice-v01, Task 21.1: 3 分钟闭环集成测试**
    /// **Validates: Requirements 1.1-1.6**
    /// 模拟完整游戏循环：新档 → 领取 → 事件 → 决策 → 存档
    func testThreeMinuteGameLoop() async throws {
        // 1. 创建新存档
        var state = SaveState(
            schemaVersion: SaveState.currentVersion,
            luckModelVersion: 1,
            contentVersion: "1.0.0",
            saveId: "test-\(UUID().uuidString)",
            lastSaveTimestamp: Int64(Date().timeIntervalSince1970),
            rngState: 12345,
            player: PlayerState(
                merit: MeritState(gongde: 500, cap: 1000, daily: 120),
                luck: LuckScore(clamped: 0),
                reserve: 100,
                yBuffer: 50
            ),
            world: WorldState(threatLevel: 300),
            shop: ShopState(coupons: 100)
        )
        
        let actionHandler = ActionHandler()
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        
        // 2. 领取每日功德
        let claimResult = actionHandler.execute(.claimDaily, state: &state, currentTimestamp: currentTimestamp)
        XCTAssertTrue(claimResult.success, "领取每日功德应该成功")
        XCTAssertEqual(state.player.merit.gongde, 620, "功德应增加 120")
        
        // 3. 验证 LuckScore 更新
        XCTAssertGreaterThan(state.player.luck.value, 0, "功德增加后 LuckScore 应为正")
        
        // 4. 执行遮掩天机
        let concealResult = actionHandler.execute(
            .activateConcealment(duration: 3600, payWithT: false),
            state: &state,
            currentTimestamp: currentTimestamp
        )
        XCTAssertTrue(concealResult.success, "遮掩天机应该成功")
        XCTAssertNotNil(state.player.concealmentUntilUtc, "遮掩有效期应被设置")
        
        // 5. 执行天机推演（首次免费）
        let auguryResult = actionHandler.execute(
            .useAugury(payWithT: false),
            state: &state,
            currentTimestamp: currentTimestamp
        )
        XCTAssertTrue(auguryResult.success, "天机推演应该成功")
        XCTAssertEqual(state.player.dailyAuguryUses, 1, "推演次数应为 1")
        XCTAssertEqual(state.player.backlashMilli, 1000, "反噬应为 1.0R")
        
        // 6. 执行护道
        let defenseResult = actionHandler.execute(
            .activateDefense(cost: 30),
            state: &state,
            currentTimestamp: currentTimestamp
        )
        XCTAssertTrue(defenseResult.success, "护道应该成功")
        XCTAssertEqual(state.player.defenseValue, 30, "护道强度应为 30")
        
        // 7. 执行抽卡
        let gachaResult = actionHandler.execute(
            .pullGacha(count: 1),
            state: &state,
            currentTimestamp: currentTimestamp
        )
        XCTAssertTrue(gachaResult.success, "抽卡应该成功")
        XCTAssertEqual(state.player.gachaPity, 1, "pity 计数应为 1")
        
        // 8. 验证存档完整性
        let saveService = SaveService()
        let tempURL = URL(fileURLWithPath: NSTemporaryDirectory())
            .appendingPathComponent("test_loop_\(UUID()).json")
        
        try await saveService.save(state: state, to: tempURL)
        let loadedState = try await saveService.load(from: tempURL)
        
        XCTAssertEqual(loadedState.player.merit.gongde, state.player.merit.gongde)
        XCTAssertEqual(loadedState.player.luck.value, state.player.luck.value)
        XCTAssertEqual(loadedState.player.backlashMilli, state.player.backlashMilli)
        XCTAssertEqual(loadedState.contentVersion, state.contentVersion)
        XCTAssertEqual(loadedState.rngState, state.rngState)
        
        try? FileManager.default.removeItem(at: tempURL)
    }
    
    /// 测试完整游戏循环包含事件处理
    func testGameLoopWithEventProcessing() async throws {
        let events = createTestEventConfigs()
        var state = SaveState(
            contentVersion: "1.0.0",
            rngState: 54321,
            player: PlayerState(
                merit: MeritState(gongde: 500, cap: 1000, daily: 120),
                luck: LuckScore(clamped: 0),
                reserve: 200,
                yBuffer: 100
            ),
            world: WorldState(threatLevel: 300)
        )
        
        let weightCalculator = EventWeightCalculator()
        let eventProcessor = EventProcessor()
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        
        // 构建选择上下文
        let context = EventWeightCalculator.SelectionContext(
            luckScore: state.player.luck.value,
            threatLevel: state.world.threatLevel,
            backlashPoints: Int(state.player.backlashMilli / 1000),
            concealmentActive: false,
            isInDebt: state.player.merit.gongde < 0,
            currentHour: 12,
            playerRealm: 0
        )
        
        // 选择事件
        var rng = SeededRNG(state: state.rngState)
        let selectionResult = weightCalculator.selectEventFromPool(
            events: events,
            context: context,
            cooldowns: state.world.eventCooldowns,
            rng: &rng
        )
        
        XCTAssertNotNil(selectionResult, "应该选择到事件")
        
        if let (event, rouletteResult) = selectionResult {
            // 验证战报生成
            XCTAssertFalse(rouletteResult.candidates.isEmpty, "候选事件列表不应为空")
            XCTAssertGreaterThan(rouletteResult.totalWeight, 0, "总权重应大于 0")
            
            // 处理 S3 降级检查
            let hasProtection = eventProcessor.hasEnoughProtection(
                cost: 120,
                reserve: state.player.reserve,
                yBuffer: state.player.yBuffer
            )
            
            let downgradeResult = eventProcessor.checkS3Downgrade(
                severity: event.severity,
                lastS3Timestamp: state.world.lastS3Date,
                currentTimestamp: currentTimestamp,
                hasProtection: hasProtection
            )
            
            // 验证降级逻辑
            XCTAssertEqual(downgradeResult.originalSeverity, event.severity)
        }
        
        state.rngState = rng.state
    }
    
    // MARK: - 21.2 离线 48h 集成测试
    
    /// **Feature: vertical-slice-v01, Task 21.2: 离线 48h 集成测试**
    /// **Validates: Requirements 6.1-6.6, 9.3**
    /// 验证不死档，验证 <5s 完成
    func testOffline48HoursNoDeath() async throws {
        let events = createTestEventConfigs()
        
        // 创建有足够保护资源的存档
        let state = SaveState(
            contentVersion: "1.0.0",
            rngState: 98765,
            player: PlayerState(
                merit: MeritState(gongde: 500, cap: 1000, daily: 120),
                luck: LuckScore(clamped: 0),
                reserve: 500,  // 足够的保护资源
                yBuffer: 300,
                hpPermille: 1000
            ),
            world: WorldState(threatLevel: 300)
        )
        
        let simulator = OfflineSimulator(
            events: events,
            contentVersion: state.contentVersion
        )
        
        // 测量执行时间
        let startTime = Date()
        
        let result = simulator.simulate(
            hours: 48,
            startState: state
        )
        
        let elapsedTime = Date().timeIntervalSince(startTime)
        
        // 验证性能：<5s 完成
        XCTAssertLessThan(elapsedTime, 5.0, "48 小时离线模拟应在 5 秒内完成，实际耗时: \(elapsedTime)s")
        
        // 验证 tick 数量
        XCTAssertEqual(result.ticksProcessed, 48, "应处理 48 个 tick")
        
        // 验证不死档（isFrozen 为 false 或有救援窗口）
        if result.finalState.world.isFrozen {
            // 如果冻结，应该有救援窗口
            XCTAssertNotNil(result.finalState.world.rescueDeadline, "冻结状态应有救援窗口")
        }
        
        // 验证战报数量限制（每 tick 最多 2 个事件）
        XCTAssertLessThanOrEqual(result.reports.count, 48 * 2, "战报数量应 <= 96")
        
        // 验证 RNG 状态更新
        XCTAssertNotEqual(result.finalRngState, state.rngState, "RNG 状态应该更新")
    }
    
    /// 测试离线模拟的 S3 限制
    func testOfflineS3Limiting() async throws {
        let events = createTestEventConfigs()
        
        // 创建低运势状态，增加 S3 触发概率
        let state = SaveState(
            contentVersion: "1.0.0",
            rngState: 11111,
            player: PlayerState(
                merit: MeritState(gongde: -100, cap: 1000, daily: 120),  // 负债状态
                luck: LuckScore(clamped: -50),  // 低运势
                reserve: 1000,  // 大量保护资源
                yBuffer: 500,
                hpPermille: 1000
            ),
            world: WorldState(threatLevel: 800)  // 高威胁
        )
        
        let simulator = OfflineSimulator(
            events: events,
            contentVersion: state.contentVersion
        )
        
        let result = simulator.simulate(
            hours: 48,
            startState: state
        )
        
        // 统计 S3 事件
        let s3Reports = result.reports.filter { $0.originalSeverity == .s3 }
        let actualS3Reports = result.reports.filter { 
            $0.originalSeverity == .s3 && $0.finalSeverity == .s3 && $0.downgradeReason == nil
        }
        
        // 验证 24h 内最多 1 次 S3
        // 由于 48h 模拟，理论上最多 2 次 S3（每 24h 一次）
        XCTAssertLessThanOrEqual(actualS3Reports.count, 2, "48h 内最多 2 次未降级 S3")
        
        // 验证降级的 S3 事件
        let downgradedS3 = result.reports.filter {
            $0.originalSeverity == .s3 && $0.downgradeReason == .s3_24h_limit
        }
        
        // 如果有多个 S3 触发，应该有降级
        if s3Reports.count > 2 {
            XCTAssertGreaterThan(downgradedS3.count, 0, "超过限制的 S3 应被降级")
        }
    }
    
    /// 测试离线模拟的冻结状态
    func testOfflineFreezeState() async throws {
        let events = createTestEventConfigs()
        
        // 创建已有救援窗口即将过期的状态
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        let state = SaveState(
            contentVersion: "1.0.0",
            lastSaveTimestamp: currentTimestamp - 3600,  // 1 小时前
            rngState: 22222,
            player: PlayerState(
                merit: MeritState(gongde: 0, cap: 1000, daily: 120),
                luck: LuckScore(clamped: 0),
                reserve: 0,  // 无保护资源
                yBuffer: 0,
                hpPermille: 500
            ),
            world: WorldState(
                rescueDeadline: currentTimestamp - 1800,  // 救援窗口已过期
                threatLevel: 500
            )
        )
        
        let simulator = OfflineSimulator(
            events: events,
            contentVersion: state.contentVersion
        )
        
        let result = simulator.simulate(
            hours: 24,
            startState: state
        )
        
        // 验证冻结状态
        XCTAssertTrue(result.finalState.world.isFrozen, "救援窗口过期后应冻结")
        
        // 验证冻结后不再处理 tick
        XCTAssertLessThan(result.ticksProcessed, 24, "冻结后应停止处理 tick")
    }
    
    // MARK: - 21.3 确定性验证测试
    
    /// **Feature: vertical-slice-v01, Task 21.3: 确定性验证测试**
    /// **Validates: Requirements 6.6**
    /// 同 rngState + contentVersion 产生相同结果
    func testOfflineSimulationDeterminism() async throws {
        let events = createTestEventConfigs()
        
        let state = SaveState(
            contentVersion: "1.0.0",
            rngState: 33333,
            player: PlayerState(
                merit: MeritState(gongde: 500, cap: 1000, daily: 120),
                luck: LuckScore(clamped: 25),
                reserve: 200,
                yBuffer: 100,
                hpPermille: 1000
            ),
            world: WorldState(threatLevel: 400)
        )
        
        let simulator = OfflineSimulator(
            events: events,
            contentVersion: state.contentVersion
        )
        
        // 第一次模拟
        let result1 = simulator.simulate(
            hours: 24,
            startState: state
        )
        
        // 第二次模拟（相同输入）
        let result2 = simulator.simulate(
            hours: 24,
            startState: state
        )
        
        // 验证确定性
        XCTAssertEqual(result1.finalRngState, result2.finalRngState, "RNG 状态应相同")
        XCTAssertEqual(result1.ticksProcessed, result2.ticksProcessed, "处理的 tick 数应相同")
        XCTAssertEqual(result1.reports.count, result2.reports.count, "战报数量应相同")
        
        // 验证每个战报相同
        for (report1, report2) in zip(result1.reports, result2.reports) {
            XCTAssertEqual(report1.eventId, report2.eventId, "事件 ID 应相同")
            XCTAssertEqual(report1.timestamp, report2.timestamp, "时间戳应相同")
            XCTAssertEqual(report1.rollResult.roll, report2.rollResult.roll, "Roll 结果应相同")
            XCTAssertEqual(report1.rollResult.rngState, report2.rollResult.rngState, "RNG 状态快照应相同")
        }
        
        // 验证最终状态相同
        XCTAssertEqual(
            result1.finalState.player.merit.gongde,
            result2.finalState.player.merit.gongde,
            "最终功德应相同"
        )
        XCTAssertEqual(
            result1.finalState.player.hpPermille,
            result2.finalState.player.hpPermille,
            "最终 HP 应相同"
        )
        XCTAssertEqual(
            result1.finalState.player.reserve,
            result2.finalState.player.reserve,
            "最终 Reserve 应相同"
        )
    }
    
    /// 测试不同 rngState 产生不同结果
    func testDifferentRngStateProducesDifferentResults() async throws {
        let events = createTestEventConfigs()
        
        let state1 = SaveState(
            contentVersion: "1.0.0",
            rngState: 44444,
            player: PlayerState(
                merit: MeritState(gongde: 500, cap: 1000, daily: 120),
                luck: LuckScore(clamped: 0),
                reserve: 200,
                yBuffer: 100
            ),
            world: WorldState(threatLevel: 400)
        )
        
        var state2 = state1
        state2.rngState = 55555  // 不同的 RNG 状态
        
        let simulator = OfflineSimulator(
            events: events,
            contentVersion: state1.contentVersion
        )
        
        let result1 = simulator.simulate(hours: 24, startState: state1)
        let result2 = simulator.simulate(hours: 24, startState: state2)
        
        // 验证不同 rngState 产生不同结果
        XCTAssertNotEqual(result1.finalRngState, result2.finalRngState, "不同 rngState 应产生不同结果")
        
        // 至少有一些战报不同（除非极端巧合）
        if result1.reports.count > 0 && result2.reports.count > 0 {
            let differentReports = zip(result1.reports, result2.reports).filter { $0.eventId != $1.eventId }
            // 不强制要求不同，因为可能巧合相同
            print("不同事件数: \(differentReports.count) / \(min(result1.reports.count, result2.reports.count))")
        }
    }
    
    /// 测试 RNG 种子生成确定性
    func testRngSeedGeneration() {
        let saveId = "test-save-123"
        let timestamp: Int64 = 1700000000
        let contentVersion = "1.0.0"
        
        // 多次生成应该相同
        let seed1 = SeededRNG.seed(from: saveId, timestamp: timestamp, contentVersion: contentVersion)
        let seed2 = SeededRNG.seed(from: saveId, timestamp: timestamp, contentVersion: contentVersion)
        
        XCTAssertEqual(seed1, seed2, "相同输入应产生相同种子")
        
        // 不同输入应产生不同种子
        let seed3 = SeededRNG.seed(from: saveId, timestamp: timestamp + 1, contentVersion: contentVersion)
        XCTAssertNotEqual(seed1, seed3, "不同时间戳应产生不同种子")
        
        let seed4 = SeededRNG.seed(from: saveId, timestamp: timestamp, contentVersion: "1.0.1")
        XCTAssertNotEqual(seed1, seed4, "不同 contentVersion 应产生不同种子")
    }
    
    // MARK: - 性能测试
    
    /// 测试离线模拟性能（168 小时上限）
    func testOfflineSimulationPerformance() async throws {
        let events = createTestEventConfigs()
        
        let state = SaveState(
            contentVersion: "1.0.0",
            rngState: 66666,
            player: PlayerState(
                merit: MeritState(gongde: 500, cap: 1000, daily: 120),
                luck: LuckScore(clamped: 0),
                reserve: 1000,
                yBuffer: 500
            ),
            world: WorldState(threatLevel: 300)
        )
        
        let simulator = OfflineSimulator(
            events: events,
            contentVersion: state.contentVersion
        )
        
        // 测试最大离线时间（168 小时 = 1 周）
        let startTime = Date()
        
        let result = simulator.simulate(
            hours: 200,  // 超过上限，应被截断为 168
            startState: state
        )
        
        let elapsedTime = Date().timeIntervalSince(startTime)
        
        // 验证上限截断
        XCTAssertLessThanOrEqual(result.ticksProcessed, 168, "tick 数应 <= 168")
        
        // 验证性能
        XCTAssertLessThan(elapsedTime, 10.0, "168 小时模拟应在 10 秒内完成")
        
        print("168 小时模拟耗时: \(elapsedTime)s, 处理 \(result.ticksProcessed) ticks, 生成 \(result.reports.count) 战报")
    }
}


// MARK: - Content Presentation Integration Tests

extension IntegrationTests {
    
    /// **Feature: content-presentation-v01, Task 37.1: 场景加载集成测试**
    /// **Validates: Requirements 1.1, 1.3, 1.4**
    func testSceneLoadingIntegration() {
        // Create a valid scene asset pack with 6 layers
        var layers: [SceneLayer] = []
        for i in 0..<6 {
            let depthPermille = Int32(i * 200)
            let scrollSpeedPermille = Int32(100 + i * 150)
            layers.append(SceneLayer(
                layerId: "L\(i)",
                textureFile: "layer_\(i).ktx2",
                depthPermille: depthPermille,
                scrollSpeedPermille: scrollSpeedPermille,
                windFlags: WindFlags(affected: i > 2, amplitudePermille: Int32(i * 500)),
                blendMode: .normal
            ))
        }
        
        let pack = SceneAssetPack(
            version: "1.0.0",
            sceneId: "hub_cangyun",
            layers: layers,
            fogConfig: FogConfig(densityPermille: 1000, depthStartPermille: 0, depthEndPermille: 800),
            windConfig: WindConfig(strengthPermille: 500, directionPermille: 1571, phaseSpeedPermille: 1000),
            particleConfig: ParticleConfig(maxCount: 2000),
            godRayConfig: nil
        )
        
        // Verify 6 layers
        XCTAssertGreaterThanOrEqual(pack.layers.count, 6)
        
        // Verify fog config
        XCTAssertTrue(pack.fogConfig.validate().isEmpty)
        
        // Verify particle config
        XCTAssertLessThanOrEqual(pack.particleConfig.maxCount, QualityTier.settings(for: .mid).particleLimit)
    }
    
    /// **Feature: content-presentation-v01, Task 37.2: 角色动画集成测试**
    /// **Validates: Requirements 2.1-2.5**
    func testCharacterAnimationIntegration() {
        let rig = CharacterRig(
            blinkTiming: BlinkTiming(minIntervalMillis: 2500, maxIntervalMillis: 3500, blinkDurationMillis: 150),
            breathingCurve: BreathingCurve(cyclesPerMinutePermille: 13000, chestAmplitudePermille: 3000, shoulderAmplitudePermille: 1500),
            windResponse: WindResponse(hairAmplitudePermille: 5000, sleeveAmplitudePermille: 3000, freqMultPermille: 1000, phaseOffsetPermille: 0),
            gazeBehavior: GazeBehavior(idleShiftMinIntervalMillis: 5000, idleShiftMaxIntervalMillis: 15000, maxOffset: Vec2(x: 8000, y: 4000)),
            haloConfig: HaloConfig(baseIntensityPermille: 700, breathingSync: true, breathingAmplitudePermille: 200)
        )
        
        // Verify rig validation
        XCTAssertTrue(rig.validate().isEmpty)
        
        // Verify breathing rate in range (12-15 cpm)
        XCTAssertGreaterThanOrEqual(rig.breathingCurve.cyclesPerMinutePermille, 12000)
        XCTAssertLessThanOrEqual(rig.breathingCurve.cyclesPerMinutePermille, 15000)
        
        // Verify blink timing in range (2-4s)
        XCTAssertGreaterThanOrEqual(rig.blinkTiming.minIntervalMillis, 2000)
        XCTAssertLessThanOrEqual(rig.blinkTiming.maxIntervalMillis, 4000)
        
        // Verify halo breathing sync
        XCTAssertTrue(rig.haloConfig.breathingSync)
    }
    
    /// **Feature: content-presentation-v01, Task 37.3: 遮掩天机完整流程测试**
    /// **Validates: Requirements 3.1-3.5**
    func testConcealmentFullFlow() {
        let vfxController = SkillVFXController()
        let fogController = FogController()
        vfxController.setFogController(fogController)
        
        var elementStates: [VFXElementState] = []
        vfxController.onElementStateChanged = { state in
            elementStates.append(state)
        }
        
        var envEffects: [EnvironmentEffects?] = []
        vfxController.onEnvironmentEffectChanged = { effect in
            envEffects.append(effect)
        }
        
        // Play concealment VFX
        vfxController.play(.concealment)
        
        // Verify VFX is playing
        XCTAssertTrue(vfxController.playing)
        
        // Verify environment effects applied
        XCTAssertFalse(envEffects.isEmpty)
        if let effect = envEffects.first, let env = effect {
            XCTAssertEqual(env.fogDensityMultPermille, 1300)
            XCTAssertEqual(env.ambientLightMultPermille, 800)
        }
        
        // Update to progress through phases
        for _ in 0..<20 {
            vfxController.update(dt: 0.1)
        }
        
        // Stop and verify cleanup
        vfxController.stop()
        XCTAssertFalse(vfxController.playing)
    }
    
    /// **Feature: content-presentation-v01, Task 37.4: 性能测试**
    /// **Validates: Requirements 10.1, 10.2, 10.4, 10.5**
    func testPresentationPerformance() {
        // Test quality tier settings
        let lowSettings = QualityTier.settings(for: .low)
        let midSettings = QualityTier.settings(for: .mid)
        let highSettings = QualityTier.settings(for: .high)
        
        // Verify particle limits
        XCTAssertEqual(lowSettings.particleLimit, 800)
        XCTAssertEqual(midSettings.particleLimit, 2000)
        XCTAssertEqual(highSettings.particleLimit, 5000)
        
        // Verify memory budgets
        XCTAssertLessThanOrEqual(lowSettings.memoryBudget.hardCapMB, 384)
        XCTAssertLessThanOrEqual(midSettings.memoryBudget.hardCapMB, 384)
        XCTAssertLessThanOrEqual(highSettings.memoryBudget.hardCapMB, 384)
        
        // Verify texture limits
        XCTAssertEqual(lowSettings.textureMaxDimension.hubMaxDimension, 4096)
        XCTAssertEqual(lowSettings.textureMaxDimension.indoorMaxDimension, 2048)
    }
}
