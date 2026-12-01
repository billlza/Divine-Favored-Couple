import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property Tests for ActionHandler**
final class ActionHandlerTests: XCTestCase {
    
    // MARK: - Property 1: Daily Merit Overflow Calculation
    
    /// **Feature: vertical-slice-v01, Property 1: Daily Merit Overflow Calculation**
    /// **Validates: Requirements 1.3**
    ///
    /// *For any* initial G value (Int64), Cap value (Int64), and Daily amount (Int64), when daily merit is claimed:
    /// - If G + Daily <= Cap, then new G = G + Daily and Y unchanged
    /// - If G + Daily > Cap, then new G = Cap and Y increases by (G + Daily - Cap) * 300 / 1000 (30% overflow)
    func testDailyMeritOverflowCalculation() {
        var rng = SeededRNG(seed: 12345)
        
        for _ in 0..<100 {
            // Generate random values within reasonable ranges
            let cap = Int64(rng.nextUInt64(upperBound: 10000)) + 100  // 100-10100
            let daily = Int64(rng.nextUInt64(upperBound: UInt64(cap / 2))) + 10  // 10 to cap/2
            
            // G can be anywhere from debtLimit to cap
            let debtLimit = -daily
            let gRange = UInt64(cap - debtLimit)
            let initialG = debtLimit + Int64(rng.nextUInt64(upperBound: gRange + 1))
            
            // Create state
            var state = SaveState()
            state.player.merit = MeritState(gongde: initialG, cap: cap, daily: daily)
            let initialY = state.player.yBuffer
            
            // Execute claim daily
            let handler = ActionHandler()
            let currentTimestamp = Int64(Date().timeIntervalSince1970)
            let result = handler.execute(.claimDaily, state: &state, currentTimestamp: currentTimestamp)
            
            XCTAssertTrue(result.success, "Claim daily should succeed")
            
            // Verify the property
            let expectedSum = initialG + daily
            
            if expectedSum <= cap {
                // No overflow: new G = G + Daily, Y unchanged
                XCTAssertEqual(state.player.merit.gongde, expectedSum,
                              "G should be \(expectedSum) when no overflow (initialG=\(initialG), daily=\(daily), cap=\(cap))")
                XCTAssertEqual(state.player.yBuffer, initialY,
                              "Y should be unchanged when no overflow")
            } else {
                // Overflow: new G = Cap, Y increases by 30% of overflow
                let overflow = expectedSum - cap
                let expectedOverflowToY = overflow * 300 / 1000
                
                XCTAssertEqual(state.player.merit.gongde, cap,
                              "G should be capped at \(cap) when overflow (initialG=\(initialG), daily=\(daily))")
                XCTAssertEqual(state.player.yBuffer, initialY + expectedOverflowToY,
                              "Y should increase by 30% of overflow (\(expectedOverflowToY))")
            }
        }
    }
    
    /// Test that claiming daily twice on the same day fails
    func testClaimDailyDuplicatePrevention() {
        var state = SaveState()
        state.player.merit = MeritState(gongde: 500, cap: 1000, daily: 120)
        
        let handler = ActionHandler()
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        
        // First claim should succeed
        let result1 = handler.execute(.claimDaily, state: &state, currentTimestamp: currentTimestamp)
        XCTAssertTrue(result1.success)
        
        // Second claim on same day should fail
        let result2 = handler.execute(.claimDaily, state: &state, currentTimestamp: currentTimestamp)
        XCTAssertFalse(result2.success)
        XCTAssertEqual(result2.message, "今日已领取每日功德")
    }
    
    /// Test that LuckScore is updated after claiming daily
    func testClaimDailyUpdatesLuckScore() {
        var state = SaveState()
        state.player.merit = MeritState(gongde: 0, cap: 1000, daily: 500)
        
        let initialLuck = state.player.luck.value
        
        let handler = ActionHandler()
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        let result = handler.execute(.claimDaily, state: &state, currentTimestamp: currentTimestamp)
        
        XCTAssertTrue(result.success)
        XCTAssertNotEqual(state.player.luck.value, initialLuck, "LuckScore should be updated")
        XCTAssertGreaterThan(state.player.luck.value, initialLuck, "LuckScore should increase with more G")
    }
}


