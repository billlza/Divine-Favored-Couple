import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Property 2: LuckScore Tanh Mapping**
/// **Validates: Requirements 1.4**
final class LuckScoreTests: XCTestCase {
    
    // MARK: - Property 2: LuckScore Tanh Mapping
    
    /// *For any* G value, Cap value, and DebtLimit value:
    /// - If G >= 0: LS = 100000 * tanh(G / Cap)
    /// - If G < 0: LS = -100000 * tanh(|G| / |DebtLimit|)
    /// - LS is always in range [-100000, 100000]
    
    func testTanhMapping_positiveGongde() {
        let mapping = LuckMapping(positiveScale: 1000, negativeScale: 120)
        
        // 测试多个正值
        let testCases: [(gongde: Double, expectedApprox: Double)] = [
            (0, 0),
            (500, 46.2),      // 100 * tanh(0.5) ≈ 46.2
            (1000, 76.2),     // 100 * tanh(1.0) ≈ 76.2
            (2000, 96.4),     // 100 * tanh(2.0) ≈ 96.4
        ]
        
        for (gongde, expectedApprox) in testCases {
            let ls = mapping.map(gongde: gongde)
            let displayValue = ls.displayValue
            XCTAssertEqual(displayValue, expectedApprox, accuracy: 1.0, 
                          "G=\(gongde) should map to LS≈\(expectedApprox), got \(displayValue)")
        }
    }
    
    func testTanhMapping_negativeGongde() {
        let mapping = LuckMapping(positiveScale: 1000, negativeScale: 120)
        
        // 测试多个负值
        let testCases: [(gongde: Double, expectedApprox: Double)] = [
            (-60, -46.2),     // -100 * tanh(0.5) ≈ -46.2
            (-120, -76.2),    // -100 * tanh(1.0) ≈ -76.2
            (-240, -96.4),    // -100 * tanh(2.0) ≈ -96.4
        ]
        
        for (gongde, expectedApprox) in testCases {
            let ls = mapping.map(gongde: gongde)
            let displayValue = ls.displayValue
            XCTAssertEqual(displayValue, expectedApprox, accuracy: 1.0,
                          "G=\(gongde) should map to LS≈\(expectedApprox), got \(displayValue)")
        }
    }
    
    func testTanhMapping_rangeConstraint() {
        let mapping = LuckMapping(positiveScale: 1000, negativeScale: 120)
        
        // 测试极端值仍在范围内
        for gongde in stride(from: -10000.0, through: 10000.0, by: 500.0) {
            let ls = mapping.map(gongde: gongde)
            XCTAssertGreaterThanOrEqual(ls.value, -100_000, "LS should be >= -100000")
            XCTAssertLessThanOrEqual(ls.value, 100_000, "LS should be <= 100000")
        }
    }
    
    func testTanhMapping_int64Input() {
        let mapping = LuckMapping(positiveScale: 1000, negativeScale: 120)
        
        // 测试 Int64 输入
        let ls1 = mapping.map(gongde: Int64(500))
        let ls2 = mapping.map(gongde: 500.0)
        XCTAssertEqual(ls1.value, ls2.value)
    }
    
    // MARK: - GoodMult / BadMult Tests
    
    func testGoodMult_calculation() {
        // GoodMult = 2^(LS/50) * 1000
        let testCases: [(ls: Double, expectedMult: Double)] = [
            (0, 1.0),         // 2^0 = 1
            (50, 2.0),        // 2^1 = 2
            (-50, 0.5),       // 2^-1 = 0.5
            (100, 4.0),       // 2^2 = 4
            (-100, 0.25),     // 2^-2 = 0.25
        ]
        
        for (ls, expectedMult) in testCases {
            let luckScore = LuckScore(clamped: ls)
            let actualMult = Double(luckScore.goodMult) / 1000.0
            XCTAssertEqual(actualMult, expectedMult, accuracy: 0.01,
                          "LS=\(ls) should have GoodMult≈\(expectedMult), got \(actualMult)")
        }
    }
    
    func testBadMult_calculation() {
        // BadMult = 2^(-LS/50) * 1000
        let testCases: [(ls: Double, expectedMult: Double)] = [
            (0, 1.0),         // 2^0 = 1
            (50, 0.5),        // 2^-1 = 0.5
            (-50, 2.0),       // 2^1 = 2
            (100, 0.25),      // 2^-2 = 0.25
            (-100, 4.0),      // 2^2 = 4
        ]
        
        for (ls, expectedMult) in testCases {
            let luckScore = LuckScore(clamped: ls)
            let actualMult = Double(luckScore.badMult) / 1000.0
            XCTAssertEqual(actualMult, expectedMult, accuracy: 0.01,
                          "LS=\(ls) should have BadMult≈\(expectedMult), got \(actualMult)")
        }
    }
    
    func testGoodBadMult_inverse() {
        // GoodMult * BadMult should always equal 1 (within floating point tolerance)
        for ls in stride(from: -100.0, through: 100.0, by: 10.0) {
            let luckScore = LuckScore(clamped: ls)
            let product = Double(luckScore.goodMult) * Double(luckScore.badMult) / 1_000_000.0
            XCTAssertEqual(product, 1.0, accuracy: 0.01,
                          "GoodMult * BadMult should ≈ 1 for LS=\(ls)")
        }
    }
    
    // MARK: - Clamping Tests
    
    func testLuckScore_clamping() {
        let extreme1 = LuckScore(clamped: 200)
        XCTAssertEqual(extreme1.value, 100_000)
        
        let extreme2 = LuckScore(clamped: -200)
        XCTAssertEqual(extreme2.value, -100_000)
    }
    
    func testLuckScore_milliInit() {
        let ls1 = LuckScore(milli: 50_000)
        XCTAssertEqual(ls1.displayValue, 50.0)
        
        let ls2 = LuckScore(milli: 150_000)  // Should clamp
        XCTAssertEqual(ls2.value, 100_000)
    }
    
    // MARK: - Property Test: Random Values
    
    func testTanhMapping_randomValues() {
        let mapping = LuckMapping(positiveScale: 1000, negativeScale: 120)
        var rng = SeededRNG(seed: 42)
        
        for _ in 0..<100 {
            let gongde = Double(rng.nextInt64(in: -10000...10000))
            let ls = mapping.map(gongde: gongde)
            
            // 验证范围
            XCTAssertGreaterThanOrEqual(ls.value, -100_000)
            XCTAssertLessThanOrEqual(ls.value, 100_000)
            
            // 验证符号一致性
            if gongde > 0 {
                XCTAssertGreaterThanOrEqual(ls.value, 0, "Positive G should give non-negative LS")
            } else if gongde < 0 {
                XCTAssertLessThanOrEqual(ls.value, 0, "Negative G should give non-positive LS")
            } else {
                XCTAssertEqual(ls.value, 0, "Zero G should give zero LS")
            }
        }
    }
}
