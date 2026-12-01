import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

/// The arena's combat rules as they stand. They are about to move out of `RenderState`
/// unchanged, so every number here is the one the game ships with today.
final class LegacyArenaCombatTests: XCTestCase {
    private typealias Dummy = RenderState.CombatDummyState
    private typealias Beast = RenderState.CombatEnemyState

    private let dummyHome = SIMD3<Float>(-3.2, 0, 1.8)
    private let beastHome = SIMD3<Float>(2.2, 0, -4.2)
    private let never = Float.greatestFiniteMagnitude

    private var freshDummy: Dummy {
        Dummy(name: "木人桩", position: dummyHome, hp: 600, maxHP: 600, isAlive: true,
              lastMessage: "遭遇战待命：J 普攻 / Space 无双开战，R 重置")
    }
    private var freshBeast: Beast {
        Beast(name: "山中狂兽", position: beastHome, hp: 520, maxHP: 520, isAlive: true,
              aiState: .chase, lastAttackTime: -999)
    }

    @MainActor private func advance(_ state: RenderState, steps: Int, of step: Float = 0.01) {
        for _ in 0..<steps { state.update(dt: step) }
    }

    /// Stands the beast beside the traveller with the encounter running and its claws held back.
    @MainActor private func engagedState(beastAt position: SIMD3<Float> = SIMD3(0, 0, 0.6)) -> RenderState {
        let state = RenderState()
        state.combatEnemy.position = position
        state.combatEnemy.lastAttackTime = never
        state.update(dt: 0.01)
        return state
    }

    @MainActor private func skill(_ id: String, name: String = "试招", zoom: Int32 = 1000, shakeX: Int32 = 0,
                                  shakeY: Int32 = 0, vignette: Int32 = 0, glow: Int32 = 0,
                                  cameraEffect: Bool = false) -> EquippedSkill {
        EquippedSkill(id: id, name: name, icon: "sparkles", vfxId: "defense", cooldown: 1,
                      hasCameraEffect: cameraEffect, cameraZoom: zoom, cameraShakeX: shakeX, cameraShakeY: shakeY,
                      vignetteIntensity: vignette, glowIntensity: glow)
    }

    @MainActor
    func testArenaOpensWithAFullDummyAWaitingBeastAndAFullHealthBar() {
        let state = RenderState()
        XCTAssertEqual(state.combatDummy, freshDummy)
        XCTAssertEqual(state.combatEnemy, freshBeast)
        XCTAssertEqual(state.playerCombatHP, 1000)
        XCTAssertEqual(state.playerCombatShield, 0)
        XCTAssertFalse(state.isCombatEngaged)
        XCTAssertFalse(state.isPlayerDefeated)
        XCTAssertEqual(state.cameraState, .default)
        XCTAssertNil(state.skillCastHUD)
        XCTAssertEqual(state.character3DPosition, .zero)
        XCTAssertTrue(state.character3DIsGrounded)
        XCTAssertTrue(state.activeVFX.isEmpty)
    }

    @MainActor
    func testAttackStrikesTheNearestTargetInsideTwoMetresAndStartsTheEncounter() {
        let state = RenderState()
        state.character3DPosition = dummyHome + SIMD3(0, 0, 1.99)
        XCTAssertTrue(state.performAttack())
        let dealt = 600 - state.combatDummy.hp
        XCTAssertTrue((80...140).contains(dealt), "\(dealt)")
        XCTAssertEqual(state.combatDummy.lastMessage, "命中 木人桩：-\(dealt) HP")
        XCTAssertTrue(state.combatDummy.isAlive)
        XCTAssertEqual(state.combatEnemy.hp, 520)
        XCTAssertTrue(state.isCombatEngaged)
        // The beast is given 0.6 s before its first strike.
        XCTAssertEqual(state.combatEnemy.lastAttackTime, 0.6)
        XCTAssertEqual(state.combatEnemy.aiState, .chase)
        XCTAssertEqual(state.activeVFX.map(\.skillId), ["combat_attack"])

        let short = RenderState()
        short.character3DPosition = dummyHome + SIMD3(0, 0, 2.01)
        XCTAssertTrue(short.performAttack(), "a swing that misses still counts as an attack")
        XCTAssertEqual(short.combatDummy.hp, 600)
        XCTAssertEqual(short.combatDummy.lastMessage, "未命中（距离 2.0，需要 ≤ 2.0）")
        XCTAssertTrue(short.isCombatEngaged)

        let beside = RenderState()
        beside.character3DPosition = beastHome + SIMD3(0, 0, 1.2)
        XCTAssertTrue(beside.performAttack())
        let wound = 520 - beside.combatEnemy.hp
        XCTAssertTrue((90...150).contains(wound), "\(wound)")
        XCTAssertEqual(beside.combatDummy.lastMessage, "命中 山中狂兽：-\(wound) HP")
        XCTAssertEqual(beside.combatDummy.hp, 600)

        let far = RenderState()
        XCTAssertTrue(far.performAttack())
        XCTAssertEqual(far.combatDummy.lastMessage, "未命中（距离 3.7，需要 ≤ 2.0）", "the dummy is the nearer of the two")
        XCTAssertEqual(far.combatEnemy.hp, 520)
    }