// MARK: - Property 13: Concealment Probability Reduction

extension ActionHandlerTests {
    
    /// **Feature: vertical-slice-v01, Property 13: Concealment Probability Reduction**
    /// **Validates: Requirements 5.1**
    ///
    /// *For any* event weight calculation where concealment is active, the fConcealment factor
    /// must be 500 (representing 0.5), effectively halving the probability of high-danger events.
    func testConcealmentProbabilityReduction() {
        var rng = SeededRNG(seed: 54321)
        let calculator = EventWeightCalculator()
        
        for _ in 0..<100 {
            // Generate random state values
            let luckScore = Int64(rng.nextInt64(in: -100000...100000))
            let threatLevel = Int64(rng.nextUInt64(upperBound: 1001))
            let backlashPoints = Int(rng.nextUInt64(upperBound: 20))
            let isInDebt = rng.nextUInt64(upperBound: 2) == 1
            
            // Create a test event
            let event = EventConfig(
                id: "test_event",
                name: "Test Event",
                severity: .s2,
                baseWeight: Int64(rng.nextUInt64(upperBound: 1000)) + 1,
                luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1000)
            )
            
            // Calculate weight with concealment INACTIVE
            let contextInactive = EventWeightCalculator.SelectionContext(
                luckScore: luckScore,
                threatLevel: threatLevel,
                backlashPoints: backlashPoints,
                concealmentActive: false,
                isInDebt: isInDebt
            )
            let factorsInactive = calculator.calculateWeightFactors(event: event, context: contextInactive)
            
            // Calculate weight with concealment ACTIVE
            let contextActive = EventWeightCalculator.SelectionContext(
                luckScore: luckScore,
                threatLevel: threatLevel,
                backlashPoints: backlashPoints,
                concealmentActive: true,
                isInDebt: isInDebt
            )
            let factorsActive = calculator.calculateWeightFactors(event: event, context: contextActive)
            
            // Verify fConcealment values
            XCTAssertEqual(factorsInactive.fConcealment, 1000,
                          "fConcealment should be 1000 (1.0) when inactive")
            XCTAssertEqual(factorsActive.fConcealment, 500,
                          "fConcealment should be 500 (0.5) when active")
            
            // Verify the final weight is halved (approximately, due to integer division)
            // finalWeight = baseWeight * fLuck / 1000 * fThreat / 1000 * fBacklash / 1000 * fConcealment / 1000
            // When concealment is active, the last factor is 500/1000 = 0.5
            if factorsInactive.finalWeight > 0 {
                // The active weight should be approximately half of inactive weight
                // Due to integer division, we allow some tolerance
                let expectedActiveWeight = factorsInactive.finalWeight * 500 / 1000
                XCTAssertEqual(factorsActive.finalWeight, expectedActiveWeight,
                              "Active weight should be half of inactive weight")
            }
        }
    }
    
    /// Test that activating concealment sets the correct expiry time
    func testActivateConcealmentSetsExpiry() {
        var state = SaveState()
        state.player.merit = MeritState(gongde: 500, cap: 1000, daily: 120)
        
        let handler = ActionHandler()
        let currentTimestamp: Int64 = 1000000
        let duration: Int64 = 3600  // 1 hour
        
        let result = handler.execute(
            .activateConcealment(duration: duration, payWithT: false),
            state: &state,
            currentTimestamp: currentTimestamp
        )
        
        XCTAssertTrue(result.success)
        XCTAssertEqual(state.player.concealmentUntilUtc, currentTimestamp + duration)
    }
    
    /// Test that T payment adds backlash
    func testActivateConcealmentWithTAddsBacklash() {
        var state = SaveState()
        state.shop.coupons = 100
        let initialBacklash = state.player.backlashMilli
        
        let handler = ActionHandler()
        let currentTimestamp: Int64 = 1000000
        
        let result = handler.execute(
            .activateConcealment(duration: 3600, payWithT: true),
            state: &state,
            currentTimestamp: currentTimestamp
        )
        
        XCTAssertTrue(result.success)
        XCTAssertEqual(state.player.backlashMilli, initialBacklash + 500,
                      "T payment should add 0.5R (500 milli)")
    }
}


