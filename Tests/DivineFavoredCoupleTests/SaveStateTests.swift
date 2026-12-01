import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property 3: Save State Round-Trip**
/// **Validates: Requirements 1.6**
final class SaveStateTests: XCTestCase {
    
    // MARK: - Property 3: SaveState Round-Trip
    
    /// 测试 SaveState JSON 编解码往返一致性
    func testSaveState_roundTrip_preservesAllFields() throws {
        let now = Int64(Date().timeIntervalSince1970)
        let original = SaveState(
            schemaVersion: SaveState.currentVersion,
            luckModelVersion: 1,
            contentVersion: "1.0.0",
            saveId: "test-save-id-12345",
            lastSaveTimestamp: now,
            rngState: 0xDEADBEEF12345678,
            player: PlayerState(
                merit: MeritState(gongde: 500, cap: 1000, daily: 120),
                luck: LuckScore(milli: 45000),
                backlash: BacklashState(points: 3),
                backlashMilli: 3500,
                reserve: 100,
                yBuffer: 50,
                hpPermille: 850,
                gachaPity: 5,
                legendaryPity: 30,
                character: CharacterState(name: "测试角色", mood: 900, hp: 850, equipmentSlots: 6),
                dailyAuguryUses: 2,
                lastDailyClaimDate: now - 86400,
                concealmentUntilUtc: now + 3600,
                defenseValue: 500,
                equippedSkills: [
                    .swordControl,
                    nil,
                    .teleport,
                    nil
                ],
                learnedSkillIds: ["sword_control", "teleport"],
                skillCooldowns: ["sword_control": now + 12]
            ),
            world: WorldState(
                lastS3Date: now - 7200,
                rescueDeadline: now + 43200,
                isFrozen: false,
                eventCooldowns: ["beast_raid": 3, "treasure_hunt": 1],
                reports: [],
                threatLevel: 600
            ),
            shop: ShopState(coupons: 200, vipRate: 750)
        )
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let data = try encoder.encode(original)
        let decoded = try decoder.decode(SaveState.self, from: data)
        
        // Verify all top-level fields
        XCTAssertEqual(decoded.schemaVersion, original.schemaVersion)
        XCTAssertEqual(decoded.luckModelVersion, original.luckModelVersion)
        XCTAssertEqual(decoded.contentVersion, original.contentVersion)
        XCTAssertEqual(decoded.saveId, original.saveId)
        XCTAssertEqual(decoded.lastSaveTimestamp, original.lastSaveTimestamp)
        XCTAssertEqual(decoded.rngState, original.rngState)
        
        // Verify PlayerState
        XCTAssertEqual(decoded.player.merit.gongde, original.player.merit.gongde)
        XCTAssertEqual(decoded.player.merit.cap, original.player.merit.cap)
        XCTAssertEqual(decoded.player.merit.daily, original.player.merit.daily)
        XCTAssertEqual(decoded.player.luck.value, original.player.luck.value)
        XCTAssertEqual(decoded.player.backlash.points, original.player.backlash.points)
        XCTAssertEqual(decoded.player.backlashMilli, original.player.backlashMilli)
        XCTAssertEqual(decoded.player.reserve, original.player.reserve)
        XCTAssertEqual(decoded.player.yBuffer, original.player.yBuffer)
        XCTAssertEqual(decoded.player.hpPermille, original.player.hpPermille)
        XCTAssertEqual(decoded.player.gachaPity, original.player.gachaPity)
        XCTAssertEqual(decoded.player.legendaryPity, original.player.legendaryPity)
        XCTAssertEqual(decoded.player.dailyAuguryUses, original.player.dailyAuguryUses)
        XCTAssertEqual(decoded.player.lastDailyClaimDate, original.player.lastDailyClaimDate)
        XCTAssertEqual(decoded.player.concealmentUntilUtc, original.player.concealmentUntilUtc)
        XCTAssertEqual(decoded.player.defenseValue, original.player.defenseValue)
        XCTAssertEqual(decoded.player.equippedSkills.count, original.player.equippedSkills.count)
        XCTAssertEqual(decoded.player.equippedSkills[0]?.id, original.player.equippedSkills[0]?.id)
        XCTAssertEqual(decoded.player.equippedSkills[2]?.id, original.player.equippedSkills[2]?.id)
        XCTAssertEqual(decoded.player.learnedSkillIds, original.player.learnedSkillIds)
        XCTAssertEqual(decoded.player.skillCooldowns, original.player.skillCooldowns)
        
        // Verify CharacterState
        XCTAssertEqual(decoded.player.character.name, original.player.character.name)
        XCTAssertEqual(decoded.player.character.mood, original.player.character.mood)
        XCTAssertEqual(decoded.player.character.hp, original.player.character.hp)
        XCTAssertEqual(decoded.player.character.equipmentSlots, original.player.character.equipmentSlots)
        
        // Verify WorldState
        XCTAssertEqual(decoded.world.lastS3Date, original.world.lastS3Date)
        XCTAssertEqual(decoded.world.rescueDeadline, original.world.rescueDeadline)
        XCTAssertEqual(decoded.world.isFrozen, original.world.isFrozen)
        XCTAssertEqual(decoded.world.eventCooldowns, original.world.eventCooldowns)
        XCTAssertEqual(decoded.world.threatLevel, original.world.threatLevel)
        
        // Verify ShopState
        XCTAssertEqual(decoded.shop.coupons, original.shop.coupons)
        XCTAssertEqual(decoded.shop.vipRate, original.shop.vipRate)
        
        // Verify full equality
        XCTAssertEqual(decoded, original)
    }