    @MainActor
    func testAttackAndUltimateDamageCoverExactlyTheirAuthoredRanges() {
        func samples(_ count: Int, at position: SIMD3<Float>, ultimate: Bool, beast: Bool) -> Set<Int> {
            var seen = Set<Int>()
            for _ in 0..<count {
                let state = RenderState()
                state.character3DPosition = position
                XCTAssertTrue(ultimate ? state.performUltimate() : state.performAttack())
                seen.insert(beast ? 520 - state.combatEnemy.hp : 600 - state.combatDummy.hp)
            }
            return seen
        }
        // Each bound is missed with a probability below 1e-10 at these sample counts.
        let nearDummy = dummyHome + SIMD3(0, 0, 1), nearBeast = beastHome + SIMD3(0, 0, 1)
        let attackDummy = samples(1500, at: nearDummy, ultimate: false, beast: false)
        XCTAssertEqual(attackDummy.min(), 80)
        XCTAssertEqual(attackDummy.max(), 140)
        let attackBeast = samples(1500, at: nearBeast, ultimate: false, beast: true)
        XCTAssertEqual(attackBeast.min(), 90)
        XCTAssertEqual(attackBeast.max(), 150)
        let ultimateDummy = samples(2000, at: nearDummy, ultimate: true, beast: false)
        XCTAssertEqual(ultimateDummy.min(), 180)
        XCTAssertEqual(ultimateDummy.max(), 260)
        let ultimateBeast = samples(2500, at: nearBeast, ultimate: true, beast: true)
        XCTAssertEqual(ultimateBeast.min(), 220)
        XCTAssertEqual(ultimateBeast.max(), 320)
    }

    @MainActor
    func testAttackAndUltimateShareOneCooldownClock() {
        let state = RenderState()
        state.character3DPosition = dummyHome + SIMD3(0, 0, 1)
        XCTAssertTrue(state.performAttack())
        XCTAssertFalse(state.performAttack())
        XCTAssertEqual(state.combatDummy.lastMessage, "攻击冷却中…")
        XCTAssertFalse(state.performUltimate())
        XCTAssertEqual(state.combatDummy.lastMessage, "无双蓄势中…")

        advance(state, steps: 34)
        XCTAssertFalse(state.performAttack(), "0.34 s after the swing")
        advance(state, steps: 2)
        let before = state.combatDummy.hp
        XCTAssertTrue(state.performAttack(), "0.36 s after the swing")
        XCTAssertLessThan(state.combatDummy.hp, before)

        advance(state, steps: 244)
        XCTAssertFalse(state.performUltimate(), "2.44 s after the last swing")
        XCTAssertEqual(state.combatDummy.lastMessage, "无双蓄势中…")
        advance(state, steps: 12)
        XCTAssertTrue(state.performUltimate(), "2.56 s after the last swing")
        XCTAssertFalse(state.performAttack(), "the ultimate restarts the same clock")
        XCTAssertEqual(state.combatDummy.lastMessage, "攻击冷却中…")
    }

    @MainActor
    func testUltimateReachesFurtherAndShakesTheCamera() {
        let state = RenderState()
        state.character3DPosition = dummyHome + SIMD3(0, 0, 2.59)
        XCTAssertTrue(state.performUltimate())
        let dealt = 600 - state.combatDummy.hp
        XCTAssertTrue((180...260).contains(dealt), "\(dealt)")
        XCTAssertEqual(state.combatDummy.lastMessage, "无双命中 木人桩：-\(dealt) HP")
        XCTAssertTrue(state.isCombatEngaged)
        XCTAssertEqual(state.activeVFX.map(\.skillId), ["combat_ultimate"])
        XCTAssertEqual(state.cameraState.zoomPermille, 1000)
        XCTAssertEqual(state.cameraState.vignetteIntensityPermille, 320)
        XCTAssertEqual(state.cameraState.glowIntensityPermille, 180)
        XCTAssertTrue((-7000...7000).contains(state.cameraState.shakeOffset.x))
        XCTAssertTrue((-5200...5200).contains(state.cameraState.shakeOffset.y))

        let short = RenderState()
        short.character3DPosition = dummyHome + SIMD3(0, 0, 2.61)
        XCTAssertTrue(short.performUltimate())
        XCTAssertEqual(short.combatDummy.hp, 600)
        XCTAssertEqual(short.combatDummy.lastMessage, "无双未命中（距离 2.6）")

        let beside = RenderState()
        beside.character3DPosition = beastHome + SIMD3(0, 0, 1.2)
        XCTAssertTrue(beside.performUltimate())
        let wound = 520 - beside.combatEnemy.hp
        XCTAssertTrue((220...320).contains(wound), "\(wound)")
        XCTAssertEqual(beside.combatDummy.lastMessage, "无双命中 山中狂兽：-\(wound) HP")
    }