// MARK: - Property 14: Augury Cost and Backlash

extension ActionHandlerTests {
    
    /// **Feature: vertical-slice-v01, Property 14: Augury Cost and Backlash**
    /// **Validates: Requirements 5.2, 5.3**
    ///
    /// *For any* augury use where daily_uses is the count of uses today:
    /// - Cost = 0 if daily_uses == 0 (first use free)
    /// - Cost = base_cost * 1.2^daily_uses for subsequent uses (using Int64 arithmetic)
    /// - Backlash increase = 1 + (daily_uses / 2) (integer division)
    /// - If payWithT is true, additional backlash = 0.5 (rounded)
    func testAuguryCostAndBacklash() {
        var rng = SeededRNG(seed: 98765)
        
        for _ in 0..<100 {
            // Generate random number of daily uses (0-10)
            let dailyUses = Int(rng.nextUInt64(upperBound: 11))
            let payWithT = rng.nextUInt64(upperBound: 2) == 1
            
            // Create state with enough resources
            var state = SaveState()
            state.player.merit = MeritState(gongde: 10000, cap: 20000, daily: 120)
            state.shop.coupons = 10000
            state.player.dailyAuguryUses = dailyUses
            let initialBacklashMilli = state.player.backlashMilli
            let initialG = state.player.merit.gongde
            let initialT = state.shop.coupons
            
            let handler = ActionHandler()
            let currentTimestamp = Int64(Date().timeIntervalSince1970)
            let result = handler.execute(.useAugury(payWithT: payWithT), state: &state, currentTimestamp: currentTimestamp)
            
            XCTAssertTrue(result.success, "Augury should succeed with sufficient resources")
            
            // Verify cost
            if dailyUses == 0 {
                // First use is free
                XCTAssertEqual(state.player.merit.gongde, initialG, "First use should be free (G unchanged)")
                XCTAssertEqual(state.shop.coupons, initialT, "First use should be free (T unchanged)")
            } else {
                // Calculate expected cost: base_cost * 1.2^daily_uses
                var expectedCost: Int64 = 50
                for _ in 0..<dailyUses {
                    expectedCost = expectedCost * 1200 / 1000
                }
                
                if payWithT {
                    XCTAssertEqual(state.shop.coupons, initialT - expectedCost,
                                  "T should decrease by \(expectedCost) for use #\(dailyUses + 1)")
                    XCTAssertEqual(state.player.merit.gongde, initialG,
                                  "G should be unchanged when paying with T")
                } else {
                    XCTAssertEqual(state.player.merit.gongde, initialG - expectedCost,
                                  "G should decrease by \(expectedCost) for use #\(dailyUses + 1)")
                    XCTAssertEqual(state.shop.coupons, initialT,
                                  "T should be unchanged when paying with G")
                }
            }
            
            // Verify backlash
            // Base backlash = 1 + (daily_uses / 2) in R, converted to milli
            // For first use (dailyUses == 0): backlash = 1.0R = 1000 milli
            // For subsequent uses: backlash = 1 + (dailyUses / 2) R
            // If payWithT: additional 0.5R = 500 milli
            var expectedBacklashMilli: Int64
            if dailyUses == 0 {
                expectedBacklashMilli = 1000  // First use: 1.0R
            } else {
                expectedBacklashMilli = 1000 + Int64(dailyUses / 2) * 1000
                if payWithT {
                    expectedBacklashMilli += 500
                }
            }
            
            XCTAssertEqual(state.player.backlashMilli, initialBacklashMilli + expectedBacklashMilli,
                          "Backlash should increase by \(expectedBacklashMilli) milli for dailyUses=\(dailyUses), payWithT=\(payWithT)")
            
            // Verify daily uses counter incremented
            XCTAssertEqual(state.player.dailyAuguryUses, dailyUses + 1,
                          "Daily uses should increment")
        }
    }
    
