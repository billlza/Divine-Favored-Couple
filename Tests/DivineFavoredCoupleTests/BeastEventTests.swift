import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Beast Event Chain Tests**
final class BeastEventTests: XCTestCase {
    
    // MARK: - Property 22: Beast Raid Weight Modifier
    
    /// **Feature: vertical-slice-v01, Property 22: Beast Raid Weight Modifier**
    /// **Validates: Requirements 8.1**
    ///
    /// *For any* state where threatLevel > 500 and LuckScore < 0, the beast_raid event's
    /// finalWeight must include the factor (1000 + threatLevel) / 1000 in addition to
    /// normal weight calculation.
    func testBeastRaidWeightModifier() {
        var rng = SeededRNG(seed: 33333)
        let calculator = EventWeightCalculator()
        
        // Create beast_raid_trigger event
        let beastRaidEvent = EventConfig(
            id: "beast_raid_trigger",
            name: "狂兽引偷家",
            severity: .s2,
            baseWeight: 150,
            luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1200)
        )
        
        // Create a non-beast event for comparison
        let normalEvent = EventConfig(
            id: "normal_event",
            name: "Normal Event",
            severity: .s2,
            baseWeight: 150,
            luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1200)
        )
        
        for _ in 0..<100 {
            // Generate threatLevel > 500 and luckScore < 0
            let threatLevel = Int64(rng.nextUInt64(upperBound: 500)) + 501  // 501-1000
            let luckScore = -Int64(rng.nextUInt64(upperBound: 100000)) - 1  // -1 to -100000
            
            let context = EventWeightCalculator.SelectionContext(
                luckScore: luckScore,
                threatLevel: threatLevel,
                backlashPoints: 0,
                concealmentActive: false,
                isInDebt: false
            )
            
            let beastFactors = calculator.calculateWeightFactors(event: beastRaidEvent, context: context)
            let normalFactors = calculator.calculateWeightFactors(event: normalEvent, context: context)
            
            // Beast raid should have higher fThreat due to the modifier
            // Normal fThreat = 1000 + threatLevel / 10
            // Beast fThreat = (1000 + threatLevel / 10) * (1000 + threatLevel) / 1000
            let baseFThreat = 1000 + threatLevel / 10
            let expectedBeastFThreat = baseFThreat * (1000 + threatLevel) / 1000
            
            XCTAssertEqual(normalFactors.fThreat, baseFThreat,
                          "Normal event should have base fThreat")
            XCTAssertEqual(beastFactors.fThreat, expectedBeastFThreat,
                          "Beast raid should have modified fThreat when threatLevel > 500 and LS < 0")
            
            // Verify beast raid has higher weight
            XCTAssertGreaterThan(beastFactors.fThreat, normalFactors.fThreat,
                                "Beast raid fThreat should be higher than normal event")
        }
    }
    
    /// Test that beast raid modifier does NOT apply when conditions are not met
    func testBeastRaidWeightModifier_notAppliedWhenConditionsNotMet() {
        let calculator = EventWeightCalculator()
        
        let beastRaidEvent = EventConfig(
            id: "beast_raid_trigger",
            name: "狂兽引偷家",
            severity: .s2,
            baseWeight: 150,
            luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1200)
        )
        
        // Case 1: threatLevel <= 500
        let context1 = EventWeightCalculator.SelectionContext(
            luckScore: -50000,
            threatLevel: 500,  // Not > 500
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: false
        )
        let factors1 = calculator.calculateWeightFactors(event: beastRaidEvent, context: context1)
        let expectedFThreat1: Int64 = 1000 + 500 / 10  // No modifier
        XCTAssertEqual(factors1.fThreat, expectedFThreat1,
                      "Beast raid should NOT have modifier when threatLevel <= 500")
        
        // Case 2: luckScore >= 0
        let context2 = EventWeightCalculator.SelectionContext(
            luckScore: 0,  // Not < 0
            threatLevel: 600,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: false
        )
        let factors2 = calculator.calculateWeightFactors(event: beastRaidEvent, context: context2)
        let expectedFThreat2: Int64 = 1000 + 600 / 10  // No modifier
        XCTAssertEqual(factors2.fThreat, expectedFThreat2,
                      "Beast raid should NOT have modifier when luckScore >= 0")
        
        // Case 3: Both conditions met - modifier should apply
        let context3 = EventWeightCalculator.SelectionContext(
            luckScore: -1,
            threatLevel: 501,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: false
        )
        let factors3 = calculator.calculateWeightFactors(event: beastRaidEvent, context: context3)
        let baseFThreat3: Int64 = 1000 + 501 / 10
        let expectedFThreat3: Int64 = baseFThreat3 * (1000 + 501) / 1000
        XCTAssertEqual(factors3.fThreat, expectedFThreat3,
                      "Beast raid SHOULD have modifier when both conditions met")
    }
    
    // MARK: - Property 23: Defense Damage Reduction
    
    /// **Feature: vertical-slice-v01, Property 23: Defense Damage Reduction**
    /// **Validates: Requirements 8.5**
    ///
    /// *For any* event where the player chooses the defense branch, the damage (deltaHP)
    /// must be reduced by 50% compared to the base event damage.
    func testDefenseDamageReduction() {
        var rng = SeededRNG(seed: 44444)
        let processor = EventProcessor()
        
        for _ in 0..<100 {
            // Generate random base damage (positive value representing HP loss)
            let baseDamage = Int64(rng.nextUInt64(upperBound: 1000)) + 1  // 1-1000
            
            // Test defense branch
            let (finalDamageDefense, reductionDefense) = processor.calculateDefenseDamageReduction(
                baseDamage: baseDamage,
                isDefenseBranch: true
            )
            
            // Verify 50% reduction
            let expectedReduction = baseDamage / 2
            let expectedFinalDamage = baseDamage - expectedReduction
            
            XCTAssertEqual(reductionDefense, expectedReduction,
                          "Defense branch should reduce damage by 50%")
            XCTAssertEqual(finalDamageDefense, expectedFinalDamage,
                          "Final damage should be base - reduction")
            
            // Test non-defense branch
            let (finalDamageNormal, reductionNormal) = processor.calculateDefenseDamageReduction(
                baseDamage: baseDamage,
                isDefenseBranch: false
            )
            
            XCTAssertEqual(reductionNormal, 0,
                          "Non-defense branch should have no reduction")
            XCTAssertEqual(finalDamageNormal, baseDamage,
                          "Non-defense branch should have full damage")
        }
    }
    
    /// Test processBranch with defense branch
    func testProcessBranch_defenseBranch() {
        let processor = EventProcessor()
        
        let baseEffects = EventEffects(
            deltaG: -80,
            deltaHP: -300,  // 300 damage
            deltaReserve: -50,
            reportText: "兽潮来袭！"
        )
        
        let defenseBranch = EventBranch(
            id: "defend",
            name: "护道抵御",
            description: "消耗护道资源抵御兽潮",
            cost: BranchCost(reserve: 60),
            outcome: EventEffects(
                deltaHP: 150,  // Heal 150
                reportText: "结界勉强挡住了兽潮，但消耗巨大。"
            )
        )
        
        let result = processor.processBranch(branch: defenseBranch, baseEffects: baseEffects)
        
        // Original damage = 300
        // Defense reduction = 150 (50%)
        // Final damage = 150
        // Branch heal = 150
        // Net HP change = -150 + 150 = 0
        XCTAssertEqual(result.originalDamage, 300)
        XCTAssertEqual(result.damageReduction, 150)
        XCTAssertEqual(result.finalDamage, 150)
        XCTAssertEqual(result.effects.deltaHP, 0)  // -150 + 150 = 0
        XCTAssertEqual(result.effects.deltaG, -80)  // Unchanged from base
    }
    
    /// Test processBranch with non-defense branch
    func testProcessBranch_rescueBranch() {
        let processor = EventProcessor()
        
        let baseEffects = EventEffects(
            deltaG: -80,
            deltaHP: -300,
            deltaReserve: -50,
            reportText: "兽潮来袭！"
        )
        
        let rescueBranch = EventBranch(
            id: "rescue",
            name: "求援",
            description: "消耗功德请求援助",
            cost: BranchCost(g: 100),
            outcome: EventEffects(
                deltaHP: 200,
                reportText: "道友及时赶到，合力击退兽潮。"
            )
        )
        
        let result = processor.processBranch(branch: rescueBranch, baseEffects: baseEffects)
        
        // No defense reduction for rescue branch
        XCTAssertEqual(result.originalDamage, 300)
        XCTAssertEqual(result.damageReduction, 0)
        XCTAssertEqual(result.finalDamage, 300)
        XCTAssertEqual(result.effects.deltaHP, -100)  // -300 + 200 = -100
        XCTAssertEqual(result.effects.deltaG, -80)  // Base G unchanged (cost handled separately)
    }
}