    @MainActor
    func testDodgeDashesAtSixAndAHalfMetresPerSecond() {
        let backwards = RenderState()
        XCTAssertTrue(backwards.performDodge())
        XCTAssertEqual(backwards.combatDummy.lastMessage, "闪避！")
        XCTAssertEqual(backwards.activeVFX.map(\.skillId), ["combat_dodge"])
        XCTAssertEqual(backwards.cameraState.vignetteIntensityPermille, 140)
        XCTAssertFalse(backwards.isCombatEngaged, "dodging alone does not start the encounter")
        backwards.update(dt: 0.05)
        // Without a direction the dash goes away from where the traveller faces, which is -z at the start.
        XCTAssertEqual(backwards.character3DPosition.x, 0, accuracy: 1e-5)
        XCTAssertEqual(backwards.character3DPosition.z, 0.325, accuracy: 1e-5)
        XCTAssertEqual(backwards.character3DPosition.y, 0)

        let sideways = RenderState()
        sideways.setMoveInput(SIMD2(1, 0))
        XCTAssertTrue(sideways.performDodge())
        sideways.update(dt: 0.05)
        XCTAssertEqual(sideways.character3DPosition.x, 0.325, accuracy: 1e-5)
        XCTAssertEqual(sideways.character3DPosition.z, 0, accuracy: 1e-5)
    }

    @MainActor
    func testDodgeLocksOtherActionsForTwentyTwoHundredthsAndCoolsDownForEightyFive() {
        let locked = RenderState()
        XCTAssertTrue(locked.performDodge())
        XCTAssertFalse(locked.performAttack())
        XCTAssertEqual(locked.combatDummy.lastMessage, "闪避中…")
        XCTAssertFalse(locked.performUltimate())
        XCTAssertEqual(locked.combatDummy.lastMessage, "闪避中…")
        XCTAssertFalse(locked.performJump())
        XCTAssertEqual(locked.combatDummy.lastMessage, "动作受限…")
        locked.performSkillKey("U")
        XCTAssertEqual(locked.combatDummy.lastMessage, "闪避中…")
        XCTAssertNil(locked.skillCastHUD)
        advance(locked, steps: 21)
        XCTAssertFalse(locked.performAttack(), "0.21 s into the dodge")
        XCTAssertEqual(locked.combatDummy.lastMessage, "闪避中…")
        advance(locked, steps: 2)
        XCTAssertTrue(locked.performAttack(), "0.23 s into the dodge")

        let cooling = RenderState()
        XCTAssertTrue(cooling.performDodge())
        XCTAssertFalse(cooling.performDodge())
        XCTAssertEqual(cooling.combatDummy.lastMessage, "闪避冷却中…")
        advance(cooling, steps: 84)
        XCTAssertFalse(cooling.performDodge(), "0.84 s after the dodge")
        advance(cooling, steps: 2)
        XCTAssertTrue(cooling.performDodge(), "0.86 s after the dodge")
        XCTAssertEqual(cooling.combatDummy.lastMessage, "闪避！")
    }

    @MainActor
    func testDodgeIgnoresStrikesForItsFirstEighteenHundredths() {
        let spared = engagedState()
        XCTAssertTrue(spared.isCombatEngaged)
        XCTAssertEqual(spared.combatDummy.lastMessage, "狂兽察觉你的气息，战斗开始！")
        XCTAssertEqual(spared.playerCombatHP, 1000)
        XCTAssertTrue(spared.performDodge())
        advance(spared, steps: 16)
        spared.combatEnemy.lastAttackTime = -999
        spared.update(dt: 0.01)
        XCTAssertEqual(spared.playerCombatHP, 1000, "a strike 0.17 s into the dodge")
        XCTAssertEqual(spared.combatDummy.lastMessage, "闪避成功！")
        XCTAssertTrue(spared.activeVFX.contains { $0.skillId == "combat_dodge_success" })

        let struck = engagedState()
        XCTAssertTrue(struck.performDodge())
        advance(struck, steps: 19)
        struck.combatEnemy.lastAttackTime = -999
        struck.update(dt: 0.01)
        let lost = 1000 - struck.playerCombatHP
        XCTAssertTrue((45...90).contains(lost), "a strike 0.20 s into the dodge took \(lost)")
        XCTAssertEqual(struck.combatDummy.lastMessage, "受到攻击：-\(lost) HP")
    }