    /// Test that augury fails when resources are insufficient
    func testAuguryInsufficientResources() {
        var state = SaveState()
        // Set up state where G is at debt limit and T is insufficient
        // With daily=10, debtLimit=-10, so G=-10 means we can't spend anything
        state.player.merit = MeritState(gongde: -10, cap: 1000, daily: 10)
        state.shop.coupons = 10  // Not enough T (need 50)
        state.player.dailyAuguryUses = 1  // Skip free use
        
        let handler = ActionHandler()
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        
        // Try with G - should fail because we're at debt limit
        let result1 = handler.execute(.useAugury(payWithT: false), state: &state, currentTimestamp: currentTimestamp)
        XCTAssertFalse(result1.success, "Should fail with insufficient G (at debt limit)")
        
        // Try with T - should fail because T < 50
        let result2 = handler.execute(.useAugury(payWithT: true), state: &state, currentTimestamp: currentTimestamp)
        XCTAssertFalse(result2.success, "Should fail with insufficient T")
    }
}


// MARK: - Property 15: Gacha Resource Restrictions

extension ActionHandlerTests {
    
    /// **Feature: vertical-slice-v01, Property 15: Gacha Resource Restrictions**
    /// **Validates: Requirements 5.5**
    ///
    /// *For any* gacha pull attempt:
    /// - Only G (gongde) can be deducted
    /// - T (天机券) cannot be used for gacha
    /// - Y (yBuffer) cannot be used for gacha
    /// - If G is insufficient, the pull must fail with success=false
    func testGachaResourceRestrictions() {
        var rng = SeededRNG(seed: 11111)
        let costPerPull: Int64 = 160
        
        for _ in 0..<100 {
            // Generate random pull count (1-10)
            let pullCount = Int(rng.nextUInt64(upperBound: 10)) + 1
            let totalCost = costPerPull * Int64(pullCount)
            
            // Generate random resource amounts
            let gongde = Int64(rng.nextUInt64(upperBound: 2000))
            let coupons = Int64(rng.nextUInt64(upperBound: 1000))
            let yBuffer = Int64(rng.nextUInt64(upperBound: 500))
            
            var state = SaveState()
            state.player.merit = MeritState(gongde: gongde, cap: 5000, daily: 120)
            state.shop.coupons = coupons
            state.player.yBuffer = yBuffer
            
            let initialT = state.shop.coupons
            let initialY = state.player.yBuffer
            
            let handler = ActionHandler()
            let currentTimestamp = Int64(Date().timeIntervalSince1970)
            let result = handler.execute(.pullGacha(count: pullCount), state: &state, currentTimestamp: currentTimestamp)
            
            // Check if G is sufficient (considering debt limit)
            let debtLimit = state.player.merit.debtLimit
            let canAfford = gongde - totalCost >= debtLimit
            
            if canAfford {
                XCTAssertTrue(result.success, "Gacha should succeed when G is sufficient")
                
                // Verify only G was deducted
                XCTAssertEqual(state.player.merit.gongde, gongde - totalCost,
                              "G should decrease by \(totalCost)")
                XCTAssertEqual(state.shop.coupons, initialT,
                              "T should NOT be used for gacha")
                XCTAssertEqual(state.player.yBuffer, initialY,
                              "Y should NOT be used for gacha")
            } else {
                XCTAssertFalse(result.success, "Gacha should fail when G is insufficient")
                
                // Verify no resources were deducted
                XCTAssertEqual(state.player.merit.gongde, gongde,
                              "G should be unchanged on failure")
                XCTAssertEqual(state.shop.coupons, initialT,
                              "T should be unchanged on failure")
                XCTAssertEqual(state.player.yBuffer, initialY,
                              "Y should be unchanged on failure")
            }
        }
    }
    
    /// Test that gacha cannot use T or Y even when G is insufficient but T+Y would be enough
    func testGachaCannotUseTOrY() {
        var state = SaveState()
        // G is insufficient, but T + Y would be enough
        state.player.merit = MeritState(gongde: 50, cap: 1000, daily: 10)  // debtLimit = -10, so max spend = 60
        state.shop.coupons = 500  // Plenty of T
        state.player.yBuffer = 500  // Plenty of Y
        
        let handler = ActionHandler()
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        
        // Try to pull (cost = 160, but we can only spend 60 from G)
        let result = handler.execute(.pullGacha(count: 1), state: &state, currentTimestamp: currentTimestamp)
        
        XCTAssertFalse(result.success, "Gacha should fail even with plenty of T and Y")
        XCTAssertEqual(state.shop.coupons, 500, "T should not be touched")
        XCTAssertEqual(state.player.yBuffer, 500, "Y should not be touched")
    }
}


