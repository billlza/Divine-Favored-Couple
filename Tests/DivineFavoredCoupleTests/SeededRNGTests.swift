import XCTest
@testable import GameKernel

/// **Feature: vertical-slice-v01, Task 1.2: RNG determinism**
/// **Validates: Requirements 6.6**
final class SeededRNGTests: XCTestCase {
    
    // MARK: - Determinism Tests
    
    /// 同 state 多次调用产生相同序列
    func testDeterminism_sameSeedProducesSameSequence() {
        let seed: UInt64 = 12345
        var rng1 = SeededRNG(seed: seed)
        var rng2 = SeededRNG(seed: seed)
        
        for _ in 0..<100 {
            XCTAssertEqual(rng1.next(), rng2.next())
        }
    }
    
    /// 从 state 恢复后继续产生相同序列
    func testDeterminism_stateRestoreProducesSameSequence() {
        let seed: UInt64 = 67890
        var rng1 = SeededRNG(seed: seed)
        
        // 消耗一些随机数
        for _ in 0..<50 {
            _ = rng1.next()
        }
        
        // 保存 state
        let savedState = rng1.state
        
        // 继续生成
        var expected: [UInt64] = []
        for _ in 0..<50 {
            expected.append(rng1.next())
        }
        
        // 从 state 恢复
        var rng2 = SeededRNG(state: savedState)
        
        // 验证序列相同
        for i in 0..<50 {
            XCTAssertEqual(rng2.next(), expected[i])
        }
    }
    
    /// 不同种子产生不同序列
    func testDeterminism_differentSeedsProduceDifferentSequences() {
        var rng1 = SeededRNG(seed: 111)
        var rng2 = SeededRNG(seed: 222)
        
        var same = true
        for _ in 0..<10 {
            if rng1.next() != rng2.next() {
                same = false
                break
            }
        }
        XCTAssertFalse(same, "Different seeds should produce different sequences")
    }
    
    // MARK: - nextUInt64(upperBound:) Tests
    
    /// nextUInt64(upperBound:) 输出范围正确
    func testNextUInt64_outputInRange() {
        var rng = SeededRNG(seed: 42)
        let upperBound: UInt64 = 1000
        
        for _ in 0..<1000 {
            let value = rng.nextUInt64(upperBound: upperBound)
            XCTAssertLessThan(value, upperBound)
        }
    }
    
    /// nextUInt64(upperBound:) 边界情况：upperBound = 1
    func testNextUInt64_upperBoundOne() {
        var rng = SeededRNG(seed: 42)
        
        for _ in 0..<100 {
            let value = rng.nextUInt64(upperBound: 1)
            XCTAssertEqual(value, 0)
        }
    }
    
    /// nextUInt64(upperBound:) 边界情况：upperBound = 0
    func testNextUInt64_upperBoundZero() {
        var rng = SeededRNG(seed: 42)
        let value = rng.nextUInt64(upperBound: 0)
        XCTAssertEqual(value, 0)
    }
    
    /// nextUInt64(upperBound:) 分布均匀性（简单检验）
    func testNextUInt64_distributionUniformity() {
        var rng = SeededRNG(seed: 12345)
        let upperBound: UInt64 = 10
        var counts = [UInt64: Int]()
        
        let iterations = 10000
        for _ in 0..<iterations {
            let value = rng.nextUInt64(upperBound: upperBound)
            counts[value, default: 0] += 1
        }
        
        // 每个值应该出现约 1000 次（10000 / 10）
        // 允许 30% 偏差
        let expected = iterations / Int(upperBound)
        let tolerance = expected * 30 / 100
        
        for i in 0..<upperBound {
            let count = counts[i] ?? 0
            XCTAssertGreaterThan(count, expected - tolerance, "Value \(i) appeared too few times")
            XCTAssertLessThan(count, expected + tolerance, "Value \(i) appeared too many times")
        }
    }
    
    // MARK: - nextInt64(in:) Tests
    
    /// nextInt64(in:) 输出范围正确
    func testNextInt64_outputInRange() {
        var rng = SeededRNG(seed: 42)
        let range: ClosedRange<Int64> = -100...100
        
        for _ in 0..<1000 {
            let value = rng.nextInt64(in: range)
            XCTAssertTrue(range.contains(value))
        }
    }
    
    /// nextInt64(in:) 负数范围
    func testNextInt64_negativeRange() {
        var rng = SeededRNG(seed: 42)
        let range: ClosedRange<Int64> = -1000 ... -500
        
        for _ in 0..<100 {
            let value = rng.nextInt64(in: range)
            XCTAssertTrue(range.contains(value))
        }
    }
    
    // MARK: - nextDouble() Tests
    
    /// nextDouble() 输出范围 [0, 1)
    func testNextDouble_outputInRange() {
        var rng = SeededRNG(seed: 42)
        
        for _ in 0..<1000 {
            let value = rng.nextDouble()
            XCTAssertGreaterThanOrEqual(value, 0.0)
            XCTAssertLessThan(value, 1.0)
        }
    }
    
    // MARK: - Seed Generation Tests
    
    /// seed(from:timestamp:contentVersion:) 确定性
    func testSeedGeneration_deterministic() {
        let saveId = "test-save-123"
        let timestamp: Int64 = 1702900000
        let contentVersion = "1.0.0"
        
        let seed1 = SeededRNG.seed(from: saveId, timestamp: timestamp, contentVersion: contentVersion)
        let seed2 = SeededRNG.seed(from: saveId, timestamp: timestamp, contentVersion: contentVersion)
        
        XCTAssertEqual(seed1, seed2)
    }
    
    /// seed(from:timestamp:contentVersion:) 不同输入产生不同种子
    func testSeedGeneration_differentInputsDifferentSeeds() {
        let seed1 = SeededRNG.seed(from: "save1", timestamp: 1000, contentVersion: "1.0.0")
        let seed2 = SeededRNG.seed(from: "save2", timestamp: 1000, contentVersion: "1.0.0")
        let seed3 = SeededRNG.seed(from: "save1", timestamp: 2000, contentVersion: "1.0.0")
        let seed4 = SeededRNG.seed(from: "save1", timestamp: 1000, contentVersion: "1.0.1")
        
        XCTAssertNotEqual(seed1, seed2)
        XCTAssertNotEqual(seed1, seed3)
        XCTAssertNotEqual(seed1, seed4)
    }
    
    // MARK: - Zero State Protection
    
    /// state = 0 时自动修正为 1
    func testZeroStateProtection() {
        let rng1 = SeededRNG(seed: 0)
        XCTAssertEqual(rng1.state, 1)
        
        let rng2 = SeededRNG(state: 0)
        XCTAssertEqual(rng2.state, 1)
    }
}