    @MainActor
    func testJumpUsesTheAuthoredImpulseAndGravity() {
        let state = RenderState()
        XCTAssertTrue(state.performJump())
        XCTAssertEqual(state.combatDummy.lastMessage, "跃起！")
        XCTAssertFalse(state.character3DIsGrounded)
        XCTAssertFalse(state.isCombatEngaged)
        state.update(dt: 0.05)
        // (5.6 - 9.8 * 0.05) * 0.05
        XCTAssertEqual(state.character3DPosition.y, 0.2555, accuracy: 1e-4)
        XCTAssertFalse(state.performJump(), "there is no second jump in the air")
        XCTAssertEqual(state.combatDummy.lastMessage, "跃起！")
        var landing: Int?
        for step in 2...40 {
            state.update(dt: 0.05)
            if state.character3DIsGrounded { landing = step; break }
        }
        XCTAssertEqual(landing, 22)
        XCTAssertEqual(state.character3DPosition.y, 0)
        XCTAssertEqual(state.combatDummy.lastMessage, "落地！")
        // The landing thud starts at 90 and has faded for one 0.05 s step of its 0.12 s by the end of the frame.
        XCTAssertEqual(state.cameraState.vignetteIntensityPermille, 52)
        XCTAssertTrue(state.performJump())
    }

    @MainActor
    func testBeastWakesInsideTwoPointEightMetresAndChasesAtItsOwnPace() {
        let asleep = RenderState()
        asleep.update(dt: 0.05)
        XCTAssertEqual(asleep.combatEnemy.aiState, .idle)
        XCTAssertEqual(asleep.combatEnemy.position, beastHome)
        XCTAssertFalse(asleep.isCombatEngaged)

        let outside = RenderState()
        outside.combatEnemy.position = SIMD3(2.81, 0, 0)
        outside.update(dt: 0.05)
        XCTAssertFalse(outside.isCombatEngaged)
        XCTAssertEqual(outside.combatEnemy.position, SIMD3(2.81, 0, 0))

        let inside = RenderState()
        inside.combatEnemy.position = SIMD3(2.79, 0, 0)
        inside.update(dt: 0.05)
        XCTAssertTrue(inside.isCombatEngaged)
        XCTAssertEqual(inside.combatDummy.lastMessage, "狂兽察觉你的气息，战斗开始！")
        XCTAssertEqual(inside.combatEnemy.aiState, .chase)
        XCTAssertEqual(inside.combatEnemy.position.x, 2.79 - 1.35 * 0.05, accuracy: 1e-5)
        XCTAssertEqual(inside.combatEnemy.position.z, 0, accuracy: 1e-6)
        XCTAssertEqual(inside.playerCombatHP, 1000)
    }

    @MainActor
    func testBeastStrikesInsideOnePointSevenMetresEveryOnePointOneSeconds() {
        let reaching = engagedState(beastAt: SIMD3(1.71, 0, 0))
        reaching.combatEnemy.position = SIMD3(1.71, 0, 0)
        reaching.combatEnemy.lastAttackTime = -999
        reaching.update(dt: 0.01)
        XCTAssertEqual(reaching.playerCombatHP, 1000, "1.71 m is out of reach")
        XCTAssertEqual(reaching.combatEnemy.aiState, .chase)

        let state = engagedState(beastAt: SIMD3(1.69, 0, 0))
        state.combatEnemy.lastAttackTime = -999
        state.update(dt: 0.01)
        let first = state.playerCombatHP
        XCTAssertTrue((910...955).contains(first), "\(first)")
        XCTAssertEqual(state.combatDummy.lastMessage, "受到攻击：-\(1000 - first) HP")
        XCTAssertEqual(state.combatEnemy.aiState, .attackCooldown)
        XCTAssertTrue(state.activeVFX.contains { $0.skillId == "combat_hit" })
        XCTAssertEqual(state.cameraState.vignetteIntensityPermille, 220)

        // The strike staggers the traveller for 0.32 s.
        XCTAssertFalse(state.performAttack())
        XCTAssertEqual(state.combatDummy.lastMessage, "硬直中…")
        XCTAssertFalse(state.performDodge())
        XCTAssertEqual(state.combatDummy.lastMessage, "硬直中…")
        XCTAssertFalse(state.performJump())
        XCTAssertEqual(state.combatDummy.lastMessage, "动作受限…")
        advance(state, steps: 31)
        XCTAssertFalse(state.performUltimate(), "0.31 s after the strike")
        XCTAssertEqual(state.combatDummy.lastMessage, "硬直中…")
        advance(state, steps: 2)
        XCTAssertTrue(state.performJump(), "0.33 s after the strike")

        advance(state, steps: 76)
        XCTAssertEqual(state.playerCombatHP, first, "1.09 s after the strike")
        advance(state, steps: 2)
        XCTAssertLessThan(state.playerCombatHP, first, "1.11 s after the strike")
    }