    /// 旧存档（v1/v2）缺少技能字段时，应能解码并使用默认值（避免读档失败→新开档）
    func testSaveState_backwardCompatible_decodeMissingSkillFields_usesDefaults() throws {
        let state = SaveState(
            schemaVersion: 2,
            player: PlayerState(defenseValue: 0)
        )

        // 先用当前模型编码，再删除 v3 新字段来模拟旧存档
        let data = try JSONEncoder().encode(state)
        let jsonAny = try JSONSerialization.jsonObject(with: data, options: [])
        var dict = try XCTUnwrap(jsonAny as? [String: Any])

        dict["schemaVersion"] = 2
        if var player = dict["player"] as? [String: Any] {
            player.removeValue(forKey: "equippedSkills")
            player.removeValue(forKey: "learnedSkillIds")
            player.removeValue(forKey: "skillCooldowns")
            player.removeValue(forKey: "sect")
            dict["player"] = player
        } else {
            XCTFail("Missing player object")
        }

        let patched = try JSONSerialization.data(withJSONObject: dict, options: [])
        let decoded = try JSONDecoder().decode(SaveState.self, from: patched)

        XCTAssertEqual(decoded.schemaVersion, 2)
        XCTAssertEqual(decoded.player.equippedSkills.count, SkillSlot.allCases.count)
        XCTAssertFalse(decoded.player.learnedSkillIds.isEmpty)
        XCTAssertTrue(decoded.player.skillCooldowns.isEmpty)
        XCTAssertEqual(decoded.player.sect.sectId, SectProgress().sectId)
    }

    /// 装配槽位长度必须稳定为 4（过短补齐，过长截断）
    func testPlayerState_equippedSkills_normalizedToFourSlots() throws {
        let tooShort = PlayerState(equippedSkills: [.swordControl])
        let tooLong = PlayerState(equippedSkills: [.swordControl, .goldenBell, .spiritBurst, .teleport, .teleport])

        let d1 = try JSONEncoder().encode(tooShort)
        let decoded1 = try JSONDecoder().decode(PlayerState.self, from: d1)
        XCTAssertEqual(decoded1.equippedSkills.count, SkillSlot.allCases.count)
        XCTAssertEqual(decoded1.equippedSkills[0]?.id, EquippedSkill.swordControl.id)

        let d2 = try JSONEncoder().encode(tooLong)
        let decoded2 = try JSONDecoder().decode(PlayerState.self, from: d2)
        XCTAssertEqual(decoded2.equippedSkills.count, SkillSlot.allCases.count)
        XCTAssertEqual(decoded2.equippedSkills[0]?.id, EquippedSkill.swordControl.id)
        XCTAssertEqual(decoded2.equippedSkills[3]?.id, EquippedSkill.teleport.id)
    }
    
    /// 测试 SaveState 默认值初始化
    func testSaveState_defaultInit_hasValidDefaults() {
        let state = SaveState()
        
        XCTAssertEqual(state.schemaVersion, SaveState.currentVersion)
        XCTAssertEqual(state.luckModelVersion, 1)
        XCTAssertEqual(state.contentVersion, "1.0.0")
        XCTAssertFalse(state.saveId.isEmpty)
        XCTAssertGreaterThan(state.lastSaveTimestamp, 0)
        XCTAssertEqual(state.rngState, 1)
        
        // PlayerState defaults
        XCTAssertEqual(state.player.hpPermille, 1000)
        XCTAssertEqual(state.player.backlashMilli, 0)
        XCTAssertNil(state.player.concealmentUntilUtc)
        XCTAssertEqual(state.player.defenseValue, 0)
        
        // WorldState defaults
        XCTAssertNil(state.world.lastS3Date)
        XCTAssertNil(state.world.rescueDeadline)
        XCTAssertFalse(state.world.isFrozen)
        XCTAssertEqual(state.world.threatLevel, 0)
    }
    