// MARK: - Property 16: Debt BadMult Penalty

extension ActionHandlerTests {
    
    /// **Feature: vertical-slice-v01, Property 16: Debt BadMult Penalty**
    /// **Validates: Requirements 5.6**
    ///
    /// *For any* state where G < 0, the BadMult used in event calculations must be
    /// multiplied by 1200/1000 (20% increase).
    func testDebtBadMultPenalty() {
        var rng = SeededRNG(seed: 22222)
        
        for _ in 0..<100 {
            // Generate random LuckScore
            let luckScoreValue = Int64(rng.nextInt64(in: -100000...100000))
            let luckScore = LuckScore(milli: luckScoreValue)
            
            // Calculate BadMult without debt
            let baseBadMult = luckScore.badMult
            
            // Calculate BadMult with debt penalty
            let badMultWithDebt = calculateBadMultWithDebtPenalty(luckScore: luckScore, isInDebt: true)
            let badMultWithoutDebt = calculateBadMultWithDebtPenalty(luckScore: luckScore, isInDebt: false)
            
            // Verify: without debt, BadMult should be unchanged
            XCTAssertEqual(badMultWithoutDebt, baseBadMult,
                          "BadMult should be unchanged when not in debt")
            
            // Verify: with debt, BadMult should be multiplied by 1.2 (1200/1000)
            let expectedBadMultWithDebt = baseBadMult * 1200 / 1000
            XCTAssertEqual(badMultWithDebt, expectedBadMultWithDebt,
                          "BadMult should be 20% higher when in debt (LS=\(luckScoreValue))")
            
            // Verify the 20% increase relationship
            // badMultWithDebt / badMultWithoutDebt should be approximately 1.2
            if badMultWithoutDebt > 0 {
                let ratio = Double(badMultWithDebt) / Double(badMultWithoutDebt)
                XCTAssertEqual(ratio, 1.2, accuracy: 0.01,
                              "Debt penalty should be exactly 20% increase")
            }
        }
    }
    
    /// Test that EventWeightCalculator applies debt penalty correctly
    func testEventWeightCalculatorDebtPenalty() {
        let calculator = EventWeightCalculator()
        
        // Create a bad event (uses BadMult)
        let event = EventConfig(
            id: "test_bad_event",
            name: "Test Bad Event",
            severity: .s2,
            baseWeight: 100,
            luckModifiers: LuckModifiers(useBadMult: true, multiplierScale: 1000)
        )
        
        let luckScore: Int64 = 0  // Neutral luck, BadMult = 1000
        
        // Calculate weight without debt
        let contextNoDebt = EventWeightCalculator.SelectionContext(
            luckScore: luckScore,
            threatLevel: 0,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: false
        )
        let factorsNoDebt = calculator.calculateWeightFactors(event: event, context: contextNoDebt)
        
        // Calculate weight with debt
        let contextWithDebt = EventWeightCalculator.SelectionContext(
            luckScore: luckScore,
            threatLevel: 0,
            backlashPoints: 0,
            concealmentActive: false,
            isInDebt: true
        )
        let factorsWithDebt = calculator.calculateWeightFactors(event: event, context: contextWithDebt)
        
        // Verify fLuck includes debt penalty
        XCTAssertEqual(factorsNoDebt.fLuck, 1000, "fLuck should be 1000 without debt (neutral luck)")
        XCTAssertEqual(factorsWithDebt.fLuck, 1200, "fLuck should be 1200 with debt (20% penalty)")
        
        // Verify final weight reflects the penalty
        // With all other factors at 1000, the weight should be 20% higher with debt
        let expectedRatio = 1.2
        let actualRatio = Double(factorsWithDebt.finalWeight) / Double(factorsNoDebt.finalWeight)
        XCTAssertEqual(actualRatio, expectedRatio, accuracy: 0.01,
                      "Final weight should be 20% higher with debt")
    }
}