    @MainActor
    func testBeastStrikesTakeFortyFiveToNinetyHealth() {
        let state = engagedState()
        var seen = Set<Int32>()
        for _ in 0..<1500 {
            state.playerCombatHP = 1000
            state.combatEnemy.lastAttackTime = -999
            state.update(dt: 0.01)
            seen.insert(1000 - state.playerCombatHP)
        }
        XCTAssertEqual(seen.min(), 45)
        XCTAssertEqual(seen.max(), 90)
    }

    @MainActor
    func testGoldenBellAbsorbsSixtyFivePercentAndLastsSixSeconds() {
        let state = engagedState()
        XCTAssertEqual(state.resolveEquippedSkillCombatEffect(skill("golden_bell")), "金钟罩展开：护盾 260，持续 6 秒")
        XCTAssertEqual(state.combatDummy.lastMessage, "金钟罩展开：护盾 260，持续 6 秒")
        XCTAssertEqual(state.playerCombatShield, 260)
        XCTAssertEqual(state.cameraState.vignetteIntensityPermille, 140)
        XCTAssertEqual(state.cameraState.glowIntensityPermille, 180)

        state.combatEnemy.lastAttackTime = -999
        state.update(dt: 0.01)
        let absorbed = 260 - state.playerCombatShield, taken = 1000 - state.playerCombatHP
        let raw = absorbed + taken
        XCTAssertTrue((45...90).contains(raw), "\(raw)")
        XCTAssertEqual(absorbed, raw * 65 / 100)
        XCTAssertEqual(state.combatDummy.lastMessage, "金钟护体吸收 \(absorbed)，受击 -\(taken) HP")

        let fading = engagedState()
        _ = fading.resolveEquippedSkillCombatEffect(skill("golden_bell"))
        advance(fading, steps: 118, of: 0.05)
        XCTAssertEqual(fading.playerCombatShield, 260, "5.9 s after the bell")
        advance(fading, steps: 4, of: 0.05)
        XCTAssertEqual(fading.playerCombatShield, 0, "6.1 s after the bell")
        XCTAssertEqual(fading.combatDummy.lastMessage, "金钟护体消散")
    }

    @MainActor
    func testEquippedTechniquesKeepTheirReachAndStrength() {
        let blink = RenderState()
        XCTAssertEqual(blink.resolveEquippedSkillCombatEffect(skill("teleport")), "瞬移拉开身位，短暂无敌")
        XCTAssertTrue(blink.isCombatEngaged)
        XCTAssertEqual(simd_length(blink.character3DPosition), 2.4, accuracy: 1e-4)
        XCTAssertEqual(simd_distance(blink.character3DPosition, beastHome), simd_length(beastHome) + 2.4, accuracy: 1e-3)
        XCTAssertEqual(blink.cameraState.shakeOffset, Vec2(x: -1600, y: 900))
        XCTAssertEqual(blink.cameraState.vignetteIntensityPermille, 90)
        XCTAssertEqual(blink.cameraState.glowIntensityPermille, 160)

        let sword = RenderState()
        let report = sword.resolveEquippedSkillCombatEffect(skill("sword_control", shakeX: 2, shakeY: -3))
        let pierced = 600 - sword.combatDummy.hp
        XCTAssertTrue((160...230).contains(pierced), "\(pierced)")
        XCTAssertEqual(report, "御剑穿刺 木人桩：-\(pierced) HP")
        XCTAssertEqual(sword.cameraState.shakeOffset, Vec2(x: 1800, y: -2700))
        XCTAssertEqual(sword.cameraState.vignetteIntensityPermille, 70)
        XCTAssertEqual(sword.cameraState.glowIntensityPermille, 120)
        let outOfReach = RenderState()
        outOfReach.character3DPosition = dummyHome + SIMD3(0, 0, 4.61)
        XCTAssertEqual(outOfReach.resolveEquippedSkillCombatEffect(skill("sword_control")), "御剑穿刺落空（距离 4.6）")
        XCTAssertEqual(outOfReach.combatDummy.hp, 600)
        let atFullReach = RenderState()
        atFullReach.character3DPosition = dummyHome + SIMD3(0, 0, 4.59)
        atFullReach.resolveEquippedSkillCombatEffect(skill("sword_control"))
        XCTAssertLessThan(atFullReach.combatDummy.hp, 600)
        XCTAssertEqual(atFullReach.combatEnemy.hp, 520)
        // Each bound is missed with a probability below 1e-10 at these sample counts.
        var pierces = Set<Int>()
        for _ in 0..<2000 {
            let state = RenderState()
            state.resolveEquippedSkillCombatEffect(skill("sword_control"))
            pierces.insert(600 - state.combatDummy.hp)
        }
        XCTAssertEqual(pierces.min(), 160)
        XCTAssertEqual(pierces.max(), 230)

        let burst = RenderState()
        burst.combatEnemy.position = dummyHome + SIMD3(3, 0, 0)
        burst.character3DPosition = dummyHome + SIMD3(1.5, 0, 0)
        let blast = burst.resolveEquippedSkillCombatEffect(skill("spirit_burst", zoom: 1012, vignette: 77, glow: 10))
        let beastLoss = 520 - burst.combatEnemy.hp, dummyLoss = 600 - burst.combatDummy.hp
        XCTAssertTrue((190...280).contains(beastLoss), "\(beastLoss)")
        XCTAssertTrue((150...220).contains(dummyLoss), "\(dummyLoss)")
        XCTAssertEqual(blast, "灵爆命中 山中狂兽 -\(beastLoss)，震荡 木人桩 -\(dummyLoss)")
        XCTAssertEqual(burst.cameraState, CameraState(zoomPermille: 1012, shakeOffset: Vec2(x: 5200, y: -3800),
                                                      vignetteIntensityPermille: 77, glowIntensityPermille: 360))
        let wide = RenderState()
        wide.character3DPosition = dummyHome + SIMD3(0, 0, 3.61)
        XCTAssertEqual(wide.resolveEquippedSkillCombatEffect(skill("spirit_burst")), "灵气爆发落空，敌人仍在圈外")
        XCTAssertEqual(wide.combatDummy.hp, 600)
        let rim = RenderState()
        rim.combatEnemy.position = dummyHome + SIMD3(0, 0, 3.59 * 2)
        rim.character3DPosition = dummyHome + SIMD3(0, 0, 3.59)
        rim.resolveEquippedSkillCombatEffect(skill("spirit_burst"))
        XCTAssertLessThan(rim.combatDummy.hp, 600)
        XCTAssertLessThan(rim.combatEnemy.hp, 520)
        var beastLosses = Set<Int>(), dummyLosses = Set<Int>()
        for _ in 0..<2400 {
            let state = RenderState()
            state.combatEnemy.position = dummyHome + SIMD3(3, 0, 0)
            state.character3DPosition = dummyHome + SIMD3(1.5, 0, 0)
            state.resolveEquippedSkillCombatEffect(skill("spirit_burst"))
            beastLosses.insert(520 - state.combatEnemy.hp)
            dummyLosses.insert(600 - state.combatDummy.hp)
        }
        XCTAssertEqual(beastLosses.min(), 190)
        XCTAssertEqual(beastLosses.max(), 280)
        XCTAssertEqual(dummyLosses.min(), 150)
        XCTAssertEqual(dummyLosses.max(), 220)

        let plain = RenderState()
        XCTAssertEqual(plain.resolveEquippedSkillCombatEffect(skill("anything_else", name: "清风诀")), "施放 清风诀")
        XCTAssertEqual(plain.cameraState, .default)
    }