    /// 测试 SaveState 边界值
    func testSaveState_boundaryValues_roundTrip() throws {
        let state = SaveState(
            rngState: UInt64.max,
            player: PlayerState(
                merit: MeritState(gongde: Int64.min / 2, cap: Int64.max / 2, daily: Int64.max / 2),
                luck: LuckScore(milli: -100000),
                backlashMilli: Int64.max / 2,
                reserve: Int64.max / 2,
                yBuffer: Int64.max / 2,
                hpPermille: 0
            ),
            world: WorldState(
                lastS3Date: Int64.max / 2,
                rescueDeadline: Int64.max / 2,
                isFrozen: true,
                threatLevel: 1000
            ),
            shop: ShopState(coupons: Int64.max / 2, vipRate: 1000)
        )
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let data = try encoder.encode(state)
        let decoded = try decoder.decode(SaveState.self, from: data)
        
        XCTAssertEqual(decoded.rngState, state.rngState)
        XCTAssertEqual(decoded.player.merit.gongde, state.player.merit.gongde)
        XCTAssertEqual(decoded.player.luck.value, state.player.luck.value)
        XCTAssertEqual(decoded.world.isFrozen, state.world.isFrozen)
        XCTAssertEqual(decoded, state)
    }
    
    /// 测试 SaveState 可选字段为 nil 时的往返
    func testSaveState_nilOptionals_roundTrip() throws {
        let state = SaveState(
            player: PlayerState(
                lastDailyClaimDate: nil,
                concealmentUntilUtc: nil
            ),
            world: WorldState(
                lastS3Date: nil,
                rescueDeadline: nil
            )
        )
        
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        let data = try encoder.encode(state)
        let decoded = try decoder.decode(SaveState.self, from: data)
        
        XCTAssertNil(decoded.player.lastDailyClaimDate)
        XCTAssertNil(decoded.player.concealmentUntilUtc)
        XCTAssertNil(decoded.world.lastS3Date)
        XCTAssertNil(decoded.world.rescueDeadline)
        XCTAssertEqual(decoded, state)
    }
    
    /// 测试多次编解码一致性（Property-based 风格）
    func testSaveState_multipleRoundTrips_consistent() throws {
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        
        // 生成多个随机状态进行测试
        for i in 0..<20 {
            let state = generateRandomSaveState(seed: i)
            
            let data = try encoder.encode(state)
            let decoded = try decoder.decode(SaveState.self, from: data)
            
            XCTAssertEqual(decoded, state, "Round-trip failed for seed \(i)")
            
            // 二次编解码
            let data2 = try encoder.encode(decoded)
            let decoded2 = try decoder.decode(SaveState.self, from: data2)
            
            XCTAssertEqual(decoded2, state, "Double round-trip failed for seed \(i)")
        }
    }
    
    /// 测试 rngState 保存和恢复
    func testSaveState_rngState_preservedForDeterminism() throws {
        var rng = SeededRNG(seed: 12345)
        
        // 生成一些随机数
        _ = rng.next()
        _ = rng.next()
        _ = rng.next()
        
        let capturedState = rng.state
        
        // 保存到 SaveState
        let saveState = SaveState(rngState: capturedState)
        
        // 编解码
        let encoder = JSONEncoder()
        let decoder = JSONDecoder()
        let data = try encoder.encode(saveState)
        let loaded = try decoder.decode(SaveState.self, from: data)
        
        // 从加载的状态恢复 RNG
        var restoredRng = SeededRNG(state: loaded.rngState)
        
        // 继续生成随机数，应该与原 RNG 一致
        var originalRng = SeededRNG(state: capturedState)
        
        for _ in 0..<10 {
            XCTAssertEqual(restoredRng.next(), originalRng.next())
        }
    }
    
    // MARK: - Helper
    
    private func generateRandomSaveState(seed: Int) -> SaveState {
        var rng = SeededRNG(seed: UInt64(seed))
        
        return SaveState(
            schemaVersion: SaveState.currentVersion,
            luckModelVersion: 1,
            contentVersion: "1.0.\(seed)",
            saveId: "test-\(seed)",
            lastSaveTimestamp: Int64(rng.nextUInt64(upperBound: 2000000000)),
            rngState: rng.next(),
            player: PlayerState(
                merit: MeritState(
                    gongde: rng.nextInt64(in: -1000...10000),
                    cap: rng.nextInt64(in: 100...10000),
                    daily: rng.nextInt64(in: 10...500)
                ),
                luck: LuckScore(milli: rng.nextInt64(in: -100000...100000)),
                backlash: BacklashState(points: Int(rng.nextUInt64(upperBound: 20))),
                backlashMilli: rng.nextInt64(in: 0...20000),
                reserve: rng.nextInt64(in: 0...1000),
                yBuffer: rng.nextInt64(in: 0...1000),
                hpPermille: rng.nextInt64(in: 0...1000),
                gachaPity: Int(rng.nextUInt64(upperBound: 100)),
                legendaryPity: Int(rng.nextUInt64(upperBound: 200)),
                dailyAuguryUses: Int(rng.nextUInt64(upperBound: 10)),
                defenseValue: rng.nextInt64(in: 0...1000)
            ),
            world: WorldState(
                isFrozen: rng.nextUInt64(upperBound: 2) == 1,
                threatLevel: rng.nextInt64(in: 0...1000)
            ),
            shop: ShopState(
                coupons: rng.nextInt64(in: 0...10000),
                vipRate: rng.nextInt64(in: 500...1000)
            )
        )
    }
}
