import Foundation

/// 确定性随机数生成器，使用 xorshift64 算法。
/// 存档必须保存 state，加载时恢复以保证离线结算确定性。
public struct SeededRNG: RandomNumberGenerator, Sendable {
    public private(set) var state: UInt64
    
    /// 从种子初始化
    public init(seed: UInt64) {
        // 确保 state 不为 0（xorshift64 要求）
        self.state = seed == 0 ? 1 : seed
    }
    
    /// 从存档状态恢复
    public init(state: UInt64) {
        self.state = state == 0 ? 1 : state
    }
    
    /// 生成下一个 UInt64 随机数（xorshift64 算法）
    public mutating func next() -> UInt64 {
        state ^= state << 13
        state ^= state >> 7
        state ^= state << 17
        return state
    }
    
    /// 生成 [0, 1) 范围的 Double
    public mutating func nextDouble() -> Double {
        Double(next()) / Double(UInt64.max)
    }
    
    /// 生成 [0, upperBound) 范围的 UInt64（拒绝采样，无 bias）
    /// 用于 Weighted Roulette 选择
    public mutating func nextUInt64(upperBound: UInt64) -> UInt64 {
        guard upperBound > 0 else { return 0 }
        
        // 拒绝采样：避免模运算导致的 bias
        // threshold = UInt64.max - (UInt64.max % upperBound)
        let threshold = UInt64.max - (UInt64.max % upperBound)
        
        var result: UInt64
        repeat {
            result = next()
        } while result >= threshold
        
        return result % upperBound
    }
    
    /// 生成 [min, max] 范围的 Int64
    public mutating func nextInt64(in range: ClosedRange<Int64>) -> Int64 {
        let span = UInt64(bitPattern: range.upperBound &- range.lowerBound) &+ 1
        let randomOffset = nextUInt64(upperBound: span)
        return range.lowerBound &+ Int64(bitPattern: randomOffset)
    }
    
    /// 从存档状态生成种子
    /// seed = hash(saveId + lastSaveTimestamp_UTC_seconds + contentVersion)
    public static func seed(from saveId: String, timestamp: Int64, contentVersion: String) -> UInt64 {
        var hasher = Hasher()
        hasher.combine(saveId)
        hasher.combine(timestamp)
        hasher.combine(contentVersion)
        let hashValue = hasher.finalize()
        return UInt64(bitPattern: Int64(hashValue))
    }
}