    @MainActor
    func testSkillKeysRunTheAuthoredCastTimeline() {
        let state = RenderState()
        state.performSkillKey("U")
        XCTAssertEqual(state.skillCastHUD, RenderState.SkillCastHUDState(
            skillId: "skill_u", displayName: "skill_u", phaseLabel: "起手", progress: 0, hasBufferedSkill: false))
        XCTAssertEqual(state.combatDummy.lastMessage, "施放技能 U")
        XCTAssertTrue(state.isCombatEngaged)

        // 0.18 s of wind-up, 0.12 s in effect, 0.22 s of recovery, measured in 2 ms steps.
        var label: String? = "起手"
        var turns: [(label: String?, step: Int)] = []
        for step in 1...400 where label != nil {
            state.update(dt: 0.002)
            let now = state.skillCastHUD?.phaseLabel
            if now != label {
                turns.append((now, step))
                label = now
                if now == "生效" { XCTAssertTrue(state.activeVFX.contains { $0.skillId == "skill_u" }) }
            }
        }
        XCTAssertEqual(turns.map(\.label), ["生效", "收招", nil])
        guard turns.count == 3 else { return }
        XCTAssertTrue((89...91).contains(turns[0].step), "\(turns[0].step)")
        XCTAssertTrue((59...61).contains(turns[1].step - turns[0].step), "\(turns[1].step - turns[0].step)")
        XCTAssertTrue((109...111).contains(turns[2].step - turns[1].step), "\(turns[2].step - turns[1].step)")

        for (key, id) in [("I", "skill_i"), ("O", "skill_o"), ("L", "skill_l")] as [(Character, String)] {
            let other = RenderState()
            other.performSkillKey(key)
            XCTAssertEqual(other.skillCastHUD?.skillId, id)
            XCTAssertEqual(other.combatDummy.lastMessage, "施放技能 \(key)")
        }
        let unknown = RenderState()
        unknown.performSkillKey("X")
        XCTAssertNil(unknown.skillCastHUD)
        XCTAssertFalse(unknown.isCombatEngaged)
    }

    @MainActor
    func testASecondSkillReplacesTheFirstEarlyAndQueuesBehindItLater() {
        let replaced = RenderState()
        replaced.performSkillKey("U")
        advance(replaced, steps: 55, of: 0.002)
        replaced.performSkillKey("I")
        XCTAssertEqual(replaced.skillCastHUD, RenderState.SkillCastHUDState(
            skillId: "skill_i", displayName: "skill_i", phaseLabel: "起手", progress: 0, hasBufferedSkill: false),
            "0.11 s into the wind-up")

        let queued = RenderState()
        queued.performSkillKey("U")
        advance(queued, steps: 65, of: 0.002)
        queued.performSkillKey("I")
        queued.update(dt: 0.002)
        XCTAssertEqual(queued.skillCastHUD?.skillId, "skill_u", "0.13 s into the wind-up")
        XCTAssertEqual(queued.skillCastHUD?.hasBufferedSkill, true)
        advance(queued, steps: 200, of: 0.002)
        XCTAssertEqual(queued.skillCastHUD?.skillId, "skill_i")
        XCTAssertEqual(queued.skillCastHUD?.hasBufferedSkill, false)
    }

    @MainActor
    func testAKillingBlowEndsTheBeastAndOffersTheAftermath() {
        let state = RenderState()
        state.combatEnemy.hp = 1
        state.character3DPosition = beastHome + SIMD3(0, 0, 1.2)
        let offered = expectation(forNotification: Notification.Name("DFC.PresentStoryChoice"), object: nil) { note in
            (note.object as? StoryChoice)?.id == "encounter_victory_01"
        }
        XCTAssertTrue(state.performAttack())
        wait(for: [offered], timeout: 1)
        XCTAssertEqual(state.combatEnemy.hp, 0)
        XCTAssertFalse(state.combatEnemy.isAlive)
        XCTAssertEqual(state.combatEnemy.aiState, .dead)
        XCTAssertEqual(state.combatDummy.lastMessage, "击倒 山中狂兽！按 R 重置")
        let resting = state.combatEnemy
        advance(state, steps: 40)
        XCTAssertEqual(state.combatEnemy, resting)
        XCTAssertEqual(state.playerCombatHP, 1000)

        state.combatDummy.hp = 1
        state.character3DPosition = dummyHome + SIMD3(0, 0, 1)
        XCTAssertTrue(state.performAttack())
        XCTAssertFalse(state.combatDummy.isAlive)
        XCTAssertEqual(state.combatDummy.lastMessage, "击倒 木人桩！按 R 重置")
        advance(state, steps: 40)
        XCTAssertTrue(state.performAttack())
        XCTAssertEqual(state.combatDummy.lastMessage, "目标已倒下（按 R 重置）")
    }

    @MainActor
    func testDefeatRefusesEveryActionUntilTheEncounterIsReset() {
        let state = engagedState()
        state.playerCombatHP = 1
        state.combatEnemy.lastAttackTime = -999
        state.setMoveInput(SIMD2(1, 0))
        state.update(dt: 0.01)
        XCTAssertEqual(state.playerCombatHP, 0)
        XCTAssertTrue(state.isPlayerDefeated)
        let message = state.combatDummy.lastMessage
        let blow = message.dropFirst("受到致命一击：-".count).prefix { $0.isNumber }
        XCTAssertEqual(message, "受到致命一击：-\(blow) HP。濒死倒地，按 R 重置遭遇战")
        XCTAssertTrue((45...90).contains(Int(blow) ?? 0), message)
        XCTAssertEqual(state.moveInput, .zero)
        XCTAssertTrue(state.activeVFX.contains { $0.skillId == "combat_defeat" })
        XCTAssertEqual(state.cameraState.vignetteIntensityPermille, 420)

        XCTAssertFalse(state.performAttack())
        XCTAssertEqual(state.combatDummy.lastMessage, "濒死倒地，无法普攻。按 R 重置遭遇战")
        XCTAssertFalse(state.performUltimate())
        XCTAssertEqual(state.combatDummy.lastMessage, "濒死倒地，无法施放无双。按 R 重置遭遇战")
        XCTAssertFalse(state.performDodge())
        XCTAssertEqual(state.combatDummy.lastMessage, "濒死倒地，无法闪避。按 R 重置遭遇战")
        XCTAssertFalse(state.performJump())
        XCTAssertEqual(state.combatDummy.lastMessage, "濒死倒地，无法跳跃。按 R 重置遭遇战")
        state.performSkillKey("U")
        XCTAssertEqual(state.combatDummy.lastMessage, "濒死倒地，无法施放技能。按 R 重置遭遇战")
        var cancelled: [String] = []
        state.requestSkillCast(skillId: "skill_u", onCancelled: { cancelled.append($0) })
        XCTAssertEqual(cancelled, ["player_defeated"])
        XCTAssertNil(state.skillCastHUD)

        let fallen = state.character3DPosition
        state.setMoveInput(SIMD2(1, 0))
        advance(state, steps: 40)
        XCTAssertEqual(state.character3DPosition, fallen)
        XCTAssertEqual(state.playerCombatHP, 0)

        state.resetCombatDummy()
        XCTAssertEqual(state.playerCombatHP, 1000)
        XCTAssertFalse(state.isPlayerDefeated)
        XCTAssertTrue(state.performJump())
    }

    @MainActor
    func testResetRestoresTheEncounterAndLeavesTheTravellerInPlace() {
        let state = engagedState()
        _ = state.resolveEquippedSkillCombatEffect(skill("golden_bell"))
        state.combatEnemy.lastAttackTime = -999
        state.update(dt: 0.01)
        advance(state, steps: 40)
        XCTAssertTrue(state.performAttack())
        XCTAssertTrue(state.performDodge())
        advance(state, steps: 23)
        state.performSkillKey("U")
        state.applyCameraImpulse(vignette: 200, duration: 5)
        XCTAssertLessThan(state.playerCombatHP, 1000)
        XCTAssertGreaterThan(state.playerCombatShield, 0)
        XCTAssertLessThan(state.combatEnemy.hp, 520)
        XCTAssertNotNil(state.skillCastHUD)
        XCTAssertNotEqual(state.cameraState, .default)
        let position = state.character3DPosition
        XCTAssertNotEqual(position, .zero)

        state.resetCombatDummy()
        XCTAssertEqual(state.combatDummy, freshDummy)
        XCTAssertEqual(state.combatEnemy, freshBeast)
        XCTAssertEqual(state.playerCombatHP, 1000)
        XCTAssertEqual(state.playerCombatShield, 0)
        XCTAssertFalse(state.isCombatEngaged)
        XCTAssertEqual(state.cameraState, .default)
        XCTAssertNil(state.skillCastHUD)
        XCTAssertEqual(state.character3DPosition, position)
        // 0.23 s after the last dodge: only a reset makes it available again this soon.
        XCTAssertTrue(state.performDodge())
    }

    @MainActor
    func testAHeldArenaRefusesCombatAndFreezesTheEncounter() {
        let state = engagedState(beastAt: SIMD3(2.5, 0, 0))
        let beast = state.combatEnemy
        state.enterArenaPhase(.held)
        XCTAssertFalse(state.performAttack())
        XCTAssertFalse(state.performUltimate())
        XCTAssertFalse(state.performDodge())
        XCTAssertFalse(state.performJump())
        state.performSkillKey("U")
        XCTAssertNil(state.skillCastHUD)
        XCTAssertEqual(state.combatDummy.lastMessage, "狂兽察觉你的气息，战斗开始！")
        advance(state, steps: 100)
        XCTAssertEqual(state.combatEnemy, beast)
        XCTAssertEqual(state.playerCombatHP, 1000)
        XCTAssertTrue(state.activeVFX.isEmpty)
        state.enterArenaPhase(.live)
        state.update(dt: 0.01)
        XCTAssertLessThan(state.combatEnemy.position.x, beast.position.x)
    }

    /// While the session walks the road the arena is hidden: none of its entry points act, and a beast close enough
    /// to wake were the arena played sleeps through two seconds of walking.
    @MainActor
    func testTheRoadNeverTouchesTheArena() async throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        let session = makeSession()
        let state = session.renderState
        session.router.targets = LegacyActionRouter.Targets(state: state, game: await makePlayableGame(for: self))
        // Close enough to the arena's traveller to wake the beast, were the arena played.
        state.combatEnemy.position = SIMD3(1, 0, 0)
        let beast = state.combatEnemy, traveller = state.character3DPosition
        try session.enterWorld(route, scene: scene, checkpoint: nil)
        XCTAssertEqual(state.arenaPhase, .hidden)
        let start = try XCTUnwrap(session.visit).stage.simulation.motor.position
        XCTAssertFalse(state.performAttack())
        XCTAssertFalse(state.performUltimate())
        XCTAssertFalse(state.performDodge())
        XCTAssertFalse(state.performJump())
        state.performSkillKey("U")
        state.setMoveInput(SIMD2(0, -1))
        XCTAssertEqual(state.moveInput, .zero)
        session.hub.keyDown(Key.w)
        for _ in 0..<120 { _ = session.runFrame(interval: 1.0 / 60, focus: .playing) }
        let end = try XCTUnwrap(session.visit).stage.simulation.motor.position
        XCTAssertGreaterThan(simd_distance(end, start), 2)
        XCTAssertEqual(end.y, try XCTUnwrap(route.groundHeight(at: SIMD2(end.x, end.z))), accuracy: 0.001)
        XCTAssertEqual(state.arenaPhase, .hidden)
        XCTAssertEqual(state.character3DPosition, traveller)
        XCTAssertEqual(state.combatDummy, freshDummy)
        XCTAssertEqual(state.combatEnemy, beast)
        XCTAssertEqual(state.playerCombatHP, 1000)
        XCTAssertFalse(state.isCombatEngaged)
        XCTAssertNil(state.skillCastHUD)
        XCTAssertTrue(state.character3DIsGrounded)
    }
}
